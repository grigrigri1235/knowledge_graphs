"""Tracker v4: the online runner for the paid runs (docs/planning/tracker_v4/overview.md sections 4, 5, 9, 10).

A copy of v3/guard/run_online_v3.py (v3.p13.3 + B3, sha256 0daab01d..., left byte-identical). The eval v2 runner
(now only tracker/runner/judge_router.py and tracker/guard/frozen_tgr.py) and the v3 runner are not changed; the runner
(tracker/runner/*.py, entry point tracker/runner/run_online_v4.py -> cli.main) only imports them. What changed, and nothing else:
  - the arms (P10 arm plan, user decision; reorg Q12/Q22 dropped tgr_tracker_v3 and direct_facts_v4, which old runs
    still hold): none, direct, tgr_frozen, tgr_tracker_v4; each step runs only its live arms (soft_stop.STEP_ARMS /
    group_arms): B1v4, B2v4 tgr_tracker_v4; B3v4 that on all 64 tasks + none, direct, tgr_frozen on the 15 fill
    tasks; Hv4 all four. The arms not run come from the v3 baseline runs (BASELINES; recorded in run.json, checked by counts / keys only on the
    real path; `baseline-check` is the $0 check);
  - the steps: B1v4, B2v4, B3v4, Hv4 (below); DEV20v4 is dropped and refused (DROPPED_STEPS);
  - the conversation id is saved with every tiny answer record and every episode line (lesson L3.10);
  - the limits and stops: tracker/runner/soft_stop.py (dev $2, B1v4 $2, B2v4 $40, B3v4 $20, Hv4 $15, cap $80; the halfway
    harm check at 742 / 160 conversations runs by script, scripts/v4_interim.sh, and the runner applies the same
    saved decision itself between groups as a backup: halfway_backup, audit P9 #1a);
  - up to 6 shards; the run folders under output/eval_v4/<step>/; logs output/logs/v4_<step>_<run_id>_s<i>.log; judge
    caches output/_llmcache/v4_<run_id>/.

What it runs
  - profiles: luna-dev (gpt-6-luna for the agent, the user simulator and the guard role) for every step but Hv4;
    Hv4: nano-agent-luna (vendor/tgr/exp_core/model_profiles.json: the agent gpt-5-nano with P6's
    settings, chat API; the user simulator, the guards and the tiny questions stay gpt-6-luna). The models of every
    role are checked against ROLE_MODELS before any call.
  - four arms, each a guard for the copied episode loop (repro_online/episode.py::run_episode, unchanged):
      none             the copy's own: repro_online.guards.build("none", domain, tools_info)
      direct           the copy's DirectGuard with the policy loader of tracker/guard/direct.py direct_guard (as v3)
      tgr_frozen       frozen TGR, fresh, built by tracker/guard/frozen_tgr.py build_online (as the v2 runner, as v3)
      tgr_tracker_v4   the v4 tracker in a live guard session (tracker/guard/session.py: tracker.build(domain,
                       tools_info, answers=<hook>, **LIVE_SWITCHES), meaning tiny, messages rule; imported lazily).
                       All four arms come from the arm registry tracker/guard/arms.py.
                       new_episode() gives the copy's Conversation with v4_blocks = [] (the escape's block memory).
                       The tiny questions online: tracker/questions/questions.py Questions with the doc
                       load_questions(); RealBackend (gpt-6-luna, low effort; approval_flag=True only on the real
                       path, after the approval words) in a real run, FakeBackend in the sandbox. Their cost is added to the guard record's usage (counted once, in the episode
                       line's guard cost). Their answers go to a fresh store in the run folder
                       (questions/answers_shard<i>of<n>.jsonl; each record also gets conversation_id and
                       where), and every ask (asked or read from the store) is one line of
                       questions/asks_shard<i>of<n>.jsonl (Questions's own ask log when it takes ask_log=, else
                       the runner's). `where` (code_change_map.md section 0.2 item 7) = {run_id, step, domain, task,
                       trial, arm, check} (+ attempt, conversation_id) is set on the hook per unit and per check.
    One judge LLM object (and cache folder) per LLM arm (the v2 JudgeRouter), so no answer is shared across arms.
  - the conversation id: "<run_id>:<arm>:<domain>:<task>:<trial>:a<attempt>" (episode line field conversation_id).
  - the B1 gate (preregistration_v4.md section 13): B2v4, B3v4 and Hv4 refuse to start unless a B1v4 run
    folder under the same out root passes b1_check and tracker/scoring/online/b1_summary.py's section 13 check (imported lazily,
    reads files only) (a real step: a real B1v4 run). A sandbox sees only sandbox
    B1v4 folders of its own dry-run root; a dry run only reports the gate.
  - the main chat's flag: the real path needs --i-am-the-main-chat (as tracker/scoring/offline/offline_eval.py); RealBackend's
    approval_flag is True only with it.
  - shards: a step-level flock (<step>/locks/group_start.flock) around a new group's check and the live-file write;
    a unit's check counts the units in flight in all shards at p90; each shard's tiny-question budget is its share
    of the step's (limit / n, max_calls // n); a unit ledger (<run>/ledger/units_shard<i>of<n>.jsonl) lets
    soft_stop count a killed shard's unit.
  - the steps (soft_stop.STEP_LIMITS_USD):
      B1v4     smoke: the fixed pair retail:4, airline:4 (the first retail and airline task of online_tasks.json, both
               val) x 1 try (trial 0) x 1 live arm = 2 conversations; 1 shard
      B2v4     output/eval_v3/online_tasks.json (99 tasks: val 33 + train 66), 3 tries x 1 arm = 297
      B3v4     output/eval_v3/b3_tasks.json (64 Stage A retail train-file tasks with 3+ expected actions), 1 try:
               64 x 1 + 15 fill tasks x 3 = 109
      Hv4      the 99 tasks of B2v4, 1 try (trial 0), the weak agent (nano-agent-luna), 4 arms = 396
      DEV20v4  DROPPED (user decision): the retail-dev-20 side check is not unseen (the build saw those 20 tasks).
               `--step DEV20v4` (and the old --dev20-enabled flag) is refused; the 20 dev tasks stay unused.
    The task files are v3's, read only (sha256 checked, B3 equal to a fresh build). The partner's test group (66 tasks:
    retail 46, airline 20) is refused everywhere: it is in no task list, a task id of it is refused, and every task of
    a test-file step is re-checked against splits.json at start. B3v4's tasks come from τ-bench's train file, which
    the partner's split does not cover.
  - unit order and shards as v3: try by try, the 5 arms of a (task, try) together, the first arm rotating with the
    task position; shard i of n takes the tasks at positions p with p mod n == i.

Run folder: output/eval_v4/<step>/<run_id>/, run id <step>_<UTC time>_<uuid8> (new-id prints one); the files as v3's
(run.json, pids.txt, watcher_command.txt, <arm>/episodes_shard<i>of<n>.jsonl, dropped_groups_*.jsonl, questions/, live/, shard records,
STOP). Stops, re-run once / drop group, resume (backups by cp, never mv; a moved backup refuses the run), one process
per shard (flock), the per-unit money check: as v3 (see v3/guard/run_online_v3.py), with tracker/runner/soft_stop.py and the
3rd v4 state error (checks of the tgr_tracker_v4 arm with a state error or a fact-code error, all run folders of the
step).

Safety: as v3 (the write guard; models per ROLE_MODELS; the tool schemas give the rule sets' tools_sha256; the eval v2
manifest is checked); a real run needs the user's approval words (--approval or --approved "<the user's words>", the
rules of questions.check_real_mode) and its stdout must be the log file. Sandbox runs: an out root under
output/eval_v4/dryrun/ blocks the network, refuses every write outside output/eval_v4/dryrun/, uses fake tiny-question
answers and never builds a real client. --dry-run: plan only (network blocked, no client, guards built, nothing
written, 0 LLM calls; get_env is only called with user_strategy="human").
Paid-call gate (W0-A): the guards' paid calls pass tracker/guard/paid_gate.py, which refuses them until cmd_run
opens it (run.open_paid_gate), on the real path only, after every check above.

Commands (run from predicate_correctness/, ~/venvs/tau-bench/bin/python -B, PYTHONDONTWRITEBYTECODE=1):
  python -B -m tracker.runner.run_online_v4 tasks-file                    check output/eval_v3/online_tasks.json (never written)
  python -B -m tracker.runner.run_online_v4 b3-tasks-file                 check output/eval_v3/b3_tasks.json (never written)
  python -B -m tracker.runner.run_online_v4 new-id --step B2v4            print a fresh run id
  python -B -m tracker.runner.run_online_v4 run --step B2v4 --run-id <id> --shard <i>/6 --workers 6 --approved "<words>" \
      --i-am-the-main-chat
  python -B -m tracker.runner.run_online_v4 b1-check --run-id <id>                  B1v4's pass check ($0, reads files only)
Find processes with: ps -eo pid,pgid,etimes,cmd | grep '[r]un_online_v4'
The halfway watcher (once per run, main chat, in the background, BEFORE the shards: a real B2v4 / B3v4 start is
refused unless it is live, i.e. holds output/logs/v4_<step>_<run_id>_watch.lock; it waits up to 900 s for pids.txt;
the start line prints it, and it is in <run_dir>/watcher_command.txt):
  bash scripts/v4_interim.sh <run_dir> <run_dir>/pids.txt > output/logs/v4_<step>_<run_id>_watcher_stdout.txt 2>&1
A real start is also refused when its approval words are in another step's run.json (one approval, one step), and
any start (not a dry run) while another run id of the same step has a live runner (audit P9 #2, #5).

Our code. Imports the runner copy through tracker/env.py (setup_imports) (lazily, inside the commands), never imports gold code,
imports a scoring module only lazily (tracker/scoring/online/b1_summary.py for the B1 gate, read only;
tracker/scoring/online/interim.py for the halfway backup, which reads files and writes only halfway.json / STOP),
and makes no LLM call itself.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Optional, Sequence

from tracker.runner.common import (
    B3_TASKS_FILE, B3_TASKS_FILE_SHA256, B3_TASKS_REL, BASELINES, DROPPED_FLAGS, DROPPED_STEPS, MAIN_CHAT_FLAG,
    MAX_SHARDS, MAX_WORKERS, PFX, RunRefused, STEPS, TASKS_FILE, TASKS_FILE_SHA256, TASKS_REL, V4_ROOT, sha256_file)
from tracker.runner.tasks import build_b3_tasks_doc, build_tasks_doc, refuse_dropped, tasks_doc_text
from tracker.runner.plan import check_run_id, new_run_id
from tracker.runner.gates import b1_check, baseline_check
from tracker.runner.run import cmd_run


def _check_task_file(path: str, rel: str, want: str, text: str) -> None:
    with open(path, encoding="utf-8") as f:
        same = f.read() == text
    print(f"{PFX} {rel}: {'equal to' if same else 'DIFFERS FROM'} a fresh build; sha256 {sha256_file(path)} "
          f"(recorded {want})")
    if not same:
        raise RunRefused(f"{rel} differs from a fresh build (v3's file; the v4 runner never writes it)")


def refuse_dropped_argv(argv: Sequence[str]) -> None:
    """Before argparse (whose "invalid choice" says nothing of why): a dropped step or its old flag is refused with
    the reason (DROPPED_STEPS, DROPPED_FLAGS)."""
    for i, x in enumerate(argv):
        if x == "--step" and i + 1 < len(argv):
            refuse_dropped(argv[i + 1])
        elif x.startswith("--step="):
            refuse_dropped(x.split("=", 1)[1])
        elif x in DROPPED_FLAGS or x.split("=", 1)[0] in DROPPED_FLAGS:
            raise RunRefused(f"{x}: refused. {DROPPED_STEPS['DEV20v4']}")


def main(argv: Optional[Sequence[str]] = None):
    argv = list(sys.argv[1:] if argv is None else argv)
    refuse_dropped_argv(argv)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tasks-file", help="check output/eval_v3/online_tasks.json against a fresh build (read only)")
    t.add_argument("--check", action="store_true", help="(the default; kept for v3's command line)")
    t3 = sub.add_parser("b3-tasks-file", help="check output/eval_v3/b3_tasks.json against a fresh build (read only)")
    t3.add_argument("--check", action="store_true", help="(the default; kept for v3's command line)")
    n = sub.add_parser("new-id", help="print a fresh run id")
    n.add_argument("--step", required=True, choices=sorted(STEPS))
    r = sub.add_parser("run", help="run one shard of a step")
    r.add_argument("--step", required=True, choices=sorted(STEPS))
    r.add_argument("--run-id", required=True)
    r.add_argument("--shard", default=None, help=f"i/n (n <= {MAX_SHARDS}; B1v4: 1 shard)")
    r.add_argument("--workers", type=int, default=6, help=f"1-{MAX_WORKERS} per shard")
    r.add_argument("--approval", "--approved", dest="approval", default=None,
                   help="the user's own approval words for this paid step (copied in)")
    r.add_argument("--task-ids", default=None, help="sandbox only (B1v4: 1 retail + 1 airline task); a real B1v4 "
                                                     "runs its fixed pair retail:4, airline:4")
    r.add_argument("--tries", type=int, default=None, help="sandbox only (real runs: fixed)")
    r.add_argument("--arms", default=None, help="sandbox only: a comma list of arms instead of the step's arm plan "
                                                "(the identity check)")
    r.add_argument("--out-root", default=V4_ROOT, help="output/eval_v4 (real) or a folder under output/eval_v4/dryrun")
    r.add_argument("--dry-run", action="store_true", help="plan only: build everything, no call, nothing written")
    r.add_argument(MAIN_CHAT_FLAG, dest="main_chat", action="store_true",
                   help="the real path (not a sandbox, not --dry-run): only the main chat runs it; needed there")
    bc = sub.add_parser("baseline-check", help="P10: does the step's v3 baseline run hold what the arm plan needs? "
                                               "($0, counts and keys only; the real start runs the same check)")
    bc.add_argument("--step", required=True, choices=sorted(BASELINES))
    c = sub.add_parser("b1-check", help="B1v4's pass check of a run folder ($0, reads files only)")
    c.add_argument("--run-id", required=True)
    c.add_argument("--out-root", default=V4_ROOT)
    a = ap.parse_args(argv)
    if a.cmd == "baseline-check":
        res = baseline_check(a.step)
        print(json.dumps(res, indent=1, default=str))
        return res
    if a.cmd == "b1-check":
        check_run_id("B1v4", a.run_id)
        res = b1_check(os.path.join(os.path.abspath(a.out_root), "B1v4", a.run_id))
        print(json.dumps(res, indent=1, default=str))
        return res
    if a.cmd == "tasks-file":
        doc = build_tasks_doc()
        _check_task_file(TASKS_FILE, TASKS_REL, TASKS_FILE_SHA256, tasks_doc_text(doc))
        return doc
    if a.cmd == "b3-tasks-file":
        doc = build_b3_tasks_doc()
        _check_task_file(B3_TASKS_FILE, B3_TASKS_REL, B3_TASKS_FILE_SHA256, tasks_doc_text(doc))
        return doc
    if a.cmd == "new-id":
        rid = new_run_id(a.step)
        print(rid)
        return rid
    return cmd_run(a, ["-m", "tracker.runner.run_online_v4"] + argv)


if __name__ == "__main__":
    main()
