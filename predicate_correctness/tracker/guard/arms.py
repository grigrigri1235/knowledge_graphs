"""The arm registry: {arm name: factory}. Every guard of a run or an offline check is built here.

    guard, info = arms.build(arm, domain, mode="live", tools_info=..., answers=...)       # the runner
    session, info = arms.build("tgr_tracker_v4", domain, mode="offline", answers=hook)  # the offline eval
    frozen, info = arms.build("tgr_frozen", domain, mode="offline")                     # offline_base's "frozen"

Arms (the names are data: run.json, episode lines, rows; keep them):
  none            live: the copy's no-guard (repro_online.guards.build("none", ...)).
  direct          live: the copy's DirectGuard with our policy loader (tracker/guard/direct.py).
  tgr_frozen      live: frozen TGR with its own judge (frozen_tgr.build_online); offline: GivenJudgeTGR (build_offline).
  tgr_tracker_v4  the v4 tracker in a guard session (tracker/guard/session.py), every mode.

The info strings are stored in run.json; they are kept byte-identical (they still name some old files).
Our code: never imports a scoring or runner module.
"""
from __future__ import annotations

import functools
import hashlib
from typing import Any, Callable, Dict, List, Optional, Tuple

from tracker.guard import session as SN

ARMS = ("none", "direct", "tgr_frozen", "tgr_tracker_v4")
TRACKER_ARM = "tgr_tracker_v4"
LIVE_SWITCHES = SN.LIVE_SWITCHES


def _sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def _live_only(arm: str, mode: str) -> None:
    if mode != "live":
        raise ValueError(f"arm {arm!r} has no {mode} guard (live only)")


def _none(domain: str, mode: str, tools_info: Optional[list], answers: Any, **kw: Any) -> Tuple[Any, dict]:
    _live_only("none", mode)
    from repro_online import guards
    g = guards.build("none", domain, tools_info)
    return g, {"arm": "none", "built_by": "repro_online.guards.build('none', domain, tools_info) (copy)"}


def _direct(domain: str, mode: str, tools_info: Optional[list], answers: Any, **kw: Any) -> Tuple[Any, dict]:
    _live_only("direct", mode)
    from tracker.guard import direct as DF
    g = DF.direct_guard(domain)
    return g, {"arm": "direct", "built_by": "tracker/guard/direct_facts_v3.py direct_guard(domain): the copy's "
                                            "DirectGuard with the policy loader (check() unchanged)",
               "class": f"{type(g).__module__}.{type(g).__qualname__}", "effort": g.effort,
               "policy_sha256": _sha256_text(g.policy)}


def _frozen(domain: str, mode: str, tools_info: Optional[list], answers: Any, **kw: Any) -> Tuple[Any, dict]:
    from tracker.guard import frozen_tgr as FT                 # the copy's own builder (unchanged)
    if mode == "live":
        g, info = FT.build_online(domain, tools_info)
        return g, dict(info, arm="tgr_frozen",
                       built_by_v4="tracker/runner/run_online.py build_guard('tgr_frozen', ...) (v2 runner)")
    return FT.build_offline(domain), {"arm": "tgr_frozen", "mode": mode}


def _tracker(domain: str, mode: str, tools_info: Optional[list], answers: Any, **kw: Any) -> Tuple[Any, dict]:
    if mode == "live" and answers is None:
        raise ValueError("the tgr_tracker_v4 arm needs the answers hook")
    s = SN.open(domain, answers, mode, tools=tools_info, **kw)
    return s, dict(s.info, arm=TRACKER_ARM)


FACTORIES: Dict[str, Callable[..., Tuple[Any, dict]]] = {
    "none": _none, "direct": _direct, "tgr_frozen": _frozen, TRACKER_ARM: _tracker}


def build(arm: str, domain: str, *, mode: str = "live", tools_info: Optional[list] = None, answers: Any = None,
          **switches: Any) -> Tuple[Any, dict]:
    """(guard object, info) of one arm and domain. Unknown arms are refused before any import of the copy."""
    if arm not in FACTORIES:
        raise ValueError(f"unknown arm {arm!r} (arms: {ARMS})")
    return FACTORIES[arm](domain, mode, tools_info, answers, **switches)


# ----------------------------------------------------------------------------------------------- offline registry
# tracker/guard/offline_base.py's registry (decide / guard_for): factory(domain) -> a TGR-like object with set_given and
# _step. The v4 variants by name (a tracker, saved_judge):
OFFLINE_VARIANTS: Dict[str, Dict[str, Any]] = {
    "v4": {"messages": "frozen", "lazy": True},
    "v4_rule": {"messages": "rule", "lazy": True},
    "v4_full": {"messages": "frozen", "lazy": False},
}


def offline_guard(arm: str, domain: str, **switches: Any) -> Any:
    """The raw TGR object of an arm for offline_base's registry."""
    g, _ = build(arm, domain, mode="offline", **switches)
    return g.guard if isinstance(g, SN.Session) else g


def register_offline(names: Optional[List[str]] = None) -> List[str]:
    """Add the v4 offline variants to offline_base's registry (once per process)."""
    from tracker.guard import offline_base as O
    done = []
    for name in (names or list(OFFLINE_VARIANTS)):
        if name not in O.GUARDS:
            O.register_guard(name, functools.partial(offline_guard, TRACKER_ARM, **OFFLINE_VARIANTS[name]))
        done.append(name)
    return done
