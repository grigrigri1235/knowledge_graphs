"""The paid-call gate of the guard and judge paths (W0-A, after the 2026-12-18 incident).

On 2026-12-18 a reviewer's snippet ran the vendor TGR._step and made one real model call. Tests swapped the judge for
a refuser, but only inside tests. This module makes the refusal hold in every process that imports tracker.guard.

What it wraps (the runner copy, vendor/tgr, never edited):
  method_tgr.llm.structured        the TGR judge (method_tgr/runtime.py, TGR._judge)
  repro_runtime.calls.structured   the explain call (method_tgr/runtime.py imports it by name as aux_structured), the
                                   EXTRACT call of the non-grounded TGR._actions (repro_runtime/extract.py), and the
                                   vocabulary call of a non-grounded TGR.__init__ (repro_runtime/vocab.py)
A wrapped call raises PaidCallRefused before it reaches the LLM object, unless approve() ran in this process.
A module that imported the function by name holds its own copy. So every loaded repro_runtime.* / method_tgr.* name
that is the unwrapped function is re-pointed to the wrapper: now, and after each later import of such a module.
That also gates repro_runtime/direct.py, shield.py and plan.py, which import `structured` the same way. So a sandbox
run of an LLM arm (direct, tgr_frozen) behind a fake client is refused at its first structured call.

Install: importing tracker.guard imports this module, and the import installs the gate. It imports no vendor module.
A vendor module loaded later is wrapped when its import finishes (a finder on sys.meta_path). The wrap happens once
per loaded module. A name set later by other code (the offline counters that replace `structured`) is left alone.

Approve: a paid entry point calls approve(entry, words) only after its own real-mode check passed:
  the online runner (run.py)        open_paid_gate(): the real path only (not a sandbox, not --dry-run)
  the offline dev check (offline_eval.py)   main(): only when check_real_flags returned the real budget
A sandbox run and a dry run never approve. The approval holds for this process only (a forked child is refused).

What it cannot cover:
  - a script that imports the vendor method_tgr (or repro_runtime) without importing tracker.guard: no gate is
    installed there;
  - a direct client call (the LLM object's own call, an openai or azure client used by hand), which never passes
    through a wrapped function;
  - code that replaces a wrapped name with its own function that makes the call itself.

Standard library only.
"""
from __future__ import annotations

import functools
import importlib.abc
import os
import sys
import threading
from typing import Any, Callable, Dict, Optional, Tuple

TARGETS: Dict[str, str] = {"method_tgr.llm": "structured", "repro_runtime.calls": "structured"}
WATCHED = ("method_tgr", "repro_runtime")          # top-level vendor packages whose modules are re-pointed

_LOCK = threading.RLock()
_STATE: Dict[str, Any] = {"approval": None, "installed": False}
_RAW: Dict[int, Tuple[Callable, Callable]] = {}  # id(unwrapped function) -> (unwrapped, wrapper)


class PaidCallRefused(RuntimeError):
    """A paid model call was refused: no approval in this process (tracker/guard/paid_gate.py)."""


# ----------------------------------------------------------------------------------------------- approval
def approve(entry: str, words: str) -> None:
    """Open the gate for this process. `entry`: the paid entry point; `words`: the user's approval words, already
    checked by that entry point's real-mode check. Call it only after that check passed."""
    if not isinstance(entry, str) or not entry.strip() or not isinstance(words, str) or not words.strip():
        raise PaidCallRefused("approve needs the entry point and the user's approval words")
    with _LOCK:
        _STATE["approval"] = {"entry": entry.strip(), "words": words.strip(), "pid": os.getpid()}


def shut() -> None:
    """Close the gate (the state before any approve)."""
    with _LOCK:
        _STATE["approval"] = None


def approval() -> Optional[Dict[str, Any]]:
    with _LOCK:
        a = _STATE["approval"]
        return dict(a) if a else None


def is_open() -> bool:
    a = approval()
    return a is not None and a["pid"] == os.getpid()


def check(site: str) -> None:
    """Raise PaidCallRefused unless approve() ran in this process."""
    if not is_open():
        raise PaidCallRefused(f"paid call refused at {site}: no approval in this process. Only a paid entry point "
                              f"calls tracker.guard.paid_gate.approve(), after its real-mode check passed")


# ----------------------------------------------------------------------------------------------- wrapping
def is_gated(fn: Any) -> bool:
    return getattr(fn, "__paid_gate_site__", None) is not None


def gated(fn: Callable, site: str) -> Callable:
    """`fn` behind the gate. A function that is already gated comes back as it is."""
    if is_gated(fn):
        return fn

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        check(site)
        return fn(*args, **kwargs)
    wrapper.__paid_gate_site__ = site
    return wrapper


def _wrap_target(mod: Any) -> None:
    attr = TARGETS.get(getattr(mod, "__name__", ""))
    fn = getattr(mod, attr, None) if attr else None
    if fn is None or is_gated(fn) or not callable(fn):
        return
    w = gated(fn, f"{mod.__name__}.{attr}")
    _RAW[id(fn)] = (fn, w)
    setattr(mod, attr, w)


def _repoint() -> None:
    """Every loaded vendor name that is an unwrapped target function now names its wrapper."""
    if not _RAW:
        return
    for name, mod in list(sys.modules.items()):
        if mod is None or name.partition(".")[0] not in WATCHED:
            continue
        for k, v in list(getattr(mod, "__dict__", {}).items()):
            pair = _RAW.get(id(v))
            if pair is not None and pair[0] is v:
                setattr(mod, k, pair[1])


def _after_exec(mod: Any) -> None:
    with _LOCK:
        _wrap_target(mod)
        _repoint()


class _Loader(importlib.abc.Loader):
    """The real loader of a vendor module, then the wrap."""

    def __init__(self, inner):
        self._inner = inner

    def create_module(self, spec):
        return self._inner.create_module(spec)

    def exec_module(self, module):
        self._inner.exec_module(module)
        _after_exec(module)

    def __getattr__(self, name):
        if name == "_inner":
            raise AttributeError(name)
        return getattr(self._inner, name)


class _Finder(importlib.abc.MetaPathFinder):
    """Finds a vendor module with the other finders and puts _Loader around its loader."""
    _paid_gate_finder = True

    def find_spec(self, name, path=None, target=None):
        if name.partition(".")[0] not in WATCHED:
            return None
        for f in sys.meta_path:
            if getattr(f, "_paid_gate_finder", False) or not hasattr(f, "find_spec"):
                continue
            spec = f.find_spec(name, path, target)
            if spec is not None:
                break
        else:
            return None
        if spec.loader is not None and hasattr(spec.loader, "exec_module") and not isinstance(spec.loader, _Loader):
            spec.loader = _Loader(spec.loader)
        return spec


def install() -> None:
    """Install the gate (once per process; a second call changes nothing)."""
    with _LOCK:
        if _STATE["installed"]:
            return
        _STATE["installed"] = True
        if not any(getattr(f, "_paid_gate_finder", False) for f in sys.meta_path):
            sys.meta_path.insert(0, _Finder())
        for name in TARGETS:
            mod = sys.modules.get(name)
            if mod is not None:
                _wrap_target(mod)
        _repoint()


install()
