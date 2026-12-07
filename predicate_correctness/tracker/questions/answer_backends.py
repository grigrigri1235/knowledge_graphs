"""Answer backends and their guards: the error classes, the network block, FakeBackend (policy answers),
SavedBackend (saved answers only), RealBackend (the paid call, with Budget and check_real_mode). Moved
verbatim from questions.py (P4a.2); the questions file functions are read through questions (lazily)."""
from __future__ import annotations

import collections
import json
import os
import re
import socket
import sys
import threading
import time
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from tracker import env  # noqa: E402

RUNNER_UTILS = os.path.join(env.TGR_ROOT, "utility", "utils.py")   # read as text only (the endpoint)
ANSWERS = ("yes", "no", "unclear")
HARD_CEILING_USD = 95.0          # the plan's total cap (progress.md); a budget above it is refused as a typo
RESERVE_OUTPUT_TOKENS = 4000     # the budget stop reserves this many output tokens for the next call
MAX_OUTPUT_TOKENS = 16000        # as the judge (repro_core/config.json); the answer is never cut short on purpose
REQUEST_TIMEOUT_S = 420
FAKE_QUOTE_WORDS = 8


def _Q():
    from tracker.questions import questions
    return questions


# ----------------------------------------------------------------------------------------------- errors

class QuestionsFileError(ValueError):
    """questions_v3.json is not well formed (or a text changed without a new version / hash)."""


class NetworkBlocked(RuntimeError):
    """A network socket was refused by the audit hook of block_network()."""


class RealModeRefused(RuntimeError):
    """Real mode cannot start: no approval words, no budget, or the network is blocked in this process."""


class BudgetExceeded(RuntimeError):
    """The next real call could pass the dollar or the call budget: a hard stop (never a fact value)."""


class AnswerNotSaved(RuntimeError):
    """SavedBackend: the answer of this question and input is not in the answers file."""


class RealCallFailed(RuntimeError):
    """A real call failed on every attempt."""


# ----------------------------------------------------------------------------------------------- the network block

_NET: Dict[str, Any] = {"installed": False, "events": []}
_NET_LOCK = threading.Lock()
NET_EVENTS = frozenset({"socket.connect", "socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr",
                        "socket.getnameinfo", "socket.sendto", "socket.sendmsg", "urllib.Request",
                        "http.client.connect", "http.client.send"})
_INET = {-1, int(socket.AF_INET), int(getattr(socket, "AF_INET6", socket.AF_INET))}


def _net_hook(event: str, args: tuple) -> None:
    hit = event in NET_EVENTS
    if not hit and event == "socket.__new__" and len(args) >= 2:
        try:
            hit = int(args[1]) in _INET
        except (TypeError, ValueError):
            hit = True
    if hit:
        with _NET_LOCK:
            _NET["events"].append(event)
        raise NetworkBlocked(f"network refused by the v3 question block (audit event {event})")


def block_network() -> None:
    """Install the audit hook that refuses every network socket (once per process; it cannot be removed)."""
    with _NET_LOCK:
        if _NET["installed"]:
            return
        _NET["installed"] = True
    sys.addaudithook(_net_hook)


def network_blocked() -> bool:
    return bool(_NET["installed"])


def network_events() -> List[str]:
    """The refused network attempts so far (the dry run must report 0)."""
    with _NET_LOCK:
        return list(_NET["events"])


# ----------------------------------------------------------------------------------------------- answers: backends

def _first_words(text: str, n: int = FAKE_QUOTE_WORDS) -> str:
    return " ".join(_Q().normalize_text(text).split()[:n])


class FakeBackend:
    """Deterministic fake answers. policy: "yes" (with a valid quote: the first words of the named message), "no",
    "unclear", "bad_quote" (yes with a quote that is in no message), a dict {cache key or (qid, normalized first quote
    source): answer dict or answer word} with `default` for the rest, or a function(qid, inputs, norm) -> answer dict
    or word. exhaustive=True: ask_first_yes asks every candidate (for the dry run's upper bound)."""
    name = "fake"

    def __init__(self, policy: Any = "yes", default: str = "no", exhaustive: bool = False):
        if isinstance(policy, str) and policy not in ("yes", "no", "unclear", "bad_quote"):
            raise ValueError(f"unknown fake policy {policy!r}")
        self.policy = policy
        self.default = default
        self.exhaustive = exhaustive
        self.calls = 0

    def _word(self, word: str, qid: str, inputs: Dict[str, Any]) -> dict:
        if word == "yes":
            src = _Q().quote_sources(qid, inputs)
            return {"answer": "yes", "quote": _first_words(src[0]) if src else ""}
        if word == "bad_quote":
            return {"answer": "yes", "quote": "zz this quote is in no message zz"}
        if word in ("no", "unclear"):
            return {"answer": word, "quote": ""}
        raise ValueError(f"unknown fake answer {word!r}")

    def answer(self, *, qid: str, inputs: Dict[str, Any], norm: Dict[str, Any], key: str, **_: Any) -> dict:
        self.calls += 1
        p = self.policy
        if callable(p):
            out = p(qid, inputs, norm)
        elif isinstance(p, dict):
            src = _Q().quote_sources(qid, inputs)
            out = p.get(key, p.get((qid, _Q().normalize_text(src[0]) if src else ""), self.default))
        else:
            out = p
        return self._word(out, qid, inputs) if isinstance(out, str) else dict(out)


class SavedBackend:
    """Answers from the store only (p12's re-run with meaning = tiny). A missing answer raises AnswerNotSaved."""
    name = "saved"
    exhaustive = False

    def answer(self, *, qid: str, key: str, **_: Any) -> dict:
        raise AnswerNotSaved(f"{qid}: answer {key[:16]}... is not saved")


def check_real_mode(approved: Any, max_usd: Any, max_calls: Any) -> Tuple[str, float, int]:
    """The guards of real mode. Raises RealModeRefused unless: the user's approval words are given (a real text, not
    a placeholder), a dollar budget 0 < max_usd <= HARD_CEILING_USD, a call budget max_calls >= 1, and this process
    does not block the network."""
    if not isinstance(approved, str) or len(approved.strip()) < 8 or re.search(r"[<>]", approved) \
            or approved.strip().lower() in ("yes", "approved", "ok", "proceed", "go ahead"):
        raise RealModeRefused("real mode needs --approved \"<the user's own approval words for this paid step>\" "
                              "(at least 8 characters, not a placeholder)")
    try:
        usd = float(max_usd)
    except (TypeError, ValueError):
        raise RealModeRefused("real mode needs a dollar budget (--max-usd)") from None
    if not 0 < usd <= HARD_CEILING_USD or usd != usd:
        raise RealModeRefused(f"the dollar budget must be > 0 and <= {HARD_CEILING_USD} (got {max_usd!r})")
    if isinstance(max_calls, bool) or not isinstance(max_calls, int) or max_calls < 1:
        raise RealModeRefused(f"real mode needs a call budget (--max-calls, an integer >= 1; got {max_calls!r})")
    if network_blocked():
        raise RealModeRefused("this process blocks the network (block_network() ran): real mode cannot start here")
    return approved.strip(), usd, max_calls


class Budget:
    """The hard stop of real mode: a dollar and a call budget at the logged list price."""

    def __init__(self, max_usd: float, max_calls: int, price: Dict[str, float]):
        self.max_usd = float(max_usd)
        self.max_calls = int(max_calls)
        self.pin = price["input_per_m"] / 1e6
        self.pout = price["output_per_m"] / 1e6
        self.spent = 0.0
        self.calls = 0
        self.stopped: Optional[str] = None       # set once the stop fired: no later call starts (thread-safe)
        self._lock = threading.Lock()

    def worst_next(self, est_input_tokens: int) -> float:
        return est_input_tokens * self.pin + RESERVE_OUTPUT_TOKENS * self.pout

    def stop(self, reason: str) -> None:
        """Fire the stop by hand (e.g. another worker stopped): every later reserve() raises BudgetExceeded."""
        with self._lock:
            self.stopped = self.stopped or reason

    def reserve(self, est_input_tokens: int) -> None:
        """Count one call, or raise BudgetExceeded if it could pass a budget. Once the stop fired, it stays: no new
        call starts afterwards, even a smaller one that would still fit (several threads share one budget)."""
        with self._lock:
            if self.stopped:
                raise BudgetExceeded(f"the budget stop already fired: {self.stopped}")
            if self.calls + 1 > self.max_calls:
                self.stopped = f"call budget reached: {self.calls} of {self.max_calls} calls made"
                raise BudgetExceeded(self.stopped)
            nxt = self.worst_next(est_input_tokens)
            if self.spent + nxt > self.max_usd:
                self.stopped = (f"dollar budget: spent ${self.spent:.4f}, the next call could cost up to "
                                f"${nxt:.4f}, budget ${self.max_usd:.2f}")
                raise BudgetExceeded(self.stopped)
            self.calls += 1

    def cost(self, input_tokens: int, output_tokens: int) -> float:
        return input_tokens * self.pin + output_tokens * self.pout

    def spend(self, usd: float) -> None:
        with self._lock:
            self.spent += usd


def runner_endpoint(path: str = RUNNER_UTILS) -> str:
    """The Azure endpoint of the runner copy's client (read as text; the copy is never imported)."""
    with open(path, encoding="utf-8") as f:
        m = re.search(r'^endpoint\s*=\s*"([^"]+)"', f.read(), re.M)
    if not m:
        raise RealModeRefused(f"no endpoint in {path}")
    return m.group(1)


def make_client(timeout: float = REQUEST_TIMEOUT_S):
    """The Azure AI Foundry client, built like the runner copy's (utility/utils.py: endpoint + Managed Identity),
    with a timeout and no hidden retries. Needs the venv (openai, azure.identity). Only RealBackend calls it."""
    from azure.identity import ManagedIdentityCredential, get_bearer_token_provider   # venv only
    from openai import OpenAI                                                          # venv only
    provider = get_bearer_token_provider(ManagedIdentityCredential(), "https://ai.azure.com/.default")

    class _Token:
        def __call__(self):
            return provider()

        def __str__(self):
            return provider()

    return OpenAI(base_url=runner_endpoint(), api_key=_Token(), timeout=timeout, max_retries=0)


def parse_answer(text: Any) -> Optional[dict]:
    """{"answer", "quote"} from the model's JSON text, or None when it is not that."""
    try:
        d = json.loads(text) if isinstance(text, str) else None
    except ValueError:
        return None
    if not isinstance(d, dict) or d.get("answer") not in ANSWERS or not isinstance(d.get("quote", ""), str):
        return None
    return {"answer": d["answer"], "quote": d.get("quote", "")}


class RealBackend:
    """Real answers (p12 only, never run by p8). See check_real_mode() for the guards and Budget for the stop."""
    name = "real"
    exhaustive = False

    def __init__(self, approved: str, max_usd: float, max_calls: int, *, client: Any = None,
                 doc: Optional[dict] = None, log: Optional[Callable[[str], None]] = None, attempts: int = 3,
                 sleep: Callable[[float], None] = time.sleep):
        self.approved, usd, calls = check_real_mode(approved, max_usd, max_calls)
        self.doc = doc or _Q().load_questions()
        self.price = {"input_per_m": self.doc["price"]["input_per_m"],
                      "output_per_m": self.doc["price"]["output_per_m"]}
        self.budget = Budget(usd, calls, self.price)
        self._client = client
        self._client_lock = threading.Lock()
        self.log = log or (lambda s: None)
        self.attempts = attempts
        self.sleep = sleep
        self.usage = collections.Counter()

    def client(self):
        with self._client_lock:
            if self._client is None:
                self._client = make_client()
            return self._client

    def answer(self, *, qid: str, prompt: Dict[str, str], **_: Any) -> dict:
        est = _Q().estimate_tokens(prompt["system"] + prompt["user"]) + 60          # + the schema
        last: Optional[BaseException] = None
        for attempt in range(self.attempts):
            self.budget.reserve(est)                                           # raises BudgetExceeded
            t0 = time.time()
            try:
                resp = self.client().responses.create(
                    model=self.doc["model"],
                    input=[{"role": "system", "content": prompt["system"]},
                           {"role": "user", "content": prompt["user"]}],
                    reasoning={"effort": self.doc["effort"]},
                    max_output_tokens=MAX_OUTPUT_TOKENS,
                    text={"format": {"type": "json_schema", "name": self.doc["schema_name"],
                                     "schema": self.doc["schema"], "strict": True}})
            except Exception as e:                       # noqa: BLE001 - transient API errors: retried, counted
                last = e
                self.budget.spend(est * self.budget.pin)          # counted as if the input was billed
                self.usage["failed_attempts"] += 1
                self.log(f"{qid}: attempt {attempt + 1} failed: {type(e).__name__}: {e}")
                self.sleep(min(30.0, 2.0 * 2 ** attempt))
                continue
            u = getattr(resp, "usage", None)
            tin = int(getattr(u, "input_tokens", 0) or 0)
            tout = int(getattr(u, "output_tokens", 0) or 0)
            reasoning = int(getattr(getattr(u, "output_tokens_details", None), "reasoning_tokens", 0) or 0)
            cached = int(getattr(getattr(u, "input_tokens_details", None), "cached_tokens", 0) or 0)
            cost = self.budget.cost(tin, tout)
            self.budget.spend(cost)
            for k, v in (("calls", 1), ("input_tokens", tin), ("output_tokens", tout),
                         ("reasoning_tokens", reasoning), ("cached_tokens", cached)):
                self.usage[k] += v
            text = getattr(resp, "output_text", None)
            parsed = parse_answer(text)
            out = dict(parsed or {"answer": "unclear", "quote": ""})
            out.update(raw=text, bad_output=parsed is None, api_status=getattr(resp, "status", None),
                       usage={"input_tokens": tin, "output_tokens": tout, "reasoning_tokens": reasoning,
                              "cached_tokens": cached},
                       cost_usd=round(cost, 8), spent_usd=round(self.budget.spent, 8),
                       seconds=round(time.time() - t0, 3), model=self.doc["model"], effort=self.doc["effort"])
            self.log(f"{qid}: {out['answer']} (${cost:.6f}; spent ${self.budget.spent:.4f} of "
                     f"${self.budget.max_usd:.2f}; calls {self.budget.calls} of {self.budget.max_calls})")
            return out
        raise RealCallFailed(f"{qid}: {self.attempts} attempts failed: {last}")
