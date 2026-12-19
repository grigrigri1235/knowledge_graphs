"""formula check slice: check_expr, tables, Scope, names_used, content_problems, build/run agreement.

Cases FORMULA-1..84, 113-115, 406-408, 416, 418, 422, 424 (RB/cases/formula.md).
"""
import ast
import dataclasses

import pytest
from g2_fakes import (E0, SC, FakeO, FakeReader, R0, RaisingReader, code_item, counting,
                      db_item, helper_item, make_env, non_code_item, patch_check_helper,
                      subtype_, tool_, type_)

from v5.formula import (FUNCTIONS, REFUSED_FORMS, REFUSED_OPERATORS, VALUES, FormulaSyntaxError,
                        FunctionSpec, Problem, Scope, check_expr, content_problems, evaluate,
                        names_used, parse_expr)

CHECK_KINDS = {"syntax", "unknown_name", "helper_as_value", "arg_count", "unknown_function",
               "refused_operator", "refused_form", "type_not_constant", "unknown_type",
               "events_argument"}
_SEEN_KINDS = set()


def kinds(expr, scope=SC):
    probs = check_expr(expr, scope)
    ks = [p.kind for p in probs]
    _SEEN_KINDS.update(ks)
    return ks


def ok(expr):
    assert check_expr(expr, SC) == []


def has(expr, kind):
    probs = check_expr(expr, SC)
    _SEEN_KINDS.update(p.kind for p in probs)
    assert kind in [p.kind for p in probs], (expr, probs)
    return probs


def params(cases):
    return pytest.mark.parametrize("expr", [c[1] for c in cases], ids=[c[0] for c in cases])


def rows(n, exprs):
    return [(f"FORMULA-{n}-{i}", e) for i, e in enumerate(exprs)]


# ---------- 1a accepted forms ----------
@pytest.mark.parametrize("expr", ["args['k'] == 7"], ids=["FORMULA-1"])
def test_formula_1_args_subscript(expr):
    ok(expr)


F2 = rows(2, ["'a' == 'a'", "1 == 1", "1.5 > 1", "True == True", "None == None"])
F3 = rows(3, ["[1,2][0] == 1", "[1,2][-1] == 2", "(1,2)[0] == 1"])
F4 = rows(4, ["args.get('k') == 1", "args.get('k', 0) == 1"])
F5 = rows(5, ["1 in [1,2]", "1 in (1,2)"])
F6 = rows(6, ["db('t','a') is None", "len(db_all('t')) == 1", "shown('t','a') is None",
              "len(shown_all('t')) == 1", "len(events()) == 0", "len(events('book')) == 0",
              "len(events(tool='book', ok=True)) == 0", "date('2025-01-02') < today",
              "len('a') == 1", "sum([1]) == 1", "any([True])", "all([True])", "min(1,2) == 1",
              "min([1,2]) == 1", "max(1,2) == 2", "abs(-1) == 1", "round(1.5) == 2",
              "round(1.5, 1) == 1.5", "exists(args)"])
F7 = rows(7, ["1 == 1", "1 != 2", "1 < 2", "1 <= 2", "2 > 1", "2 >= 1", "1 in [1]",
              "1 not in [2]", "None is None", "1 is not None"])
F8 = rows(8, ["1 + 1 == 2", "3 - 1 == 2", "2 * 2 == 4", "4 / 2 == 2", "5 % 2 == 1",
              "5 // 2 == 2", "2 ** 2 == 4", "-1 < 0"])
F9 = rows(9, ["True and False", "True or False", "not True", "1 < 2 < 3"])
F10 = rows(10, ["any(r['p'] > 1 for r in db_all('t'))",
                "len([r for r in db_all('t') if r['p'] > 1]) == 1",
                "min(r['p'] for r in db_all('t')) == 2"])
F11 = rows(11, ["min(r for r in [1])", "max(r for r in [1])", "sum(r for r in [1])",
                "any(r for r in [True])", "all(r for r in [True])"])
F12 = rows(12, ["args['k'] < limit", "today is None", "gold_tier == 'gold'"])
F13 = rows(13, ["h1(1) == 1", "h2(1,2) == 3"])
F14 = rows(14, ["[r for r in db_all('t') if r['n'] > 0] == []"])
ACCEPTED = F2 + F3 + F4 + F5 + F6 + F7 + F8 + F9 + F10 + F11 + F12 + F13 + F14


@params(ACCEPTED)
def test_formula_accepted_forms_1_to_14(expr):
    ok(expr)


# ---------- 1b problems ----------
def _problem_test(n, exprs, kind):
    cases = rows(n, exprs)

    @params(cases)
    def t(expr):
        has(expr, kind)
    t.__name__ = f"test_formula_{n}_{kind}"
    return t


test_formula_15 = _problem_test(15, ["foo == 1"], "unknown_name")
test_formula_16 = _problem_test(16, ["limt == 1"], "unknown_name")
test_formula_17 = _problem_test(17, ["h1 == 1"], "helper_as_value")
test_formula_18 = _problem_test(18, ["[h2] == []"], "helper_as_value")
test_formula_19 = _problem_test(19, [f"{x} == 1" for x in [
    "db('t')", "db('t','a','b')", "db_all()", "db_all('t','x')", "shown('t')", "shown_all()",
    "events(1,2)", "date()", "date(1,2)", "len()", "len(1,2)", "sum()", "any()", "all()",
    "min()", "min(1,2,3)", "max()", "abs()", "abs(1,2)", "round()", "round(1,2,3)",
    "exists()", "exists(1,2)"]], "arg_count")
test_formula_20 = _problem_test(20, ["h1() == 1", "h1(1,2) == 1", "h2(1) == 1",
                                     "h2(1,2,3) == 1"], "arg_count")
test_formula_21 = _problem_test(21, ["str(1) == '1'", "int(1) == 1", "open('f')", "foo(1)"],
                                "unknown_function")
test_formula_22 = _problem_test(22, ["1 @ 2", "1 & 2", "1 | 2", "1 ^ 2", "1 << 2", "1 >> 2",
                                     "~1", "+1"], "refused_operator")
test_formula_23 = _problem_test(23, ["args.k == 1", "db('t','a').name"], "refused_form")
test_formula_24 = _problem_test(24, ["'a'.lower() == 'a'", "args.keys()"], "refused_form")
test_formula_25 = _problem_test(25, ["(1 if True else 2) == 1"], "refused_form")
test_formula_26 = _problem_test(26, ["[1,2][0:1] == [1]", "[1,2][::2]"], "refused_form")
test_formula_27 = _problem_test(27, ["[*[1]] == [1]", "max(*[1,2])"], "refused_form")
test_formula_28 = _problem_test(28, ["{} == {}", "{'a':1} == args"], "refused_form")
test_formula_29 = _problem_test(29, ["{1} == {1}", "{r for r in [1]}", "{r:1 for r in [1]}"],
                                "refused_form")
test_formula_30 = _problem_test(30, ["(lambda: 1)() == 1"], "refused_form")
test_formula_31 = _problem_test(31, ["(y := 1) == 1"], "refused_form")
test_formula_32 = _problem_test(32, ["f'a' == 'a'", "f'{1}' == '1'"], "refused_form")
test_formula_33 = _problem_test(33, ["b'a' == b'a'", "1j == 1j"], "refused_form")
test_formula_34 = _problem_test(34, ["await args", "(yield 1)", "(yield)"], "refused_form")
test_formula_35 = _problem_test(35, ["events(foo=1)", "len(x=1)", "h1(a=1)",
                                     "db(kind='t', oid='a')", "max(1, key=abs)"],
                                "refused_form")
test_formula_36 = _problem_test(36, ["events(**{})", "h1(**args)"], "refused_form")
test_formula_37 = _problem_test(37, ["[a for (a, b) in [(1,2)]]", "[a for a.b in [1]]"],
                                "refused_form")
test_formula_38 = _problem_test(38, ["[args for args in [1]]", "[today for today in [1]]"],
                                "refused_form")
test_formula_39 = _problem_test(39, ["[len for len in [1]]", "[h1 for h1 in [1]]",
                                     "[limit for limit in [1]]"], "refused_form")
test_formula_40 = _problem_test(40, ["(r for r in [1]) == 1", "list(r for r in [1])",
                                     "len(r for r in [1])", "sum((r for r in [1]), 0)",
                                     "abs(r for r in [1])"], "refused_form")
test_formula_42 = _problem_test(42, ["db(1,'a')", "db(args['t'],'a')", "db_all(db('t','a'))",
                                     "shown(None,'a')", "shown_all(1)"], "type_not_constant")
test_formula_43 = _problem_test(43, ["db('nosuch','a')", "db_all('nosuch')",
                                     "shown('nosuch','a')", "shown_all('nosuch')"],
                                "unknown_type")
test_formula_44 = _problem_test(44, ["events(tool='nosuch')"], "events_argument")
test_formula_45 = _problem_test(45, ["events(tool=args['t'])", "events(tool=1)",
                                     "events(tool=None)"], "events_argument")
test_formula_46 = _problem_test(46, ["events(ok=1)", "events(ok='yes')", "events(ok=None)",
                                     "events(ok=args['k'])"], "events_argument")
test_formula_407 = _problem_test(407, ["events('nosuch')", "events(args['t'])", "events(1)"],
                                 "events_argument")
test_formula_422 = _problem_test(422, ["len == 1", "[db] == []"], "unknown_name")
test_formula_406 = _problem_test(406, ["[r for r in [1]] == [] and r == 1"], "unknown_name")


def test_formula_43_detail_names_type():
    probs = check_expr("db('nosuch','a')", SC)
    assert any(p.kind == "unknown_type" and "nosuch" in p.detail for p in probs)


def test_formula_15_detail_names_foo():
    probs = check_expr("foo == 1", SC)
    assert any(p.kind == "unknown_name" and "foo" in p.detail for p in probs)


def test_formula_406_detail_names_r():
    probs = check_expr("[r for r in [1]] == [] and r == 1", SC)
    assert any(p.kind == "unknown_name" and "r" in p.detail for p in probs)


def test_formula_407_known_event_tool_ok():
    assert check_expr("len(events('book')) == 0", SC) == []


def test_formula_47_events_tool_ok_false():
    assert check_expr("events(tool='book', ok=False)", SC) == []


@pytest.mark.parametrize("expr", ["1 +", "args[", ")", "a b"],
                         ids=["FORMULA-48-0", "FORMULA-48-1", "FORMULA-48-2", "FORMULA-48-3"])
def test_formula_48_syntax_only(expr):
    assert kinds(expr) == ["syntax"]


@pytest.mark.parametrize("expr", ["", "   "], ids=["FORMULA-49-empty", "FORMULA-49-blank"])
def test_formula_49_empty_is_syntax(expr):
    assert "syntax" in kinds(expr)


def test_formula_50_collects_all_problems():
    probs = check_expr("foo == 1 and bar == 2 and h1", SC)
    unk = [p for p in probs if p.kind == "unknown_name"]
    assert len(unk) >= 2
    assert any("foo" in p.detail for p in unk) and any("bar" in p.detail for p in unk)
    assert [p.kind for p in probs].count("helper_as_value") == 1


@pytest.mark.parametrize("expr", ["x = 1", "import os", "a; b"],
                         ids=["FORMULA-51-0", "FORMULA-51-1", "FORMULA-51-2"])
def test_formula_51_statements_are_syntax(expr):
    assert "syntax" in kinds(expr)


@pytest.mark.parametrize("expr", ["1 +", "x = 1", "((", "", "@@", "def f(): pass"],
                         ids=[f"FORMULA-52-{i}" for i in range(6)])
def test_formula_52_never_raises(expr):
    probs = check_expr(expr, SC)
    assert isinstance(probs, list) and probs
    for p in probs:
        assert isinstance(p, Problem) and isinstance(p.kind, str)
        assert isinstance(p.detail, str) and p.detail


def test_formula_53_kinds_in_check_set():
    # run every expression from cases 15-51 (some already ran above)
    exprs = ["foo == 1", "h1 == 1", "db('t')", "h1()", "str(1)", "1 @ 2", "args.k == 1",
             "(1 if True else 2) == 1", "db(1,'a')", "db('nosuch','a')", "events(tool='nosuch')",
             "1 +", "x = 1", "[len for len in [1]]", "(r for r in [1]) == 1"]
    for e in exprs:
        kinds(e)
    assert _SEEN_KINDS
    assert _SEEN_KINDS <= CHECK_KINDS


# ---------- 1c tables ----------
def test_formula_54_functions_keys():
    assert set(FUNCTIONS) == {"db", "db_all", "shown", "shown_all", "events", "date", "len",
                              "sum", "any", "all", "min", "max", "abs", "round", "exists",
                              "hours_since"}  # ar_rulings_part4 R1


def test_formula_55_function_specs():
    want = {"db": (2, 2), "db_all": (1, 1), "shown": (2, 2), "shown_all": (1, 1),
            "events": (0, 1), "date": (1, 1), "len": (1, 1), "sum": (1, 1), "any": (1, 1),
            "all": (1, 1), "abs": (1, 1), "exists": (1, 1), "min": (1, 2), "max": (1, 2),
            "round": (1, 2), "hours_since": (1, 1)}  # ar_rulings_part4 R1
    for name, (lo, hi) in want.items():
        spec = FUNCTIONS[name]
        assert (spec.min_args, spec.max_args) == (lo, hi), name
        assert isinstance(spec.note, str) and spec.note.strip(), name
    assert {"tool", "ok"} <= set(FUNCTIONS["events"].keywords)


def test_formula_56_refused_operators():
    assert len(REFUSED_OPERATORS) == 8
    assert all(isinstance(s, str) for s in REFUSED_OPERATORS)
    assert {"@", "&", "|", "^", "<<", ">>", "~"} <= set(REFUSED_OPERATORS)
    assert any("+" in s and s not in {"@", "&", "|", "^", "<<", ">>", "~"}
               for s in REFUSED_OPERATORS)


def test_formula_57_values():
    assert tuple(VALUES) == ("args", "today")


def _refused_nodes():
    types = set()
    attr_not_call_func = False
    call_attr_not_get = False
    for samples in REFUSED_FORMS.values():
        for s in samples:
            tree = ast.parse(s, mode="eval")
            funcs = {id(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)}
            for n in ast.walk(tree):
                types.add(type(n).__name__)
                if isinstance(n, ast.Attribute) and id(n) not in funcs:
                    attr_not_call_func = True
                if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                        and n.func.attr != "get"):
                    call_attr_not_get = True
    return types, attr_not_call_func, call_attr_not_get


def test_formula_58_refused_forms_structure():
    assert REFUSED_FORMS
    for label, samples in REFUSED_FORMS.items():
        assert isinstance(label, str) and label
        assert isinstance(samples, tuple) and len(samples) >= 2
        assert all(isinstance(s, str) for s in samples)
    types, attr, call_attr = _refused_nodes()
    assert {"IfExp", "Slice", "Starred", "Dict", "Set", "Lambda", "NamedExpr",
            "JoinedStr"} <= types
    assert types & {"SetComp", "DictComp"}
    assert attr and call_attr


def test_formula_59_refused_forms_all_refused():
    assert REFUSED_FORMS
    for label, samples in REFUSED_FORMS.items():
        for s in samples:
            assert "refused_form" in kinds(s), (label, s)


# ---------- 1d Scope.from_o ----------
def _scope_o():
    return FakeO(types=[type_("t"), type_("user")],
                 items=[db_item("limit"), helper_item("h1", ["a"])],
                 subtypes=[subtype_("gold_member", {"expr": "True"})],
                 tools=[tool_("book")])


def test_formula_60_scope_from_o():
    sc = Scope.from_o(_scope_o())
    assert sc.types == frozenset({"t", "user"})
    assert sc.names == frozenset({"limit", "gold_member"})
    assert dict(sc.helpers) == {"h1": 1}
    assert sc.actions == frozenset({"book", "respond"})


def test_formula_61_scope_helper_counts():
    o = FakeO(items=[helper_item("h1", ["a"]), helper_item("h3", ["a", "b", "c"])])
    assert dict(Scope.from_o(o).helpers) == {"h1": 1, "h3": 3}


def test_formula_62_scope_frozen():
    # build via from_o so the test fails on the skeleton like the others
    sc = Scope.from_o(FakeO())
    with pytest.raises(dataclasses.FrozenInstanceError):
        sc.types = frozenset()


# ---------- 1e names_used ----------
def test_formula_63_names_used_single():
    assert names_used("limit > 1", SC) == ["limit"]


def test_formula_64_names_used_sorted_distinct():
    assert names_used("gold_tier == 'gold' and limit > 1 and limit < 9", SC) == \
        ["gold_tier", "limit"]


def test_formula_65_names_used_values_ignored():
    assert names_used("args['k'] > 1 and today is None", SC) == []


def test_formula_66_names_used_loop_var():
    assert names_used("any(r['n'] > 1 for r in db_all('t'))", SC) == []


F457 = ("args['nonfree_baggages'] == max(0, args['total_baggages'] - "
        "len(db('reservation', args['reservation_id'])['passengers']) * "
        "free_bags_per_passenger(db('user', db('reservation', args['reservation_id'])"
        "['user_id'])['membership'], db('reservation', args['reservation_id'])['cabin']))")


def test_formula_67_names_used_f457():
    sc = Scope(types=frozenset({"reservation", "user"}), names=frozenset(),
               helpers={"free_bags_per_passenger": 2}, actions=frozenset())
    assert names_used(F457, sc) == []


def test_formula_68_names_used_outside_scope():
    assert names_used("zzz == 1", SC) == []


def test_formula_69_names_used_refused_but_parses():
    assert names_used("limit > 1 and args.k", SC) == ["limit"]


@pytest.mark.parametrize("expr", ["limit >", ""], ids=["FORMULA-70-0", "FORMULA-70-1"])
def test_formula_70_names_used_syntax_raises(expr):
    with pytest.raises(FormulaSyntaxError):
        names_used(expr, SC)


def test_formula_71_syntax_error_class():
    assert issubclass(FormulaSyntaxError, ValueError)
    with pytest.raises(FormulaSyntaxError) as ei:
        parse_expr("1 +")
    assert ei.value.kind == "syntax"
    with pytest.raises(FormulaSyntaxError) as ei2:
        names_used("limit >", SC)
    assert ei2.value.kind == "syntax"


def test_formula_72_parse_expr():
    assert isinstance(parse_expr("1 + 1"), ast.Expression)
    with pytest.raises(FormulaSyntaxError):
        parse_expr("x = 1")
    with pytest.raises(FormulaSyntaxError):
        parse_expr("")


def test_formula_73_parse_expr_refused_parses():
    assert isinstance(parse_expr("args.k"), ast.Expression)


def test_formula_408_names_inside_comprehension():
    assert names_used("any(r['p'] > limit for r in db_all('t'))", SC) == ["limit"]
    assert names_used("[gold_tier for r in db_all('t')] == []", SC) == ["gold_tier"]


def test_formula_416_parser_overflow():
    text = "-" * 100000 + "1"
    assert kinds(text) == ["syntax"]
    r = evaluate(text, make_env())
    assert r.blocked and r.kind == "refused" and r.value is None
    with pytest.raises(FormulaSyntaxError):
        names_used(text, SC)
    with pytest.raises(FormulaSyntaxError):
        parse_expr(text)


# ---------- 1f content_problems ----------
def _o(items=(), subtypes=(), types=("t",)):
    return FakeO(types=[type_(t) for t in types], items=list(items), subtypes=list(subtypes))


def test_formula_74_clean_items():
    o = _o([code_item("c1", "args['k'] == 7"), non_code_item("q1")])
    assert content_problems(o) == []


def test_formula_75_bad_expr_unknown_name():
    ps = content_problems(_o([code_item("c1", "foo == 1")]))
    assert len(ps) == 1
    assert (ps[0].record, ps[0].field, ps[0].code) == ("c1", "expr", "unknown_name")


def test_formula_76_syntax_expr():
    ps = content_problems(_o([code_item("c1", "1 +")]))
    assert [(p.record, p.field, p.code) for p in ps] == [("c1", "expr", "syntax")]


def test_formula_77_skip_refused_operator():
    ps = content_problems(_o([non_code_item("q1", skip="1 @ 2")]))
    assert [(p.record, p.field, p.code) for p in ps] == [("q1", "skip", "refused_operator")]
    assert content_problems(_o([non_code_item("q1", skip=None)])) == []


def test_formula_78_subtype_test():
    ps = content_problems(_o(subtypes=[subtype_("gold", {"expr": "foo == 1"})]))
    assert [(p.record, p.field, p.code) for p in ps] == [("gold", "test", "unknown_name")]
    o = _o([non_code_item("q1")], [subtype_("gold", {"item": "q1"})])
    assert content_problems(o) == []




@pytest.fixture
def mp(monkeypatch):
    return monkeypatch


def test_formula_79_helper_static_reported(mp):
    fake = patch_check_helper(mp, ["import: os"])
    ps = content_problems(_o([helper_item("h1", ["a"], python="SRC")]))
    assert fake.calls == [("SRC", "h1", ["a"])]
    assert len(ps) == 1
    assert (ps[0].record, ps[0].field, ps[0].code) == ("h1", "python", "helper_static")
    assert "import" in ps[0].text


def test_formula_79_helper_clean(mp):
    patch_check_helper(mp, [])
    assert content_problems(_o([helper_item("h1", ["a"], python="SRC")])) == []


@pytest.mark.parametrize("derived", [["gold_tier"], [], ["limit", "gold_tier"]],
                         ids=["FORMULA-80-wrong", "FORMULA-80-empty", "FORMULA-80-extra"])
def test_formula_80_derived_from_mismatch(derived):
    o = _o([db_item("limit"), db_item("gold_tier"),
            code_item("c1", "limit > 1", derived_from=derived)])
    ps = content_problems(o)
    assert [(p.record, p.field, p.code) for p in ps] == [("c1", "derived_from", "derived_from")]


def test_formula_81_derived_from_order_free():
    o = _o([db_item("limit"), db_item("gold_tier"),
            code_item("c1", "gold_tier == 'gold' and limit > 1",
                      derived_from=["limit", "gold_tier"])])
    assert content_problems(o) == []


def test_formula_82_malformed_records_skipped():
    bad_code_no_expr = Item_like("c_noexpr", {})
    bad_code_int = Item_like("c_int", {"expr": 5})
    bad_helper = Item_like("h_bad", {"docstring": "d", "python": "x"}, kind="helper")
    o = _o([bad_code_no_expr, bad_code_int, bad_helper, code_item("c2", "foo == 1")],
           [subtype_("s1", {}), subtype_("s2", "x")])
    ps = content_problems(o)
    assert [(p.record, p.code) for p in ps] == [("c2", "unknown_name")]


def Item_like(name, extra, kind="code"):
    from v5.ontology import Item
    return Item(name, kind, "added", ["S1"], [], extra=extra)


def test_formula_83_one_problem_per_fault():
    o = _o([code_item("c1", "foo == 1"), code_item("c2", "bar == 1")])
    recs = sorted(p.record for p in content_problems(o))
    assert recs == ["c1", "c2"]


def test_formula_84_problem_fields_and_codes(mp):
    patch_check_helper(mp, ["import: os"])
    o = _o([db_item("limit"), code_item("c1", "foo == 1"), code_item("c2", "1 +"),
            code_item("c3", "limit > 1", derived_from=[]),
            non_code_item("q1", skip="1 @ 2"), helper_item("h1", ["a"])],
           [subtype_("g", {"expr": "bar == 1"})])
    ps = content_problems(o)
    assert len(ps) >= 5
    for p in ps:
        assert p.field in {"expr", "skip", "test", "python", "derived_from"}
        assert p.code in CHECK_KINDS | {"helper_static", "derived_from"}


def test_formula_418_broken_records_skipped():
    o = _o([code_item("c1", "foo == 1", broken=True)],
           [subtype_("s1", {"expr": "foo == 1"}, broken=True)])
    assert content_problems(o) == []


def test_formula_424_checks_against_scope_from_o():
    o = _o([helper_item("h1", ["a"], python="def h1(a):\n    return a\n"), code_item("c1", "h1(1) == 1"),
            code_item("c2", "h1(1, 2) == 1"), code_item("c3", "db('nosuch','a') is None")])
    ps = {p.record: p for p in content_problems(o)}
    assert set(ps) == {"c2", "c3"}
    assert (ps["c2"].field, ps["c2"].code) == ("expr", "arg_count")
    assert ps["c3"].code == "unknown_type"


# ---------- 1h build and run agree ----------
@pytest.mark.parametrize("expr", [e for _, e in ACCEPTED],
                         ids=[i for i, _ in ACCEPTED])
def test_formula_113_accepted_never_unsupported(expr):
    assert check_expr(expr, SC) == []
    assert evaluate(expr, make_env()).kind != "unsupported"


@pytest.mark.parametrize("expr", [
    "min(r['p'] for r in db_all('t')) == 2", "max(r['p'] for r in db_all('t')) == 5",
    "sum(r['n'] for r in db_all('t')) == 3", "any(r['p'] > 4 for r in db_all('t'))",
    "all(r['p'] > 1 for r in db_all('t'))"],
    ids=["FORMULA-114-min", "FORMULA-114-max", "FORMULA-114-sum", "FORMULA-114-any",
         "FORMULA-114-all"])
def test_formula_114_generators_evaluate(expr):
    r = evaluate(expr, make_env())
    assert (r.value, r.blocked, r.kind) == (True, False, None)


def test_formula_115_refused_never_run_reader():
    rd = FakeReader()
    r = evaluate("db('t','a') is None and 1 @ 2", make_env(reader=rd))
    assert r.blocked and r.kind == "refused" and r.value is None
    assert rd.calls == []


def test_formula_115_refused_never_run_helper():
    h = counting(lambda a: a)
    r = evaluate("h1(1) == 1 and 1 @ 2", make_env(helpers={"h1": h, "h2": lambda a, b: a + b}))
    assert r.blocked and r.kind == "refused" and r.value is None
    assert h.n == 0
