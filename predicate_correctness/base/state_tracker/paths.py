"""Paths to the partner data and the data files (all located through tracker.env; data/ and vendor/)."""
from __future__ import annotations

import os

from tracker import env

PC_DIR = env.ROOT                                         # predicate_correctness/
TAU_DIR = os.path.join(env.VENDOR, "tau_bench_copy")     # τ-bench repository copy (LICENSE, tau_bench/)
RULES_DIR = env.data("rules")                            # <domain>/rule_set.json
POLICIES_DIR = env.data("policies")
RUNS_DIR = env.data("partner_runs")                      # <run>/<domain>/tgr/episodes.jsonl
SPLITS_FILE = env.data("splits.json")
STATE_TRACKER_DIR = os.path.join(PC_DIR, "base", "state_tracker")
TOOL_TABLE = env.data("tool_table.json")
LOOKUPS_DIR = env.data("lookups")                        # lookups_<domain>.json
OUTPUT_DIR = env.OUTPUT
LOGS_DIR = os.path.join(OUTPUT_DIR, "logs")              # output of every command

DOMAINS = ("airline", "retail")
RUNS = ("luna_train_v5", "nano_train")
RUN_DOMAINS = tuple((r, d) for r in RUNS for d in DOMAINS)   # the 4 saved train runs (used by the frozen replay.py)


def rule_set_path(domain: str) -> str:
    return os.path.join(RULES_DIR, domain, "rule_set.json")


def episodes_path(run: str, domain: str) -> str:
    return os.path.join(RUNS_DIR, run, domain, "tgr", "episodes.jsonl")



def steps_path(run: str, domain: str) -> str:
    """Step records of one run and domain (Part 2, base/state_tracker/load_steps.py read_steps)."""
    return os.path.join(OUTPUT_DIR, f"steps_{run}_{domain}.jsonl")
