"""Make the copied runner code (from_shieldagent/runner/) importable, without editing it.

- Puts from_shieldagent/runner/ first on sys.path and turns off bytecode writing, so no __pycache__ lands in the copy.
- Never imports anything from ~/ShieldAgent.

Standard library only.
"""
from __future__ import annotations

import os
import sys

PC_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))          # predicate_correctness/
RUNNER_DIR = os.path.join(PC_DIR, "from_shieldagent", "runner")


def setup() -> str:
    """Put the runner copy on sys.path (once). Returns the runner folder."""
    sys.dont_write_bytecode = True
    if RUNNER_DIR not in sys.path:
        sys.path.insert(0, RUNNER_DIR)
    if PC_DIR not in sys.path:
        sys.path.append(PC_DIR)
    return RUNNER_DIR
