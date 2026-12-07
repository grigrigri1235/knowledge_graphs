"""Paths and the agent / branch maps the offline readers use (base/fork/schema.py). The ForkPoint / ForkState classes of
the Stage B fork builders were deleted (P2).
Standard library only. Never import gold code (v3/tests/test_no_gold_import.py).
"""
from __future__ import annotations

import os
from base.state_tracker import paths

EVAL_V2_DIR = os.path.join(paths.OUTPUT_DIR, "eval_v2")
STAGE_A_DIR = os.path.join(EVAL_V2_DIR, "stage_a")      # stage_a/<agent>/<guard>/episodes*.jsonl (one or more files)
STAGE_B_DIR = os.path.join(EVAL_V2_DIR, "stage_b")      # stage_b/<fork_id>/<branch>/<try>.json

AGENTS = {"luna": "luna-dev", "nano": "nano-agent-luna"}   # agent name -> profile
BRANCH_GUARD = {"A": "tgr_frozen", "B": "tgr_tracker"}      # A: frozen TGR decision, then frozen TGR; B: tracker
