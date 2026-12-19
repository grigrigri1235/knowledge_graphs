"""Stage 2 slice 2a: facts, parts, polarity, twins, allow (STG2-51..98, 100, 211)."""
import pytest
from g2_fakes import (code, compile_lib, lib_o, non_code, patch_g1, rule,
                      subtype)


@pytest.fixture(autouse=True)
def _g1(monkeypatch):
    patch_g1(monkeypatch)


def R(cond, sents=("S5",), action="renew_loan", id="C2.r1", **kw):
    return rule(id, action, cond, list(sents), **kw)


def F(c, name):
    return c.facts["facts"][name]


def Q(c, item):
    return [e for e in c.questions["questions"].values() if e["item"] == item]


def row(c, rid):
    return next(r for r in c.rule_set["rules"] if r["id"] == rid)


def trow(c, rid):
    return next(r for r in c.rule_table["rules"] if r["id"] == rid)


def single(expr, name="x", action="renew_loan", sents=("S5",), o=None):
    o = o or lib_o()
    o.items.append(code(name, expr, ("S5",)))
    return compile_lib([R(name, sents, action)], o=o)


def test_stg2_51_fact_keys():
    c = compile_lib([R("under_renewal_limit")])
    assert set(F(c, "under_renewal_limit")) == {
        "item", "kind", "sources", "parts", "combine", "blocking_value",
        "rules", "policy", "missing", "stub"}


def test_stg2_52_only_used_names():
    c = compile_lib([R("under_renewal_limit")])
    assert set(c.facts["facts"]) == {"under_renewal_limit"}


def test_stg2_53_database_code_part():
    c = compile_lib([R("no_fines", ("S6",))])
    f = F(c, "no_fines")
    a = f["parts"]["a"]
    assert a["source"] == "database"
    assert a["expr"] == "db_all('loan') == []"
    assert a["question"] is None and a["log_event"] is None and a["about"] is None
    assert f["sources"] == ["database"]
    assert f["combine"] == "a"


def test_stg2_54_event_expr_kept():
    expr = "len(events(tool='renew_loan', ok=True)) > 0"
    f = F(single(expr, "ev"), "ev")
    assert f["parts"]["a"]["source"] == "event"
    assert f["parts"]["a"]["expr"] == expr


def test_stg2_55_arguments():
    c = compile_lib([R("is_manager", ("S8",))])
    assert F(c, "is_manager")["parts"]["a"]["source"] == "arguments"


def test_stg2_56_database_forms():
    o = lib_o()
    o.items += [code("c1", "shown('loan', args['loan_id']) is None"),
                code("c2", "shown_all('loan') == []"),
                code("c3", "db_all('member') == []")]
    c = compile_lib([R("c1 AND c2 AND c3")], o=o)
    for n in ("c1", "c2", "c3"):
        assert F(c, n)["parts"]["a"]["source"] == "database"


def test_stg2_57_structure():
    assert F(single("1 + 1 == 2"), "x")["parts"]["a"]["source"] == "structure"


def test_stg2_58_event_beats_database():
    e = "len(events(tool='get_loan')) > 0 and db_all('loan') == []"
    assert F(single(e), "x")["parts"]["a"]["source"] == "event"


def test_stg2_59_question_beats_all():
    o = lib_o()
    o.items.append(code("x", "user_confirmed and db_all('loan') == []"))
    c = compile_lib([R("x")], o=o)
    assert F(c, "x")["parts"]["a"]["source"] == "question"


def test_stg2_60_database_beats_arguments():
    e = "args['role'] == 'm' and db_all('loan') == []"
    assert F(single(e), "x")["parts"]["a"]["source"] == "database"


def test_stg2_61_db_field_atom():
    c = compile_lib([R("loan__active", action="get_loan")])
    a = F(c, "loan__active")["parts"]["a"]
    assert a["source"] == "database" and a["expr"] is None and a["log_event"] is None


def test_stg2_62_call_arg_and_target():
    c = compile_lib([R("renew_loan__loan_id AND renew_loan__target")])
    for n in ("renew_loan__loan_id", "renew_loan__target"):
        a = F(c, n)["parts"]["a"]
        assert a["source"] == "arguments" and a["expr"] is None


def test_stg2_63_log_event_atom():
    c = compile_lib([R("get_loan__ok_call")])
    a = F(c, "get_loan__ok_call")["parts"]["a"]
    assert a["source"] == "event" and a["expr"] is None
    assert a["log_event"] == {"tool": "get_loan", "arg": None, "ok": True}


def test_stg2_64_subtype_test_expr():
    f = F(compile_lib([R("staff_member", ("S9",))]), "staff_member")
    assert set(f["parts"]) == {"a"}
    assert f["parts"]["a"]["expr"] == "member__role == 'staff'"
    assert f["combine"] == "a" and f["kind"] == "subtype"


def test_stg2_65_subtype_test_item_code():
    o = lib_o()
    o.subtypes.append(subtype("managed", "member", item="is_manager"))
    f = F(compile_lib([R("managed")], o=o), "managed")
    assert f["parts"]["a"]["expr"] == "is_manager"
    assert f["parts"]["a"]["source"] == "arguments"


def test_stg2_66_subtype_of_subtype():
    f = F(compile_lib([R("senior_staff", ("S9",))]), "senior_staff")
    assert set(f["parts"]) == {"a", "p"}
    assert f["parts"]["p"]["expr"] == "staff_member"
    assert f["parts"]["a"]["expr"] == "member__tenure > 5"
    assert f["combine"] == "p AND a"


def test_stg2_211_subtype_test_item_non_code():
    o = lib_o()
    o.subtypes.append(subtype("confirmed_member", "member", item="user_confirmed"))
    c = compile_lib([R("confirmed_member")], o=o)
    a = F(c, "confirmed_member")["parts"]["a"]
    assert a["expr"] == "user_confirmed" and a["source"] == "question"
    assert a["question"] == "K1"
    ents = Q(c, "user_confirmed")
    assert len(ents) == 1 and ents[0]["id"] == "K1"
    assert ents[0]["facts"] == [] and ents[0]["allow"] == {}


def test_stg2_67_skip_true():
    f = F(compile_lib([R("user_asked_renew", ("S6",))]), "user_asked_renew")
    a, b = f["parts"]["a"], f["parts"]["b"]
    assert a["source"] == "question" and a["question"] == "K1" and a["expr"] is None
    assert b["expr"] == "loan__renewals == 0" and b["question"] is None
    assert b["if_nonexistent"] is False
    assert f["combine"] == "b OR a"


def test_stg2_68_skip_false():
    o = lib_o()
    o.item("user_asked_renew").extra["skip_value"] = False
    f = F(compile_lib([R("user_asked_renew", ("S6",))], o=o), "user_asked_renew")
    assert f["combine"] == "NOT b AND a"


def test_stg2_69_no_skip():
    f = F(compile_lib([R("user_confirmed", ("S7",))]), "user_confirmed")
    assert set(f["parts"]) == {"a"} and f["combine"] == "a"


def test_stg2_70_negated_skip_item():
    f = F(compile_lib([R("NOT user_asked_renew", ("S6",))]), "user_asked_renew")
    assert f["blocking_value"] is True
    assert f["parts"]["a"]["if_nonexistent"] is True
    assert f["parts"]["b"]["if_nonexistent"] is False


def test_stg2_71_sources_order():
    f = F(compile_lib([R("user_asked_renew", ("S6",))]), "user_asked_renew")
    assert f["sources"] == ["database", "question"]


def test_stg2_72_skip_reads_question():
    o = lib_o()
    o.item("user_asked_renew").extra["skip"] = "user_confirmed"
    c = compile_lib([R("user_asked_renew", ("S6",))], o=o)
    st = [s for s in c.stubs if s.name == "user_asked_renew"]
    assert len(st) == 1 and st[0].reason.startswith("skip reads a question")
    assert Q(c, "user_asked_renew") == []


def _k_of(c, item):
    ents = Q(c, item)
    assert len(ents) == 1
    return ents[0]["id"]


def test_stg2_73_one_question_reached():
    o = lib_o()
    o.items.append(code("x", "user_confirmed and db_all('loan') == []"))
    c = compile_lib([R("x")], o=o)
    a = F(c, "x")["parts"]["a"]
    assert a["question"] == _k_of(c, "user_confirmed")
    assert a["source"] == "question"


def test_stg2_74_two_questions_reached():
    o = lib_o()
    o.items.append(code("x", "user_confirmed and user_asked_renew"))
    c = compile_lib([R("x")], o=o)
    st = [s for s in c.stubs if s.name == "x"]
    assert len(st) == 1 and st[0].reason.startswith("reaches several questions")
    assert Q(c, "x") == []


def test_stg2_75_no_question_reached():
    c = compile_lib([R("under_renewal_limit")])
    assert F(c, "under_renewal_limit")["parts"]["a"]["question"] is None


def test_stg2_76_positive_atom():
    f = F(compile_lib([R("under_renewal_limit")]), "under_renewal_limit")
    assert f["blocking_value"] is False
    assert f["parts"]["a"]["if_nonexistent"] is False
    assert f["missing"] == "A missing or failed part takes the blocking value (false)."


def test_stg2_77_negated_atom():
    f = F(compile_lib([R("NOT under_renewal_limit")]), "under_renewal_limit")
    assert f["blocking_value"] is True
    assert f["parts"]["a"]["if_nonexistent"] is True
    assert f["missing"] == "A missing or failed part takes the blocking value (true)."


def test_stg2_78_double_not():
    f = F(compile_lib([R("NOT NOT under_renewal_limit")]), "under_renewal_limit")
    assert f["blocking_value"] is False
    assert trow(compile_lib([R("NOT NOT under_renewal_limit")]), "1")["polarity"] == {
        "under_renewal_limit": "positive"}


@pytest.mark.parametrize("op", ["AND", "OR"])
def test_stg2_79_and_or(op):
    c = compile_lib([R(f"under_renewal_limit {op} no_fines", ("S5", "S6"))])
    assert F(c, "under_renewal_limit")["blocking_value"] is False
    assert F(c, "no_fines")["blocking_value"] is False
    assert trow(c, "1")["polarity"] == {"no_fines": "positive",
                                         "under_renewal_limit": "positive"}


def test_stg2_80_policy_item_sentences():
    c = compile_lib([R("under_renewal_limit", ("S5", "S6"))])
    assert F(c, "under_renewal_limit")["policy"] == ["S5"]


def test_stg2_81_layer0_policy():
    c = compile_lib([R("loan__active", ("S5",), "get_loan", "C2.r1"),
                     R("loan__active", ("S9", "S2"), "get_loan", "C2.r2")])
    assert F(c, "loan__active")["policy"] == ["S2", "S5", "S9"]


def test_stg2_82_rules_sorted_by_int():
    rs = [R("no_fines" if i in (2, 10) else "under_renewal_limit",
            ("S6",) if i in (2, 10) else ("S5",), id=f"C2.r{i}")
          for i in range(1, 12)]
    c = compile_lib(rs)
    assert F(c, "no_fines")["rules"] == ["2", "10"]


def test_stg2_83_exception_atom_rules_parent():
    rs = [R("under_renewal_limit"),
          R("no_fines", ("S9",), id="C2.r5", exception_of="C2.r1",
            exception_subtype="staff_member")]
    c = compile_lib(rs)
    assert F(c, "no_fines")["rules"] == ["1"]
    assert F(c, "staff_member")["rules"] == ["1"]


def test_stg2_84_table_matches_facts_file():
    c = compile_lib([R("under_renewal_limit")])
    t = c.rule_table["facts"]["under_renewal_limit"]
    f = F(c, "under_renewal_limit")
    assert t["blocking_value"] == f["blocking_value"]
    assert t["rules"] == f["rules"]
    assert t["sentences"] == f["policy"]


def _twin_rules():
    return [R("under_renewal_limit", id="C2.r1"),
            R("NOT under_renewal_limit", id="C2.r2")]


def test_stg2_85_twin_created():
    c = compile_lib(_twin_rules())
    assert F(c, "under_renewal_limit")["blocking_value"] is False
    assert F(c, "under_renewal_limit")["rules"] == ["1"]
    tw = F(c, "under_renewal_limit__bv_true")
    assert tw["blocking_value"] is True and tw["rules"] == ["2"]
    assert row(c, "2")["logic"] == (
        "renew_loan IMPLIES (NOT under_renewal_limit__bv_true)")
    assert row(c, "1")["logic"] == "renew_loan IMPLIES (under_renewal_limit)"


def test_stg2_86_twin_full_copy():
    c = compile_lib(_twin_rules())
    b, t = F(c, "under_renewal_limit"), F(c, "under_renewal_limit__bv_true")
    for k in ("item", "kind", "policy", "sources", "combine"):
        assert t[k] == b[k]
    assert set(t["parts"]) == set(b["parts"])
    assert t["parts"]["a"]["expr"] == b["parts"]["a"]["expr"]
    assert t["parts"]["a"]["if_nonexistent"] is True
    assert t["missing"] == "A missing or failed part takes the blocking value (true)."
    assert t["rules"] == ["2"]


def test_stg2_86b_twin_skip_part_stays_false():
    c = compile_lib([R("user_asked_renew", ("S6",), id="C2.r1"),
                     R("NOT user_asked_renew", ("S6",), id="C2.r2")])
    t = F(c, "user_asked_renew__bv_true")
    assert t["blocking_value"] is True
    assert t["parts"]["a"]["if_nonexistent"] is True
    assert t["parts"]["b"]["if_nonexistent"] is False


def test_stg2_87_twin_in_facts_and_predicates():
    c = compile_lib(_twin_rules())
    preds = c.rule_set["predicates"]
    assert "under_renewal_limit__bv_true" in c.facts["facts"]
    assert preds["under_renewal_limit__bv_true"]["name"] == "under_renewal_limit__bv_true"
    assert set(preds) == set(c.facts["facts"])


def test_stg2_88_all_negated_no_twin():
    c = compile_lib([R("NOT under_renewal_limit", id="C2.r1"),
                     R("NOT under_renewal_limit", id="C2.r2")])
    assert "under_renewal_limit__bv_true" not in c.facts["facts"]
    assert F(c, "under_renewal_limit")["blocking_value"] is True
    assert row(c, "1")["logic"] == "renew_loan IMPLIES (NOT under_renewal_limit)"


def _both():
    return compile_lib([R("under_renewal_limit AND NOT under_renewal_limit")])


def test_stg2_89_both_polarity():
    c = _both()
    r = row(c, "1")
    assert r["logic"] == ("renew_loan IMPLIES (under_renewal_limit AND "
                          "NOT under_renewal_limit__bv_true)")
    assert r["condition"] == "under_renewal_limit AND NOT under_renewal_limit"
    assert F(c, "under_renewal_limit")["blocking_value"] is False
    assert F(c, "under_renewal_limit__bv_true")["blocking_value"] is True
    assert any(w.get("kind") == "both_polarity" and w.get("stage") == "stage2"
               for w in c.warnings)


def test_stg2_90_no_both_in_table():
    t = trow(_both(), "1")
    assert set(t["polarity"].values()) <= {"positive", "negative"}
    assert t["blocking_values"] == {"under_renewal_limit": [False],
                                    "under_renewal_limit__bv_true": [True]}


def test_stg2_91_polarity_words():
    c = compile_lib([R("under_renewal_limit AND NOT no_fines", ("S5", "S6"))])
    assert trow(c, "1")["polarity"] == {"under_renewal_limit": "positive",
                                         "no_fines": "negative"}


def test_stg2_92_triple_not():
    c = compile_lib([R("NOT (NOT (NOT under_renewal_limit))")])
    assert trow(c, "1")["polarity"] == {"under_renewal_limit": "negative"}
    assert F(c, "under_renewal_limit")["blocking_value"] is True
    assert "under_renewal_limit__bv_true" not in c.facts["facts"]


def test_stg2_93_condition_unchanged():
    c = compile_lib(_twin_rules())
    assert row(c, "2")["condition"] == "NOT under_renewal_limit"
    assert "__bv_true" in row(c, "2")["logic"]


def test_stg2_94_twin_name_collision():
    o = lib_o()
    o.items.append(code("under_renewal_limit__bv_true", "loan__renewals < 2"))
    c = compile_lib(_twin_rules(), o=o)
    from v5 import stage2
    assert len(stage2.check(c)) >= 1


def test_stg2_95_allow_positive():
    c = compile_lib([R("user_asked_renew", ("S6",))])
    assert Q(c, "user_asked_renew")[0]["allow"] == {"user_asked_renew": True}


def test_stg2_96_allow_negated():
    c = compile_lib([R("NOT user_asked_renew", ("S6",))])
    assert Q(c, "user_asked_renew")[0]["allow"] == {"user_asked_renew": False}


def test_stg2_97_allow_with_twin():
    c = compile_lib([R("user_confirmed", ("S7",), id="C2.r1"),
                     R("NOT user_confirmed", ("S7",), id="C2.r2")])
    e = Q(c, "user_confirmed")[0]
    assert e["allow"] == {"user_confirmed": True, "user_confirmed__bv_true": False}
    assert e["facts"] == ["user_confirmed", "user_confirmed__bv_true"]


def test_stg2_98_allow_both_ways():
    c = compile_lib([R("user_confirmed AND NOT user_confirmed", ("S7",))])
    e = Q(c, "user_confirmed")[0]
    assert e["allow"] == {}
    assert e["facts"] == ["user_confirmed", "user_confirmed__bv_true"]


def test_stg2_100_unused_question_item():
    c = compile_lib([R("under_renewal_limit")])
    assert Q(c, "user_asked_renew") == []
    assert c.questions["questions"] == {}
