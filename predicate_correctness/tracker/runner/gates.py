"""Paid-run gates (kept as is): the B1v4 pass check and gate (scoring's B1 summary imported lazily:
B1_SUMMARY_MODULE) and the v3 baseline check of the arms a step does not run."""
from __future__ import annotations

import importlib
import json
import os
from typing import Any, Dict, List, Optional, Sequence, Tuple

from tracker.runner import soft_stop
from tracker import env as tenv

from tracker.runner.common import (
    ARMS, B1_CONVERSATIONS, B1_MEAN_COST_LIMIT_USD, B1_SUMMARY_MODULE, BASELINES, CONTENT_FILTER_RE, DROPPED_ARMS,
    DRYRUN_ROOT, RUN_ID_RE, STEP_ARMS, V4_ARM, _under)
from tracker.runner.plan import load_step_tasks
from tracker.runner.meters import tracker_part
from tracker.runner.run_files import _lines_of, unit_key, v4_state_error_checks


def b1_check(run_dir: str) -> dict:
    """B1v4 passes when: 2 tasks x 1 live arm (tgr_tracker_v4) = 2 conversations, each with a
    line without error, no line of another arm; 0 error lines (1
    content-filter error allowed); the mean cost per conversation <= B1_MEAN_COST_LIMIT_USD ($0.032 = 3 x $0.0106, v3 B2's
    mean; preregistration_v4.md section 13); and (audit C #4)
    0 Direct + facts v4 checks with a facts failure (rec["direct_facts"]["facts_failure"]; only an old run has that
    arm) and 0 v4 state errors (checks with a state error or a fact-code error). Reads the run folder only; the folders
    of the dropped arms are read too, so an old 2-arm B1v4 run fails "arms"."""
    lines: Dict[str, List[dict]] = {}
    for a_ in ARMS + DROPPED_ARMS:                        # every arm folder (a B1v4 run has only its live arm)
        d = os.path.join(run_dir, a_)
        if os.path.isdir(d):
            for name in sorted(os.listdir(d)):
                if soft_stop.is_episodes_file(name):
                    lines.setdefault(a_, []).extend(_lines_of(os.path.join(d, name)))
    allr = [r for rs in lines.values() for r in rs]
    done = {unit_key(r) for r in allr if r.get("error") is None}
    errs = [r for r in allr if r.get("error") is not None]
    cf = [r for r in errs if CONTENT_FILTER_RE.search(str(r.get("error")))]
    units = {unit_key(r) for r in allr}
    df_fail = df_state = 0
    for r in lines.get("direct_facts_v4", []):
        for at in r.get("attempts") or []:
            part = (at.get("guard") or {}).get("direct_facts") or {}
            df_fail += part.get("facts_failure") is not None
            df_state += part.get("state_error") is not None
    v4_state = sum(v4_state_error_checks(r) for r in lines.get(V4_ARM, []))
    v4_state_only = sum(1 for r in lines.get(V4_ARM, []) for at in r.get("attempts") or []
                        if tracker_part(at.get("guard")).get("state_errors"))
    cost = sum(soft_stop.line_cost(r) for r in allr)
    n_conv = len(units)
    mean = cost / n_conv if n_conv else 0.0
    limit = B1_MEAN_COST_LIMIT_USD
    want_done = B1_CONVERSATIONS - (1 if len(cf) == 1 and len(errs) == 1 else 0)
    checks = {"conversations": n_conv == B1_CONVERSATIONS, "units_done": len(done) >= want_done,
              "arms": set(lines) <= set(STEP_ARMS["B1v4"]),
              "error_lines": len(errs) == 0 or (len(errs) == 1 and len(cf) == 1),
              "mean_cost": mean <= limit + 1e-12, "direct_facts_facts_failures": df_fail == 0,
              "v4_state_errors": v4_state == 0}
    return {"run_dir": run_dir, "pass": all(checks.values()), "checks": checks, "conversations": n_conv,
            "units_done": len(done), "lines": len(allr), "error_lines": len(errs), "content_filter_errors": len(cf),
            "cost_usd": round(cost, 6), "mean_cost_usd": round(mean, 6), "mean_cost_limit_usd": round(limit, 6),
            "direct_facts_facts_failures": df_fail, "direct_facts_state_errors": df_state,
            "v4_state_errors": v4_state, "v4_checks_with_state_errors": v4_state_only,
            "per_arm_lines": {a_: len(v) for a_, v in sorted(lines.items())}}


def b1_summary_module() -> Any:
    """tracker/scoring/online/v4_b1_summary.py (section 13's pass mark; reads files only). A test may put a stand-in first."""
    return importlib.import_module(B1_SUMMARY_MODULE)


def b1_summary_check(run_dir: str) -> dict:
    """Section 13's B1 pass mark from tracker/scoring/online/v4_b1_summary.py summarize(run_dir)["check"] (the mean cost <= $0.032,
    0 errors, the facts failures, the v4 state errors and the safety count; reads files only)."""
    try:
        chk = b1_summary_module().summarize(run_dir)["check"]
        return {"pass": bool(chk.get("pass")), "checks": chk.get("checks"), "mean_cost_usd": chk.get("mean_cost_usd"),
                "safety_bad": chk.get("safety_bad")}
    except Exception as e:  # noqa: BLE001 - a summary that cannot be made is a fail
        return {"pass": False, "error": f"{type(e).__name__}: {e}"[:400]}


def b1_gate(out_root: str, real: bool) -> dict:
    """preregistration_v4.md section 13 (audit P7 #2): B2v4, B3v4 and Hv4 start only after a B1v4 run folder
    under <out_root>/B1v4/ passes b1_check AND tracker/scoring/online/v4_b1_summary.py's section 13 check. A real run
    (out_root output/eval_v4) also needs the B1v4 run to be a real one (run.json sandbox false, not under the dry-run folder). A sandbox finds only the B1v4
    folders of its own dry-run out root. Returns {"ok", "b1_run_dir", "tried": [...]}. Reads files only."""
    b1_dir = os.path.join(os.path.abspath(out_root), "B1v4")
    tried: List[dict] = []
    names = sorted(os.listdir(b1_dir)) if os.path.isdir(b1_dir) else []
    for name in reversed(names):                               # the newest run id first
        rd = os.path.join(b1_dir, name)
        if not RUN_ID_RE.match(name) or not name.startswith("B1v4_") or not os.path.isdir(rd):
            continue
        why: List[str] = []
        try:
            with open(os.path.join(rd, "run.json"), encoding="utf-8") as f:
                rj = json.load(f)
        except (OSError, ValueError) as e:
            tried.append({"run_dir": rd, "why": [f"run.json unreadable: {type(e).__name__}"]})
            continue
        if (rj.get("ident") or {}).get("step") != "B1v4" or (rj.get("ident") or {}).get("run_id") != name:
            why.append("run.json is not this B1v4 run's")
        if real and (rj.get("sandbox") is not False or _under(rd, DRYRUN_ROOT)):
            why.append("a sandbox B1v4 run (a real step needs a real B1v4)")
        if os.path.exists(os.path.join(rd, soft_stop.STOP_FILENAME)):
            why.append("its STOP file is present")
        rc = b1_check(rd)
        if not rc["pass"]:
            why.append(f"b1_check fails: {sorted(k for k, v in rc['checks'].items() if not v)}")
        sc = b1_summary_check(rd) if not why else {"pass": None, "skipped": True}
        if not why and not sc["pass"]:
            why.append(f"section 13 check (tracker/scoring/online/v4_b1_summary.py) fails: "
                       f"{sc.get('error') or sorted(k for k, v in (sc.get('checks') or {}).items() if not v)}")
        tried.append({"run_dir": rd, "why": why, "b1_check": rc["pass"], "summary_check": sc.get("pass"),
                      "mean_cost_usd": rc.get("mean_cost_usd")})
        if not why:
            return {"ok": True, "b1_run_dir": rd, "tried": tried}
    return {"ok": False, "b1_run_dir": None, "tried": tried,
            "reason": f"no passing B1v4 run under {b1_dir}" + ("" if names else " (no B1v4 folder)")}


# ---- the P10 baseline: the v3 run that stands in for the arms a step does not run (B2v4, B3v4)
def baseline_info(step: str) -> Optional[dict]:
    """The baseline of a step as run.json keeps it ("baseline": run_dir, run_id, arms, task_file_sha256), or None."""
    b = BASELINES.get(step)
    if b is None:
        return None
    return {"run_dir": b["run_dir"], "run_id": b["run_id"], "arms": list(b["arms"]),
            "task_file": b["task_file"], "task_file_sha256": b["task_file_sha256"],
            "lines_per_arm": b.get("lines_per_arm"), "tasks_per_arm": b.get("tasks_per_arm"),
            "missing_tasks": [f"{d}:{t}" for d, t in b.get("missing_tasks") or ()]}


def baseline_check(step: str, pc_dir: str = tenv.ROOT, all_tasks: Optional[Sequence[Tuple[str, int]]] = None) -> dict:
    """Does the step's baseline folder hold what the arm plan needs? Reads COUNTS AND KEYS ONLY (never conversation
    content): its run.json's tasks_file_sha256 (top level or ident) must be the recorded one; per baseline arm, the
    lines of <arm>/episodes*.jsonl: B2v4 exactly lines_per_arm (297) per arm; B3v4 the distinct (domain, task) keys of
    each arm (only the "env" / "task_index" fields of a line are kept) must be exactly the B3 task list minus the 15
    fill tasks (49). {"ok", "problems", "per_arm", ...}. A step without a baseline: ok. Only the real path calls it
    (and the $0 `baseline-check` command)."""
    b = BASELINES.get(step)
    out: Dict[str, Any] = {"step": step, "baseline": baseline_info(step), "ok": True, "problems": [], "per_arm": {}}
    if b is None:
        return out
    rd = os.path.join(pc_dir, *b["run_dir"].split("/"))
    probs = out["problems"]
    try:
        with open(os.path.join(rd, "run.json"), encoding="utf-8") as f:
            rj = json.load(f)
        sha = rj.get("tasks_file_sha256") or (rj.get("ident") or {}).get("tasks_file_sha256")
        if (rj.get("ident") or {}).get("run_id") not in (None, b["run_id"]):
            probs.append(f"run.json is of run {(rj.get('ident') or {}).get('run_id')}, not {b['run_id']}")
    except (OSError, ValueError) as e:
        sha = None
        probs.append(f"{b['run_dir']}/run.json unreadable: {type(e).__name__}")
    out["task_file_sha256_found"] = sha
    if sha != b["task_file_sha256"]:
        probs.append(f"task-file sha256 {sha} != recorded {b['task_file_sha256']}")
    want_tasks = None
    if b.get("tasks_per_arm") is not None:
        fill = set(b.get("missing_tasks") or ())
        if all_tasks is None:
            all_tasks = [(x["domain"], x["task_index"]) for x in load_step_tasks(step)["tasks"]]
        want_tasks = {tuple(k) for k in all_tasks} - fill
        if len(want_tasks) != b["tasks_per_arm"]:
            probs.append(f"the task list minus the fill tasks has {len(want_tasks)} tasks, not {b['tasks_per_arm']}")
    for arm in b["arms"]:
        d = os.path.join(rd, arm)
        n, keys = 0, set()
        names = sorted(x for x in os.listdir(d) if soft_stop.is_episodes_file(x)) if os.path.isdir(d) else []
        for name in names:
            with open(os.path.join(d, name), "rb") as f:
                for raw in f:
                    if not raw.strip():
                        continue
                    n += 1
                    if want_tasks is not None:
                        try:
                            r = json.loads(raw)
                            keys.add((r.get("env") or r.get("domain"), int(r.get("task_index"))))
                        except (ValueError, TypeError):
                            probs.append(f"{arm}/{name}: a line without its task key")
                        r = None                        # nothing but the key is kept
        out["per_arm"][arm] = {"files": len(names), "lines": n, "tasks": len(keys) if want_tasks is not None else None}
        if not names:
            probs.append(f"{arm}: no episodes file")
        if b.get("lines_per_arm") is not None and n != b["lines_per_arm"]:
            probs.append(f"{arm}: {n} lines, not {b['lines_per_arm']}")
        if want_tasks is not None and keys != want_tasks:
            probs.append(f"{arm}: {len(keys)} tasks, not the {len(want_tasks)} expected (missing "
                         f"{sorted(want_tasks - keys)[:5]}, extra {sorted(keys - want_tasks)[:5]})")
    out["ok"] = not probs
    return out
