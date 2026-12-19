"""formula.evaluate: access, dates, reads, helpers (FORMULA-181..238, 409-415, 417)."""
from __future__ import annotations

import pytest

from g2_fakes import (E0, E_today_none, E_nonames, FakeReader, R0, RU,
                      make_env, counting, ret_helper, raise_helper)
from v5.formula import evaluate
from v5.helpers import HelperError

BLOCK_KINDS = {"none_compare", "none_in", "bad_operand", "zero_division", "overflow",
               "non_finite", "complex_result", "not_bool", "missing_record",
               "missing_field", "bad_index", "bad_argument", "empty_sequence",
               "helper_none_arg", "type_error", "non_plain_result", "unbound_name",
               "read_unknown", "refused", "unsupported", "internal"}


def V(expr, env=E0, value=True):
    r = evaluate(expr, env)
    assert (r.blocked, r.value, r.kind) == (False, value, None), (expr, r)


def B(expr, kind, env=E0):
    r = evaluate(expr, env)
    assert r.blocked is True and r.value is None and r.kind == kind, (expr, r)


def henv(fn, name="h1"):
    helpers = dict(E0.helpers)
    helpers[name] = fn
    return make_env(helpers=helpers)


# ---- 181-208
@pytest.mark.parametrize("cid,expr,kind", [
    ("181", "[1,2][5] == 1", "bad_index"),
    ("182", "[][-1] == 1", "bad_index"),
    ("183", "[1,2]['a'] == 1", "bad_index"),
])
def test_blocked_basic(cid, expr, kind):
    B(expr, kind)


def test_FORMULA_184():
    V("[1,2][-1] == 2")


@pytest.mark.parametrize("cid,expr", [
    ("185", "db('t','nan')['f'] < 1"),
    ("186", "1 > db('t','nan')['f']"),
    ("187", "db('t','nan')['f'] == db('t','nan')['f']"),
    ("188", "db('t','nan')['f'] != 1"),
    ("189", "db('t','inf')['f'] > 1"),
])
def test_non_finite(cid, expr):
    B(expr, "non_finite")


@pytest.mark.parametrize("cid,expr,val", [
    ("190", "date('2025-01-02') < date('2025-01-03')", True),
    ("191", "date('2025-01-02 10:00:00') == date('2025-01-02 10:00:00')", True),
    ("192", "date('bad') is None", True),
    ("193", "date(5) is None", True),
    ("194", "date(None) is None", True),
    ("195", "date('2025-02-30') is None", True),
    ("196", "date('2025-01-02T10:00:00') is None", True),
    ("197", "date('2025-01-02') == today", False),
    ("200", "date('2025-01-02') < today", True),
])
def test_dates(cid, expr, val):
    V(expr, E0, val)


def test_FORMULA_198():
    B("date('bad') < today", "none_compare")


def test_FORMULA_199():
    B("date('2025-01-02') < today", "none_compare", E_today_none)


def test_FORMULA_201():
    V("today is None", E_today_none)


def test_FORMULA_202():
    B("db('t','a') is None", "read_unknown", make_env(reader=RU))


def test_FORMULA_203():
    B("len(db_all('t')) == 0", "read_unknown", make_env(reader=RU))


@pytest.mark.parametrize("expr", ["shown('t','a') is None",
                                  "len(shown_all('t')) == 0", "len(events()) == 0"])
def test_FORMULA_204(expr):
    B(expr, "read_unknown", make_env(reader=RU))


@pytest.mark.parametrize("expr", [
    "db('t','a') is not None", "exists(db('t','a'))", "not exists(db('t','a'))",
    "db('t','a').get('f') is None", "len(db_all('t')) > 0"])
def test_FORMULA_204b(expr):
    B(expr, "read_unknown", make_env(reader=RU))


def test_FORMULA_205():
    V("False and db('t','a') is None", make_env(reader=RU), False)


def test_FORMULA_206():
    V("1 == 1", make_env(reader=RU))


def test_FORMULA_207():
    B("limit == 5", "unbound_name", E_nonames)


@pytest.mark.parametrize("expr", [
    "db('t','a')['n'] == 3", "len(db_all('t')) == 2", "shown('t','a')['k'] == 1",
    "len(shown_all('t')) == 2", "len(events(tool='book', ok=True)) == 1",
    "len(events()) == 0"])
def test_FORMULA_208(expr):
    V(expr)


# ---- 209-238 helpers
def test_FORMULA_209():
    h = counting(lambda a: a)
    B("h1(db('t','zz')) == 1", "helper_none_arg", henv(h))
    assert h.n == 0


def test_FORMULA_210():
    h = counting(lambda a: a)
    B("h1(None) == 1", "helper_none_arg", henv(h))
    assert h.n == 0


@pytest.mark.parametrize("expr", ["h2(1, None) == 1", "h2(None, 1) == 1"])
def test_FORMULA_211(expr):
    B(expr, "helper_none_arg")


def test_FORMULA_212():
    B("h1(args.get('m')) == 1", "helper_none_arg")


@pytest.mark.parametrize("cid,expr", [
    ("213", "h1([1, None]) == 1"),
    ("214", "h1([[1, None]]) == 1"),
    ("215", "h1([r.get('zz') for r in db_all('t')]) == 1"),
])
def test_helper_none_in_list(cid, expr):
    h = counting(lambda a: a)
    B(expr, "helper_none_arg", henv(h))
    assert h.n == 0


def test_FORMULA_216():
    V("h1([1, 2]) == [1,2]")


def test_FORMULA_217():
    B("h1(1) == 1", "type_error", henv(raise_helper(ValueError("x"))))


@pytest.mark.parametrize("exc", [KeyError("k"), ZeroDivisionError(), RuntimeError("r"),
                                 HelperError("x", kind="raised")])
def test_FORMULA_218(exc):
    B("h1(1) == 1", "type_error", henv(raise_helper(exc)))


@pytest.mark.parametrize("kind", ["unknown", "arg_count", "not_runnable"])
def test_FORMULA_219(kind):
    B("h1(1) == 1", "type_error", henv(raise_helper(HelperError("x", kind=kind))))


@pytest.mark.parametrize("cid,kind,want", [
    ("220", "none_arg", "helper_none_arg"),
    ("221", "non_plain", "non_plain_result"),
    ("222", "non_finite", "non_finite"),
])
def test_helper_error_map(cid, kind, want):
    B("h1(1) == 1", want, henv(raise_helper(HelperError("x", kind=kind))))


def test_FORMULA_223():
    B("h1(1) > 0", "non_finite", henv(ret_helper(float("nan"))))


@pytest.mark.parametrize("v", [float("inf"), float("-inf")])
def test_FORMULA_224(v):
    B("h1(1) > 0", "non_finite", henv(ret_helper(v)))


@pytest.mark.parametrize("v", [[1, float("nan")], {"a": [float("inf")]}])
def test_FORMULA_225(v):
    B("h1(1) is None", "non_finite", henv(ret_helper(v)))


@pytest.mark.parametrize("cid,v", [
    ("226", {1, 2}), ("227", (1, 2)), ("228", __import__("datetime").datetime(2025, 1, 1)),
    ("229", object()), ("230", [1, {2}])])
def test_non_plain(cid, v):
    B("h1(1) is None", "non_plain_result", henv(ret_helper(v)))


@pytest.mark.parametrize("v", [1, 1.5, "a", True, None, [1, "a", None], {"k": [1]}])
def test_FORMULA_231(v):
    V("h1(1) is None", henv(ret_helper(v)), v is None)


def test_FORMULA_232():
    V("h1(True)", henv(ret_helper(True)))


def test_FORMULA_233():
    V("h1(False)", henv(ret_helper(False)), False)


@pytest.mark.parametrize("expr", ["h1(True) and h1(True)", "not h1(False)"])
def test_FORMULA_234(expr):
    env = henv(lambda a: a)
    V(expr, env)


def test_FORMULA_235():
    B("h1(5)", "not_bool", henv(ret_helper(5)))


@pytest.mark.parametrize("v", ["ok", [True], None])
def test_FORMULA_236(v):
    B("h1(1)", "not_bool", henv(ret_helper(v)))


def test_FORMULA_237():
    V("h2(1, 2) == 3")


def test_FORMULA_238():
    V("h1(3) > 2")


# ---- 409-417
def test_FORMULA_409():
    r = FakeReader()
    V("db('t', args['k']) is None", make_env(reader=r))
    (m, a, k), = r.calls
    assert m == "db"
    got = dict(zip(("kind", "oid"), a))
    got.update(k)
    assert got == {"kind": "t", "oid": 7}
    r = FakeReader()
    V("len(events(tool='book', ok=True)) == 1", make_env(reader=r))
    (m, a, k), = r.calls
    assert m == "events" and (k.get("tool", a[0] if a else None)) == "book"
    assert k.get("ok", a[1] if len(a) > 1 else None) is True
    r = FakeReader()
    V("len(events('book')) == 0", make_env(reader=r))
    (m, a, k), = r.calls
    assert m == "events" and (k.get("tool", a[0] if a else None)) == "book"
    assert k.get("ok", a[1] if len(a) > 1 else None) is None


@pytest.mark.parametrize("expr", [
    "db('t','a') is None or True", "True and len(db_all('t')) == 0",
    "not (db('t','a') is None)", "any(r['p'] > 0 for r in db_all('t')) or True"])
def test_FORMULA_410(expr):
    B(expr, "read_unknown", make_env(reader=RU))


@pytest.mark.parametrize("expr", [
    "args.get('m').get('x') is None", "args.get('m')['x'] == 1", "(1).get('x') is None"])
def test_FORMULA_411(expr):
    r = evaluate(expr, E0)
    assert r.blocked is True and r.value is None and r.kind in BLOCK_KINDS


@pytest.mark.parametrize("expr,kind,val", [
    ("today < 1", "bad_operand", None),
    ("date('2025-01-02') < 'a'", "bad_operand", None),
    ("today == 'x'", None, False)])
def test_FORMULA_412(expr, kind, val):
    if kind:
        B(expr, kind)
    else:
        V(expr, E0, val)


@pytest.mark.parametrize("expr", ["1 < 1.5", "2.0 == 2", "1.5 + 1 == 2.5"])
def test_FORMULA_413(expr):
    V(expr)


def test_FORMULA_414():
    V("date('2025-01-02 10:00:00') > date('2025-01-02')")


def test_FORMULA_415():
    env = make_env(names={"limit": None, "gold_tier": "gold"})
    V("limit is None", env)
    B("limit > 1", "none_compare", env)


def test_FORMULA_417():
    r = evaluate("not " * 3000 + "True", E0)
    assert r.blocked is True or (r.value is True and r.kind is None)
