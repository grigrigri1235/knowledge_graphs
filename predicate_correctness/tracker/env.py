"""The one place for paths, interpreters and import setup. Standard library only; imports nothing from the package.

Layout: ROOT is the predicate_correctness/ folder (the one that holds pyproject.toml). DATA, OUTPUT and VENDOR sit
under it. All constants are plain `str` (drop-in for the old `PC_DIR` strings used with os.path.join).

Partner location: ONE constant, TGR_ROOT (vendor/tgr, the partner TGR code, an import root).

setup_imports(kind), the sys.path effects the current code relies on (base/guard/runner_path.py setup(), and the
removed paths.add_code_path()):
  "tgr": sets sys.dont_write_bytecode = True; puts TGR_ROOT at sys.path[0] unless it is already somewhere in
         sys.path (the partner code uses absolute top-level imports: repro_core, repro_runtime, method_tgr,
         exp_core, utility ...; an earlier entry is never moved); APPENDS ROOT unless present (so `from base...`
         still works while the package is not installed; appended, never ahead of the runner). Sets
         LITELLM_LOCAL_MODEL_COST_MAP=True with setdefault (no network for model prices). No hashing.
  "tau": same bytecode flag and litellm default; makes `tau_bench` importable (the venv package; used for its
         tasks_*.py and envs/user.py). Never touches sys.path[0]. If tau_bench is not importable, the venv
         site-packages is APPENDED (never shadows anything).
Hidden side-effect imports (`from base.guard import runner_path; runner_path.setup()` at import time in
tgr_tracker / feedback_v4 etc., `# noqa: F401`) are replaced later by one explicit call per entry point, made
before the first partner import. Order matters: call setup_imports("tgr") BEFORE importing repro_core & co.

Process-level PYTHONHASHSEED=0 cannot be set from inside Python; child_env() sets it for subprocesses.
"""
from __future__ import annotations

import glob
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))    # predicate_correctness/
DATA = os.path.join(ROOT, "data")
OUTPUT = os.path.join(ROOT, "output")
VENDOR = os.path.join(ROOT, "vendor")
# Partner TGR code root (sys.path entry).
TGR_ROOT = os.path.join(VENDOR, "tgr")

VENV_PY = os.path.expanduser("~/venvs/tau-bench/bin/python")
# output/<step>/ folders written by the code (OUTPUT_DIR joins in the current code). Unknown names are a typo.
OUT_STEPS = frozenset({"eval_v2", "eval_v3", "eval_v4", "logs", "online", "_llmcache", "archive", "refactor_baseline"})


def _join(base: str, parts: tuple) -> str:
    for p in parts:
        p = os.fspath(p)
        if os.path.isabs(p) or ".." in p.replace("\\", "/").split("/"):
            raise ValueError(f"path part must be relative and stay inside its folder: {p!r}")
    return os.path.join(base, *map(os.fspath, parts))


def data(*parts) -> str:
    """DATA/<parts>."""
    return _join(DATA, parts)


def out(step: str, *parts) -> str:
    """OUTPUT/<step>/<parts>, e.g. out("eval_v4", "B2v4"), out("logs", "x.log")."""
    if step not in OUT_STEPS:
        raise ValueError(f"unknown output step {step!r}; known: {sorted(OUT_STEPS)}")
    return _join(os.path.join(OUTPUT, step), parts)


def _litellm_default() -> None:
    os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")


def _tau_site_packages() -> str | None:
    for sp in sorted(glob.glob(os.path.join(os.path.dirname(os.path.dirname(python("tau"))), "lib", "python3*", "site-packages"))):
        if os.path.isdir(os.path.join(sp, "tau_bench")):
            return sp
    return None


def tau_bench_dir() -> str | None:
    """Folder of the installed tau_bench package ($TAU_BENCH_DIR, else found without importing it), or None."""
    env = os.environ.get("TAU_BENCH_DIR")
    if env:
        return env
    spec = importlib.util.find_spec("tau_bench")
    if spec is not None and spec.origin:
        return os.path.dirname(spec.origin)
    sp = _tau_site_packages()
    return os.path.join(sp, "tau_bench") if sp else None


def setup_imports(kind: str) -> str:
    """Idempotent import setup, see the module docstring. kind: "tgr" or "tau". Returns the main folder touched."""
    sys.dont_write_bytecode = True
    _litellm_default()
    if kind == "tgr":
        if TGR_ROOT not in sys.path:
            sys.path.insert(0, TGR_ROOT)
        if ROOT not in sys.path:
            sys.path.append(ROOT)
        return TGR_ROOT
    if kind == "tau":
        if importlib.util.find_spec("tau_bench") is None:
            sp = _tau_site_packages()
            if sp and sp not in sys.path:
                sys.path.append(sp)
        return tau_bench_dir() or ""
    raise ValueError(f"unknown import kind {kind!r} (use 'tgr' or 'tau')")


def python(kind: str = "tau") -> str:
    """Interpreter for subprocesses. "tau"/"tgr": $TRACKER_PY, else ~/venvs/tau-bench/bin/python. "stdlib": sys.executable."""
    if kind in ("tau", "tgr"):
        return os.environ.get("TRACKER_PY") or VENV_PY
    if kind == "stdlib":
        return sys.executable
    raise ValueError(f"unknown interpreter kind {kind!r} (use 'tau', 'tgr' or 'stdlib')")


def child_env(**extra: str) -> dict:
    """Environment for subprocesses: current env + PYTHONPATH with ROOT first + PYTHONHASHSEED=0 (+ no bytecode)."""
    env = dict(os.environ)
    old = env.get("PYTHONPATH")
    env["PYTHONPATH"] = ROOT + (os.pathsep + old if old else "")
    env["PYTHONHASHSEED"] = "0"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    env.update(extra)
    return env


# ---- data layout (moved verbatim from base/state_tracker/paths.py, P3.3). DOMAINS order sets the row order.
DOMAINS = ("airline", "retail")
RUNS = ("luna_train_v5", "nano_train")
RUN_DOMAINS = tuple((r, d) for r in RUNS for d in DOMAINS)   # the 4 saved train runs (used by the frozen replay.py)


def rule_set_path(domain: str) -> str:
    return os.path.join(DATA, "rules", domain, "rule_set.json")


def episodes_path(run: str, domain: str) -> str:
    return os.path.join(DATA, "partner_runs", run, domain, "tgr", "episodes.jsonl")


def steps_path(run: str, domain: str) -> str:
    """Step records of one run and domain (Part 2, tracker/state/load_steps.py read_steps)."""
    return os.path.join(OUTPUT, f"steps_{run}_{domain}.jsonl")
