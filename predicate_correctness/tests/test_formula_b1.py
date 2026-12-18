"""B1 (council result, 2026-12-18): % // ** and min max abs round exists; a non-True/False result and a None record
into an O helper give the blocking value. B5: a None operand in == != in / not in is plain True/False. No LLM, no network.

Run from predicate_correctness/:  ~/venvs/tau-bench/bin/python -B -m unittest tests.test_formula_b1 -v
"""
import unittest

from tracker.facts import expr as L
from tracker.facts import fact_eval as F
from tests.test_expr_arith import Stub, run


def entry(expr, blocking=True, nonexistent=None):
    part = {"source": "database", "expr": expr, "if_nonexistent": nonexistent}
    return {"parts": {"p": part}, "combine": "p", "who": "agent", "blocking_value": blocking, "sources": []}


def fact(expr, args=None, rows=None, blocking=True, nonexistent=None):
    return F.evaluate(entry(expr, blocking, nonexistent), Stub(rows), args or {}, name="t")


class Operators(unittest.TestCase):
    def test_validate_ok(self):
        for e in ("7 % 3 == 1", "7 // 2 == 3", "2 ** 3 == 8", "-7 // 2 == -4", "min(1, 2) == 1", "max([1, 2]) == 2",
                  "abs(-3) == 3", "round(2.5) == 2", "round(2.567, 2) == 2.57", "exists(args)"):
            L.validate(e)
            F.validate_expr(e)

    def test_values(self):
        for e in ("7 % 3 == 1", "7 // 2 == 3", "2 ** 3 == 8", "-7 // 2 == -4", "-7 % 3 == 2", "2 ** -1 == 0.5",
                  "min(3, 1) == 1", "max(3, 1) == 3", "min([3, 1, 2]) == 1",
                  "max([3, 1, 2]) == 3", "abs(-3) == 3", "abs(2.5) == 2.5", "round(2.6) == 3", "round(2.567, 2) == 2.57",
                  "args['a'] % 4 == 2", "min([x for x in [5, 2]]) == 2"):
            r = run(e, {"a": 10})
            self.assertEqual((r["how"], r["value"]), ("value", True), e)

    def test_bad_operand_blocks(self):
        for e in ("args['a'] % 2 == 0", "args['a'] // 2 == 0", "args['a'] ** 2 == 0", "2 ** args['a'] == 0"):
            for a in (None, "12", [1], True):
                r = run(e, {"a": a})
                self.assertEqual((r["how"], r.get("problem")), ("problem", "type_error"), (e, a))

    def test_zero_and_complex_block(self):
        for e in ("1 % 0 == 0", "1 // 0 == 0", "1 % 0.0 == 0", "1.5 // 0 == 0", "0 ** -1 == 0", "(-8) ** 0.5 > 0",
                  "10.0 ** 400 > 0"):
            r = run(e)
            self.assertEqual((r["how"], r.get("problem")), ("problem", "type_error"), e)

    def test_functions_fail_closed(self):
        for e in ("min(None, 1) == 1", "max('a', 'b') == 'a'", "abs(None) == 1", "abs('x') == 1", "abs(True) == 1",
                  "round(None) == 1", "round('x') == 1", "round(1.5, None) == 1", "round(1.5, 1.5) == 1",
                  "min([]) == 1", "max([1, None]) == 1", "min(5) == 5", "min([1, 'a']) == 1", "max(True, 1) == 1"):
            r = run(e)
            self.assertEqual((r["how"], r.get("problem")), ("problem", "type_error"), e)

    def test_arity_rejected(self):
        for e in ("min() == 1", "abs(1, 2) == 1", "round(1, 2, 3) == 1", "exists() == True", "exists(1, 2)"):
            with self.assertRaises(L.LookupFormatError, msg=e):
                L.validate(e)

    def test_exists(self):
        rows = {("order", "o1"): {"n": 1}}
        for e, want in (("exists(db('order', 'o1'))", True), ("exists(db('order', 'zz'))", False),
                        ("exists(args.get('k'))", True), ("exists(None)", False), ("not exists(db('order', 'zz'))", True),
                        ("exists(db('order', 'o1').get('k'))", False)):
            r = run(e, {"k": 1}, rows)
            self.assertEqual((r["how"], r["value"]), ("value", want), e)

    def test_names_reserved(self):
        for n in ("min", "max", "abs", "round", "exists"):
            self.assertIn(n, L.FUNCTIONS)
        with self.assertRaises(L.LookupFormatError):
            L.validate("[min for min in [1]][0] == 1")


class NoneInComparison(unittest.TestCase):
    """B5 (user, 2026-12-18): a None operand in == != in / not in is plain True/False again. Field names come from the
    database and are checked at build time (ontology.field_problems), so None there means the field is truly absent."""
    ROWS = {("order", "o1"): {"status": "gold", "k": None, "other": 1}}

    def test_missing_key_compares_as_plain_none(self):
        for blocking in (True, False):
            r = fact("db('order', 'o1').get('k') != 'gold'", rows=self.ROWS, blocking=blocking)
            self.assertEqual((r["how"], r["value"], r.get("problems")), ("combine", True, []))
            r = fact("db('order', 'o1').get('nope') == 'gold'", rows=self.ROWS, blocking=blocking)
            self.assertEqual((r["how"], r["value"], r.get("problems")), ("combine", False, []))

    def test_every_equality_form(self):
        for e, want in (("args.get('z') == 1", False), ("args.get('z') != 1", True), ("1 == args.get('z')", False),
                        ("1 != args.get('z')", True), ("args.get('z') in [1, 2]", False),
                        ("args.get('z') not in [1, 2]", True), ("args.get('z') == None", True),
                        ("1 < 2 != args.get('z')", True), ("[x for x in [1] if args.get('z') != 'q'] == [1]", True)):
            r = run(e, {})
            self.assertEqual((r["how"], r["value"]), ("value", want), e)

    def test_none_inside_a_list_is_fine(self):
        for e, want in (("'a' in [None, 'a']", True), ("[None] == [None]", True), ("'b' not in [None, 'a']", True)):
            r = run(e)
            self.assertEqual((r["how"], r["value"]), ("value", want), e)

    def test_explicit_absence_tests_stay_plain(self):
        for e, want in (("args.get('z') is None", True), ("args.get('z') is not None", False),
                        ("exists(args.get('z'))", False), ("args.get('z', 'd') != 'gold'", True),
                        ("args.get('z') is None or args.get('z') != 'gold'", True),
                        ("args.get('a') == 1", True), ("args.get('a') != 'x'", True)):
            r = run(e, {"a": 1})
            self.assertEqual((r["how"], r["value"]), ("value", want), e)

    def test_none_in_an_order_comparison_still_blocks(self):
        r = run("args.get('z') < 1", {})
        self.assertEqual((r["how"], r.get("problem")), ("problem", "type_error"))

    def test_missing_record_path_unchanged(self):
        r = run("db('order', 'zz').get('k') != 'gold'")
        self.assertEqual(r["how"], "nonexistent")


class NonBooleanResult(unittest.TestCase):
    ROWS = {("order", "o1"): {"n": 5}}

    def test_none_result_is_blocking_value(self):
        e = "db('order', 'zz') and db('order', 'zz')['n'] > 1"
        for blocking in (True, False):
            r = fact(e, blocking=blocking)
            self.assertEqual((r["how"], r["value"]), ("blocking_value", blocking))
            self.assertEqual(r["problems"][0]["kind"], "not_boolean")

    def test_other_non_bool_results(self):
        for e in ("1 + 1", "args", "'x'", "[True]", "db('order', 'o1')", "db('order', 'o1')['n']", "None"):
            r = fact(e, rows=self.ROWS, blocking=False)
            self.assertEqual((r["how"], r["value"]), ("blocking_value", False), e)
            self.assertEqual(r["problems"][0]["kind"], "not_boolean", e)

    def test_part_level(self):
        r = run("1 + 1")
        self.assertEqual((r["how"], r["problem"], r["value"]), ("problem", "not_boolean", None))

    def test_true_false_unchanged(self):
        self.assertIs(run("1 < 2")["value"], True)
        self.assertIs(run("1 > 2")["value"], False)
        self.assertEqual(run("db('order', 'o1') and db('order', 'o1')['n'] > 1", rows=self.ROWS)["value"], True)


class NoneIntoHelper(unittest.TestCase):
    def setUp(self):
        self.calls = []

        def helper(x):
            self.calls.append(x)
            return True

        def wrap(ctx, *a):
            return helper(*a)
        self.scope = F.HelperScope({"oh": F.Helper("oh", wrap, 1, 2, (), "arguments", "")})

    def run_fact(self, expr, rows=None, blocking=True, nonexistent=None, args=None):
        with F.scoped(self.scope):
            return fact(expr, args, rows, blocking, nonexistent)

    def test_none_record_blocks_and_helper_not_run(self):
        for blocking in (True, False):
            r = self.run_fact("oh(db('order', 'zz'))", blocking=blocking, nonexistent=blocking)
            self.assertEqual((r["how"], r["value"]), ("combine", blocking))
            self.assertEqual(r["parts"]["p"]["how"], "nonexistent")
            self.assertEqual(self.calls, [])

    def test_none_second_argument_and_nested(self):
        r = self.run_fact("oh(1, db('order', 'zz'))", nonexistent=True)
        self.assertEqual(r["parts"]["p"]["how"], "nonexistent")
        r = self.run_fact("oh(args.get('z', None)) and True", nonexistent=True, args={})
        self.assertEqual(r["parts"]["p"]["how"], "nonexistent")
        self.assertEqual(self.calls, [])

    def test_real_record_runs(self):
        r = self.run_fact("oh(db('order', 'o1'))", rows={("order", "o1"): {"n": 1}})
        self.assertEqual((r["how"], r["value"]), ("combine", True))
        self.assertEqual(self.calls, [{"n": 1}])

    def test_registered_v4_helpers_unchanged(self):
        seen = []

        def v4(ctx, x):
            seen.append(x)
            return True
        F.register_name("b1_probe_v4", v4, 1, 1, source="arguments")
        try:
            r = fact("b1_probe_v4(db('order', 'zz'))")
        finally:
            F.unregister_name("b1_probe_v4")
        self.assertEqual(seen, [None])
        self.assertEqual(r["value"], True)


if __name__ == "__main__":
    unittest.main()
