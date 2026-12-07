"""The v4 online runner's entry point (thin shim; the code is in the tracker/runner/ modules below).

Run it as before:  python -B -m tracker.runner.run_online_v4 <tasks-file|b3-tasks-file|new-id|run|baseline-check|b1-check>
(usage and the rules: tracker/runner/cli.py's docstring, which is the old docstring of this file).

Why this file stays: the module name is the runner's process mark. soft_stop.RUNNER_CMD_MARK (b"run_online_v4"),
scripts/v4_interim.sh (DEF_MARK) and the tests' fake runners find a live runner by "run_online_v4" in
/proc/<pid>/cmdline, so the runner is always started through this name.

Module map (P4d split, a move of the old file, no redesign):
  common     constants (steps, arms, models, limits, paths, module-name strings), RunRefused, sha / time helpers
  tasks      the tasks files, select_tasks, the unit plan (plan_units, unit_arms), shards (shard_units, parse_shard)
  plan       run ids, resolve_paths, plan_identity, ensure_run_json, the step's tasks file
  safety     approval words, main-chat flag, role models, tiny budget, halfway watcher, other live runs
  gates      the B1v4 check and gate, the v3 baseline check
  meters     TinyMeter, JudgeMeter, the tracker part of a check record
  answers    `where` / conversation id, ConversationStore, AskLog, make_answers_hook
  run_files  RunFiles, line writers, ledger, the runner's STOP file, halfway backup
  pool       GroupPool
  locks      shard / step locks
  sandbox    no-client and network seams
  run        cmd_run, _cmd_run_locked (the orchestration), the runner's arm adapters (arms: tracker/guard/arms.py)
  cli        argument parsing and main()
  soft_stop  limits, spend, stop rules, halfway rule (one module; was soft_stop.py + soft_stop_v4.py)

Every public name of those modules is re-exported here, so `from tracker.runner import run_online_v4 as R` still
reads them. To replace a function for a test, patch the module that calls it (e.g. tracker.runner.cli.cmd_run).
"""
from __future__ import annotations

from tracker.runner import soft_stop  # noqa: F401
from tracker.runner import soft_stop as soft_stop_v4  # noqa: F401  (old name, read by tests and tools)
from tracker.runner.common import *  # noqa: F401,F403
from tracker.runner.tasks import *  # noqa: F401,F403
from tracker.runner.plan import *  # noqa: F401,F403
from tracker.runner.safety import *  # noqa: F401,F403
from tracker.runner.gates import *  # noqa: F401,F403
from tracker.runner.meters import *  # noqa: F401,F403
from tracker.runner.answers import *  # noqa: F401,F403
from tracker.runner.run_files import *  # noqa: F401,F403
from tracker.runner.pool import *  # noqa: F401,F403
from tracker.runner.locks import *  # noqa: F401,F403
from tracker.runner.sandbox import *  # noqa: F401,F403
from tracker.runner.run import *  # noqa: F401,F403
from tracker.runner.run import _cmd_run_locked  # noqa: F401
from tracker.runner.cli import *  # noqa: F401,F403
from tracker.runner.cli import main

if __name__ == "__main__":
    main()
