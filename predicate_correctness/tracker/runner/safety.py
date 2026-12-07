"""Paid-run safety checks (kept as is): the approval words, the main-chat flag, the role models, the tiny-question
budget, the halfway watcher, other live runs of a step, real-start refusals."""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional, Tuple

from tracker.runner import soft_stop
from tracker import env as tenv

from tracker.runner.common import (
    ALLOWED_MODELS, LOGS_DIR, PLACEHOLDER_RE, ROLE_MODELS, RUN_ID_RE, RunRefused, STEPS, V4_ROOT, WATCHED_STEPS,
    WATCHER_SCRIPT)
from tracker.runner.locks import shard_lock_held


def watcher_command(step: str, run_id: str, out_root: str = V4_ROOT) -> str:
    """The exact command line of the halfway watcher (scripts/v4_interim.sh) for one step's run folder: every 300 s
    it runs tracker/scoring/online/v4_online_interim.py --write-stop on the folder; it ends when no pid of pids.txt is alive or a
    STOP file exists. The main chat starts it once per step (in the background); its logs go to output/logs/."""
    import shlex
    run_dir = os.path.join(os.path.abspath(out_root), step, run_id)
    out = os.path.join(LOGS_DIR, f"v4_{step}_{run_id}_watcher_stdout.txt")
    return (f"bash {shlex.quote(os.path.join(tenv.ROOT, *WATCHER_SCRIPT.split('/')))} {shlex.quote(run_dir)} "
            f"{shlex.quote(os.path.join(run_dir, 'pids.txt'))} > {shlex.quote(out)} 2>&1")


def watcher_lock_path(step: str, run_id: str, logs_dir: str = LOGS_DIR) -> str:
    """The flock the watcher (scripts/v4_interim.sh) holds while it runs: <logs>/v4_<step>_<run_id>_watch.lock."""
    return os.path.join(logs_dir, f"v4_{step}_{run_id}_watch.lock")


def watcher_live(step: str, run_id: str, logs_dir: str = LOGS_DIR) -> bool:
    """Is the halfway watcher of this run running now (its lock file exists and is held)? Reads only; never creates
    the lock file (audit P9 #1d)."""
    path = watcher_lock_path(step, run_id, logs_dir)
    if not os.path.exists(path):
        return False
    return bool(shard_lock_held(path))


def _norm_words(x: Any) -> str:
    return " ".join(str(x or "").split()).casefold()


def approval_used_elsewhere(step: str, approval: Any, root: str = V4_ROOT) -> List[str]:
    """The run.json files of OTHER steps under root (real runs only: <root>/<step>/<run_id>/run.json; the dry-run
    folder is never read) whose approval words are the same as these (whitespace and case ignored). Audit P9 #5: one
    approval is for one step."""
    want = _norm_words(approval)
    out: List[str] = []
    if not want:
        return out
    for other in sorted(STEPS):
        if other == step:
            continue
        d = os.path.join(root, other)
        if not os.path.isdir(d):
            continue
        for name in sorted(os.listdir(d)):
            rj = os.path.join(d, name, "run.json")
            if not RUN_ID_RE.match(name) or not os.path.isfile(rj):
                continue
            try:
                with open(rj, encoding="utf-8") as f:
                    doc = json.load(f)
            except (OSError, ValueError):
                continue
            words = {_norm_words(doc.get("approval_quote")), _norm_words((doc.get("ident") or {}).get("approval_quote"))}
            if want in words:
                out.append(rj)
    return out


def other_runs_live(step_dir: str, run_id: str) -> List[dict]:
    """Live runner processes of ANOTHER run id of the same step (audit P9 #2): every shard lock file of the step
    (<step>/locks/shard*.lock: "pid time [run id]") whose pid is a live run_online_v4 process (not this one) whose
    command line does not name this run id; and every pid of another run folder's pids.txt that is a live runner of
    that run. Reads only."""
    out: List[dict] = []
    mine = run_id.encode("utf-8")
    seen = set()
    d = os.path.join(step_dir, "locks")
    if os.path.isdir(d):
        for name in sorted(os.listdir(d)):
            if not (name.startswith("shard") and name.endswith(".lock")):
                continue
            try:
                with open(os.path.join(d, name), encoding="utf-8") as f:
                    words = f.read(300).split()
            except OSError:
                continue
            if not words or not words[0].isdigit() or int(words[0]) == os.getpid():
                continue
            pid = int(words[0])
            cmd = soft_stop.pid_cmdline(pid)
            if cmd is None or soft_stop.RUNNER_CMD_MARK not in cmd or mine in cmd:
                continue
            seen.add(pid)
            out.append({"pid": pid, "lock": os.path.join(d, name), "run_id": words[2] if len(words) > 2 else None})
    if os.path.isdir(step_dir):
        for rd in sorted(os.listdir(step_dir)):
            pf = os.path.join(step_dir, rd, "pids.txt")
            if rd == run_id or not RUN_ID_RE.match(rd) or not os.path.isfile(pf):
                continue
            try:
                with open(pf, encoding="utf-8") as f:
                    pids = [int(ln.split()[0]) for ln in f if ln.split() and ln.split()[0].isdigit()]
            except OSError:
                continue
            for pid in pids:
                if pid in seen or pid == os.getpid() or not soft_stop.pid_alive(pid, (rd,)):
                    continue
                seen.add(pid)
                out.append({"pid": pid, "pids_file": pf, "run_id": rd})
    return out


def real_start_problems(step: str, run_id: str, approval: Any, root: str = V4_ROOT,
                        logs_dir: str = LOGS_DIR) -> List[str]:
    """The refusals of a real start that only read files (audit P9): the approval words already used by another
    step's run (#5), and for B2v4 / B3v4 no live halfway watcher of this run (#1d). [] = none."""
    out = []
    used = approval_used_elsewhere(step, approval, root)
    if used:
        out.append(f"these approval words were already given for another step ({used[:3]}): one approval is for one "
                   f"step, the user must approve {step} in their own words")
    if step in WATCHED_STEPS and not watcher_live(step, run_id, logs_dir):
        out.append(f"no live halfway watcher for {step}/{run_id} (its lock {watcher_lock_path(step, run_id, logs_dir)} "
                   f"is not held): the main chat starts it FIRST, in the background (it waits for pids.txt), then the "
                   f"shards: {watcher_command(step, run_id, root)}")
    return out


def approval_problem(quote: Any) -> Optional[str]:
    """The rules of questions.check_real_mode for the approval words (without the network rule)."""
    if not isinstance(quote, str) or len(quote.strip()) < 8 or PLACEHOLDER_RE.search(quote) \
            or quote.strip().lower() in ("yes", "approved", "ok", "proceed", "go ahead"):
        return "the user's own approval words for this paid step are needed (--approval, 8+ characters, no <...>)"
    return None


def check_role_models(profile: str, used: Dict[str, str]) -> None:
    """The models of every role must be the profile's (ROLE_MODELS): Hv4 only has gpt-5-nano, for the agent only."""
    want = ROLE_MODELS[profile]
    if used != want or any(m not in ALLOWED_MODELS for m in used.values()):
        raise RunRefused(f"models {used} refused: profile {profile} must give {want}")


def main_chat_given(a) -> bool:
    return getattr(a, "main_chat", False) is True


def real_approval_flag(sandbox: bool, dry: bool, main_chat: bool) -> bool:
    """RealBackendV4's approval_flag: True only on the real path (not a sandbox, not a dry run) with MAIN_CHAT_FLAG."""
    return (not sandbox) and (not dry) and main_chat is True


def tiny_budget(limit_usd: float, max_calls: int, n_shards: int) -> Tuple[float, int]:
    """Each shard's tiny-question budget (audit P7 #4): its share of the step's hard limit and call budget, so the
    shards together never get more than the step's (limit / n dollars, floor(max_calls / n) calls)."""
    n = max(1, int(n_shards))
    return float(limit_usd) / n, max(1, int(max_calls) // n)
