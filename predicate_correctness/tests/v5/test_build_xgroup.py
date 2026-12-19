"""build XG tests (need real G1/G3 behavior). Slice A block first; other writers append below."""
from __future__ import annotations

import socket
import sys
from pathlib import Path

from g2_build_fakes import make_cfg, real_env_root


# ===== slice A XG block =====
def test_BLD_22_real_backend_real_gate(tmp_path, monkeypatch, drop_deliberate_refusals):
    from v5 import build

    def no_connect(*a, **k):
        raise AssertionError("network call")

    monkeypatch.setattr(socket.socket, "connect", no_connect)
    cfg = make_cfg(tmp_path, backend="real", env_root=real_env_root())
    r = build.run_build(cfg)
    assert r.exit_code == 2 and "paid call refused" in r.summary["reasons"]
    assert r.summary["failed"] is True
    assert not (Path(cfg.out_dir) / "compiled" / "build_ok.json").exists()
    assert "litellm" not in sys.modules
# ===== end slice A XG block =====
