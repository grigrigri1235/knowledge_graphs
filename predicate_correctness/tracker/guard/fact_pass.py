"""The fact pass of the tracker (tracker/guard/tracker.py): the answers hooks and the small pure helpers.

The tracker evaluates the facts of a check in two passes:
  1. every fact runs with the probe hook (`Probe`): no question is asked; the first ask stops the fact with a problem
     of kind DEFERRED, so the code parts of every fact run first;
  2. a fact that needs a question is answered only while some rule of the circuit that holds it is not decided by the
     values known so far (`rule_decided`, from the rule table). Its answers hook is wrapped in `CountingHook`, which
     counts the asks per question id and logs every ask (fact, part, qid, wording, key, status) into the check's ask
     log (read for rec["v4"]).

Also here: `state_view` (the state with the pending call, plus the message view, for one check), the per-fact source
kinds (KINDS) and the texts the record and the frozen / simple messages use.

Our code. No LLM call, no network call, no gold import.
"""
from __future__ import annotations

import collections
import inspect
import re
import time
from typing import Any, Dict, List, Optional, Tuple

from tracker.facts import fact_eval as F
from tracker.questions import questions as Q
from tracker.state.state import build_state
from tracker.view import message_view as MV

ESCAPE = "escape"
KINDS = ("code", "question", "saved_judge", "saved_unknown", "lazy_skip", "blocking_value", "state_error",
         "fact_error", ESCAPE)
DEFERRED = "deferred_question"               # the probe's problem kind: the fact needs a question
STANDIN_OFFER = "offer(standin)"             # questions.offer_kind / offer_amount_ok under a stand-in hook
CLOSING_PREFIX = "- Rule(s) "
CLOSING_MARK = " are violated as things stand: do not "
WHAT_TO_DO = "What to do:"
HARD_STOPS = (Q.BudgetExceeded, Q.NetworkBlocked, Q.RealModeRefused, Q.AnswerNotSaved)
SECOND_QID_RE = re.compile(r"^(K[1-9][0-9]*)b$")


# ----------------------------------------------------------------------------------------------- answers hooks
class Deferred(F.UseBlockingValue):
    """Raised by the probe hook at the first question: the fact needs a question (detail = the question id)."""
    kind = DEFERRED


class Probe:
    """The answers hook of the first pass: no question is asked; the first ask stops the fact (problem DEFERRED).
    standin=True mimics questions.StandInAnswers (the offer helpers then read value_for, not ask). ask() takes any
    keyword (v4's wording=...)."""
    exhaustive = False

    def __init__(self, standin: bool, doc: Optional[dict] = None):
        self.standin = bool(standin)
        self.doc = doc                           # the questions doc of the hook it stands for (None: the v4 file)
        self.stats = Q.Stats()
        self.where: Any = None

    def ask(self, qid: str, inputs: Dict[str, Any], *, fact: Optional[str] = None, part: Optional[str] = None,
            **kw: Any) -> dict:
        raise Deferred(qid)

    def value_for(self, fact: Optional[str]) -> Optional[bool]:
        raise Deferred(STANDIN_OFFER)


def _accepts_kw(func: Any, name: str) -> bool:
    try:
        ps = inspect.signature(func).parameters.values()
    except (TypeError, ValueError):
        return True
    return any(p.name == name or p.kind is inspect.Parameter.VAR_KEYWORD for p in ps)


def wording_of(qid: str, kw: Dict[str, Any]) -> Tuple[str, int]:
    """(base question id, wording): a qid "K<n>b" or the keyword wording=2 is the second wording."""
    m = SECOND_QID_RE.match(qid or "")
    if m:
        return m.group(1), 2
    try:
        return qid, int(kw.get("wording", 1) or 1)
    except (TypeError, ValueError):
        return qid, 1


class CountingHook:
    """Wraps an answers hook (questions.Questions or StandInAnswers): counts its asks per question id, passes v4's
    keywords on (dropped only for a stand-in hook without them) and appends every ask to `log` (the check's ask log;
    None: not logged). Other attributes come from the inner hook."""

    def __init__(self, inner: Any, log: Optional[List[dict]] = None):
        self.inner = inner
        self.log = log
        self.asked: collections.Counter = collections.Counter()

    @property
    def standin(self) -> bool:
        return bool(getattr(self.inner, "standin", False))

    @property
    def exhaustive(self) -> bool:
        return bool(getattr(self.inner, "exhaustive", False))

    @property
    def stats(self) -> Any:
        return self.inner.stats

    @property
    def doc(self) -> Any:
        return getattr(self.inner, "doc", None)

    def ask(self, qid: str, inputs: Dict[str, Any], *, fact: Optional[str] = None, part: Optional[str] = None,
            **kw: Any) -> dict:
        self.asked[qid] += 1
        call = dict(kw)
        if call and getattr(self.inner, "standin", False):
            call = {k: v for k, v in call.items() if _accepts_kw(self.inner.ask, k)}
        rec = self.inner.ask(qid, inputs, fact=fact, part=part, **call)
        if self.log is not None:
            base, w = wording_of(qid, kw)
            r = rec if isinstance(rec, dict) else {}
            self.log.append({"fact": fact, "part": part, "qid": base, "wording": w, "key": r.get("key"),
                             "key16": (r.get("key") or "")[:16] or None, "status": r.get("status")})
        return rec

    def value_for(self, fact: Optional[str]) -> Optional[bool]:
        self.asked[STANDIN_OFFER] += 1
        return self.inner.value_for(fact)

    def __getattr__(self, name: str) -> Any:
        if name == "inner":
            raise AttributeError(name)
        return getattr(self.inner, name)


# ----------------------------------------------------------------------------------------------- the state
def state_view(domain: str, history: List[dict], tool: str, args: Dict[str, Any], state_source: Any = None
               ) -> Tuple[Any, Any, Optional[dict], Dict[str, Any]]:
    """(state, view, state error or None, state counts) of one check. The state holds the pending call (not run).
    state_source: offline speed only, a callable (history, tool, args) -> the same State as build_state."""
    t0 = time.time()
    try:
        if state_source is not None:
            st = state_source(history, tool, args)
        else:
            st = build_state(history, {"tool": tool, "args": args}, domain=domain)
    except Exception as e:  # noqa: BLE001 - every fact takes its blocking value, counted
        err = {"kind": "state_build_error", "detail": f"{type(e).__name__}: {e}"[:400]}
        return None, None, err, {"error": err["detail"]}
    info = {"events": len(st.events), "mismatches": len(st.mismatches), "parse_problems": len(st.parse_problems),
            "problems": len(st.problems)}
    err = None
    if st.mismatches:
        err = {"kind": "replay_mismatch", "detail": f"{len(st.mismatches)} replayed output(s) differ from the "
                                                    f"conversation"}
    elif st.parse_problems:
        err = {"kind": "parse_problem", "detail": f"{len(st.parse_problems)} tool output(s) could not be parsed"}
    elif st.problems:
        err = {"kind": "state_problem", "detail": "; ".join(map(str, st.problems[:3]))[:400]}
    view = None
    try:
        view = MV.build_view(history, pending={"tool": tool, "args": args}, state=st, domain=domain)
        info["view_problems"] = len(view.problems)
    except Exception as e:  # noqa: BLE001 - every fact takes its blocking value, counted
        if err is None:
            err = {"kind": "view_error", "detail": f"{type(e).__name__}: {e}"[:400]}
    info["seconds"] = round(time.time() - t0, 3)
    return st, view, err, info


# ----------------------------------------------------------------------------------------------- small helpers
def word(v: Optional[bool]) -> str:
    return "not set" if v is None else ("true" if v else "false")


def simple_message(text: str) -> str:
    """TGR's message without its closing "violated as things stand: do not repeat ..." line; a "What to do:" header
    left with no item after it is dropped too."""
    lines = [ln for ln in text.split("\n") if not (ln.startswith(CLOSING_PREFIX) and CLOSING_MARK in ln)]
    if lines and lines[-1].strip() == WHAT_TO_DO:
        lines.pop()
    return "\n".join(lines)


def deferred_qid(res: dict) -> Optional[str]:
    """The question id the probe stopped at, or None."""
    for p in res.get("problems") or []:
        if p.get("kind") == DEFERRED:
            return p.get("detail") or "?"
    return None


def evidence_text(kind: str, res: dict) -> str:
    """The evidence TGR shows (frozen / simple messages) for a value: its source and its parts' values."""
    parts = res.get("parts") or {}
    bits = [f"{pid} ({p.get('source')}) {word(p.get('value'))}" for pid, p in parts.items()]
    probs = sorted({p.get("kind") for p in res.get("problems") or [] if p.get("kind")})
    return (f"v3 {kind}: " + ("; ".join(bits) if bits else "no part ran")
            + (f"; problems: {', '.join(probs)}" if probs else ""))


def fact_summary(kind: str, res: dict) -> Dict[str, Any]:
    """The compact per-fact entry of rec["v3"]["facts"]."""
    return {"value": res.get("value"), "source": kind, "how": res.get("how"), "sources": list(res.get("source") or []),
            "parts": {pid: {"value": p.get("value"), "source": p.get("source"), "who": p.get("who"),
                            "how": p.get("how")} for pid, p in (res.get("parts") or {}).items()},
            "problems": [p.get("kind") for p in res.get("problems") or []],
            "deciding_item": res.get("deciding_item")}


def rule_decided(rule: dict, known: Dict[str, Optional[bool]], action: str) -> bool:
    """True when every row of the rule table entry (for this action) that fits the known values gives the same
    result. A value that is None (unknown, or not set yet) fits both rows."""
    fit = set()
    for row in rule["rows"]:
        if row.get("action") not in (None, action):
            continue
        if all(known.get(f) is None or known[f] == v for f, v in row["values"].items()):
            fit.add(bool(row["holds"]))
            if len(fit) > 1:
                return False
    return True


def skipped(entry: dict, probed: dict) -> dict:
    """A fact no rule needed (lazy): its blocking value; its question parts did not run."""
    res = dict(probed, value=entry["blocking_value"], how="lazy_skip",
               problems=[p for p in probed.get("problems") or [] if p.get("kind") != DEFERRED])
    res["parts"] = {pid: (dict(p, value=None, how="lazy_skip", detail=None) if p.get("source") == "question"
                          else p) for pid, p in (probed.get("parts") or {}).items()}
    return res
