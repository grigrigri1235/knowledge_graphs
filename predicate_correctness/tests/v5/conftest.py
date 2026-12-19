"""$0 guard for every pytest run under tests/v5.

This file must load before any v5, vendor or tau-bench code runs under pytest.
It installs `v5.paid_gate` once per process (idempotent), at import time, so
no test module can import v5 code, vendor code or tau-bench first.

`allow_subprocess=True`: pytest children (paid_gate cases) spawn
`sys.executable`. Network tools are then stopped by the gate inside the child.

It exposes the session fixture `paid_gate` and prints the refusal count in the
terminal summary.
"""

from __future__ import annotations
import os

import pytest

import pytest

from v5 import paid_gate as _paid_gate_mod

# Contract B19: callers pass the standard fragments. B21 adds `_llmcache`.
_FORBID_READS = (
    "data/facts",
    "data/rule_tables",
    "data/rules",
    "data/questions",
    "data/tool_table.json",
)

# Install at conftest import, before pytest imports any test module.
_GATE = _paid_gate_mod.install(forbid_reads=_FORBID_READS, allow_subprocess=True)


@pytest.fixture(scope="session")
def paid_gate():
    return _GATE


@pytest.fixture
def drop_deliberate_refusals():
    """For tests that trigger a refusal on purpose: drop only that test's refusals.

    The refusal list is put back to what it was before the test. So deliberate
    refusals stay out of the terminal footer, and a refusal recorded by an
    earlier test (a real leak) stays in. A footer above 0 means a refusal
    nobody asked for.
    """
    earlier = _GATE.snapshot()
    try:
        yield
    finally:
        _GATE.restore(earlier)


def pytest_terminal_summary(terminalreporter, exitstatus, config) -> None:
    by_path: dict[str, int] = {}
    for r in _GATE.refused():
        by_path[r.path] = by_path.get(r.path, 0) + 1
    detail = ", ".join(f"{k}={v}" for k, v in sorted(by_path.items())) or "none"
    terminalreporter.write_sep("-", "v5 $0 guard")
    terminalreporter.write_line(f"refused paid/network calls: {_GATE.count()} (in log: {detail})")


@pytest.fixture(autouse=True)
def _tau_bench_dir_default(monkeypatch):
    """build checks TAU_BENCH_DIR before clearing; fakes need it set. Tests may delenv it."""
    if not os.environ.get("TAU_BENCH_DIR"):
        monkeypatch.setenv("TAU_BENCH_DIR", "/home/azureuser/opt/tau-bench-59a200c/tau_bench/envs")
