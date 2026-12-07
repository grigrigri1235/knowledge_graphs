"""Make the copied runner code (from_shieldagent/runner/) importable, without editing it.

- Puts from_shieldagent/runner/ first on sys.path and turns off bytecode writing, so no __pycache__ lands in the copy.
- The Part 1 copy from_shieldagent/code/ also has packages named repro_core and repro_runtime (a subset, same files).
  If one of them is already imported from code/ (for example by base/state_tracker/tgr_to_aspm.py in a test process), its
  package path gets the runner folder added, so the missing modules (calls.py, shield.py, llm.py, ...) load from the
  runner copy.
- Never imports anything from ~/ShieldAgent.

Standard library only.
"""
from __future__ import annotations

import os
import sys

PC_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))          # predicate_correctness/
RUNNER_DIR = os.path.join(PC_DIR, "from_shieldagent", "runner")
SHARED_PACKAGES = ("repro_core", "repro_runtime")      # also in from_shieldagent/code/ (Part 1)


def setup() -> str:
    """Put the runner copy on sys.path (once). Returns the runner folder."""
    sys.dont_write_bytecode = True
    if RUNNER_DIR not in sys.path:
        sys.path.insert(0, RUNNER_DIR)
    if PC_DIR not in sys.path:
        sys.path.append(PC_DIR)
    for pkg in SHARED_PACKAGES:
        mod = sys.modules.get(pkg)
        if mod is None:
            continue
        rdir = os.path.join(RUNNER_DIR, pkg)
        pkg_path = getattr(mod, "__path__", None)
        if pkg_path is None or rdir in list(pkg_path):
            continue
        pkg_path.append(rdir)
    return RUNNER_DIR
