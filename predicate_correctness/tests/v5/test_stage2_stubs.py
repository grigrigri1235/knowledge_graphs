"""Stage 2 slice 2b: stubs, fixpoint, bind_sources (STG2-101..143, 215, 216)."""
from __future__ import annotations

import pytest

from g2_fakes import (code, compile_lib, lib_o, non_code, patch_g1, rule,
                      subtype)
from v5.ontology import Arg, Tool
from v5.stage2 import Bind, Stub, bind_sources


@pytest.fixture(autouse=True)
def _g1(monkeypatch):
    patch_g1(monkeypatch)


def put(o, item):
    for i, it in enumerate(o.items):
        if it.name == item.name:
            o.items[i] = item
            return o
    o.items.append(item)
    return o


def R(n, action, cond, sents=("S5",)):
    return rule(f"C2.r{n}", action, cond, list(sents))


def F(c, name):
    return c.facts["facts"][name]


def stub_by_name(c):
    return {s.name: s for s in c.stubs}


def assert_stub_shape(f, name, reason, by):
    assert list(f["parts"]) == ["a"]
    a = f["parts"]["a"]
    assert a["source"] == "structure"
    assert a["expr"] == f"v5_broken('{name}')"
    assert a["question"] is None
    assert a["about"] == reason
    assert a["if_nonexistent"] == f["blocking_value"]
    assert f["combine"] == "a"
    assert f["sources"] == ["structure"]
    assert f["stub"] == {"reason": reason, "by": by}


def rule_ids(c):
    return [r["rule_id"] for r in c.rule_set["rules"]]


# ---- Stage 1 stubs ----
def test_STG2_101_broken_code():
    o = put(lib_o(), code("no_fines", "db_all('loan') == []", ("S6",),
                          broken=True, broken_reason="bad expr"))
    c = compile_lib([R(1, "renew_loan", "no_fines")], o=o)
    f = F(c, "no_fines")
    assert_stub_shape(f, "no_fines", "bad expr", "stage1")
    assert f["kind"] == "code"
    assert f["parts"]["a"]["if_nonexistent"] is False


def test_STG2_102_broken_subtype():
    o = lib_o()
    o.subtypes[0] = subtype("staff_member", "member", expr="member__role == 'staff'",
                            broken=True, broken_reason="bad sub")
    c = compile_lib([R(1, "renew_loan", "staff_member")], o=o)
    f = F(c, "staff_member")
    assert_stub_shape(f, "staff_member", "bad sub", "stage1")
    assert f["kind"] == "subtype"


def test_STG2_103_stage1_stub_not_in_stubs():
    o = put(lib_o(), code("no_fines", "db_all('loan') == []", ("S6",),
                          broken=True, broken_reason="x"))
    c = compile_lib([R(1, "renew_loan", "no_fines")], o=o)
    assert "no_fines" not in stub_by_name(c)
    assert c.stubs == []


def test_STG2_104_broken_question_item_no_entry():
    o = put(lib_o(), non_code("user_asked_renew", ("S6",), broken=True, broken_reason="x"))
    c = compile_lib([R(1, "renew_loan", "user_asked_renew AND user_confirmed")], o=o)
    qs = c.questions["questions"]
    assert list(qs) == ["K1"]
    assert qs["K1"]["item"] == "user_confirmed"
    assert F(c, "user_asked_renew")["stub"]["by"] == "stage1"


# ---- Stage 2 stubs by reach ----
def broken_nofines(o):
    return put(o, code("no_fines", "db_all('loan') == []", ("S6",),
                       broken=True, broken_reason="bad expr"))


def test_STG2_105_reaches_broken():
    o = broken_nofines(lib_o())
    put(o, code("a_item", "no_fines", ("S6",), derived_from=["no_fines"]))
    c = compile_lib([R(1, "renew_loan", "a_item")], o=o)
    s = stub_by_name(c)["a_item"]
    assert s.reason.startswith("reaches broken no_fines")
    assert_stub_shape(F(c, "a_item"), "a_item", s.reason, "stage2")


def test_STG2_106_chain_any_depth():
    o = broken_nofines(lib_o())
    put(o, code("b_item", "no_fines", ("S6",)))
    put(o, code("a_item", "b_item", ("S6",)))
    c = compile_lib([R(1, "renew_loan", "a_item AND b_item")], o=o)
    assert {s.name for s in c.stubs} == {"a_item", "b_item"}


def test_STG2_107_skip_names_broken():
    o = broken_nofines(lib_o())
    put(o, non_code("q1", ("S6",), skip="no_fines", skip_value=True))
    c = compile_lib([R(1, "renew_loan", "q1")], o=o)
    assert stub_by_name(c)["q1"].reason.startswith("reaches broken no_fines")


def test_STG2_108_key_args_names_broken():
    o = broken_nofines(lib_o())
    put(o, non_code("q1", ("S6",), key_args=["no_fines"]))
    c = compile_lib([R(1, "renew_loan", "q1")], o=o)
    assert stub_by_name(c)["q1"].reason.startswith("reaches broken no_fines")


def test_STG2_109_parent_subtype_broken():
    o = lib_o()
    o.subtypes.append(subtype("bsub", "member", expr="member__role == 'x'",
                              broken=True, broken_reason="bad"))
    o.subtypes.append(subtype("child", "bsub", expr="member__tenure > 1"))
    c = compile_lib([R(1, "renew_loan", "child")], o=o)
    assert stub_by_name(c)["child"].reason.startswith("reaches broken bsub")


def test_STG2_110_test_item_broken():
    o = broken_nofines(lib_o())
    o.subtypes.append(subtype("by_item", "member", item="no_fines"))
    c = compile_lib([R(1, "renew_loan", "by_item")], o=o)
    assert stub_by_name(c)["by_item"].reason.startswith("reaches broken no_fines")


def test_STG2_111_kept_rule_reads_stub():
    o = broken_nofines(lib_o())
    c = compile_lib([R(1, "renew_loan", "no_fines")], o=o)
    assert rule_ids(c) == ["C2.r1"]
    assert c.drops == []


# ---- unbound names ----
def test_STG2_112_bound_not_stubbed():
    c = compile_lib([R(1, "get_loan", "loan__active")])
    assert F(c, "loan__active")["stub"] is None
    assert c.stubs == []


def test_STG2_113_unbound_on_create():
    c = compile_lib([R(1, "open_loan", "loan__active")])
    s = stub_by_name(c)["loan__active"]
    assert s.reason.startswith("unbound name")
    assert_stub_shape(F(c, "loan__active"), "loan__active", s.reason, "stage2")
    assert rule_ids(c) == ["C2.r1"]


def test_STG2_114_two_binds_ambiguous():
    o = lib_o()
    o.tools.append(Tool(name="swap_loans", writes=False, kind="read",
                        args=[Arg("loan_id", "string", refers_to="loan"),
                              Arg("other_loan_id", "string", refers_to="loan")]))
    c = compile_lib([R(1, "swap_loans", "loan__active")], o=o)
    assert stub_by_name(c)["loan__active"].reason.startswith("unbound name")


def test_STG2_115_one_global_stub():
    c = compile_lib([R(1, "get_loan", "loan__active"), R(2, "open_loan", "loan__active")])
    assert F(c, "loan__active")["stub"]["by"] == "stage2"
    assert F(c, "loan__active")["rules"] == ["1", "2"]
    assert len(c.stubs) == 1


def test_STG2_116_log_event_arg_unbound():
    c = compile_lib([R(1, "open_loan", "renew_loan__loan_id_ok_call")])
    assert stub_by_name(c)["renew_loan__loan_id_ok_call"].reason.startswith("unbound name")


def test_STG2_117_unknown_name():
    c = compile_lib([R(1, "renew_loan", "mystery")])
    f = F(c, "mystery")
    assert f["item"] == "mystery" and f["kind"] == "code"
    assert f["stub"]["by"] == "stage2"
    assert f["stub"]["reason"].startswith("unknown name")
    assert f["policy"] == ["S5"]
    assert "mystery" in stub_by_name(c)


def test_STG2_215_stub_shape_all_kinds():
    s113 = compile_lib([R(1, "open_loan", "loan__active")])
    s117 = compile_lib([R(1, "renew_loan", "mystery")])
    o = put(lib_o(), non_code("q2", ("S6",), skip="user_confirmed", skip_value=True))
    s72 = compile_lib([R(1, "renew_loan", "q2")], o=o)
    o = put(lib_o(), non_code("user_confirmed", ("S7",), skip=None, skip_value=True))
    s119 = compile_lib([R(1, "renew_loan", "user_confirmed"),
                        R(2, "renew_loan", "NOT user_confirmed")], o=o)
    for c, name, prefix in [(s113, "loan__active", "unbound name"),
                            (s117, "mystery", "unknown name"),
                            (s72, "q2", "skip reads a question"),
                            (s119, "user_confirmed", "kept skip value is blocking")]:
        st = stub_by_name(c)[name]
        assert st.reason.startswith(prefix)
        assert_stub_shape(F(c, name), name, st.reason, "stage2")


def test_STG2_216_not_unknown_blocking_true():
    c = compile_lib([R(1, "renew_loan", "NOT mystery")])
    f = F(c, "mystery")
    assert f["blocking_value"] is True
    assert f["parts"]["a"]["if_nonexistent"] is True
    assert "(true)" in f["missing"]


def test_STG2_118_counts_in_rate():
    c = compile_lib([R(1, "open_loan", "under_renewal_limit"),
                     R(2, "open_loan", "loan__active"),
                     R(3, "renew_loan", "mystery")])
    s = stub_by_name(c)
    assert s["under_renewal_limit"].counts_in_rate is True
    assert s["loan__active"].counts_in_rate is False
    assert s["mystery"].counts_in_rate is False


# ---- kept skip value ----
def skipval_o(value):
    return put(lib_o(), non_code("user_confirmed", ("S7",), skip=None, skip_value=value))


def test_STG2_119_blocking_equals_skip_value_twin():
    c = compile_lib([R(1, "renew_loan", "user_confirmed"),
                     R(2, "renew_loan", "NOT user_confirmed")], o=skipval_o(True))
    assert len(c.stubs) == 1
    st = c.stubs[0]
    assert st.name == "user_confirmed" and st.reason.startswith("kept skip value is blocking")
    assert st.counts_in_rate is True
    assert F(c, "user_confirmed")["stub"]["by"] == "stage2"
    assert F(c, "user_confirmed__bv_true")["stub"]["by"] == "stage2"
    assert c.questions["questions"] == {}


def test_STG2_120_positive_only_skip_true_not_stubbed():
    c = compile_lib([R(1, "renew_loan", "user_confirmed")], o=skipval_o(True))
    assert F(c, "user_confirmed")["stub"] is None
    assert c.stubs == []


def test_STG2_121_positive_only_skip_false_stubbed():
    c = compile_lib([R(1, "renew_loan", "user_confirmed")], o=skipval_o(False))
    assert stub_by_name(c)["user_confirmed"].reason.startswith("kept skip value is blocking")


def test_STG2_122_skip_false_twin_any_fact():
    c = compile_lib([R(1, "renew_loan", "user_confirmed"),
                     R(2, "renew_loan", "NOT user_confirmed")], o=skipval_o(False))
    assert len(c.stubs) == 1
    assert F(c, "user_confirmed")["stub"] is not None
    assert F(c, "user_confirmed__bv_true")["stub"] is not None


# ---- respond drops ----
def test_STG2_123_respond_names_stage2_stub():
    c = compile_lib([R(1, "respond", "mystery")])
    assert [(d.rule_id, d.reason) for d in c.drops] == [
        ("C2.r1", "respond rule names a Stage 2 stub")]
    assert c.rule_set["rules"] == []


def test_STG2_124_respond_names_broken():
    o = broken_nofines(lib_o())
    c = compile_lib([R(1, "respond", "no_fines")], o=o)
    assert [d.reason for d in c.drops] == ["respond rule names a stub"]


def test_STG2_125_respond_reaches_unbound():
    c = compile_lib([R(1, "respond", "under_renewal_limit")])
    assert [d.reason for d in c.drops] == ["respond rule names a Stage 2 stub"]
    assert c.rule_set["rules"] == []


def test_STG2_126_respond_parent_with_exception():
    p = R(1, "respond", "mystery")
    e = rule("C2.r5", "respond", "TRUE", ["S9"], exception_of="C2.r1",
             exception_subtype="staff_member")
    c = compile_lib([p, e])
    assert any(d.rule_id == "C2.r1" and d.reason == "respond rule names a Stage 2 stub"
               for d in c.drops)
    assert c.rule_set["rules"] == []


def test_STG2_127_ids_renumbered_after_drop():
    c = compile_lib([R(1, "renew_loan", "under_renewal_limit"),
                     R(2, "respond", "no_fines AND mystery", ("S6",)),
                     R(3, "get_loan", "loan__active")])
    assert [d.rule_id for d in c.drops] == ["C2.r2"]
    assert c.rule_set["rule_ids"] == {"1": "C2.r1", "2": "C2.r3"}
    assert "no_fines" not in c.facts["facts"]


def test_STG2_128_dropped_rule_leaves_no_twin():
    c = compile_lib([R(1, "renew_loan", "under_renewal_limit"),
                     R(2, "respond", "NOT under_renewal_limit AND mystery", ("S6",))])
    assert [d.rule_id for d in c.drops] == ["C2.r2"]
    assert "under_renewal_limit__bv_true" not in c.facts["facts"]
    assert F(c, "under_renewal_limit")["blocking_value"] is False


@pytest.mark.parametrize("order", [(0, 1), (1, 0)])
def test_STG2_129_cascade_both_orders(order):
    r1 = R(1, "renew_loan", "NOT user_confirmed")
    r3 = R(3, "respond", "user_confirmed", ("S7",))
    c = compile_lib([[r1, r3][i] for i in order], o=skipval_o(True))
    assert [(d.rule_id, d.reason) for d in c.drops] == [
        ("C2.r3", "respond rule names a Stage 2 stub")]
    assert [r["rule_id"] for r in c.rule_set["rules"]] == ["C2.r1"]
    assert c.rule_set["rules"][0]["logic"] == "renew_loan IMPLIES (NOT user_confirmed)"
    f = F(c, "user_confirmed")
    assert f["stub"]["by"] == "stage2" and f["blocking_value"] is True
    assert "user_confirmed__bv_true" not in c.facts["facts"]
    assert [s.name for s in c.stubs] == ["user_confirmed"]


# ---- bookkeeping ----
def test_STG2_131_one_stub_per_name():
    c = compile_lib([R(1, "renew_loan", "mystery"), R(2, "renew_loan", "mystery"),
                     R(3, "renew_loan", "mystery")])
    assert [s.name for s in c.stubs] == ["mystery"]


def test_STG2_132_drop_not_incomplete():
    c = compile_lib([R(1, "respond", "mystery")])
    assert c.drops
    assert not [w for w in c.warnings if w.get("kind") == "incomplete"]


def test_STG2_133_on_unclear_allow_not_stubbed():
    o = put(lib_o(), non_code("user_confirmed", ("S7",), on_unclear="allow"))
    c = compile_lib([R(1, "renew_loan", "user_confirmed")], o=o)
    assert c.stubs == []
    assert F(c, "user_confirmed")["stub"] is None


# ---- bind_sources ----
def test_STG2_134_read_arg():
    assert bind_sources(lib_o(), "get_loan", "loan") == [Bind("arg", "loan_id", None)]


def test_STG2_135_write_arg():
    assert bind_sources(lib_o(), "renew_loan", "loan") == [Bind("arg", "loan_id", None)]


def test_STG2_136_list_arg_no_bind():
    o = lib_o()
    o.tools.append(Tool(name="get_loans", writes=False, kind="read",
                        args=[Arg("loan_ids", "list", refers_to="loan")]))
    assert bind_sources(o, "get_loans", "loan") == []


def test_STG2_137_create_arg():
    assert bind_sources(lib_o(), "open_loan", "member") == [Bind("arg", "member_id", None)]


def test_STG2_138_update_fk():
    assert bind_sources(lib_o(), "renew_loan", "member") == [Bind("fk", "loan_id", "member_id")]


def test_STG2_139_read_no_fk():
    assert bind_sources(lib_o(), "get_loan", "member") == []


def test_STG2_140_create_no_rule2():
    assert bind_sources(lib_o(), "open_loan", "loan") == []


def test_STG2_141_two_fks():
    o = lib_o()
    o.type("loan").foreign_keys["co_member_id"] = "member"
    b = bind_sources(o, "renew_loan", "member")
    assert len(b) == 2
    assert {x.via for x in b} == {"fk"}
    assert {x.field for x in b} == {"member_id", "co_member_id"}


def test_STG2_142_arg_wins_over_fk():
    o = lib_o()
    o.tool("renew_loan").args.append(Arg("member_id", "string", refers_to="member"))
    assert bind_sources(o, "renew_loan", "member") == [Bind("arg", "member_id", None)]


@pytest.mark.parametrize("t", ["loan", "member", "anything"])
def test_STG2_143_respond_binds_nothing(t):
    assert bind_sources(lib_o(), "respond", t) == []
