"""Rejection tests for helper holes (F1 follow-ups a-f). Helper static check and loader: tracker/extract/helpers.py."""
import unittest

from tracker.extract import helpers as H
from tracker.extract import ontology as O
from tests.test_extract_ontology import item, problems, with_helper


def src(body: str, head: str = "") -> str:
    return head + "def f(x):\n" + "\n".join("    " + ln for ln in body.splitlines()) + "\n"


class HelperHoles(unittest.TestCase):
    def rejected(self, code):
        p = H.check("f", ["x"], code)
        self.assertTrue(p, code)

    def test_a_load_error_is_a_problem(self):
        for code in ("from datetime import nope\n\ndef f(x):\n    return x\n",
                     "def f(x: 1/0):\n    return x\n"):
            q = H.load_problems("f", ["x"], code)
            self.assertTrue(q, code)
            d = with_helper(name="f", params=("x",), python=code)
            self.assertTrue(problems(d), code)          # validate does not raise
        with self.assertRaises(H.HelperError):
            H.compile_helper("f", ["x"], "from datetime import nope\n\ndef f(x):\n    return x\n")

    def test_b_v4_name_clash_without_register_all(self):
        import subprocess, sys, os
        code = ("from tests.test_extract_ontology import with_helper, problems\n"
                "d = with_helper(name='user_typed', params=('x',), python='def user_typed(x):\\n    return x\\n')\n"
                "assert any('registered v4 helper' in x for x in problems(d)), problems(d)\n")
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                           cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_c_frame_attributes(self):
        for a in ("gi_frame", "f_back", "f_globals", "f_locals", "tb_frame", "co_code", "func_globals", "cr_frame"):
            self.rejected(src(f"return x.{a}"))

    def test_d_clock_and_random(self):
        for body in ("return datetime.now()", "return datetime.utcnow()", "return datetime.today()",
                     "return date.today()", "return datetime.datetime.now()"):
            self.rejected(src(body, "from datetime import datetime, date\n"))
        self.rejected(src("return random.random()", "import random\n"))
        self.rejected(src("import time\nreturn time.time()"))

    def test_e_common_exceptions_allowed(self):
        code = src("try:\n    return 1 / x\nexcept ZeroDivisionError:\n    return 0\nexcept (OverflowError, AttributeError, "
                   "KeyError, IndexError, TypeError):\n    return 1\nexcept Exception:\n    raise ValueError('x')")
        self.assertEqual(H.check("f", ["x"], code), [])
        fn = H.compile_helper("f", ["x"], code)
        self.assertEqual(fn(0), 0)

    def test_f_derived_from_helper_rejected(self):
        d = with_helper()
        item(d, "user_approved_fare_increase")["derived_from"].append("hours_between")
        self.assertTrue(any("derived_from names helper" in x for x in problems(d)))

    # ---- p11a finding 3 and 4 follow-ups
    def call(self, code, *args):
        return H.wrap("f", H.compile_helper("f", ["x"], code))(None, *args)

    def test_g_lazy_result_error_is_type_error(self):
        for body in ("return map(int, x)", "return (int(v) for v in x)", "return filter(None, map(int, x))"):
            with self.assertRaises(TypeError, msg=body):
                self.call(src(body), ["a"])

    def test_h_lazy_result_becomes_list(self):
        self.assertEqual(self.call(src("return map(int, x)"), ["1", "2"]), [1, 2])
        self.assertEqual(self.call(src("return range(3)"), 0), [0, 1, 2])

    def test_i_non_plain_result_rejected(self):
        with self.assertRaises(TypeError):
            self.call(src("return set(x)"), [1])
        with self.assertRaises(TypeError):
            self.call(src("return [map(int, x)]"), ["1"])
        self.assertEqual(self.call(src("return {'a': [1, (2.5, None, 'z', True)]}"), 0), {"a": [1, (2.5, None, "z", True)]})

    def test_j_power_rejected(self):
        for body in ("return 10**10**9", "return x ** 2", "x **= 2\nreturn x"):
            self.rejected(src(body))

    def test_k_big_literal_rejected(self):
        self.rejected(src("return 1000001"))
        self.rejected(src("return -10000000"))
        self.assertEqual(H.check("f", ["x"], src("return 1000000")), [])

    def test_l_big_range_rejected(self):
        self.rejected(src("for i in range(1000000000):\n    pass\nreturn x"))
        self.rejected(src("for i in range(1000 * 1000 * 1000):\n    pass\nreturn x"))
        self.assertEqual(H.check("f", ["x"], src("for i in range(10):\n    pass\nreturn x")), [])

    def test_m_while_still_rejected(self):
        self.rejected(src("while True:\n    pass"))


if __name__ == "__main__":
    unittest.main()
