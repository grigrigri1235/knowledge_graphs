"""Paths to the copies in predicate_correctness/from_shieldagent/ (see from_shieldagent/PROVENANCE.md)."""
from __future__ import annotations

import os

PC_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))     # predicate_correctness/
FROM_SA = os.path.join(PC_DIR, "from_shieldagent")
TAU_DIR = os.path.join(FROM_SA, "tau_bench")            # τ-bench repository root (LICENSE, tau_bench/)
RULES_DIR = os.path.join(FROM_SA, "rules")              # <domain>/rule_set.json
POLICIES_DIR = os.path.join(FROM_SA, "policies")
RUNS_DIR = os.path.join(FROM_SA, "runs")                # <run>/<domain>/tgr/episodes.jsonl
SPLITS_FILE = os.path.join(FROM_SA, "splits", "splits.json")
STATE_TRACKER_DIR = os.path.join(PC_DIR, "base", "state_tracker")   # tool_table.json, lookups_<domain>.json
OUTPUT_DIR = os.path.join(PC_DIR, "output")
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
