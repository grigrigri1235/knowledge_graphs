"""Session C review O9 / O10-3 cases for stage2 (FX-S2). O10-1, O10-2 wait for a ruling."""
import copy
import pytest

from g2_fakes import code, compile_lib, lib_o, non_code, patch_g1, rule
from v5 import stage2
from v5.stage2 import CompiledFormatError


@pytest.fixture(autouse=True)
def _g1(monkeypatch):
    patch_g1(monkeypatch)


def R(cond, sents=("S5",), action="renew_loan", id="C2.r1"):
    return rule(id, action, cond, list(sents), **{})


def base():
    return compile_lib([R("under_renewal_limit AND user_asked_renew", ("S5", "S6"))])


def tampered(fn):
    c = copy.deepcopy(base())
    fn(c)
    return stage2.check(c)


def _stubbed(c, name):
    return c.facts["facts"][name]["stub"]


def test_O9_1_reader_of_stub_question_is_stub():
    o = lib_o()
    o.items.append(non_code("q_clear", question="Is it clear?", skip=None, skip_value=False))
    o.items.append(code("c_reads", "q_clear", ("S7",)))
    c = compile_lib([R("q_clear AND c_reads", ("S5", "S7"))], o=o)
    assert _stubbed(c, "c_reads") or stage2.check(c)


def test_O9_2a_blocking_value_vs_polarity():
    def f(c):
        c.facts["facts"]["under_renewal_limit"]["blocking_value"] = True
        c.facts["facts"]["under_renewal_limit"]["parts"]["a"]["if_nonexistent"] = True
        c.rule_table["facts"]["under_renewal_limit"]["blocking_value"] = True
        c.rule_table["rules"][0]["blocking_values"]["under_renewal_limit"] = [True]
    assert tampered(f)


def test_O9_2b_combine_vs_skip_value():
    def f(c):
        c.facts["facts"]["user_asked_renew"]["combine"] = "NOT b AND a"
    assert tampered(f)


def test_O9_3a_rule_actions_match_action():
    assert tampered(lambda c: c.rule_set["rules"][0].__setitem__("actions", ["get_loan"]))


def test_O9_3b_row_cited_sentences_match_rule():
    assert tampered(lambda c: c.rule_table["rules"][0].__setitem__("cited_sentences", ["S9"]))


def test_O9_3c_sources_no_repeats():
    assert tampered(lambda c: c.facts["facts"]["under_renewal_limit"].__setitem__(
        "sources", ["database", "database"]))


def test_O9_3d_sentences_string_is_type_error():
    probs = tampered(lambda c: c.rule_set["rules"][0].__setitem__("sentences", "S5"))
    assert probs and not any("unknown sentence" in p for p in probs)


def test_O9_4_load_bad_policy_bytes(tmp_path):
    stage2.write(base(), tmp_path)
    (tmp_path / "policy.txt").write_bytes(b"\xff\n")
    with pytest.raises(CompiledFormatError):
        stage2.load(tmp_path)


def test_O9_4_load_unreadable_json(tmp_path):
    stage2.write(base(), tmp_path)
    p = tmp_path / "facts.json"
    p.unlink()
    p.mkdir()  # reading a directory raises OSError
    with pytest.raises(CompiledFormatError):
        stage2.load(tmp_path)


def test_O10_3_reader_of_kept_stub_is_stub():
    o = lib_o()
    o.items.append(non_code("kept_q", question="Kept?", skip=None, skip_value=True))
    o.items.append(code("uses_kept", "kept_q", ("S7",)))
    c = compile_lib([R("NOT kept_q AND uses_kept", ("S5", "S7"))], o=o)
    assert _stubbed(c, "uses_kept")
