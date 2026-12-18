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

ARMS = ("none", "direct", "tgr_frozen", "tgr_tracker_v4", "tracker_v5")
TRACKER_ARM = "tgr_tracker_v4"
V5_ARM = "tracker_v5"
V5_DATA_REL = ("data", "v5")                 # data/v5/<domain>/: O.json (or O0.json), rule_set.json, rule_table_<d>.json,
                                             # facts.json, questions.json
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


def v5_files(domain: str, data_dir: Optional[str] = None) -> Dict[str, str]:
    """The v5 files of a domain (data_dir = the folder that holds them; default data/v5/<domain>)."""
    import os
    from tracker import env
    d = data_dir or os.path.join(env.ROOT, *V5_DATA_REL, domain)
    o = os.path.join(d, "O.json")
    if not os.path.isfile(o):
        o = os.path.join(d, "O0.json")
    return {"dir": d, "o": o, "rules_dir": d, "rule_table": os.path.join(d, f"rule_table_{domain}.json"),
            "facts": os.path.join(d, "facts.json"), "questions": os.path.join(d, "questions.json")}


def _env_package_missing(domain: str, e: BaseException) -> bool:
    """True when `e` says "this domain has no env package". Any other error (a broken package, a bad data file, a
    missing dependency of the package) is not that and must be raised."""
    if isinstance(e, FileNotFoundError):
        from tracker.state import tau_copy
        import os
        want = os.path.join(tau_copy.ENVS_DIR, domain)
        return os.path.abspath(str(getattr(e, "filename", "") or "")).startswith(os.path.abspath(want) + os.sep)
    if isinstance(e, ModuleNotFoundError):                 # the package itself, not one of its imports
        return e.name is None or e.name.startswith((f"_pc_tau_copy_{domain}", f"tau_bench.envs.{domain}"))
    return False


def offline_v5_source(domain: str, o: Any, policy_text: Optional[str] = None) -> Callable[..., Any]:
    """Offline state source of the v5 arm: kinds, tool spec and today from O. With an env package for the domain the
    database is rebuilt by replaying the saved run (the replay uses the env's own tool code). Without one there is no
    replay: the state holds the shown objects only, and database reads fail closed (empty database). Decided ONCE,
    here: only "the domain has no env package" gives the empty database; any other load error is raised. The result
    has `.label`: "rebuilt" or "empty_db"."""
    from tracker.state import live_db, state as S
    kinds, spec = live_db.kinds_from_o(o), live_db.spec_from_o(o)
    today = S.today_from_text(policy_text)
    try:
        S.load_db(domain)
        has_pkg = True
    except Exception as e:  # noqa: BLE001 - classified below
        if not _env_package_missing(domain, e):
            raise
        has_pkg = False

    def source(history: List[dict], tool: str, args: Dict[str, Any]) -> Any:
        if not has_pkg:
            return live_db.build_live_state(history, {"tool": tool, "args": args}, domain=domain,
                                            provider=dict, o=o, policy_text=policy_text)
        st = S.Tracker(domain, db=S.load_db(domain), kinds=kinds, spec=spec, today=today).feed(history).finish()
        st.pending = S.normalize_action({"tool": tool, "args": args})
        return st
    source.label = "rebuilt" if has_pkg else "empty_db"      # type: ignore[attr-defined]
    return source


def v4_helpers_used(fdoc: dict, scope_helpers: Any) -> List[str]:
    """Names of the helpers the parts of a facts doc call that are not in the v5 scope (O's helpers, v5_window, the v5
    ask). Must run inside bind_v5. Expressions that do not parse are left to FF.validate."""
    from tracker.facts import expr as L
    from tracker.facts import fact_eval as FE
    bad = set()
    for e in ((fdoc or {}).get("facts") or {}).values():
        for part in ((e or {}).get("parts") or {}).values():
            expr = part.get("expr") if isinstance(part, dict) else None
            if not isinstance(expr, str) or not expr.strip():
                continue
            try:
                used = FE.validate_expr(expr, None, (FE.ITEM,))["helpers"]
            except (L.LookupFormatError, FE.UnknownName):
                continue
            bad.update(h for h in used if h not in scope_helpers)
    return sorted(bad)


def build_v5_tracker(domain: str, tools_info: Optional[list], answers: Any, *, mode: str, data_dir: Optional[str] = None,
                     **kw: Any) -> Tuple[Any, dict]:
    """The v4 guard on the v5 files. Fact evaluation runs inside bind_v5 (v5 questions); the state source is the live
    database online (live_db.bind(env) wraps the episode, see the runner); offline it stays the rebuilt database."""
    import json
    import os
    from tracker.extract import ontology as ONT
    from tracker.extract.runtime_v5 import bind_v5
    from tracker.facts import fact_file as FF
    from tracker.state import live_db
    f = v5_files(domain, data_dir)
    o = ONT.load(f["o"])
    with open(f["questions"], encoding="utf-8") as fh:
        qdoc = json.load(fh)
    with open(f["facts"], encoding="utf-8") as fh:
        fdoc_raw = json.load(fh)
    with open(os.path.join(f["rules_dir"], "rule_set.json"), encoding="utf-8") as fh:
        rule_set = json.load(fh)
    with open(f["rule_table"], encoding="utf-8") as fh:
        rule_table = json.load(fh)
    if answers is not None and getattr(answers, "v5_doc", False) is not True:   # no hook at all is fine; a non-v5 one: fail closed (R3-5): a v4 hook would answer from the v4 questions file
        raise ValueError("tracker_v5 needs a v5 answers hook (make_v5_answers sets v5_doc = True); "
                         f"got {type(answers).__name__} without it")
    from tracker.guard import tracker as T
    T.F.register_all()
    with bind_v5(o, qdoc, fdoc_raw):                    # the v5 helpers must be known while the facts are checked
        fdoc = FF.load_facts(domain, path=f["facts"])
        # v5 rule set, v5 rule table, O's kinds: no v4 file (study 0b D1)
        problems = FF.validate(fdoc, domain, rule_set=rule_set, rule_table=rule_table, kinds=[t.name for t in o.types])
        from tracker.facts import fact_eval as FE
        v4_used = v4_helpers_used(fdoc, FE._SCOPE.get().helpers)
        if v4_used:                                     # only O helpers and the v5 expression language (R3-7)
            problems = list(problems) + [f"helper {h!r} is a v4 helper: not allowed in a v5 facts file" for h in v4_used]
    if problems:
        raise T.FactFileProblem(f"{domain}: {len(problems)} v5 fact file problems: {problems[:3]}")
    kw = dict(kw, rules_dir=f["rules_dir"], rule_table_path=f["rule_table"], facts_doc=fdoc, v5=(o, qdoc, fdoc))
    s = SN.open(domain, answers, mode, tools=tools_info, **kw)
    g = s.guard
    policy_text = None                                  # None: today is None, facts that need it take their blocking value
    pp = os.path.join(f["dir"], "policy.txt")
    if os.path.isfile(pp):
        with open(pp, encoding="utf-8") as fh:
            policy_text = fh.read()
    if mode == "live":
        g.state_source = live_db.live_source(domain, o=o, policy_text=policy_text)
    else:
        g.state_source = offline_v5_source(domain, o, policy_text)
    g.info.update({"arm": V5_ARM, "v5_dir": f["dir"], "facts_file": f["facts"], "questions_file": f["questions"],
                   "o_file": f["o"], "state_source": "live_db" if mode == "live" else g.state_source.label})
    return s, dict(s.info, arm=V5_ARM)


def _tracker_v5(domain: str, mode: str, tools_info: Optional[list], answers: Any, **kw: Any) -> Tuple[Any, dict]:
    if mode == "live" and answers is None:
        raise ValueError("the tracker_v5 arm needs the answers hook")
    return build_v5_tracker(domain, tools_info, answers, mode=mode, **kw)


FACTORIES: Dict[str, Callable[..., Tuple[Any, dict]]] = {
    "none": _none, "direct": _direct, "tgr_frozen": _frozen, TRACKER_ARM: _tracker, V5_ARM: _tracker_v5}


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
V5_OFFLINE_VARIANTS: Dict[str, Dict[str, Any]] = {          # the same switches on the v5 files
    "v5": {"messages": "frozen", "lazy": True},
    "v5_rule": {"messages": "rule", "lazy": True},
}


def offline_guard(arm: str, domain: str, **switches: Any) -> Any:
    """The raw TGR object of an arm for offline_base's registry."""
    g, _ = build(arm, domain, mode="offline", **switches)
    return g.guard if isinstance(g, SN.Session) else g


def register_offline(names: Optional[List[str]] = None) -> List[str]:
    """Add the v4 offline variants (and, by name, the v5 ones) to offline_base's registry (once per process)."""
    from tracker.guard import offline_base as O
    done = []
    for name in (names or list(OFFLINE_VARIANTS)):
        if name not in O.GUARDS:
            if name in V5_OFFLINE_VARIANTS:
                O.register_guard(name, functools.partial(offline_guard, V5_ARM, **V5_OFFLINE_VARIANTS[name]))
            else:
                O.register_guard(name, functools.partial(offline_guard, TRACKER_ARM, **OFFLINE_VARIANTS[name]))
        done.append(name)
    return done
