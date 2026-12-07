"""Judge routing and call counting for the online runner (moved from the eval v2 runner wrapper, unchanged).

JudgeRouter: one judge LLM object (and cache folder) per guard arm in one process, behind the copy's
repro_runtime.calls.shared_llm seam. CallCounter: counts the agent and user-simulator calls.

Standard library only; the runner copy's modules are passed in by the caller.
"""
from __future__ import annotations

import contextlib
import os
import threading
from typing import Callable, Dict


class JudgeRouter:
    """One judge LLM object (and cache folder) per guard, in one process.

    The copied TGR code takes its LLM object from repro_runtime.calls.shared_llm() (one per process). install()
    re-points that seam to route(): each worker thread says which guard it runs (`with router.use(guard)`), and gets
    that guard's LLM object. build() makes each object with the copy's own activated factory
    (repro_runtime.calls.structured_llm, set by exp_core.models.activate), with exp_core.models.CACHE_ROOT set to the
    guard's folder while it runs, so the objects differ only in their cache folder. A call outside a unit, or for a
    guard without an object, raises."""

    def __init__(self, cache_dirs: Dict[str, str]):
        self.cache_dirs = dict(cache_dirs)          # guard -> <cache_root>/<guard>/structured
        self.llms: Dict[str, object] = {}
        self.calls: Dict[str, int] = {g: 0 for g in cache_dirs}
        self._tls = threading.local()
        self._lock = threading.Lock()
        self.calls_module = None

    def build(self, models_module, calls_module) -> None:
        """Build every guard's LLM object (main thread, before the workers start). Creates the cache folders."""
        old = models_module.CACHE_ROOT
        try:
            for g, d in self.cache_dirs.items():
                models_module.CACHE_ROOT = os.path.dirname(d)
                llm = calls_module.structured_llm()
                if os.path.realpath(llm.cache_dir) != os.path.realpath(d):
                    raise RuntimeError(f"judge cache of {g}: {llm.cache_dir} != {d}")
                self.llms[g] = llm
        finally:
            models_module.CACHE_ROOT = old

    def install(self, calls_module) -> None:
        calls_module._llm = None
        calls_module.shared_llm = self.route
        self.calls_module = calls_module

    @contextlib.contextmanager
    def use(self, guard: str):
        prev = getattr(self._tls, "guard", None)
        self._tls.guard = guard
        try:
            yield
        finally:
            self._tls.guard = prev

    def route(self):
        g = getattr(self._tls, "guard", None)
        if g is None:
            raise RuntimeError("judge call outside a unit (no guard set for this thread)")
        llm = self.llms.get(g)
        if llm is None:
            raise RuntimeError(f"no judge LLM object for guard {g!r} (dry run, or not built)")
        with self._lock:
            self.calls[g] += 1
        return llm


class CallCounter:
    """Counts the agent and user-simulator calls of this process (a pass-through wrapper)."""

    def __init__(self):
        self.n: Dict[str, int] = {"agent": 0, "user": 0}
        self._lock = threading.Lock()

    def wrap(self, role: str, fn: Callable) -> Callable:
        def counted(*args, **kw):
            with self._lock:
                self.n[role] += 1
            return fn(*args, **kw)
        return counted
