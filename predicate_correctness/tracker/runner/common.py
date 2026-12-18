"""Runner constants (steps, arms, models, limits, paths, module-name strings) and small helpers.

Part of the runner split (P4d): what was the top of tracker/runner/run_online_v4.py. Standard library only."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import threading
import time
from typing import Any, Dict, Optional

from tracker.runner import soft_stop
from tracker import env as tenv


sys.dont_write_bytecode = True
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")   # litellm must not fetch its price map (audit B #10)

PFX = "[v4-online]"
NAME = "run_online_v4"
VERSION = "v4.p1.1"
V3_VERSION = "v3.p13.3"            # the v3 runner version written into online_tasks.json (its fresh build must match)
OUTPUT_DIR = tenv.OUTPUT
V4_ROOT = soft_stop.V4_ROOT                                   # output/eval_v4
DRYRUN_ROOT = os.path.join(V4_ROOT, soft_stop.DRYRUN_DIRNAME)  # output/eval_v4/dryrun
LLMCACHE_DIR = os.path.join(OUTPUT_DIR, "_llmcache")
LOGS_DIR = tenv.out("logs")
TASKS_REL = "data/tasks/online_tasks.json"
TASKS_FILE = os.path.join(tenv.ROOT, *TASKS_REL.split("/"))
TASKS_FILE_SHA256 = "5f7b9b71c727531c29cbe1ab8e7189b4bcf67195bb5b78f02437f98d08baf96e"
SPLITS_FILE = tenv.data("splits.json")
B3_TASKS_REL = "data/tasks/b3_tasks.json"                   # B3 only (p14, optional)
B3_TASKS_FILE = os.path.join(tenv.ROOT, *B3_TASKS_REL.split("/"))
B3_TASKS_FILE_SHA256 = "0394a99ad08d3c832419f63333bc22b78096b993af5fb39c36c20a47917b33ff"
B3_GROUP = "stage_a"                                              # task_group of B3 lines (not a partner group)
B3_TASK_SPLIT = "train"                                           # τ-bench's retail train task file (Stage A)
B3_MIN_ACTIONS = 3
B3_N_TRAIN = 500
B3_BUILD = "v3.p14.b3"                                            # written into b3_tasks.json (v3's file)
# DEV20v4 (the retail-dev-20 side check) is DROPPED (user decision: the build saw those 20 tasks, so they are not
# unseen). It has no step, no limit and no task list; every way to ask for it is refused with this text.
DROPPED_STEPS = {"DEV20v4": "DEV20v4 is dropped (user decision): the retail-dev-20 side check is not unseen (the build "
                            "saw those 20 tasks), so it is not run; the steps are B1v4, B2v4, B3v4, Hv4"}
DROPPED_FLAGS = ("--dev20-enabled",)

PROFILE = "luna-dev"                                              # every step but Hv4
H_PROFILE = "nano-agent-luna"                                     # Hv4: the weak agent only (user, guards: luna)
ROLE_MODELS = {"luna-dev": {"agent": "gpt-6-luna", "user": "gpt-6-luna", "guard": "gpt-6-luna"},
               "nano-agent-luna": {"agent": "gpt-5-nano", "user": "gpt-6-luna", "guard": "gpt-6-luna"}}
ALLOWED_MODELS = ("gpt-6-luna", "gpt-5-nano")                     # per role: ROLE_MODELS
# P10 arm plan (user decision; soft_stop.STEP_ARMS / group_arms): every arm the runner knows; each step runs only
# its live arms (B1v4 / B2v4: tgr_tracker_v4; B3v4: that on all 64 tasks + none, direct, tgr_frozen on the 15 fill
# tasks; Hv4: all four)
ARMS = soft_stop.ALL_ARMS
STEP_ARMS = soft_stop.STEP_ARMS
B3_FILL_ARMS = soft_stop.B3_FILL_ARMS
B3_FILL_TASKS = soft_stop.B3_FILL_TASKS
SELECTABLE_ARMS = ARMS + ("tracker_v5",)                           # --arms (sandbox) may name these; no step plan lists tracker_v5
LLM_ARMS = ("direct", "tgr_frozen")                               # structured calls (one judge cache each)
V4_ARM = "tgr_tracker_v4"
V5_ARM = "tracker_v5"                                              # the v5 guard arm (arms.V5_ARM); live_db.bind(env) wraps its episode
# arms old runs hold but this runner no longer builds (reorg Q12/Q22): read only (b1_check sees their folders)
DROPPED_ARMS = ("tgr_tracker_v3", "direct_facts_v4")
V4_MODULE = "tracker.guard.tracker"                                # Tracker (other agents; imported lazily)
QUESTIONS_MODULE = "tracker.questions.questions"                     # Questions, RealBackend (agent A3; lazily)
B1_SUMMARY_MODULE = "tracker.scoring.online.b1_summary"                       # section 13's B1 pass mark (read only; lazily)
QUESTIONS_FILES = soft_stop.QUESTIONS_FILES                 # the dev / cases answers files: never a run store
# the real path needs this flag (the same name and meaning as tracker/scoring/offline/offline_eval.py MAIN_CHAT_FLAG): only the
# main chat runs a paid step; RealBackend's approval_flag is set only when it is given (audit P7 #1)
MAIN_CHAT_FLAG = "--i-am-the-main-chat"
# preregistration_v4.md section 13: these steps start only after a passing B1v4 run
# (audit P7 #2). The B1v4 folder is looked up under the run's own out root: output/eval_v4/B1v4/ for a real run;
# a sandbox finds only sandbox B1v4 folders (under its own dry-run root), and a real run never reads those.
B1_GATED_STEPS = ("B2v4", "B3v4", "Hv4")
LEDGER_DIRNAME = soft_stop.LEDGER_DIRNAME                      # <run_dir>/ledger/units_shard<i>of<n>.jsonl
QUESTION_MODEL, QUESTION_EFFORT = "gpt-6-luna", "low"
DOMAINS = ("retail", "airline")
GROUPS = ("val", "train")
WANT_COUNTS = {"val": {"retail": 23, "airline": 10}, "train": {"retail": 46, "airline": 20}}
PARTNER_TEST_COUNTS = {"retail": 46, "airline": 20}               # the partner's test 66: never run
TASK_SPLIT = "test"                                               # τ-bench's test task files
MAX_STEPS = 30
MAX_SHARDS = 6
UNIT_ATTEMPTS = 2                                                 # a failed unit is re-run once
STATE_ERROR_STOP = 3                                              # the 3rd v4 state error stops new groups
MAX_WORKERS = 8                                                   # per shard (audit B #8)
TINY_CALL_FAILURES = ("RealCallFailed",)                          # questions.py: a real tiny call failed 3 times
# preregistration_v4.md section 13: B1v4's mean cost per conversation is at most 3 x the point estimate
# = 3 x $0.0106 (v3 B2's measured mean per conversation) = $0.032
B1_POINT_USD_PER_CONVERSATION = 0.0106
B1_MEAN_COST_LIMIT_USD = 0.032
B1_CONVERSATIONS = 2                                              # 2 tasks x 1 live arm (tgr_tracker_v4)
CONTENT_FILTER_RE = re.compile(r"content[ _-]?filter|content[ _-]?policy|responsibleaipolicy", re.I)
SHARDS_ANY = (1, 2, 3, 4, 5, 6)
STEPS: Dict[str, dict] = {
    "B1v4": {"tries": 1, "first_try": 0, "groups": ("val", "train"), "n_tasks": 2, "shards": (1,),
             "max_calls": 2000, "profile": PROFILE, "tasks": "online"},
    "B2v4": {"tries": 3, "first_try": 0, "groups": ("val", "train"), "n_tasks": 99, "shards": SHARDS_ANY,
             "max_calls": 40000, "profile": PROFILE, "tasks": "online"},
    "B3v4": {"tries": 1, "first_try": 0, "groups": (B3_GROUP,), "n_tasks": 64, "shards": SHARDS_ANY,
             "max_calls": 10000, "profile": PROFILE, "tasks": "b3"},
    "Hv4": {"tries": 1, "first_try": 0, "groups": ("val", "train"), "n_tasks": 99, "shards": SHARDS_ANY,
            "max_calls": 15000, "profile": H_PROFILE, "tasks": "online"},
}
WANT_UNITS = {"B1v4": 2, "B2v4": 297, "B3v4": 109, "Hv4": 396}   # 2x1x1, 99x3x1, 64x1 + 15x3, 99x4
# P10: the v3 runs that stand in for the arms a step does not run (counts and keys only are read, never content)
BASELINES: Dict[str, dict] = {
    "B2v4": {"run_id": "B2_20261023T155537Z_c842d895", "run_dir": "output/eval_v3/B2/B2_20261023T155537Z_c842d895",
             "arms": ("none", "direct", "tgr_frozen", "tgr_tracker_v3"), "task_file": TASKS_REL,
             "task_file_sha256": TASKS_FILE_SHA256, "lines_per_arm": 297},
    "B3v4": {"run_id": "B3_20261023T190740Z_9bf882c0", "run_dir": "output/eval_v3/B3/B3_20261023T190740Z_9bf882c0",
             "arms": ("none", "direct", "tgr_frozen", "tgr_tracker_v3"), "task_file": B3_TASKS_REL,
             "task_file_sha256": B3_TASKS_FILE_SHA256, "tasks_per_arm": 49, "missing_tasks": B3_FILL_TASKS},
}
RUN_ID_RE = re.compile(r"^(B1v4|B2v4|B3v4|Hv4)_(\d{8}T\d{6}Z)_([0-9a-f]{8})$")
# the halfway watcher (scripts/v4_interim.sh): the runner prints its command at start and writes it into the run
# folder (WATCHER_FILENAME), for the main chat to start once per step
WATCHER_SCRIPT = "scripts/v4_interim.sh"
WATCHER_FILENAME = "watcher_command.txt"
# audit P9 #1d: a real start of these steps (the ones with the halfway rule) is refused unless the watcher of that run
# is live (it holds its lock output/logs/v4_<step>_<run_id>_watch.lock); the main chat starts it FIRST (it waits up to
# 900 s for pids.txt), then the shards
WATCHED_STEPS = ("B2v4", "B3v4")
# audit P9 #1a: the runner's own halfway backup between groups (tracker/scoring/online/interim.py's once-only decision,
# halfway.json; never a second rule); a fresh look at most every HALFWAY_BACKUP_EVERY_S seconds per shard until saved
INTERIM_MODULE = "tracker.scoring.online.interim"
HALFWAY_BACKUP_EVERY_S = 60.0
TIMING_KEYS = ("seconds", "api_seconds", "latency", "seconds_facts")   # left out when records are compared
PLACEHOLDER_RE = re.compile(r"[<>]")

_write_lock = threading.Lock()


class RunRefused(SystemExit):
    """A safety rule refuses the run."""


def _under(path: str, root: str) -> bool:
    p, r = os.path.realpath(path), os.path.realpath(root)
    return p == r or p.startswith(r + os.sep)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def canonical(x: Any) -> str:
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)


def utc_stamp(t: Optional[float] = None) -> str:
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(t))
