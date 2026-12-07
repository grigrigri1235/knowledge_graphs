"""Shard and step locks (flock)."""
from __future__ import annotations

import contextlib
import fcntl
import os
from typing import Optional, Tuple

from tracker.runner.common import RunRefused, utc_stamp


# ---- one process per shard (audit B #3)
def shard_lock_path(step_dir: str, shard: Tuple[int, int]) -> str:
    return os.path.join(step_dir, "locks", f"shard{shard[0]}of{shard[1]}.lock")


def acquire_shard_lock(path: str, run_id: Optional[str] = None) -> int:
    """An exclusive fcntl.flock on the shard's lock file, held until release (or the process ends). Raises RunRefused
    if another process holds it. Writes "<pid> <UTC> [<run id>]" into it (soft_stop.live_steps and
    other_runs_live read it). Returns the file descriptor."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        raise RunRefused(f"another process runs this shard (the lock {path} is held): refused; one process per "
                         f"shard, never a second one on a paused shard")
    os.ftruncate(fd, 0)
    os.write(fd, (f"{os.getpid()} {utc_stamp()}" + (f" {run_id}" if run_id else "") + "\n").encode())
    return fd


def shard_lock_held(path: str) -> Optional[bool]:
    """Dry run: is the lock held now? (None: no lock file; nothing is created.)"""
    if not os.path.exists(path):
        return None
    fd = os.open(path, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(fd, fcntl.LOCK_UN)
        return False
    except OSError:
        return True
    finally:
        os.close(fd)


def release_shard_lock(fd: Optional[int]) -> None:
    if fd is None:
        return
    try:
        fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


# ---- the step's group-start lock (audit P7 #4): every shard of a step takes it (blocking) around a new group's
# can_start and the live-file write after it, so two shards never decide on a new group from each other's old
# live files. A separate open file per use: threads of one process exclude each other too.
def step_lock_path(step_dir: str) -> str:
    return os.path.join(step_dir, "locks", "group_start.flock")


@contextlib.contextmanager
def step_flock(path: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield fd
    finally:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)
