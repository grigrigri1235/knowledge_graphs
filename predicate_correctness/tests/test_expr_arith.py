"""Tests for + - * / and unary minus in the expression language (tracker/facts/expr.py). No LLM, no network.

Run from predicate_correctness/:  ~/venvs/tau-bench/bin/python -B -m unittest tests.test_expr_arith -v
"""
import unittest

from tracker.facts import expr as L
from tracker.facts import fact_eval as F


class Stub:
    """Just enough of a State for the evaluator: db_get reads a dict; pending holds the call's args."""
    domain = "retail"
    today = None
    pending = None
    _kinds = {"order": 1}
    reads = []

    def __init__(self, rows=None):
        self.rows = rows or {}

    def db_get(self, kind, oid):
        return self.rows.get((kind, oid))


def run(expr, args=None, rows=None):
    """Evaluate one fact part through the real evaluator path; returns the part dict."""
    code, info = F.compile_expr(expr)
    entry = {"parts": {"p": {"source": "code"}}, "who": "agent"}
    return F._run_part("t", "p", entry, code, info, Stub(rows), F.wrap_args(args or {}), F._NO_ITEM,
                       None, None, lambda s: s)


class Parse(unittest.TestCase):
    def test_validate_ok(self):
        for e in ("1 + 2 > 2", "args['a'] - args['b'] > 100", "-args['a'] < 0", "(1 + 2) * 3 / 4 == 2.25",
                  "sum([1, 2]) - 1 == 2", "[-x for x in [1]][0] == -1"):
            L.validate(e)
            F.validate_expr(e)

    def test_other_operators_rejected(self):
        for e in ("1 @ 2 == 1", "1 & 1 == 1", "1 | 1 == 1", "1 ^ 1 == 0", "1 << 1 == 2", "~1 == 0", "+1 == 1",
                  "+args['a'] == 1"):
            with self.assertRaises(L.LookupFormatError, msg=e):
                L.validate(e)

    def test_helpers_still_resolve(self):
        info = F.validate_expr("db('order', 'o1')['fare'] - args['x'] > 0 and len([1]) == 1")
        self.assertEqual(info["kinds"], ["order"])
        with self.assertRaises(L.LookupFormatError):
            L.validate("ghost + 1 > 0")
        with self.assertRaises(L.LookupFormatError):
            L.validate("__arith('+', 1, 2) > 0")


class Eval(unittest.TestCase):
    def test_values(self):
        for e, want in (("1 + 2 == 3", True), ("5 - 7 == -2", True), ("2 * 3.5 == 7", True), ("7 / 2 == 3.5", True),
                        ("-(2 + 3) == -5", True), ("--3 == 3", True), ("1 + 2 * 3 == 7", True),
                        ("2 - -3 == 5", True)):
            r = run(e)
            self.assertEqual((r["how"], r["value"]), ("value", want), e)

    def test_none_operand(self):
        r = run("args['a'] + 1 > 0", {"a": None})
        self.assertEqual((r["how"], r["problem"]), ("problem", "type_error"))
        r = run("-args['a'] < 0", {"a": None})
        self.assertEqual(r["problem"], "type_error")

    def test_wrong_type(self):
        for a in ("12", [1], True):
            r = run("args['a'] - 1 > 0", {"a": a})
            self.assertEqual(r.get("problem"), "type_error", repr(a))
        self.assertEqual(run("'a' + 'b' == 'ab'")["problem"], "type_error")
        self.assertEqual(run("[1] + [2] == [1, 2]")["problem"], "type_error")

    def test_unary_minus_on_non_number(self):
        for e in ("-True < 0", "-'a' < 0", "-None < 0", "-[1] < 0", "-(not True) < 0"):
            r = run(e)
            self.assertEqual((r["how"], r.get("problem")), ("problem", "type_error"), e)
        self.assertEqual(run("-2.5 < 0")["value"], True)
        self.assertEqual(run("[1, 2][-1] == 2")["value"], True)

    def test_division_by_zero(self):
        r = run("args['a'] / args['b'] > 1", {"a": 1, "b": 0})
        self.assertEqual((r["how"], r["problem"]), ("problem", "type_error"))
        self.assertIn("division by zero", r["detail"])
        self.assertEqual(run("1 / 0.0 > 1")["problem"], "type_error")

    def test_nested_with_comparison(self):
        rows = {("order", "o1"): {"price": 150, "fee": 20}}
        r = run("db('order', args['id'])['price'] - db('order', args['id'])['fee'] > 100", {"id": "o1"}, rows)
        self.assertEqual((r["how"], r["value"]), ("value", True))
        r = run("args['a'] - args['b'] > 100", {"a": 150, "b": 60})
        self.assertIs(r["value"], False)

    def test_missing_object_and_arg_unchanged(self):
        r = run("db('order', 'zz')['price'] - 1 > 0")
        self.assertEqual(r["how"], "nonexistent")
        r = run("args['nope'] - 1 > 0")
        self.assertEqual(r.get("problem"), "missing_argument")

    def test_negative_index_unchanged(self):
        self.assertIs(run("[1, 2, 3][-1] == 3")["value"], True)

    def test_arith_unit(self):
        self.assertEqual(L.arith("neg", 3), -3)
        with self.assertRaises(TypeError):
            L.arith("+", 1, None)
        with self.assertRaises(TypeError):
            L.arith("/", 1, 0)


if __name__ == "__main__":
    unittest.main()
