"""Session C part 7, conv 19#7: an integer code item (free_baggage_allowance) is read as a bare name
inside a comparison. fact_eval runs the item's expr through formula.evaluate, which only accepts bool.
Seam: formula.evaluate(expr, env, allow_value=True) returns the non-bool value; default stays bool-only."""
from __future__ import annotations

from g2_fakes import E0
from v5.formula import evaluate


def test_integer_expr_refused_by_default():
    r = evaluate("1 + 1", E0)
    assert r.blocked is True and r.kind == "not_bool"


def test_s7_19_7_integer_helper_allowed_when_value_ok():
    r = evaluate("sum(t for t in [1, 2]) * 2", E0, allow_value=True)
    assert r.blocked is False and r.value == 6 and type(r.value) is int
