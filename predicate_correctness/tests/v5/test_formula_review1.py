"""formula review-1 additions: FORMULA-425..435 (RB/cases/formula.md, `## Review-1 additions`)."""
from types import SimpleNamespace

import pytest
from g2_fakes import E0, SC, FakeO, FakeReader, code_item, make_env, patch_check_helper, type_

from v5.formula import Scope, check_expr, content_problems, evaluate
from v5.ontology import Item

NAN = float("nan")
INF = float("inf")


def _blocked(expr, env, kind=None):
    r = evaluate(expr, env)
    assert r.blocked is True and r.value is None, (expr, r)
    if kind is not None:
        assert r.kind == kind, (expr, r)
    return r


def test_formula_425_events_positional_and_tool():
    expr = "events('book', tool='cancel')"
    assert "events_argument" in [p.kind for p in check_expr(expr, SC)]
    reader = FakeReader()
    r = _blocked(expr, make_env(reader=reader))
    assert r.kind != "internal"
    assert [c for c in reader.calls if c[0] == "events"] == []


@pytest.mark.parametrize("cid,expr,args", [
    ("426", "5 not in args['l']", {"l": [NAN]}),
    ("427", "5 in args['l']", {"l": [NAN]}),
    ("428a", "args['l'] == args['l']", {"l": [INF]}),
    ("428b", "args['l'] == args['l']", {"l": (INF,)}),
    ("429a", "args['d'] == {'a': 1}", {"d": {"a": NAN}}),
    ("429b", "args['d'] == args['d']", {"d": {"a": [NAN]}}),
    ("430a", "exists(args['x'])", {"x": NAN}),
    ("430b", "exists(args['x'])", {"x": INF}),
], ids=lambda v: v if isinstance(v, str) and v[:1].isdigit() else None)
def test_formula_nested_non_finite(cid, expr, args):
    _blocked(expr, make_env(args=args), "non_finite")


def test_formula_429_dict_literal_with_nan_arg_on_right():
    _blocked("args['d'] == args['e']", make_env(args={"d": {"a": 1}, "e": {"a": NAN}}), "non_finite")


def _attr_item(name, kind, **attrs):
    return SimpleNamespace(name=name, kind=kind, provenance="added", sentences=["S1"],
                           derived_from=[], about=None, extra={}, **attrs)


def _o(items):
    return FakeO(types=[type_("t")], items=list(items))


def test_formula_431_attribute_expr_bad_name(monkeypatch):
    patch_check_helper(monkeypatch, [])
    it = _attr_item("c1", "code", expr="foo == 1", value_type="boolean", broken=False,
                    broken_reason=None)
    ps = content_problems(_o([it]))
    assert [(p.record, p.field, p.code) for p in ps] == [("c1", "expr", "unknown_name")]


def test_formula_432_attribute_expr_syntax(monkeypatch):
    patch_check_helper(monkeypatch, [])
    it = _attr_item("c1", "code", expr="1 +", value_type="boolean", broken=False,
                    broken_reason=None)
    ps = content_problems(_o([it]))
    assert ps and [(p.record, p.code) for p in ps] == [("c1", "syntax")]


def test_formula_433_attribute_params_in_scope(monkeypatch):
    patch_check_helper(monkeypatch, [])
    h = _attr_item("h1", "helper", params=["a", "b"], python="def h1(a, b):\n    return a\n",
                   docstring="d")
    o = _o([h, code_item("c1", "h1(1, 2) == 1")])
    assert Scope.from_o(o).helpers["h1"] == 2
    assert content_problems(o) == []


def _bad_helper(name, params):
    return Item(name, "helper", "added", ["S1"], [],
                extra={"params": params, "docstring": "d", "python": "def f(a):\n    return a\n"})


@pytest.mark.parametrize("cid,item", [
    ("434", _bad_helper("h1", 5)),
    ("435", _bad_helper(["h"], ["a"])),
], ids=["FORMULA-434", "FORMULA-435"])
def test_formula_b46_malformed_helper_no_raise(monkeypatch, cid, item):
    patch_check_helper(monkeypatch, [])
    o = _o([item, code_item("c1", "args['k'] == 7")])
    Scope.from_o(o)  # must not raise
    assert content_problems(o)  # reported as a problem (kind not named in the contract)
