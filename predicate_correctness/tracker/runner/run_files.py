"""A run folder on disk: RunFiles (episodes, errors, dropped groups), line / atomic JSON writers, the ledger, the
runner's STOP file and the halfway backup (scoring's interim module, imported lazily: INTERIM_MODULE)."""
from __future__ import annotations

import collections
import importlib
import json
import os
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

from tracker.runner import soft_stop

from tracker.runner.common import ARMS, HALFWAY_BACKUP_EVERY_S, INTERIM_MODULE, V4_ARM, _write_lock, utc_stamp
from tracker.runner.meters import is_api_fact_error, tracker_part


def unit_key(r: dict) -> Tuple[str, int, int, str]:
    return (r.get("env"), r.get("task_index"), r.get("trial"), r.get("guard"))


def v4_state_error_checks(rec: dict) -> int:
    """The checks of a tgr_tracker_v4 line with a state error or a fact error of the fact code (a fact error from a
    failed real tiny-question call is left out: the pre-registered stop is for an exception in the fact code)."""
    n = 0
    for at in rec.get("attempts") or []:
        part = tracker_part(at.get("guard"))
        fe = [e for e in part.get("fact_errors") or [] if not is_api_fact_error(e)]
        if part.get("state_errors") or fe:
            n += 1
    return n


class RunFiles:
    """What the run folder says (all shards): units done (a line without error), error lines per unit, dropped
    groups; and the v4 state errors (checks of the tgr_tracker_v4 arm with a state error or a fact-code error) of
    every run folder of the step (step_dir; audit B #12)."""

    def __init__(self, run_dir: str, step_dir: Optional[str] = None):
        self.run_dir = run_dir
        self.step_dir = step_dir
        self._tail = soft_stop.JsonlTail()
        self.done: set = set()
        self.errors: collections.Counter = collections.Counter()
        self.dropped: Dict[tuple, dict] = {}
        self._v4_err: Dict[str, int] = {}                       # v4 episodes file -> state-error checks
        self.problems: List[str] = []
        self._lock = threading.Lock()

    @property
    def v4_state_errors(self) -> int:
        return sum(self._v4_err.values())

    def _other_runs(self) -> None:
        """The v4 arm's files of the step's other run folders (state errors only)."""
        if not self.step_dir or not os.path.isdir(self.step_dir):
            return
        mine = os.path.realpath(self.run_dir)
        for rd in sorted(os.listdir(self.step_dir)):
            d = os.path.join(self.step_dir, rd, V4_ARM)
            if os.path.realpath(os.path.join(self.step_dir, rd)) == mine or not os.path.isdir(d):
                continue
            for name in sorted(os.listdir(d)):
                if not soft_stop.is_episodes_file(name):
                    continue
                path = os.path.join(d, name)
                recs, restarted = self._tail.read_new(path)
                if restarted:
                    self._v4_err[path] = 0
                self._v4_err[path] = self._v4_err.get(path, 0) + sum(v4_state_error_checks(r) for r in recs
                                                                     if r.get("guard") == V4_ARM)

    def scan(self) -> "RunFiles":
        with self._lock:
            self._other_runs()
            if not os.path.isdir(self.run_dir):
                return self
            for a in ARMS:
                d = os.path.join(self.run_dir, a)
                if not os.path.isdir(d):
                    continue
                for name in sorted(os.listdir(d)):
                    if not soft_stop.is_episodes_file(name):
                        continue
                    bad: List[dict] = []
                    path = os.path.join(d, name)
                    recs, restarted = self._tail.read_new(path, bad=bad)
                    if restarted:
                        self.problems.append(f"{a}/{name} was cut or replaced (episode files are append only)")
                        self._v4_err[path] = 0
                    self.problems += [f"{a}/{name} line {b['line']}: {b['error']}" for b in bad]
                    for r in recs:
                        if r.get("guard") != a:
                            self.problems.append(f"{a}/{name}: a line of arm {r.get('guard')!r}")
                            continue
                        k = unit_key(r)
                        if r.get("error") is None:
                            self.done.add(k)
                        else:
                            self.errors[k] += 1
                        if a == V4_ARM:
                            self._v4_err[path] = self._v4_err.get(path, 0) + v4_state_error_checks(r)
            for name in sorted(os.listdir(self.run_dir)):
                if name.startswith("dropped_groups") and name.endswith(".jsonl"):
                    recs, _ = self._tail.read_new(os.path.join(self.run_dir, name))
                    for r in recs:
                        self.dropped.setdefault((r["env"], r["task_index"], r["trial"]), r)
        return self


def write_line(path: str, rec: dict) -> None:
    with _write_lock:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")


def write_atomic_json(path: str, obj: Any) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp_{os.getpid()}_{threading.get_ident()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, default=str)
    os.replace(tmp, path)


def interim_module() -> Any:
    """tracker/scoring/online/v4_online_interim.py (the halfway rule and its once-only decision; reads files, writes halfway.json
    once). Imported lazily. A test may put a stand-in first."""
    return importlib.import_module(INTERIM_MODULE)


def write_runner_stop(run_dir: str, stop: List[str], reason: str, **extra: Any) -> bool:
    """The STOP file of a run folder (O_EXCL: an existing one is never changed). True if this call wrote it."""
    p = os.path.join(run_dir, soft_stop.STOP_FILENAME)
    line = json.dumps(dict({"stop": list(stop), "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                            "by": "tracker/runner/run_online_v4.py (halfway backup)", "reason": reason[:500]}, **extra),
                      sort_keys=True, default=str)
    try:
        fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    except FileExistsError:
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(line + "\n")
    return True


def halfway_backup(run_dir: str, step: str, units_done: int, state: Optional[dict] = None,
                   every_s: float = HALFWAY_BACKUP_EVERY_S, mod: Any = None) -> Tuple[bool, str]:
    """The runner's own halfway check between groups (audit P9 #1a), a backup of the watcher: the SAME once-only
    decision as tracker/scoring/online/v4_online_interim.py (harm_check: the saved <run>/halfway.json if any, else the snapshot in
    line-time order, saved once the mark is reached; no second rule here). (ok, reason): ok False = no new group; on a
    fire the STOP file is written (reason "harm"). Steps without a halfway rule (B1v4, Hv4): always ok. Before any
    halfway.json exists, a fresh look is made only when the run has at least the mark's units done (fewer cannot fill
    the mark) and at most every `every_s` seconds (state["last"]). A check that fails (an exception) is a stop (fail
    closed) and writes STOP with the reason."""
    st = state if state is not None else {}
    try:
        half = soft_stop.HALFWAY_CONVERSATIONS.get(step)     # P10: conversations of the v4 arms at the mark
        if half is None:
            return True, f"halfway: no rule for {step}"
        I = mod if mod is not None else interim_module()
        saved = I.read_halfway([run_dir])
        if saved is None:
            if units_done < half:                           # fewer done units cannot fill the mark: no look yet
                return True, f"halfway: {units_done} units done < the mark's {half}"
            now = time.time()
            if now - float(st.get("last") or 0.0) < every_s:
                return True, "halfway: looked less than a minute ago"
            st["last"] = now
            h = I.harm_check([run_dir], I.raw_lines([run_dir]), step, save=True)
        else:
            h = I.harm_check([run_dir], {}, step, save=True)      # the saved decision (a step mix-up raises)
    except Exception as e:  # noqa: BLE001 - fail closed: no new group, and STOP for the main chat to look
        why = f"halfway backup check failed ({type(e).__name__}: {e})"[:400]
        write_runner_stop(run_dir, ["halfway_check_failed"], why + "; no new group starts (fail closed)")
        return False, why + ": no new group (fail closed)"
    st["last_result"] = {k: h.get(k) for k in ("reached", "fire", "diff", "source", "complete_groups")}
    if h.get("fire"):
        why = (f"halfway harm: v4 - frozen TGR = {h.get('diff')} <= {getattr(I, 'HARM', -0.15)} on "
               f"{h.get('complete_groups')} complete groups ({h.get('source')}, tracker/scoring/online/v4_online_interim.py)")
        write_runner_stop(run_dir, ["harm"], why, harm_diff=h.get("diff"))
        return False, why
    if h.get("reached"):
        return True, f"halfway: reached, no fire (diff {h.get('diff')}; {h.get('source')})"
    return True, f"halfway: not reached ({h.get('conversations_in_complete_groups')} conversations)"


def others_live(run_dir: str, mine: str) -> Tuple[int, int]:
    """(running, left in open groups) of the other shards (their live files)."""
    d = os.path.join(run_dir, "live")
    run = left = 0
    if os.path.isdir(d):
        for name in os.listdir(d):
            p = os.path.join(d, name)
            if not name.endswith(".json") or os.path.abspath(p) == os.path.abspath(mine):
                continue
            try:
                with open(p, encoding="utf-8") as f:
                    x = json.load(f)
                run += int(x.get("running", 0))
                left += int(x.get("left_open", 0))
            except (OSError, ValueError, TypeError):
                continue
    return run, left


# ---- the unit ledger (audit P7 #6): "start" before a unit's first call, "end" after its episode line; soft_stop
# counts a start without an end whose pid is gone (a killed shard's unit) at ORPHAN_UNIT_USD + its tiny questions
def ledger_line(path: str, event: str, where: dict, unit: tuple) -> None:
    write_line(path, {"event": event, "conversation_id": where["conversation_id"], "unit": list(unit),
                      "attempt": where.get("attempt"), "pid": os.getpid(), "time": utc_stamp()})


# ---- B1v4's pass check (as v3's B1 check; audit C #4)
def _lines_of(path: str) -> List[dict]:
    recs, _ = soft_stop.JsonlTail().read_new(path, final=True)
    return recs
