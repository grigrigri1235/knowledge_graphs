"""Smoke test for e2e_kit: build the made-up env once, load a guard."""
import pytest

import e2e_kit as K


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    return K.build_library(tmp_path_factory.mktemp("kit"))


def test_build_and_guard(built, paid_gate):
    n0 = paid_gate.count()
    res, out, env_root, pol = built
    assert res.exit_code == 0
    assert K.rid(out, "C2.r1")
    g = K.load_guard(out, env_root=env_root, policy_path=pol)
    rec = K.check_last(g, K.cv("L1", "2024-06-15"))
    assert rec.decision in ("allow", "block")
    assert paid_gate.count() == n0
