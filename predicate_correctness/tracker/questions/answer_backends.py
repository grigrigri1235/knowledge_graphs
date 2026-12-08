"""Answer backend pieces and their guards: the error classes, the network block, SavedBackend (saved answers only),
Budget, check_real_mode and the client of the paid call. The fake and real backends (FakeBackend, RealBackend) are
in questions.py; the questions file functions are read through questions (lazily)."""
from __future__ import annotations

import os
import re
import socket
import sys
import threading
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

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
    """The questions file is not well formed (or a text changed without a new version / hash)."""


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
