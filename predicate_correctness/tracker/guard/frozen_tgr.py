"""The frozen TGR baseline: everything about it in one module, online and offline.

The frozen TGR is the partner's TGR guard, unchanged (vendor/tgr/method_tgr/runtime.py, class TGR): the frozen rule
set (data/rules/<domain>/rule_set.json), its judge prompt, its decision (repro_runtime mln.decide, epsilon 0.1, all
weights 1) and its block message (method_tgr feedback.py, component C).

Online (the `tgr_frozen` arm):
    g, info = build_online(domain, tools_info)
  the partner runner's own builder, exp_core/run_online.py::build_guard("tgr", domain, tools_info, None, rules_dir)
  (imported lazily: exp_core pulls the model setup). info = the guard info written to run.json.
    tools_sha256(tools_info): the hash of the tool schemas the rule sets record (manifest input.tools_sha256).

Offline (no LLM call; the judge's values are given, not asked):
    tgr = build_offline(domain)            # GivenJudgeTGR: TGR with only its judge call (`_judge`) replaced
    tgr.set_given(judged)                  # {name: {value, evidence}}; then tgr._step(conv, step)
  With no values given, GivenJudgeTGR._judge raises RuntimeError (the v3/v4 tracker's own given-judge mixin raises its
  own exception; each caller keeps its behaviour).
    judge_names, judge_prompt, judge_cache_key, judge_evidence_from_cache: find the judge's own evidence of a saved
  eval-v2 tgr_tracker record in its run's judge cache; own_judge_answer / saved_judge_answer: the judge's answer of a
  saved record; feedback_of(rec): the block message the episode loop sends.

Never sets any global LLM client and never imports gold code. Importing this module puts the runner copy on sys.path
(tracker/env.py setup_imports("tgr")); some offline modules import it for that.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
from typing import Any, Dict, List, Optional, Tuple

from tracker import env

env.setup_imports("tgr")

from method_tgr import prompts as tgr_prompts                            # noqa: E402  (runner copy)
from method_tgr.runtime import JUDGE_SCHEMA, TGR, TGRConfig, load_rule_set   # noqa: E402
from repro_core.llm import llm_config                                    # noqa: E402  (runner copy; reads config.json)
from repro_core.taubench_steps import render_history                     # noqa: E402
from repro_online.guards import make_step  # noqa: E402,F401  (runner copy; loaded as before, offline callers use it)

NOT_RETURNED = "(not returned by the judge)"       # what TGR writes when the judge skipped a predicate
DEFAULT_FEEDBACK = "BLOCKED by policy guardrail."   # what the episode loop sends when a block has no text
JUDGE_STAGE, JUDGE_SCHEMA_NAME = "tgr_judge", "predicate_values"
JUDGE_EFFORT = "medium"                             # as repro_online/guards.py::TGRGuard
EPSILON = 0.1


# ----------------------------------------------------------------------------------------------- online
def tools_sha256(tools_info: list) -> str:
    return hashlib.sha256(json.dumps(tools_info, sort_keys=True).encode()).hexdigest()


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rules_dir_of(domain: str) -> str:
    return os.path.join(env.data("rules"), domain)


def build_online(domain: str, tools_info: list, rules_dir: Optional[str] = None):
    """(guard object, info) of the online frozen TGR: the copied TGR guard unchanged, built by the copied runner's
    own builder, exp_core/run_online.py::build_guard("tgr", domain, tools_info, None, rules_dir)."""
    rules_dir = rules_dir or rules_dir_of(domain)
    from exp_core.run_online import build_guard as copied_build_guard
    g = copied_build_guard("tgr", domain, tools_info, None, rules_dir)
    cfg = g.config
    return g, {"guard": "tgr_frozen", "built_by": "exp_core/run_online.py::build_guard('tgr', env, tools_info, None, "
                                                  "rules_dir) (copied runner, unchanged)",
               "class": f"{type(g).__module__}.{type(g).__qualname__}", "copy_name": g.name, "domain": domain,
               "rules_dir": rules_dir, "rule_set_sha256": sha256_file(os.path.join(rules_dir, "rule_set.json")),
               "judge_effort": cfg.judge_effort, "epsilon": cfg.epsilon,
               "actionable_feedback": cfg.actionable_feedback, "history_chars": cfg.history_chars}


# ----------------------------------------------------------------------------------------------- offline
class GivenJudgeTGR(TGR):
    """The copied TGR with its judge call replaced by given values (set with set_given before each check)."""

    def _given_store(self) -> threading.local:
        st = self.__dict__.get("_given_tls")
        if st is None:
            st = self.__dict__["_given_tls"] = threading.local()
        return st

    def set_given(self, judged: Dict[str, dict]) -> None:
        self._given_store().values = judged

    def _judge(self, step, a_text: str, circuit: List[str], names: List[str], meter) -> Dict[str, dict]:
        given = getattr(self._given_store(), "values", None)
        if given is None:
            raise RuntimeError("GivenJudgeTGR: no judge values given (set_given was not called)")
        self._given_store().asked = list(names)
        out = {}
        for n in names:
            v = given.get(n)
            out[n] = ({"value": v.get("value"), "evidence": v.get("evidence", "")} if v is not None
                      else {"value": None, "evidence": NOT_RETURNED})
        return out

    def asked(self) -> Optional[List[str]]:
        """The predicate names of the last judge call (None if the judge was not called)."""
        return getattr(self._given_store(), "asked", None)


def config() -> TGRConfig:
    """The frozen TGR's config (as the online TGRGuard: actionable feedback, judge effort medium, epsilon 0.1)."""
    return TGRConfig(actionable_feedback=True, judge_effort=JUDGE_EFFORT, epsilon=EPSILON)


def build_offline(domain: str, rules_dir: Optional[str] = None) -> GivenJudgeTGR:
    """The offline frozen TGR of one domain (the frozen rule set, built with flags A and B)."""
    if domain not in env.DOMAINS:
        raise ValueError(f"unknown domain {domain!r}")
    rules_dir = rules_dir or rules_dir_of(domain)
    rs = load_rule_set(os.path.join(rules_dir, "rule_set.json"))
    if rs["flags"]["a"] is not True or rs["flags"]["b"] is not True:
        raise ValueError(f"the rule set in {rules_dir} is not built with A and B")
    return GivenJudgeTGR(rs, [], config())


# ----------------------------------------------------------------------------------------------- the judge's own values
def judge_names(tgr: TGR, circuit: List[str]) -> List[str]:
    """The predicates TGR asks the judge for, as TGR._step computes them."""
    aspm = tgr.aspm
    return sorted({n for r in circuit for n in aspm.rules[r].atoms} - aspm.action_predicates)


def judge_prompt(tgr: TGR, history: List[dict], a_text: str, circuit: List[str], names: List[str]) -> Tuple[str, str]:
    """(system, user) of TGR's judge call. The same text as method_tgr/runtime.py TGR._judge (lines 122-128)."""
    aspm = tgr.aspm
    rules = "\n".join(f"[{r}] {aspm.rules[r].description}\n    logic: {aspm.rules[r].logic}" for r in circuit)
    preds = "\n".join(f"- {n}: {aspm.descriptions.get(n, '')}"
                      + (f" (evidence from: {', '.join(tgr.predicates[n]['source'])})"
                         if tgr.grounded and tgr.predicates.get(n, {}).get("source") else "") for n in names)
    facts = "\n".join(f"- {b['text']}" for b in tgr.rule_set.get("background", [])) or "(none)"
    return tgr_prompts.render("judge", history=render_history(history, max_chars=tgr.config.history_chars),
                              action=a_text, rules=rules, facts=facts, predicates=preds)


def judge_cache_key(system: str, user: str, model: str, effort: str,
                    max_output_tokens: Optional[int] = None) -> str:
    """The cache key of the judge call (policy_pipeline/llm.py LLM.call, method_tgr/llm.py structured)."""
    params = {"model": model, "effort": effort,
              "max_output_tokens": max_output_tokens or llm_config()["max_output_tokens"],
              "schema_name": JUDGE_SCHEMA_NAME, "schema": JUDGE_SCHEMA, "sample": 0}
    return hashlib.sha256(json.dumps({"system": system, "user": user, "params": params},
                                     sort_keys=True).encode()).hexdigest()


def judge_evidence_from_cache(tgr: TGR, cache_dir: Optional[str], history: List[dict], rec: dict, model: str
                              ) -> Tuple[Optional[Dict[str, dict]], str]:
    """The judge's own answer {name: {value, evidence}} for a saved guard record, from the run's judge cache.
    Returns (answer or None, status). Status: 'found', 'no cache folder', 'not in cache', 'unreadable'."""
    if not cache_dir or not os.path.isdir(cache_dir):
        return None, "no cache folder"
    names = judge_names(tgr, rec["circuit"])
    system, user = judge_prompt(tgr, history, rec["action_text"], rec["circuit"], names)
    key = judge_cache_key(system, user, model, tgr.config.judge_effort)
    path = os.path.join(cache_dir, key[:2], key + ".json")
    if not os.path.exists(path):
        return None, "not in cache"
    try:
        with open(path, encoding="utf-8") as f:
            parsed = json.load(f)["parsed"]
        got = {p["name"]: {"value": {"true": True, "false": False, "unknown": None}[p["value"]],
                           "evidence": p["evidence"]} for p in parsed["predicates"] if p["name"] in names}
    except (OSError, KeyError, ValueError, TypeError):
        return None, "unreadable"
    for n in names:
        got.setdefault(n, {"value": None, "evidence": NOT_RETURNED})
    return got, "found"


def own_judge_values(rec: dict) -> Dict[str, Optional[bool]]:
    """The judge's own values of a tgr_tracker guard record (tracker.judge_values); {} if the judge was skipped."""
    return dict(((rec.get("tracker") or {}).get("judge_values")) or {})


def own_judge_answer(tgr: TGR, rec: dict, history: List[dict], cache_dir: Optional[str], model: str
                     ) -> Tuple[Dict[str, dict], Dict[str, Any]]:
    """The judge's own answer {name: {value, evidence}} of a tgr_tracker guard record.

    Values: tracker.judge_values. Evidence: the saved `judge` entry where the tracker did not change the value (then
    the guard kept the judge's evidence); for a changed value, the judge's evidence from the run's judge cache, or ""
    if it is not there. info = {evidence: {name: 'saved' | 'cache' | 'missing'}, cache: status, problems: [...]}."""
    jv = own_judge_values(rec)
    changed = set((rec.get("tracker") or {}).get("changed") or [])
    saved = rec.get("judge") or {}
    out: Dict[str, dict] = {}
    info: Dict[str, Any] = {"evidence": {}, "cache": None, "problems": []}
    cached = None
    if changed:
        cached, info["cache"] = judge_evidence_from_cache(tgr, cache_dir, history, rec, model)
        if cached is not None:
            bad = [n for n in jv if cached.get(n, {}).get("value") is not jv[n]]
            if bad:
                info["problems"].append(f"cached judge values differ from tracker.judge_values: {bad}")
                cached = None
                info["cache"] = "cache values differ"
    for n, v in jv.items():
        s = saved.get(n) or {}
        if n in changed:
            if cached is not None:
                out[n] = {"value": v, "evidence": cached[n]["evidence"]}
                info["evidence"][n] = "cache"
            else:
                out[n] = {"value": v, "evidence": ""}
                info["evidence"][n] = "missing"
        else:
            if s.get("value") is not v:
                info["problems"].append(f"{n}: saved value {s.get('value')!r} != judge value {v!r} but not changed")
            out[n] = {"value": v, "evidence": s.get("evidence", "")}
            info["evidence"][n] = "saved"
    return out, info


def saved_judge_answer(rec: dict) -> Dict[str, dict]:
    """The judge's answer of a frozen TGR guard record: {name: {value, evidence}} (as TGR._judge returned it)."""
    return {n: {"value": v.get("value"), "evidence": v.get("evidence", "")} for n, v in (rec.get("judge") or {}).items()}


def feedback_of(rec: dict) -> Optional[str]:
    """The block message the episode loop sends for a guard record (None when the guard allows)."""
    if rec.get("action_allowed", True):
        return None
    return rec.get("feedback_text") or DEFAULT_FEEDBACK
