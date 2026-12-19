"""Session C review tests, row FX-FM: formula F1, F2, F3 (+ O6-1). Blind, via public interface."""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from g2_fakes import FakeO, FakeReader, code_item, helper_item, patch_check_helper, type_

from v5.formula import (Env, FormulaSyntaxError, Scope, And, Not, Or, Atom,
                        atoms, check_expr, content_problems, evaluate,
                        names_used, parse_condition, polarity, rename_negated)
from v5.formula import check as _check
from v5.formula import language_section

NAN = float("nan")
INF = float("inf")


def _scope(helpers=None, names=()):
    return Scope(types=frozenset({"t"}), names=frozenset(names),
                 helpers=dict(helpers or {}), actions=frozenset())


def _env(helpers=None, args=None, tables=None, names=()):
    return Env(scope=_scope({k: _arity(v) for k, v in (helpers or {}).items()}, names),
               args=args or {}, today=None, names={}, helpers=helpers or {},
               reader=FakeReader(tables=tables or {}, all_tables={}, events_map={}))


def _arity(f):
    return f.__code__.co_argcount


# ---------------- F1 ----------------
@pytest.mark.parametrize("name,params,body,expr", [
    ("exists", ["x"], "x == 'active'", "exists(args['s'])"),
    ("round", ["x"], "x == 10", "round(args['s']) == 10"),
    ("abs", ["x"], "x == 1", "abs(args['s']) == 1"),
    ("min", ["a", "b"], "a == b", "min(1, 2) == 1"),
    ("max", ["a", "b"], "a == b", "max(1, 2) == 2"),
], ids=lambda v: v if isinstance(v, str) and v.isidentifier() else None)
def test_F1_1_helper_named_like_builtin_function_is_reported(monkeypatch, name, params, body, expr):
    patch_check_helper(monkeypatch, [])
    py = f"def {name}({', '.join(params)}):\n    return {body}\n"
    o = FakeO(types=[type_("t")],
              items=[helper_item(name, params, py), code_item("c", expr)])
    probs = content_problems(o)
    on_record = [p for p in probs if getattr(p, "record", None) == name or getattr(p, "name", None) == name]
    assert probs and (on_record or check_expr(expr, Scope.from_o(o)))


def test_F2_2_helper_named_exists_not_silently_replaced_by_builtin():
    # same defect seen at run time: built-in must not shadow a helper without a problem
    o = FakeO(types=[type_("t")], items=[helper_item("exists", ["rec"], "def exists(rec):\n    return False\n")])
    sc = Scope.from_o(o)
    assert check_expr("exists(args['s'])", sc) != [] or "exists" not in sc.helpers


def test_F1_2_pow_sentence_printed():
    assert "** has no size limit" in language_section()


@pytest.mark.parametrize("subtypes", [[None], [SimpleNamespace(name="s")], [{"name": "s"}]],
                         ids=["none", "no_test_attr", "dict"])
def test_F1_3_bad_subtype_record_does_not_raise(monkeypatch, subtypes):
    patch_check_helper(monkeypatch, [])
    o = FakeO(types=[type_("t")], items=[code_item("c", "args['k'] == 1")], subtypes=subtypes)
    Scope.from_o(o)
    ps = content_problems(o)
    if subtypes[0] is None:
        assert [p.code for p in ps].count("bad_record") == 1


def test_F1_4_accepted_forms_table_backs_the_section():
    table = _check.ACCEPTED_FORMS
    sc = _scope({"h1": 1}, names=["limit"])
    section = language_section()
    for label, samples in table.items():
        assert label in section
        for s in samples:
            assert check_expr(s, sc) == [], s


def test_F1_5_names_used_skips_args_and_today():
    sc = Scope(types=frozenset(), names=frozenset({"args", "today", "p"}),
               helpers={}, actions=frozenset())
    assert names_used("args['k'] == 1 and today is None and p > 1", sc) == ["p"]


# ---------------- F2 ----------------
_T = {("t", "nan"): {"f": NAN}, ("t", "inf"): {"f": INF}}


@pytest.mark.parametrize("expr,helpers,args", [
    ("lt100(db('t','nan')['f'])", {"lt100": lambda a: a < 100}, {}),
    ("not lt100(db('t','nan')['f'])", {"lt100": lambda a: a < 100}, {}),
    ("rec_ok(db('t','nan'))", {"rec_ok": lambda r: r["f"] <= 50}, {}),
    ("lt100(db('t','inf')['f'])", {"lt100": lambda a: a < 100}, {}),
    ("lt100(1e999)", {"lt100": lambda a: a < 100}, {}),
    ("ln(args['l'])", {"ln": lambda l: len(l) > 0}, {"l": [1, NAN]}),
], ids=["nan_arg", "not_nan_arg", "nan_in_record", "inf_arg", "literal_inf", "nan_in_list"])
def test_F2_1_nonfinite_into_helper_blocks(expr, helpers, args):
    r = evaluate(expr, _env(helpers, args, _T))
    assert (r.blocked, r.kind) == (True, "non_finite")


def test_F2_1_control_finite_arg_runs():
    r = evaluate("lt100(5)", _env({"lt100": lambda a: a < 100}))
    assert (r.blocked, r.value) == (False, True)


@pytest.mark.parametrize("expr", [
    "db('t', args['x']) is None",
    "date(args['x']) is None",
    "args['d'].get(args['x']) is None",
], ids=["db_id", "date", "get_key"])
def test_F2_4_nan_into_builtin_blocks(expr):
    r = evaluate(expr, _env(args={"x": NAN, "d": {"a": None}}))
    assert (r.blocked, r.kind) == (True, "non_finite")


def test_F2_3_sum_agrees_with_python_sum():
    env = _env({"hsum": lambda l: sum(l) == 0.6}, {"p": [0.1, 0.2, 0.3]})
    assert evaluate("hsum(args['p'])", env).value is True
    assert evaluate("sum(args['p']) == 0.6", env).value is True
    assert evaluate("sum(args['q']) == 1.0", _env(args={"q": [0.1] * 10})).value is True


def test_F2_5_huge_int_index_gives_bad_index_not_internal():
    r = evaluate("[1,2][10**5000] == 1", _env())
    assert (r.blocked, r.kind) == (True, "bad_index")


def test_F2_5_huge_int_key_gives_missing_field_not_internal():
    r = evaluate("args['d'][10**5000] == 1", _env(args={"d": {}}))
    assert (r.blocked, r.kind) == (True, "missing_field")


# ---------------- F3 / O6-1 ----------------
@pytest.mark.parametrize("text", [
    "(" * 300 + "a" + ")" * 300,
    "NOT " * 2000 + "a",
], ids=["parens", "nots"])
def test_F3_1_deep_nesting_is_syntax_error(text):
    with pytest.raises(FormulaSyntaxError):
        parse_condition(text)


def test_F3_1_rename_negated_deep_is_syntax_error():
    with pytest.raises(FormulaSyntaxError):
        rename_negated("NOT " + "(" * 300 + "a" + ")" * 300, "a", "a__bv_true")


def test_F3_1_moderate_nesting_still_parses():
    assert parse_condition("(" * 20 + "a" + ")" * 20) == Atom("a")


def test_O6_1_deep_condition_error_kind_is_syntax():
    with pytest.raises(FormulaSyntaxError) as ei:
        parse_condition("(" * 300 + "TRUE" + ")" * 300)
    assert getattr(ei.value, "kind", "syntax") == "syntax"


def test_F3_2_atoms_polarity_do_not_raise_on_bad_tree():
    assert atoms(And(operands=None)) == []
    assert polarity(Atom(name=[1])) == {}
