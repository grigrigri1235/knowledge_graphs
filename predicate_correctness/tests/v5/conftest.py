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

import pytest

from v5 import paid_gate as _paid_gate_mod

# Contract B19: callers pass the standard fragments. B21 adds `_llmcache`.
_FORBID_READS = (
    "_llmcache",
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


def pytest_terminal_summary(terminalreporter, exitstatus, config) -> None:
    by_path: dict[str, int] = {}
    for r in _GATE.refused():
        by_path[r.path] = by_path.get(r.path, 0) + 1
    detail = ", ".join(f"{k}={v}" for k, v in sorted(by_path.items())) or "none"
    terminalreporter.write_sep("-", "v5 $0 guard")
    terminalreporter.write_line(f"refused paid/network calls: {_GATE.count()} (in log: {detail})")
