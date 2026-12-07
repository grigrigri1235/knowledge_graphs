"""Meters: the tiny-question meter (TinyMeter), the judge meter (JudgeMeter) and the tracker part of a check record."""
from __future__ import annotations

import threading
from typing import Any, Callable, Dict, Optional

from tracker.runner.common import TINY_CALL_FAILURES


class TinyMeter:
    """Per-thread cost of the tiny questions: the backend's budget.spend (real mode: every call's list price, and
    the estimate of a failed attempt) and the backend calls, for the check in progress and for the episode."""

    def __init__(self, backend: Any):
        self.backend = backend
        self._tls = threading.local()
        self.total = {"calls": 0, "usd": 0.0}
        self._lock = threading.Lock()
        inner = backend.answer
        backend.answer = self._answer(inner)
        budget = getattr(backend, "budget", None)
        if budget is not None:
            spend = budget.spend

            def metered_spend(usd, _spend=spend):
                _spend(usd)
                self._add(usd=float(usd))
            budget.spend = metered_spend

    def _st(self) -> dict:
        st = getattr(self._tls, "st", None)
        if st is None:
            st = self._tls.st = {"check": {"calls": 0, "usd": 0.0}, "episode": {"calls": 0, "usd": 0.0}}
        return st

    def _add(self, calls: int = 0, usd: float = 0.0) -> None:
        st = self._st()
        for k in ("check", "episode"):
            st[k]["calls"] += calls
            st[k]["usd"] += usd
        with self._lock:
            self.total["calls"] += calls
            self.total["usd"] += usd

    def _answer(self, inner: Callable) -> Callable:
        def answer(**kw):
            self._add(calls=1)
            try:
                return inner(**kw)
            except Exception as e:  # noqa: BLE001 - remembered for the check, then raised as before
                if is_tiny_call_failure(e):
                    self._st()["failed"] = f"{type(e).__name__}: {e}"[:400]
                raise
        return answer

    def start_episode(self) -> None:
        self._st()["episode"] = {"calls": 0, "usd": 0.0}

    def start_check(self) -> None:
        st = self._st()
        st["check"] = {"calls": 0, "usd": 0.0}
        st["failed"] = None

    def check_failed(self) -> Optional[str]:
        """The failed real tiny-question call of the check in progress (None if none)."""
        return self._st().get("failed")

    def check(self) -> dict:
        return dict(self._st()["check"])

    def episode(self) -> dict:
        return dict(self._st()["episode"])


def is_tiny_call_failure(e: BaseException) -> bool:
    """A failed real tiny-question API call (questions.RealCallFailed, by class name: v3 code is not imported here)."""
    return any(c.__name__ in TINY_CALL_FAILURES for c in type(e).__mro__)


def is_api_fact_error(err: Any) -> bool:
    """A v4 (or v3) fact error that came from a failed real tiny-question call (not an exception in the fact code)."""
    if not isinstance(err, dict):
        return False
    return err.get("error") in TINY_CALL_FAILURES or any(f"{n}:" in str(err.get("detail") or "")
                                                         for n in TINY_CALL_FAILURES)


class TinyQuestionCallFailed(RuntimeError):
    """A v4 check needed a tiny question whose real API call failed: the unit becomes an error line (re-run once,
    then its group is dropped), as an API error of any other arm."""


TRACKER_PART_KEYS = ("v3", "v4")          # the tracker's parts of a check record (code_change_map.md section 0.1:


def tracker_part(rec: Optional[dict]) -> dict:
    """The state and fact errors of a v4 guard record: rec["v3"]'s lists (TrackerTGRv4 keeps TrackerTGRv3's
    record) plus rec["v4"]'s, if it has its own. {"state_errors": [...], "fact_errors": [...]}."""
    rec = rec or {}
    out: Dict[str, list] = {"state_errors": [], "fact_errors": []}
    for k in TRACKER_PART_KEYS:
        part = rec.get(k)
        if isinstance(part, dict):
            for f in out:
                out[f] += list(part.get(f) or [])
    return out


def finish_v4_check(rec: dict, meter: "TinyMeter") -> dict:
    """The online wrapper's part of a v4 check: the tiny questions' cost and calls go into the record's usage; a
    failed real tiny-question call raises TinyQuestionCallFailed (audit B #2)."""
    c = meter.check()
    u = rec.setdefault("usage", {"n_llm_calls": 0, "cost_usd": 0.0})
    u["n_llm_calls"] = int(u.get("n_llm_calls") or 0) + c["calls"]
    u["cost_usd"] = round(float(u.get("cost_usd") or 0.0) + c["usd"], 8)
    if c["calls"]:
        by = dict(u.get("calls_by_stage") or {})
        by["tiny_question"] = by.get("tiny_question", 0) + c["calls"]
        u["calls_by_stage"] = by
    rec["tiny_questions"] = {"backend_calls": c["calls"], "cost_usd": round(c["usd"], 8)}
    api = [e for e in (tracker_part(rec).get("fact_errors") or []) if is_api_fact_error(e)]
    failed = meter.check_failed()
    if failed or api:
        raise TinyQuestionCallFailed(f"a tiny question's API call failed in a v4 check: "
                                     f"{failed or api[0].get('detail')}"[:500])
    return rec


class JudgeMeter:
    """Per-thread judge cost of the LLM arms (audit B #4): wraps the copy's repro_runtime.calls.Meter.add (a pass-
    through: every judge call of Direct, Direct + facts and frozen TGR goes through a Meter), priced as the copy's
    Meter.summary (calls.cost of the tokens; cache hits at their first price). Only error lines use it."""

    def __init__(self):
        self._tls = threading.local()
        self.total = {"calls": 0, "usd": 0.0}
        self._lock = threading.Lock()

    def install(self, calls_module: Any) -> None:
        M = calls_module.Meter
        if getattr(M.add, "_v3_judge_meter", None) is not None:
            M.add = M.add._v3_inner
        inner, price, meter = M.add, calls_module.cost, self

        def add(self_, stage, effort, hit, usage, seconds, n=1):
            out = inner(self_, stage, effort, hit, usage, seconds, n=n)
            try:
                usd = float(price(float((usage or {}).get("input_tokens", 0) or 0),
                                  float((usage or {}).get("output_tokens", 0) or 0)))
            except Exception:  # noqa: BLE001 - the meter never changes the guard's work
                usd = 0.0
            meter._add(int(n or 1), usd)
            return out
        add._v3_judge_meter = self
        add._v3_inner = inner
        M.add = add

    def _st(self) -> dict:
        st = getattr(self._tls, "st", None)
        if st is None:
            st = self._tls.st = {"calls": 0, "usd": 0.0}
        return st

    def _add(self, calls: int, usd: float) -> None:
        st = self._st()
        st["calls"] += calls
        st["usd"] += usd
        with self._lock:
            self.total["calls"] += calls
            self.total["usd"] += usd

    def start_episode(self) -> None:
        self._tls.st = {"calls": 0, "usd": 0.0}

    def episode(self) -> dict:
        return dict(self._st())
