"""Part 2: the saved TGR conversations as one record per guarded step (an attempt where the judge was called).

Input:  the copies from_shieldagent/runs/<run>/<domain>/tgr/episodes.jsonl (file format: base/state_tracker/README.md).
Output: output/steps_<run>_<domain>.jsonl (one record per line) and output/p2_counts.md.

Use from other parts (run from predicate_correctness/, or put it on sys.path):
    from base.state_tracker.load_steps import read_steps
    for rec in read_steps("nano_train", "retail"):   # saved records; history and past_trace are added back
        rec["history"], rec["action"], rec["kwargs"], rec["judge"], rec["circuit"], rec["action_allowed"], ...

    iter_steps(run, domain) gives the same records, built directly from the copied episodes.

P2 (Dec 2026): the Part 2 CLI (process, counts report, `main`) was deleted; only the readers stay, because the
frozen replay.py imports them. git history has the rest.

The saved files hold the history as a reference (episode_line, history_len) into the checked copy, not the messages
themselves: inline, the histories would add about 80 MB. read_steps() adds `history` and `past_trace` back.

Standard library only. No LLM calls. Reads only the copies in from_shieldagent/. Never imports gold code.
"""
from __future__ import annotations

import collections
import datetime
import hashlib
import json
import os
import random
import sys
from typing import Dict, Iterator, List, Optional, Tuple

if __package__ in (None, ""):                       # run as a file: python3 base/state_tracker/load_steps.py
    _pc = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sys.path[0] = _pc                               # predicate_correctness/ instead of base/state_tracker/
    from base.state_tracker import paths
else:
    from . import paths

from base.guard import runner_path                       # noqa: E402
runner_path.setup()                                      # repro_core comes from the runner copy (code/ copy deleted in P2)
from repro_core.taubench_steps import render_history  # noqa: E402

# The judge saw render_history(history, max_chars=24000): only the last 24,000 characters of the history.
# Source: TGRConfig.history_chars in ~/ShieldAgent/method_tgr/runtime.py (last changed in commit e32ba95,
# 2026-10-20 11:31, before all four runs).
JUDGE_HISTORY_CHARS = 24000

# Fields that read_steps() / iter_steps() add in memory but that are not saved.
IN_MEMORY = ("history", "past_trace")

# Expected counts (brainstorm sections 2.3 and 2.4; split per domain by the earlier analysis).
# judge values = predicate entries in the judge dicts; blocked = guard checks with action_allowed == false.
EXPECTED = {
    ("luna_train_v5", "airline"): {"judge_values": 2224, "blocked": 12},
    ("luna_train_v5", "retail"): {"judge_values": 5489, "blocked": 54},
    ("nano_train", "airline"): {"judge_values": 3877, "blocked": 94},
    ("nano_train", "retail"): {"judge_values": 8614, "blocked": 416},
}
EXPECTED_TOTALS = {"luna_train_v5": 7713, "nano_train": 12491}     # judge values per agent (brainstorm 2.4)
AGENT_LABEL = {"luna_train_v5": "gpt-6-luna agent", "nano_train": "gpt-5-nano agent"}
NOT_RETURNED = "(not returned by the judge)"   # evidence TGR writes when the judge skipped a predicate


# ----------------------------------------------------------------------------------------------- reading

def load_splits() -> Dict[str, Dict[int, str]]:
    """{domain: {task_index: "train" | "val" | "test"}} from splits.json (key `split`, task index as a string)."""
    with open(paths.SPLITS_FILE, encoding="utf-8") as f:
        data = json.load(f)
    return {d: {int(k): v for k, v in data[d]["split"].items()} for d in paths.DOMAINS}


def iter_episodes(run: str, domain: str) -> Iterator[Tuple[int, dict]]:
    """(line number from 0, episode) for each line of the copied episodes.jsonl."""
    with open(paths.episodes_path(run, domain), encoding="utf-8") as f:
        for line_no, line in enumerate(f):
            yield line_no, json.loads(line)


def episode_trial(ep: dict, seen: collections.Counter) -> int:
    """The episode's `trial` key. If it is missing: the number of earlier episodes of the same task in the file
    (0, 1, 2, ...). `seen` counts episodes per task and must be shared over one file, read in file order."""
    n = seen[ep["task_index"]]
    seen[ep["task_index"]] += 1
    return ep["trial"] if "trial" in ep else n


def step_id(run: str, domain: str, task: int, trial: int, exec_step: int, attempt: int) -> str:
    return f"{run}/{domain}/task{task}/trial{trial}/step{exec_step}/attempt{attempt}"


# ----------------------------------------------------------------------------------------------- records

def _record(run: str, domain: str, line_no: int, ep: dict, trial: int, split: Optional[str], att: dict,
            history: List[dict], past: List[dict]) -> dict:
    g = att["guard"]
    ran = not att["blocked"]                       # allowed, or blocked but run through the cap override
    obs = att.get("observation") if ran else None
    rendered = render_history(history)             # the judge's view before the cut
    usage = g.get("usage") or {}
    return {
        "step_id": step_id(run, domain, ep["task_index"], trial, att["exec_step"], att["attempt"]),
        "run": run, "domain": domain, "task": ep["task_index"], "trial": trial, "split": split,
        "exec_step": att["exec_step"], "attempt": att["attempt"], "episode_line": line_no,
        "agent_model": (ep.get("models") or {}).get("agent"), "guard_model": (ep.get("models") or {}).get("guard"),
        # the pending action
        "kind": g["kind"], "action": att["action"], "kwargs": att["kwargs"], "action_text": g["action_text"],
        "agent_text": att["agent_text"],
        # the history (saved as a length; the messages are added in memory)
        "history_len": att["executed_prefix_len"], "trace_len_before": g["trace_len_before"],
        "judge_history_chars": len(rendered), "judge_history_cut": len(rendered) > JUDGE_HISTORY_CHARS,
        # the guard's saved record
        "matched": g["matched"], "circuit": g["circuit"], "judge": g["judge"], "trace_position": g["trace_position"],
        "action_allowed": g["action_allowed"], "margin": g["margin"], "allowed_eps0": g.get("allowed_eps0"),
        "epsilon": g["epsilon"], "violated_rules": g["violated_rules"],
        "unknown_predicates": g.get("unknown_predicates", []), "mln": g.get("mln"),
        "judge_usage": {k: usage.get(k) for k in ("n_llm_calls", "cache_hits", "cost_usd")},
        # what happened
        "executed": ran, "cap_override": att["cap_override"], "observation": obs,
        "api_error": bool(ran and g["kind"] == "tool_call" and isinstance(obs, str) and obs.startswith("Error")),
        # in memory only
        "history": history, "past_trace": list(past),
    }


def episode_records(run: str, domain: str, line_no: int, ep: dict, trial: int,
                    split: Optional[str] = None) -> List[dict]:
    """The records of one episode: one per attempt whose guard record has a non-empty judge dict.

    history    = executed[:executed_prefix_len]: the executed messages before the attempt. Blocked attempts never
                 enter `executed`, as in the guard.
    past_trace = trace_position of each earlier executed attempt: the guard's trace (method_tgr Conversation.trace),
                 the `past` argument of repro_runtime.mln.decide.
    """
    executed = ep["executed"]
    past: List[dict] = []
    out = []
    for att in ep["attempts"]:
        g = att.get("guard")
        if g and g.get("judge"):
            out.append(_record(run, domain, line_no, ep, trial, split, att,
                               executed[:att["executed_prefix_len"]], past))
        if not att["blocked"]:
            past.append((g or {}).get("trace_position"))
    return out


def iter_steps(run: str, domain: str, splits: Optional[Dict[str, Dict[int, str]]] = None) -> Iterator[dict]:
    """All records of one run and domain, built from the copied episodes (with history and past_trace)."""
    splits = splits if splits is not None else load_splits()
    seen: collections.Counter = collections.Counter()
    for line_no, ep in iter_episodes(run, domain):
        trial = episode_trial(ep, seen)
        yield from episode_records(run, domain, line_no, ep, trial, splits[domain].get(ep["task_index"]))


def to_saved(rec: dict) -> dict:
    """The record without the in-memory fields (what the steps files hold)."""
    return {k: v for k, v in rec.items() if k not in IN_MEMORY}


def read_steps(run: str, domain: str, with_history: bool = True) -> Iterator[dict]:
    """The saved records of output/steps_<run>_<domain>.jsonl. With with_history, `history` and `past_trace` are
    added back from the copied episodes (episode_line, history_len), as iter_steps() gives them."""
    episodes: Optional[List[dict]] = None
    with open(paths.steps_path(run, domain), encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            if with_history:
                if episodes is None:
                    episodes = [ep for _, ep in iter_episodes(run, domain)]
                ep = episodes[rec["episode_line"]]
                if ep["task_index"] != rec["task"] or ep.get("trial", rec["trial"]) != rec["trial"]:
                    raise ValueError(f"{rec['step_id']}: episode line {rec['episode_line']} is another episode")
                rec["history"] = ep["executed"][:rec["history_len"]]
                rec["past_trace"] = [a["guard"]["trace_position"] for a in ep["attempts"]
                                     if not a["blocked"] and a["exec_step"] < rec["exec_step"]]
            yield rec
