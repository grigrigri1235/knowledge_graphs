"""FORMULA-116..180: evaluate general rules and Table 1 compare/absence/access rows."""
from __future__ import annotations

import pytest

from g2_fakes import E0, E_args0, E_nonames, E_today_none, R0, FakeReader, make_env
from v5.formula import evaluate


def _blocked(expr, kind, env=None):
    r = evaluate(expr, env if env is not None else E0)
    assert r.blocked is True
    assert r.kind == kind
    assert r.value is None
    assert isinstance(r.detail, str)


def _val(expr, value, env=None):
    r = evaluate(expr, env if env is not None else E0)
    assert r.blocked is False
    assert r.kind is None
    assert r.value is value


# ---- 2a general ----
def test_FORMULA_116():
    _val("1 == 1", True)


def test_FORMULA_117():
    _val("1 == 2", False)


@pytest.mark.parametrize("expr", ["None", "0", "1", "'x'", "[]", "[True]", "10 ** 400"])
def test_FORMULA_118(expr):
    _blocked(expr, "not_bool")


def test_FORMULA_119():
    rd = FakeReader()
    _blocked("1 @ 2", "refused", make_env(reader=rd))
    assert rd.calls == []


@pytest.mark.parametrize("expr", ["1 +", ""])
def test_FORMULA_120(expr):
    _blocked(expr, "refused")


def test_FORMULA_121():
    _blocked("foo == 1", "refused")


def test_FORMULA_122():
    _val("False and 1 / 0", False)


def test_FORMULA_123():
    _val("True or 1 / 0", True)


def test_FORMULA_124():
    _blocked("True and 1 / 0", "zero_division")


def test_FORMULA_125():
    _blocked("False or 1 / 0", "zero_division")


def test_FORMULA_126():
    _blocked("(1 == 1) and (db('t','zz')['f'] == 1)", "missing_record")


def test_FORMULA_127():
    _blocked("[r['x'] for r in db_all('t')] == []", "missing_field")


def test_FORMULA_128():
    _val("1 < 2 < 3", True)


def test_FORMULA_129():
    _val("2 < 1 < None", False)


def test_FORMULA_130():
    _blocked("1 < None < 3", "none_compare")


def test_FORMULA_131():
    _blocked("1 <= 2 < None", "none_compare")


@pytest.mark.parametrize("expr,expected", [
    ("args['k'] == 7", True), ("limit == 5", True),
    ("gold_tier == 'gold'", True), ("today is None", False)])
def test_FORMULA_132(expr, expected):
    _val(expr, expected)


def test_FORMULA_133():
    _blocked("limit == 5", "unbound_name", E_nonames)


def test_FORMULA_134():
    _val("False and limit == 5", False, E_nonames)


def test_FORMULA_136():
    from g2_fakes import RaisingReader
    _blocked("db('t','a') is None", "internal", make_env(reader=RaisingReader(RuntimeError("x"))))


@pytest.mark.parametrize("exc,expr", [
    (MemoryError(), "len(db_all('t')) == 0"),
    (KeyError("k"), "db('t','a') is None")])
def test_FORMULA_137(exc, expr):
    from g2_fakes import RaisingReader
    _blocked(expr, "internal", make_env(reader=RaisingReader(exc)))


@pytest.mark.parametrize("exc", [RecursionError(), OverflowError(), MemoryError()])
def test_FORMULA_138(exc):
    from g2_fakes import raise_helper
    env = make_env(helpers={"h1": raise_helper(exc), "h2": lambda a, b: a + b})
    _blocked("h1(1) == 1", "type_error", env)


def test_FORMULA_139():
    from v5.formula import check_expr
    from g2_fakes import SC
    expr = "(" * 500 + "1" + ")" * 500 + " == 1"
    probs = check_expr(expr, SC)
    assert [p.kind for p in probs] == ["syntax"]
    _blocked(expr, "refused")


def test_FORMULA_140():
    _val("2 ** 10 == 1024", True)


# ---- 2b Table 1 ----
def test_FORMULA_142():
    _val("db('t','a').get('zz') != 'gold'", True)


def test_FORMULA_143():
    _val("None == None", True)


def test_FORMULA_144():
    _val("db('t','a').get('zz') == None", True)


def test_FORMULA_145():
    _val("None != 3", True)


@pytest.mark.parametrize("n,expr", [
    (146, "1 < None"), (147, "None >= 1"), (148, "None < None"), (149, "1 <= 2 < None")])
def test_FORMULA_146_149(n, expr):
    _blocked(expr, "none_compare")


@pytest.mark.parametrize("n,expr", [(150, "1 in None"), (151, "'a' not in None")])
def test_FORMULA_150_151(n, expr):
    _blocked(expr, "none_in")


@pytest.mark.parametrize("n,expr,exp", [
    (152, "None in [1]", False), (153, "None in []", False),
    (154, "db('t','zz') is None", True), (155, "db('t','zz') is not None", False),
    (156, "exists(db('t','zz'))", False), (157, "exists(db('t','a'))", True),
    (158, "exists(1)", True), (159, "exists(0)", True), (160, "exists('')", True),
    (161, "'1000' <= '90'", True), (162, "'b' > 'a'", True), (163, "'a' < 'a'", False)])
def test_FORMULA_152_163(n, expr, exp):
    _val(expr, exp)


@pytest.mark.parametrize("n,expr", [
    (164, "'a' < 1"), (165, "[1] < [2]"), (166, "1 in 'abc'"),
    (167, "'a' in 5"), (168, "1 in 5")])
def test_FORMULA_164_168(n, expr):
    _blocked(expr, "bad_operand")


@pytest.mark.parametrize("n,expr,exp", [
    (169, "'a' in 'abc'", True), ("170a", "'k' in db('t','a')", True),
    ("170b", "'zz' in db('t','a')", False), (171, "2 in [1, 2]", True)])
def test_FORMULA_169_171(n, expr, exp):
    _val(expr, exp)


def test_FORMULA_172():
    _blocked("db('t','a')['zz'] == 1", "missing_field")


@pytest.mark.parametrize("n,expr,exp", [
    (173, "db('t','a').get('zz') is None", True),
    (174, "db('t','a').get('zz', 5) == 5", True),
    (175, "db('t','a').get('k', 5) == 1", True)])
def test_FORMULA_173_175(n, expr, exp):
    _val(expr, exp)


def test_FORMULA_176():
    _blocked("db('t','zz')['f'] == 1", "missing_record")


def test_FORMULA_177():
    _blocked("db('t','zz').get('f') is None", "missing_record")


def test_FORMULA_178():
    _blocked("args['m'] == 1", "missing_field")


def test_FORMULA_179():
    _val("args.get('m') is None", True)


def test_FORMULA_180():
    _blocked("args['k'] == 7", "missing_field", E_args0)


# ---- 135, 141 (id range 116-180) ----
def test_FORMULA_135():
    import dataclasses
    ok = evaluate("1 == 1", E0)
    bad = evaluate("1 < None", E0)
    assert isinstance(ok.detail, str) and isinstance(bad.detail, str)
    with pytest.raises(dataclasses.FrozenInstanceError):
        ok.value = False


_KINDS = {"none_compare", "none_in", "bad_operand", "zero_division", "overflow", "non_finite",
          "complex_result", "not_bool", "missing_record", "missing_field", "bad_index",
          "bad_argument", "empty_sequence", "helper_none_arg", "type_error",
          "non_plain_result", "unbound_name", "read_unknown", "refused", "unsupported",
          "internal"}


@pytest.mark.parametrize("expr", [
    "1 < None", "1 in None", "'a' < 1", "True and 1 / 0", "1", "db('t','zz')['f'] == 1",
    "db('t','a')['zz'] == 1", "[1][5] == 1", "1 @ 2", "foo == 1", "limit == 5"])
def test_FORMULA_141(expr):
    r = evaluate(expr, E_nonames if expr == "limit == 5" else E0)
    assert r.blocked and r.kind in _KINDS
