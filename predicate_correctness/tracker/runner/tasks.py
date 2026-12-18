"""Task selection and the unit plan: the tasks files (online_tasks.json, b3_tasks.json), select_tasks, the arm
plan per (task, try) group (plan_units), arms override parsing, shards (shard_units, parse_shard)."""
from __future__ import annotations

import json
import os
import re
from typing import Dict, List, Optional, Sequence, Tuple

from tracker.runner import soft_stop

from tracker.runner.common import (
    ARMS, SELECTABLE_ARMS, B3_BUILD, B3_GROUP, B3_MIN_ACTIONS, B3_N_TRAIN, B3_TASKS_FILE, B3_TASKS_FILE_SHA256, B3_TASK_SPLIT,
    DOMAINS, DROPPED_STEPS, GROUPS, MAX_SHARDS, RunRefused, SPLITS_FILE, STEPS, TASKS_FILE, TASKS_FILE_SHA256,
    TASK_SPLIT, V3_VERSION, WANT_COUNTS, canonical, sha256_file, sha256_text)


def load_splits(path: str = SPLITS_FILE) -> Dict[str, Dict[str, str]]:
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    return {dom: dict(d[dom]["split"]) for dom in DOMAINS}


def interleave(by_domain: Dict[str, List[int]]) -> List[Tuple[str, int]]:
    """Both domains in one list, spread evenly: item j of a domain with n items sits at (j + 0.5) / n."""
    keyed = [((j + 0.5) / len(ids), DOMAINS.index(d), d, t) for d, ids in by_domain.items() for j, t in enumerate(ids)]
    return [(d, t) for _, _, d, t in sorted(keyed)]


def tau_test_tasks() -> Dict[str, Tuple[list, str]]:
    """{domain: (τ-bench test tasks, sha256 of the task file)} from the venv's τ-bench (what get_env runs)."""
    import tau_bench
    from tau_bench.envs.airline.tasks_test import TASKS as airline
    from tau_bench.envs.retail.tasks_test import TASKS_TEST as retail
    base = os.path.join(os.path.dirname(tau_bench.__file__), "envs")
    return {"retail": (retail, sha256_file(os.path.join(base, "retail", "tasks_test.py"))),
            "airline": (airline, sha256_file(os.path.join(base, "airline", "tasks_test.py")))}


def build_tasks_doc() -> dict:
    """The tasks file content (deterministic: no time in it)."""
    splits = load_splits()
    tau = tau_test_tasks()
    order: List[Tuple[str, str, int]] = []
    for g in GROUPS:
        by = {d: sorted(int(k) for k, v in splits[d].items() if v == g) for d in DOMAINS}
        order += [(g, d, t) for d, t in interleave(by)]
    tasks = []
    for pos, (g, d, t) in enumerate(order):
        task = tau[d][0][t]
        dump = task.model_dump()
        tasks.append({"pos": pos, "domain": d, "task_index": t, "group": g, "user_id": dump.get("user_id"),
                      "task_sha256": sha256_text(canonical(dump))})
    counts = {g: {d: sum(1 for x in tasks if x["group"] == g and x["domain"] == d) for d in DOMAINS} for g in GROUPS}
    if counts != WANT_COUNTS:
        raise RunRefused(f"task counts {counts} != {WANT_COUNTS}")
    if any(splits[x["domain"]][str(x["task_index"])] not in GROUPS for x in tasks):
        raise RunRefused("a task of the partner's test group got into the task list")
    return {"written_by": f"guard/run_online_v3.py tasks-file ({V3_VERSION})",      # v3's file: v3's text; old-layout path kept on purpose: the file's sha is pre-registered
            "what": "the 99 hard tasks we may use (p14.md, Q12): τ-bench test-split tasks of the partner's val and "
                    "train groups; the partner's test group is never used",
            "task_split": TASK_SPLIT, "groups": list(GROUPS), "counts": counts, "n_tasks": len(tasks),
            "order": "val block first, then train; in each block both domains interleaved evenly "
                     "((j + 0.5) / n per domain); pos is the run position of the task",
            "source": {"splits": {"path": "from_shieldagent/splits/splits.json",   # recorded label (now data/splits.json)
                                   "sha256": sha256_file(SPLITS_FILE)},
                       "tau_bench_tasks_test": {d: {"path": f"tau_bench (venv) envs/{d}/tasks_test.py",
                                                    "sha256": tau[d][1], "n": len(tau[d][0])} for d in DOMAINS},
                       "task_sha256": "sha256 of the task's model_dump() as sorted-key compact JSON"},
            "tasks": tasks}


def tasks_doc_text(doc: dict) -> str:
    return json.dumps(doc, indent=1, ensure_ascii=False) + "\n"


def load_tasks_file(path: str = TASKS_FILE, want_sha256: Optional[str] = TASKS_FILE_SHA256) -> dict:
    """The tasks file, sha256 checked, every task re-checked against splits.json (val or train only)."""
    got = sha256_file(path)
    if want_sha256 is not None and got != want_sha256:
        raise RunRefused(f"{path}: sha256 {got} != recorded {want_sha256}")
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    splits = load_splits()
    for x in doc["tasks"]:
        lab = splits[x["domain"]].get(str(x["task_index"]))
        if lab != x["group"] or lab not in GROUPS:
            raise RunRefused(f"task {x['domain']}:{x['task_index']} is {lab!r} in splits.json, the file says "
                             f"{x['group']!r}: refused (never the partner's test group)")
    if doc.get("counts") != WANT_COUNTS or len(doc["tasks"]) != 99:
        raise RunRefused(f"{path}: counts {doc.get('counts')} (99 tasks expected)")
    doc["sha256"] = got
    return doc


def parse_task_ids(spec: Optional[str]) -> Optional[List[Tuple[str, int]]]:
    """'retail:5,airline:3' -> [("retail", 5), ("airline", 3)]."""
    if spec is None:
        return None
    out = []
    for part in [p.strip() for p in spec.split(",") if p.strip()]:
        m = re.fullmatch(r"(retail|airline):(\d+)", part)
        if not m:
            raise RunRefused(f"--task-ids {spec!r}: use domain:index, e.g. retail:5,airline:3")
        out.append((m.group(1), int(m.group(2))))
    if not out or len(set(out)) != len(out):
        raise RunRefused(f"--task-ids {spec!r}: no task, or a task repeated")
    return out


def step_task_split(step: str) -> str:
    """τ-bench's task file of a step: "train" for B3v4, "test" for B1v4 / B2v4 / Hv4."""
    kind = STEPS[step]["tasks"]
    return B3_TASK_SPLIT if kind == "b3" else TASK_SPLIT


def tau_train_tasks() -> Tuple[list, str]:
    """(τ-bench's retail train tasks, sha256 of tasks_train.py) from the venv's τ-bench (what get_env runs)."""
    import tau_bench
    from tau_bench.envs.retail.tasks_train import TASKS_TRAIN as retail
    base = os.path.join(os.path.dirname(tau_bench.__file__), "envs")
    return retail, sha256_file(os.path.join(base, "retail", "tasks_train.py"))


def build_b3_tasks_doc() -> dict:
    """The B3 tasks file content (deterministic): every retail train task with B3_MIN_ACTIONS or more expected
    actions (len(task.actions)), in task index order."""
    tau, sha = tau_train_tasks()
    if len(tau) != B3_N_TRAIN:
        raise RunRefused(f"τ-bench's retail train file has {len(tau)} tasks, not {B3_N_TRAIN}")
    tasks = []
    for t, task in enumerate(tau):
        dump = task.model_dump()
        n = len(dump["actions"])
        if n < B3_MIN_ACTIONS:
            continue
        tasks.append({"pos": len(tasks), "domain": "retail", "task_index": t, "group": B3_GROUP,
                      "user_id": dump.get("user_id"), "task_sha256": sha256_text(canonical(dump)),
                      "n_expected_actions": n})
    if len(tasks) != STEPS["B3v4"]["n_tasks"]:
        raise RunRefused(f"B3: {len(tasks)} train tasks with {B3_MIN_ACTIONS}+ expected actions, expected "
                         f"{STEPS['B3v4']['n_tasks']}")
    return {"written_by": f"guard/run_online_v3.py b3-tasks-file ({B3_BUILD})",  # old-layout path kept on purpose: this file's sha is pre-registered
            "what": "B3 (p14, optional): the Stage A retail tasks with 3 or more expected actions, from τ-bench's "
                    "retail train task file (the 500 easy tasks of eval v2 Stage A); the train file is not in the "
                    "partner's split (its test group is never used)",
            "task_split": B3_TASK_SPLIT, "groups": [B3_GROUP], "counts": {B3_GROUP: {"retail": len(tasks)}},
            "n_tasks": len(tasks),
            "order": "τ-bench train task index, ascending; pos is the run position of the task",
            "source": {"tau_bench_tasks_train": {"retail": {"path": "tau_bench (venv) envs/retail/tasks_train.py",
                                                            "sha256": sha, "n": len(tau)}},
                       "selection": f"len(task.actions) >= {B3_MIN_ACTIONS} (τ-bench's expected actions)",
                       "task_sha256": "sha256 of the task's model_dump() as sorted-key compact JSON"},
            "tasks": tasks}


def load_b3_tasks_file(path: Optional[str] = None, want_sha256: Optional[str] = B3_TASKS_FILE_SHA256) -> dict:
    """The B3 tasks file, sha256 checked and equal to a fresh build from τ-bench's train file (retail only, train
    split, 64 tasks with 3+ expected actions, each task's sha256)."""
    path = path or B3_TASKS_FILE
    got = sha256_file(path)
    if want_sha256 is not None and got != want_sha256:
        raise RunRefused(f"{path}: sha256 {got} != recorded {want_sha256}")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if text != tasks_doc_text(build_b3_tasks_doc()):
        raise RunRefused(f"{path} differs from a fresh build from τ-bench's retail train file: refused")
    doc = json.loads(text)
    if doc.get("task_split") != B3_TASK_SPLIT or any(x["domain"] != "retail" or x["group"] != B3_GROUP
                                                     for x in doc["tasks"]):
        raise RunRefused(f"{path}: B3 runs retail train-file tasks only")
    doc["sha256"] = got
    return doc


def select_b3_tasks(doc: dict, task_ids: Optional[List[Tuple[str, int]]]) -> List[dict]:
    """B3's tasks, in the file's order (all 64, or a sandbox's --task-ids, each in the file)."""
    by_key = {(x["domain"], x["task_index"]): x for x in doc["tasks"]}
    if task_ids is not None:
        bad = [f"{d}:{t}" for d, t in task_ids if (d, t) not in by_key]
        if bad:
            raise RunRefused(f"tasks {bad} are not in the B3 task list (retail train tasks with "
                             f"{B3_MIN_ACTIONS}+ expected actions): refused")
        keys = set(task_ids)
        out = [x for x in doc["tasks"] if (x["domain"], x["task_index"]) in keys]
    else:
        out = list(doc["tasks"])
        if len(out) != STEPS["B3v4"]["n_tasks"]:
            raise RunRefused(f"B3v4: {len(out)} tasks, expected {STEPS['B3v4']['n_tasks']}")
    if any(x["domain"] != "retail" or x["group"] != B3_GROUP for x in out):
        raise RunRefused("B3 runs retail Stage A (train file) tasks only")
    return [dict(x) for x in out]


def b1_tasks(doc: dict) -> List[Tuple[str, int]]:
    """B1's fixed pair: the first retail and the first airline task in the file's order (retail:4, airline:4)."""
    first: Dict[str, Tuple[str, int]] = {}
    for x in doc["tasks"]:
        first.setdefault(x["domain"], (x["domain"], x["task_index"]))
    return [first["retail"], first["airline"]]


def select_tasks(doc: dict, step: str, task_ids: Optional[List[Tuple[str, int]]]) -> List[dict]:
    """The tasks of a step, in the file's order. Refuses any task that is not in the file (the partner's test group
    is not in it)."""
    cfg = STEPS[step]
    if cfg["tasks"] == "b3":                        # its own list (τ-bench's train file, not in splits.json)
        return select_b3_tasks(doc, task_ids)
    by_key = {(x["domain"], x["task_index"]): x for x in doc["tasks"]}
    splits = load_splits()
    if task_ids is not None:
        bad = [k for k in task_ids if k not in by_key]
        if bad:
            labels = {f"{d}:{t}": splits.get(d, {}).get(str(t)) for d, t in bad}
            raise RunRefused(f"tasks {labels} are not in the online task list (val / train only; the partner's test "
                             f"group is never run): refused")
        keys = set(task_ids)
        out = [x for x in doc["tasks"] if (x["domain"], x["task_index"]) in keys]
    else:
        if step == "B1v4":                         # the fixed pair (a sandbox may give its own with --task-ids)
            return select_tasks(doc, step, b1_tasks(doc))
        out = list(doc["tasks"])
    out = [x for x in out if x["group"] in cfg["groups"]] if task_ids is None else out
    bad = [f"{x['domain']}:{x['task_index']}" for x in out if x["group"] not in cfg["groups"]]
    if bad:
        raise RunRefused(f"{step} runs {cfg['groups']} tasks only; {bad} refused")
    if step == "B1v4":
        doms = sorted(x["domain"] for x in out)
        if doms != ["airline", "retail"]:
            raise RunRefused(f"B1v4 runs exactly 1 retail and 1 airline task (got {doms})")
    elif task_ids is None and len(out) != cfg["n_tasks"]:
        raise RunRefused(f"{step}: {len(out)} tasks, expected {cfg['n_tasks']}")
    for x in out:                                   # belt and braces: splits.json says val or train
        if splits[x["domain"]].get(str(x["task_index"])) not in GROUPS:
            raise RunRefused(f"task {x['domain']}:{x['task_index']} is in the partner's test group: refused")
    return [dict(x) for x in out]


def arm_order(pos: int, arms: Sequence[str] = ARMS) -> List[str]:
    arms = tuple(arms)
    r = pos % len(arms)
    return list(arms[r:] + arms[:r])


def unit_arms(step: Optional[str], domain: str, task: int, only: Optional[Sequence[str]] = None) -> Tuple[str, ...]:
    """The live arms of one (domain, task) group of a step (soft_stop.group_arms; P10 arm plan); a sandbox's
    --arms (`only`) replaces the step's arms for every task. No step: every arm (ARMS)."""
    if only is not None:
        return tuple(a for a in SELECTABLE_ARMS if a in set(only))
    if step is None:
        return tuple(ARMS)
    return soft_stop.group_arms(step, domain, task)


def plan_units(tasks: Sequence[dict], tries: int, first_try: int = 0, step: Optional[str] = None,
               only: Optional[Sequence[str]] = None) -> List[Tuple[str, int, int, str]]:
    """Every unit (domain, task, trial, arm) of the step, in run order: try by try, task by task (the list's order),
    the live arms of a (task, try) (unit_arms) next to each other, the first arm rotating with the task's position."""
    out = []
    for k in range(first_try, first_try + tries):
        for p, x in enumerate(tasks):
            out += [(x["domain"], x["task_index"], k, a)
                    for a in arm_order(p, unit_arms(step, x["domain"], x["task_index"], only))]
    return out


def parse_arms(spec: Optional[str]) -> Optional[Tuple[str, ...]]:
    """--arms (sandbox only): a comma list of known arms ("none,direct,tgr_frozen"), in ARMS order."""
    if spec is None:
        return None
    got = [x.strip() for x in spec.split(",") if x.strip()]
    bad = [x for x in got if x not in SELECTABLE_ARMS]
    if not got or bad or len(set(got)) != len(got):
        raise RunRefused(f"--arms {spec!r}: a comma list of {SELECTABLE_ARMS}, each once")
    return tuple(a for a in SELECTABLE_ARMS if a in got)


def shard_units(units: Sequence[tuple], tasks: Sequence[dict], shard: Tuple[int, int]) -> List[tuple]:
    """The units of shard i of n: the tasks at list positions p with p % n == i (every try and arm of them)."""
    i, n = shard
    pos = {(x["domain"], x["task_index"]): p for p, x in enumerate(tasks)}
    return [u for u in units if pos[(u[0], u[1])] % n == i]


def parse_shard(spec: Optional[str]) -> Tuple[int, int]:
    if spec is None:
        return 0, 1
    m = re.fullmatch(r"\s*(\d+)\s*/\s*(\d+)\s*", spec)
    if not m:
        raise RunRefused(f"--shard {spec!r}: use i/n, for example 0/4")
    i, n = int(m.group(1)), int(m.group(2))
    if not (1 <= n <= MAX_SHARDS and 0 <= i < n):
        raise RunRefused(f"--shard {spec!r}: need 0 <= i < n <= {MAX_SHARDS}")
    return i, n


def shard_suffix(shard: Tuple[int, int]) -> str:
    return f"_shard{shard[0]}of{shard[1]}"


def refuse_dropped(step: Optional[str]) -> None:
    """A dropped step (DROPPED_STEPS: DEV20v4) is refused with its reason."""
    if step in DROPPED_STEPS:
        raise RunRefused(f"--step {step}: refused. {DROPPED_STEPS[step]}")
