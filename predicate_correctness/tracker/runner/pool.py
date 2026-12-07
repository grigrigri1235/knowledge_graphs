"""GroupPool: runs the units of (task, try) groups with a worker pool; groups start only when the soft stop allows."""
from __future__ import annotations

import collections
import contextlib
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable, Dict, Optional, Sequence, Tuple

from tracker.runner.common import UNIT_ATTEMPTS


class PoolAborted(RuntimeError):
    """A unit job raised (for example a line could not be written): the queued units were cancelled."""


class GroupPool:
    """Runs the units of one shard on a thread pool, in order, by (task, try) group.

    can_start(units_of_group, running, left_open) -> (ok, reason) is asked before the first unit of each new group
    (under the lock). After a "no", the stop is sticky: no new group starts; units of open groups still start.
    can_start_unit(running=n) -> (ok, reason) (optional; n = the units running in this shard, the next one
    included) is asked before every other unit of an open group and before a re-run:
    a "no" drops the unit's group from all arms (on_drop) and sets the stop (audit B #8).
    run_unit(unit, attempt) -> record (the line written); a record with an error is re-run once (attempt 2) while the
    unit has fewer than UNIT_ATTEMPTS error lines in all and its group is not dropped yet; then its group is dropped:
    on_drop(group, record) once, and its units not started yet are skipped.
    open_groups: groups that already have a line (a resume): they are open from the start and finish, even under a
    stop (audit B #9). stop: a stop that holds from the start (only open groups run).
    If a job raises (a line cannot be written), the queued units are cancelled, the running ones finish, and run()
    raises PoolAborted (audit B #5)."""

    def __init__(self, units: Sequence[tuple], run_unit: Callable, can_start: Callable, workers: int,
                 prior_errors: Optional[Dict[tuple, int]] = None, dropped: Sequence[tuple] = (),
                 on_result: Optional[Callable] = None, on_stop: Optional[Callable] = None,
                 on_drop: Optional[Callable] = None, on_live: Optional[Callable] = None,
                 can_start_unit: Optional[Callable] = None, open_groups: Sequence[tuple] = (),
                 stop: Optional[str] = None, group_lock: Optional[Callable[[], Any]] = None):
        self.units = list(units)
        self.run_unit, self.can_start, self.workers = run_unit, can_start, workers
        self.can_start_unit = can_start_unit
        # group_lock() -> a context manager held around a new group's can_start and the live-file write that follows
        # (the step's flock: no two shards decide on a new group at the same time; audit P7 #4)
        self.group_lock = group_lock
        self.prior_errors = dict(prior_errors or {})
        self.on_result, self.on_stop, self.on_drop, self.on_live = on_result, on_stop, on_drop, on_live
        self.group_units: Dict[tuple, int] = collections.Counter(u[:3] for u in self.units)
        self.state: Dict[tuple, str] = {g: "new" for g in self.group_units}
        for g in dropped:
            if g in self.state:
                self.state[g] = "dropped"
        self.not_started_in_group: Dict[tuple, int] = dict(self.group_units)
        self.counts = {"started": 0, "finished": 0, "lines": 0, "not_started": 0, "skipped_dropped": 0,
                       "retries": 0, "dropped_groups": 0, "running": 0, "groups_started": 0, "groups_resumed": 0,
                       "units_refused": 0, "reruns_skipped_dropped": 0, "cancelled": 0}
        for g in open_groups:
            if self.state.get(g) == "new":
                self.state[g] = "open"
                self.counts["groups_resumed"] += 1
        self.stop: Optional[str] = stop
        self.abort: Optional[str] = None
        self._lock = threading.Lock()

    def left_open(self) -> int:
        return sum(n for g, n in self.not_started_in_group.items() if self.state[g] == "open")

    def _live(self) -> None:
        if self.on_live is not None:
            self.on_live(self.counts["running"], self.left_open())

    def _refuse_unit(self, g: tuple, reason: str) -> bool:
        """Under the lock: the unit is refused (money); its group is dropped. True if this dropped the group."""
        self.counts["units_refused"] += 1
        first = self.state[g] != "dropped"
        self.state[g] = "dropped"
        if first:
            self.counts["dropped_groups"] += 1
        if self.stop is None:
            self.stop = reason
            if self.on_stop is not None:
                self.on_stop(reason)
        return first

    def _unit_check(self, extra: int) -> Tuple[bool, str]:
        """Under the lock: can_start_unit, with the units running in this shard (+ extra: the one about to start)."""
        return self.can_start_unit(running=self.counts["running"] + extra)

    def _job(self, u: tuple):
        g = u[:3]
        refused = None
        # the step's flock around a new group's check AND (audit P9 #3) around the unit check of an open group, so no
        # two shards decide on money in flight at the same time (taken for any group that may still start a unit)
        gl = (self.group_lock() if self.group_lock is not None and self.state.get(g) in ("new", "open")
              else contextlib.nullcontext())
        with gl, self._lock:                                  # the step's flock first, then the pool's lock
            if self.abort is not None:
                self.counts["cancelled"] += 1
                self.not_started_in_group[g] -= 1
                return []
            st = self.state[g]
            if st == "dropped":
                self.counts["skipped_dropped"] += 1
                self.not_started_in_group[g] -= 1
                return []
            if st == "new":
                if self.stop is None:
                    ok, reason = self.can_start(self.group_units[g], self.counts["running"], self.left_open())
                    if not ok:
                        self.stop = reason
                        if self.on_stop is not None:
                            self.on_stop(reason)
                if self.stop is not None:
                    self.state[g] = "skipped"
                else:
                    self.state[g] = "open"
                    self.counts["groups_started"] += 1
            elif st == "open" and self.can_start_unit is not None:
                ok, reason = self._unit_check(1)
                if not ok:
                    self.not_started_in_group[g] -= 1
                    refused = (self._refuse_unit(g, reason), reason)
            if refused is None and self.state[g] == "skipped":
                self.counts["not_started"] += 1
                self.not_started_in_group[g] -= 1
                return []
            if refused is None:
                self.not_started_in_group[g] -= 1
                self.counts["started"] += 1
                self.counts["running"] += 1
                self._live()                                  # still under the step's flock for a new group
        if refused is not None:
            if refused[0] and self.on_drop is not None:
                self.on_drop(g, {"guard": u[3], "error": refused[1], "drop_reason": f"{u[3]}: {refused[1]}"})
            return []
        out = []
        try:
            errors = self.prior_errors.get(u, 0)
            while True:
                rec = self.run_unit(u, errors + 1)
                out.append(rec)
                if rec.get("error") is None:
                    break
                errors += 1
                if errors >= UNIT_ATTEMPTS:
                    with self._lock:
                        first = self.state[g] != "dropped"
                        self.state[g] = "dropped"
                        if first:
                            self.counts["dropped_groups"] += 1
                    if first and self.on_drop is not None:
                        self.on_drop(g, rec)
                    break
                rl = (self.group_lock() if self.group_lock is not None and self.can_start_unit is not None
                      else contextlib.nullcontext())          # the re-run's unit check under the step's flock too
                with rl, self._lock:
                    if self.state[g] == "dropped":           # another arm dropped the group: no paid re-run
                        self.counts["reruns_skipped_dropped"] += 1
                        break
                    if self.can_start_unit is not None:
                        ok, reason = self._unit_check(0)     # this unit is counted in running already
                        if not ok:
                            first = self._refuse_unit(g, reason)
                            refused = (first, reason)
                    if refused is None:
                        self.counts["retries"] += 1
                if refused is not None:
                    if refused[0] and self.on_drop is not None:
                        self.on_drop(g, dict(rec, drop_reason=f"{u[3]} failed once; its re-run {refused[1]}"))
                    break
        except BaseException as e:
            with self._lock:
                if self.abort is None:
                    self.abort = f"{type(e).__name__}: {e}"[:400]
            raise
        finally:
            with self._lock:
                self.counts["running"] -= 1
                self.counts["finished"] += 1
                self._live()
        return out

    def run(self) -> dict:
        ex = ThreadPoolExecutor(max_workers=self.workers)
        try:
            n = 0
            futs = [ex.submit(self._job, u) for u in self.units]
            for fut in as_completed(futs):
                for r in fut.result():
                    n += 1
                    self.counts["lines"] += 1
                    if self.on_result is not None:
                        self.on_result(r, n)
        except BaseException as e:
            with self._lock:
                if self.abort is None:
                    self.abort = f"{type(e).__name__}: {e}"[:400]
                if self.stop is None:
                    self.stop = f"aborted: {self.abort}"
            ex.shutdown(wait=True, cancel_futures=True)       # queued units never start; running ones finish
            raise PoolAborted(f"the run stopped: {self.abort}; queued units cancelled") from e
        ex.shutdown(wait=True)
        return dict(self.counts, stop=self.stop)
