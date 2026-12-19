"""formula.evaluate: arithmetic, numbers, functions, logic. Cases FORMULA-239..349."""
from __future__ import annotations

import pytest

from g2_fakes import E0, FakeReader, make_env
from v5.formula import evaluate


def _blocked(expr, kind, env=None):
    r = evaluate(expr, env if env is not None else E0)
    assert r.blocked is True
    assert r.value is None
    assert r.kind == kind
    assert isinstance(r.detail, str)


def _value(expr, value, env=None):
    r = evaluate(expr, env if env is not None else E0)
    assert r.blocked is False
    assert r.kind is None
    assert r.value is value


def _p(rows):
    return [pytest.param(e, k, id=i) for i, e, k in rows]


# ---- 3a. arithmetic and numbers -------------------------------------------
BLOCK_A = _p([
    ("F239", "None + 1 == 1", "bad_operand"),
    ("F240", "1 - None == 1", "bad_operand"),
    ("F241", "'a' + 'b' == 'ab'", "bad_operand"),
    ("F242", "[1] + [2] == [1,2]", "bad_operand"),
    ("F243", "db('t','a') * 2 == 1", "bad_operand"),
    ("F244", "'a' * 2 == 'aa'", "bad_operand"),
    ("F245", "'%d' % 5 == '5'", "bad_operand"),
    ("F246", "True + 1 == 2", "bad_operand"),
    ("F247", "2 * False == 0", "bad_operand"),
    ("F248", "True // 1 == 1", "bad_operand"),
    ("F249", "db('t','bl')['n'] + 1 == 2", "bad_operand"),
    ("F250", "-'a' == 1", "bad_operand"),
    ("F251", "-None == 1", "bad_operand"),
    ("F252", "-True == 1", "bad_operand"),
    ("F253", "-[1] == 1", "bad_operand"),
    ("F259", "1 / 0 == 1", "zero_division"),
    ("F260", "1 % 0 == 1", "zero_division"),
    ("F261", "1 // 0 == 1", "zero_division"),
    ("F262", "1 / 0.0 == 1", "zero_division"),
    ("F263", "0 ** -1 == 1", "zero_division"),
    ("F264", "0.0 ** -1 == 1", "zero_division"),
    ("F265", "10 ** 400 / 3 > 1", "overflow"),
    ("F266", "2.0 ** 10000 > 1", "overflow"),
    ("F267", "1e308 * 10 > 1", "non_finite"),
    ("F268", "db('t','big')['f'] * 10 > 1", "non_finite"),
    ("F269", "(-8) ** 0.5 > 0", "complex_result"),
    ("F271a", "1", "not_bool"),
    ("F271b", "0", "not_bool"),
    ("F271c", "'x'", "not_bool"),
    ("F271d", "None", "not_bool"),
    ("F271e", "[True]", "not_bool"),
    ("F271f", "10 ** 400", "not_bool"),
    ("F272", "db('t','nan')['f'] + 1 > 0", "non_finite"),
    ("F273a", "min(db('t','nan')['f'], 1) == 1", "non_finite"),
    ("F273b", "abs(db('t','nan')['f']) > 0", "non_finite"),
    ("F273c", "round(db('t','nan')['f']) == 1", "non_finite"),
    ("F273d", "max([1, db('t','inf')['f']]) > 0", "non_finite"),
    ("F274a", "db('t','inf')['f'] - 1 > 0", "non_finite"),
    ("F274b", "-db('t','inf')['f'] < 0", "non_finite"),
    ("F275a", "sum([db('t','nan')['f']]) > 0", "non_finite"),
    ("F275b", "db('t','nan')['f'] == 1", "non_finite"),
    ("F276", "db('t','nan')['f'] in [1]", "non_finite"),
])


@pytest.mark.parametrize("expr,kind", BLOCK_A)
def test_arith_blocked(expr, kind):
    _blocked(expr, kind)


VAL_A = [pytest.param(e, v, id=i) for i, e, v in [
    ("F254", "-3 < 0", True),
    ("F255", "7 % 4 == 3", True),
    ("F256", "7 // 2 == 3", True),
    ("F257", "2 ** 3 == 8", True),
    ("F258", "1 / 4 == 0.25", True),
    ("F270", "10 ** 400 > 5", True),
]]


@pytest.mark.parametrize("expr,val", VAL_A)
def test_arith_value(expr, val):
    _value(expr, val)


# ---- 3b. functions ---------------------------------------------------------
BLOCK_F = _p([
    ("F282", "min(1, True) == 1", "bad_argument"),
    ("F283", "max(None, 1) == 1", "bad_argument"),
    ("F284", "min('a','b') == 'a'", "bad_argument"),
    ("F285", "min([1,'a']) == 1", "bad_argument"),
    ("F286", "min([True]) == True", "bad_argument"),
    ("F287", "min([]) == 1", "empty_sequence"),
    ("F288", "max([]) == 1", "empty_sequence"),
    ("F289", "max(r['p'] for r in db_all('user')) > 0", "empty_sequence"),
    ("F291", "abs('a') == 1", "bad_argument"),
    ("F292", "abs(None) == 1", "bad_argument"),
    ("F293", "abs(True) == 1", "bad_argument"),
    ("F297", "round('a') == 1", "bad_argument"),
    ("F298", "round(True) == 1", "bad_argument"),
    ("F299", "round(1.5, True) == 2", "bad_argument"),
    ("F300", "round(1.5, 1.5) == 1", "bad_argument"),
    ("F301", "round(1.5, None) == 2", "bad_argument"),
    ("F306", "sum([1, None]) == 1", "bad_argument"),
    ("F307", "sum(['a']) == 1", "bad_argument"),
    ("F308", "sum(None) == 1", "bad_argument"),
    ("F309", "sum(5) == 5", "bad_argument"),
    ("F310", "sum([[1]]) == 1", "bad_argument"),
    ("F314", "len(None) == 0", "bad_argument"),
    ("F315", "len(5) == 0", "bad_argument"),
    ("F316", "len(db('t','a')) == 3", "bad_argument"),
    ("F321", "any([1])", "not_bool"),
    ("F322", "all(['a'])", "not_bool"),
    ("F323", "any([None])", "not_bool"),
    ("F324", "any(None)", "bad_argument"),
    ("F325", "all(5)", "bad_argument"),
])


@pytest.mark.parametrize("expr,kind", BLOCK_F)
def test_func_blocked(expr, kind):
    _blocked(expr, kind)


VAL_F = [pytest.param(e, v, id=i) for i, e, v in [
    ("F277", "min(1, 2) == 1", True),
    ("F278", "max(0, 5) == 5", True),
    ("F279", "min([3, 1]) == 1", True),
    ("F280", "max(r['p'] for r in db_all('t')) > 0", True),
    ("F281", "max(r['p'] for r in db_all('t')) > 5", False),
    ("F290", "abs(-2) == 2", True),
    ("F294", "round(2.5) == 2", True),
    ("F295", "round(3.5) == 4", True),
    ("F296", "round(2.567, 2) == 2.57", True),
    ("F302", "sum([True, True, False]) == 2", True),
    ("F303", "sum([]) == 0", True),
    ("F304", "sum([1.5, 2]) == 3.5", True),
    ("F305", "sum(r['n'] for r in db_all('t')) == 3", True),
    ("F311", "len([1]) == 1", True),
    ("F312", "len('ab') == 2", True),
    ("F313", "len(()) == 0", True),
    ("F317", "any([])", False),
    ("F318", "all([])", True),
    ("F319", "any([True, False])", True),
    ("F320", "all([True, False])", False),
]]


@pytest.mark.parametrize("expr,val", VAL_F)
def test_func_value(expr, val):
    _value(expr, val)


# ---- 3c. logic -------------------------------------------------------------
BLOCK_L = _p([
    ("F326", "not 1", "not_bool"),
    ("F327", "not None", "not_bool"),
    ("F328", "not 'x'", "not_bool"),
    ("F329", "not []", "not_bool"),
    ("F331", "1 and True", "not_bool"),
    ("F332", "True and 1", "not_bool"),
    ("F333", "None or True", "not_bool"),
    ("F335", "False or None", "not_bool"),
    ("F338", "len([r for r in db_all('t') if r['n']]) == 1", "not_bool"),
    ("F343", "date('2025-01-03') - date('2025-01-02') == 1", "bad_operand"),
    ("F344", "today + 1 == 1", "bad_operand"),
    ("F345", "db('t','txt')['n'] + 1 > 2", "bad_operand"),
    ("F346", "db('t','nul')['n'] + 1 > 2", "bad_operand"),
])


@pytest.mark.parametrize("expr,kind", BLOCK_L)
def test_logic_blocked(expr, kind):
    _blocked(expr, kind)


VAL_L = [pytest.param(e, v, id=i) for i, e, v in [
    ("F330a", "not True", False),
    ("F330b", "not False", True),
    ("F334", "True or None", True),
    ("F336", "False and 1", False),
    ("F337", "True or 1", True),
    ("F339", "len([r for r in db_all('t') if r['p'] > 2]) == 1", True),
    ("F340", "True == 1", True),
    ("F341", "1 == 1.0", True),
    ("F342", "'1' == 1", False),
    ("F347", "db('t','a')['n'] + 1 > 3", True),
    ("F348", "[r['p'] for r in db_all('t')] == [2, 5]", True),
]]


@pytest.mark.parametrize("expr,val", VAL_L)
def test_logic_value(expr, val):
    _value(expr, val)


def test_F349_small_fixture_expression():
    env = make_env(
        args={"n": 0, "t": 3, "r": "r1"},
        reader=FakeReader(tables={("reservation", "r1"): {"p": [1, 2]}}),
        helpers={"h1": lambda a: a, "h2": lambda a, b: 2},
    )
    _value("args['n'] == max(0, args['t'] - len(db('reservation', args['r'])['p']) * h2(1, 1))",
           True, env)
