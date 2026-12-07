"""Make the partner TGR code (vendor/tgr/, tracker.env.TGR_ROOT) importable, without editing it.

- Puts vendor/tgr/ first on sys.path and turns off bytecode writing, so no __pycache__ lands in the copy.
- Never imports anything from ~/ShieldAgent.

Standard library only (+ tracker.env).
"""
from __future__ import annotations

from tracker import env

PC_DIR = env.ROOT                                       # predicate_correctness/
RUNNER_DIR = env.TGR_ROOT


def setup() -> str:
    """Put the partner code on sys.path (once). Returns the partner code folder."""
    return env.setup_imports("tgr")
