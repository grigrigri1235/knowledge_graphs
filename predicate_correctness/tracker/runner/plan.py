"""Run ids, run paths and the run's identity (resolve_paths, plan_identity, ensure_run_json, the step's tasks file)."""
from __future__ import annotations

import json
import os
import threading
import uuid
from typing import Any, Dict, Optional, Sequence, Tuple

from tracker.runner import soft_stop

from tracker.runner.common import (
    ARMS, SELECTABLE_ARMS, B3_TASKS_REL, DRYRUN_ROOT, LLMCACHE_DIR, LLM_ARMS, LOGS_DIR, MAX_STEPS, PROFILE, QUESTION_EFFORT,
    QUESTION_MODEL, ROLE_MODELS, RUN_ID_RE, RunRefused, STATE_ERROR_STOP, STEPS, TASKS_REL, TASK_SPLIT,
    UNIT_ATTEMPTS, V4_ROOT, VERSION, _under, utc_stamp)
from tracker.runner.tasks import load_b3_tasks_file, load_tasks_file, refuse_dropped, shard_suffix


def new_run_id(step: str, t: Optional[float] = None) -> str:
    refuse_dropped(step)
    if step not in STEPS:
        raise RunRefused(f"unknown step {step!r} (built: {sorted(STEPS)})")
    return f"{step}_{utc_stamp(t)}_{uuid.uuid4().hex[:8]}"


def check_run_id(step: str, run_id: str) -> None:
    m = RUN_ID_RE.match(run_id or "")
    if not m or m.group(1) != step:
        raise RunRefused(f"--run-id {run_id!r}: use the id of new-id for step {step} (<step>_<UTC time>_<uuid8>)")


def is_sandbox(out_root: str) -> bool:
    return _under(out_root, DRYRUN_ROOT)


def resolve_paths(out_root: str, step: str, run_id: str, shard: Tuple[int, int]) -> dict:
    out_root = os.path.abspath(out_root)
    if not (_under(out_root, V4_ROOT)):
        raise RunRefused(f"--out-root {out_root} is not under {V4_ROOT}")
    if out_root != os.path.realpath(V4_ROOT) and not is_sandbox(out_root):
        raise RunRefused(f"--out-root: {V4_ROOT} (real runs) or a folder under {DRYRUN_ROOT} (sandbox) only")
    sandbox = is_sandbox(out_root)
    run_dir = os.path.join(out_root, step, run_id)
    sfx = shard_suffix(shard)
    cache = (os.path.join(out_root, "_llmcache", f"v4_{run_id}") if sandbox
             else os.path.join(LLMCACHE_DIR, f"v4_{run_id}"))
    return {"out_root": out_root, "sandbox": sandbox, "step_dir": os.path.join(out_root, step), "run_dir": run_dir,
            "run_json": os.path.join(run_dir, "run.json"), "pids": os.path.join(run_dir, "pids.txt"),
            "stop_file": os.path.join(run_dir, soft_stop.STOP_FILENAME),
            "episodes": {a: os.path.join(run_dir, a, f"episodes{sfx}.jsonl") for a in SELECTABLE_ARMS},
            "dropped": os.path.join(run_dir, f"dropped_groups{sfx}.jsonl"),
            "questions_store": os.path.join(run_dir, "questions", f"answers{sfx}.jsonl"),
            "live": os.path.join(run_dir, "live", f"shard{shard[0]}of{shard[1]}.json"),
            "ledger": os.path.join(run_dir, soft_stop.LEDGER_DIRNAME, f"units{sfx}.jsonl"),
            "step_lock": os.path.join(out_root, step, "locks", "group_start.flock"),
            "shard_record": os.path.join(run_dir, f"shard{shard[0]}of{shard[1]}_{utc_stamp()}.json"),
            "asks_log": os.path.join(run_dir, "questions", f"asks{sfx}.jsonl"),
            "cache_root": cache, "structured_cache": {a: os.path.join(cache, a, "structured") for a in LLM_ARMS},
            "log": os.path.join(LOGS_DIR, f"v4_{step}_{run_id}_s{shard[0]}.log"), "shard_suffix": sfx}


def plan_identity(step: str, run_id: str, tasks: Sequence[dict], tries: int, first_try: int, n_shards: int,
                  approval: str, cap: float, limit: float, tasks_sha: str, task_split: str = TASK_SPLIT,
                  tasks_file: str = TASKS_REL, profile: str = PROFILE,
                  switches: Optional[Dict[str, Any]] = None) -> dict:
    """What every process of one run must share."""
    return {"step": step, "run_id": run_id, "profile": profile, "role_models": dict(ROLE_MODELS[profile]),
            "arms": list(ARMS), "v4_switches": dict(switches or {}),
            "questions": {"model": QUESTION_MODEL, "effort": QUESTION_EFFORT}, "task_split": task_split,
            "tasks_file": tasks_file, "tasks_file_sha256": tasks_sha,
            "tasks": [f"{x['domain']}:{x['task_index']}:{x['group']}" for x in tasks], "n_tasks": len(tasks),
            "tries": tries, "first_try": first_try, "n_shards": n_shards, "max_steps": MAX_STEPS, "cap": 3,
            "approval_quote": approval, "cap_usd": cap, "hard_limit_usd": limit,
            "unit_attempts": UNIT_ATTEMPTS, "state_error_stop": STATE_ERROR_STOP, "runner_version": VERSION}


def ensure_run_json(path: str, ident: dict, extra: dict) -> Tuple[dict, bool]:
    """Create run.json once (atomic link; a race has one winner), then check that this process has the same plan
    Raises RunRefused."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    created = False
    if not os.path.exists(path):
        tmp = f"{path}.tmp_{os.getpid()}_{threading.get_ident()}"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(dict(ident=ident, **extra), f, indent=1, default=str)
        try:
            os.link(tmp, path)
            created = True
        except FileExistsError:
            pass
        finally:
            os.remove(tmp)
    with open(path, encoding="utf-8") as f:
        have = json.load(f)
    if have.get("ident") != json.loads(json.dumps(ident, default=str)):
        diff = sorted(k for k in set(ident) | set(have.get("ident") or {})
                      if (have.get("ident") or {}).get(k) != json.loads(json.dumps(ident.get(k), default=str)))
        raise RunRefused(f"{path}: this process's plan differs from the run's ({diff}): refused")
    return have, created


def load_step_tasks(step: str) -> dict:
    """The task list document of a step (v3's files read only, sha256 checked)."""
    kind = STEPS[step]["tasks"]
    if kind == "b3":
        return load_b3_tasks_file()
    return load_tasks_file()


def step_tasks_file(step: str) -> str:
    kind = STEPS[step]["tasks"]
    return B3_TASKS_REL if kind == "b3" else TASKS_REL
