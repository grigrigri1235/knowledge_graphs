"""Offline safety shims (tracker/scoring/offline/rebuild_check.py): block the network, refuse writes outside output/, and make every
judge or user-simulator call fail. Used by the offline evals (v3_audit, v3_offline_eval, v3_p9_run, v4_offline_eval).
The Stage-B fork-point checks that lived here were deleted (P2); git history has them."""
from __future__ import annotations

import os
import sys
from typing import List, Optional

from tracker.guard import points_tgr as PT                                # noqa: E402,F401  (sets up the runner path)
from tracker import env                                  # noqa: E402

_VENV: Optional[bool] = None
NETWORK_ATTEMPTS: List[str] = []


# ----------------------------------------------------------------------------------------------- safety
def _no_network(event, args):
    if event in ("socket.connect", "socket.getaddrinfo", "socket.gethostbyname", "socket.create_connection"):
        NETWORK_ATTEMPTS.append(event)
        raise RuntimeError(f"network blocked in the fork checks ({event})")


class _NoLLM:
    """Put in place of the runner's shared judge client: any judge call fails loudly."""
    model, max_output_tokens = "no-llm", 16000
    cache_dir = os.path.join(env.OUTPUT, "_no_llm_never_written")

    def call(self, **_):
        raise RuntimeError("an LLM judge call was attempted in the fork checks")


def _no_user(*_, **__):
    raise RuntimeError("a user-simulator LLM call was attempted in the fork checks")


def safety_setup() -> None:
    """For the CLIs only (never at import): block the network, refuse writes outside output/, and make every judge
    or user-simulator call fail."""
    sys.addaudithook(_no_network)
    from tracker.runner import write_guard
    write_guard.install([env.OUTPUT])
    from repro_runtime import calls                     # runner copy (path set by tracker.guard.points_tgr)
    calls._llm = _NoLLM()
    if venv_available():
        import tau_bench.envs.user as user_mod
        user_mod.completion = _no_user


def venv_available() -> bool:
    """True when the real tau_bench can be imported (the venv Python)."""
    global _VENV
    if _VENV is None:
        os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
        try:
            import tau_bench.envs  # noqa: F401
            _VENV = True
        except Exception:  # noqa: BLE001 - standard library Python
            _VENV = False
    return _VENV
