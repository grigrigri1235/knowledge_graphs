"""Session C review O9 / O10-3 cases for stage2 (FX-S2). O10-1/2 follow ruling R2."""
import copy
import pytest

from g2_fakes import code, compile_lib, lib_o, non_code, patch_g1, rule, subtype
from test_fact_eval_a import FakeHelpers
from v5.fact_eval import FactBook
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


# ---- O10-1 / O10-2 (ruling R2) ----
def _k_of(c, item):
    return next(k for k, e in c.questions["questions"].items() if e["item"] == item)


def _o_conf():
    o = lib_o()
    o.subtypes.append(subtype("conf_member", "member", item="user_confirmed"))
    o.subtypes.append(subtype("senior_conf", "conf_member", expr="member__tenure > 5"))
    return o


def test_O10_1_subtype_parent_question_part_is_last():
    o = _o_conf()
    c = compile_lib([R("senior_conf", ("S5", "S9"))], o=o)
    f = c.facts["facts"]["senior_conf"]
    assert f["parts"]["a"]["source"] != "question"
    assert f["parts"]["a"]["question"] is None
    assert f["parts"]["p"]["source"] == "question"
    assert f["parts"]["p"]["question"] == _k_of(c, "user_confirmed")
    assert f["combine"] == "a AND p"


def test_O10_1_subtype_parent_question_check_clean_and_book_builds():
    o = _o_conf()
    c = compile_lib([R("senior_conf", ("S5", "S9"))], o=o)
    assert stage2.check(c) == []
    FactBook(c, o, FakeHelpers())


def test_O10_2_code_reaching_two_questions_is_stub():
    o = lib_o()
    o.items.append(code("both_q", "user_confirmed and user_asked_renew", ("S7",)))
    c = compile_lib([R("both_q", ("S5", "S7"))], o=o)
    f = c.facts["facts"]["both_q"]
    assert f["stub"]["reason"] == "reaches several questions"
    assert f["stub"]["by"] == "stage2"
    assert list(f["parts"]) == ["a"]
    assert f["parts"]["a"]["expr"] == "v5_broken('both_q')"
    assert f["parts"]["a"]["question"] is None
    assert not [e for e in c.questions["questions"].values() if "both_q" in e["facts"]]
    assert stage2.check(c) == []
    FactBook(c, o, FakeHelpers())


def test_O10_2_subtype_a_and_p_both_reach_question_is_stub():
    o = lib_o()
    o.subtypes.append(subtype("conf_member", "member", item="user_confirmed"))
    o.subtypes.append(subtype("both_sub", "conf_member", item="user_asked_renew"))
    c = compile_lib([R("both_sub", ("S5", "S9"))], o=o)
    f = c.facts["facts"]["both_sub"]
    assert f["stub"]["reason"] == "reaches several questions"
    assert list(f["parts"]) == ["a"]
    assert stage2.check(c) == []


def test_O10_2_check_flags_question_source_without_id():
    def f(c):
        c.facts["facts"]["user_asked_renew"]["parts"]["a"]["question"] = None
    probs = tampered(f)
    assert len(probs) == 1
