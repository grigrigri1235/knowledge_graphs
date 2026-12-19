"""Stage 2 XG: needs real G1 ontology.save/load (STG2-217)."""
import pytest
from g2_fakes import compile_lib, lib_o, patch_g1, rule
from v5 import stage2


@pytest.fixture(autouse=True)
def _g1(monkeypatch):
    patch_g1(monkeypatch)


def test_STG2_217(tmp_path):
    rules = [rule("C2.r1", "renew_loan", "under_renewal_limit AND user_asked_renew", ["S5", "S6"])]
    c = compile_lib(rules)
    stage2.write(c, tmp_path)
    d = stage2.load(tmp_path)
    assert d.o.to_dict() == c.o.to_dict()
    assert d.rule_set == c.rule_set and d.facts == c.facts
    assert d.questions == c.questions and d.rule_table == c.rule_table
    assert d.policy_text.rstrip("\n") == c.policy_text.rstrip("\n")
    assert d.drops == [] and d.stubs == [] and d.warnings == []
