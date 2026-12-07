"""The `direct` arm: the partner's Direct guard (one LLM call per step with the whole policy), run from the runner copy.

The copy's DirectGuard (vendor/tgr/repro_online/guards.py) opens a policy_docs/ folder the copy does not have, so
direct_guard(domain) builds it with the policy loader below; its check() is the copy's own code, unchanged.
The policy text: data/policies/<domain>_wiki.txt, read by path, sha256 checked (equal to the partner's policy_docs
file and to τ-bench's envs/<domain>/wiki.md at 59a200c, checked on 2026-10-23).

Main API:
    g = direct_guard(domain)      # needs tracker.env.setup_imports("tgr") (done on call)
    text = load_policy(domain)    # stdlib only

Standard library at import; the runner copy is imported only inside direct_guard(). Never imports gold code and makes
no LLM call itself.
"""
from __future__ import annotations

import hashlib
import os

from tracker import env

EFFORT = "medium"                       # the copy's DirectGuard default
POLICY_REL = "data/policies/{}_wiki.txt"
POLICY_SHA256 = {
    "retail": "d539fd2a46a8b8dd2e934ff9ed92f43e9f6b56bc7a718db8d2803ba8ad8f6bf7",
    "airline": "56c335801c16e26b54f600f9db99eb04d31db477e86eb160341d5c66b796c5c8",
}


class DirectInputChanged(RuntimeError):
    """A policy file differs from its recorded sha256."""


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _abs(rel: str) -> str:
    return os.path.join(env.ROOT, *rel.split("/"))


def load_policy(domain: str) -> str:
    """The policy text of a domain (data/policies/<domain>_wiki.txt), read by path, sha256 checked."""
    if domain not in POLICY_SHA256:
        raise ValueError(f"unknown domain {domain!r}")
    with open(_abs(POLICY_REL.format(domain)), "rb") as f:
        raw = f.read()
    h = sha256_bytes(raw)
    if h != POLICY_SHA256[domain]:
        raise DirectInputChanged(f"{POLICY_REL.format(domain)}: sha256 {h} != recorded {POLICY_SHA256[domain]}")
    return raw.decode("utf-8")


def direct_guard(domain: str, effort: str = EFFORT):
    """The copy's DirectGuard with the policy loader above (its __init__ would open policy_docs/, which the copy does
    not have). Its check() is the copy's own code, unchanged."""
    env.setup_imports("tgr")
    from repro_online.guards import DirectGuard                          # runner copy
    g = DirectGuard.__new__(DirectGuard)
    g.policy = load_policy(domain)
    g.effort = effort
    return g
