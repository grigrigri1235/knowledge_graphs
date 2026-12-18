"""B3: the Stage 1 prompt's language section is generated from the checker (tracker/extract/language_spec.py).
No LLM, no network.

Run from predicate_correctness/:  ~/venvs/tau-bench/bin/python -B -m unittest tests.test_language_spec -v
"""
import ast
import unittest
from pathlib import Path

from tests.test_expr_arith import Stub
from tracker.extract import helpers as H
from tracker.extract import language_spec as LS
from tracker.facts import expr as L
from tracker.facts import fact_eval as F

PROMPT = Path(__file__).resolve().parent.parent / "tracker" / "extract" / "prompts" / "stage1.md"


class EmptyDb(Stub):
    """A state with no data at all."""

    def db_all(self, kind):
        return []

    def events_where(self, tool=None, ok=None):
        return []


def run(expr, args):
    code, info = F.compile_expr(expr)
    entry = {"parts": {"p": {"source": "code"}}, "who": "agent"}
    return F._run_part("t", "p", entry, code, info, EmptyDb(), F.wrap_args(args), F._NO_ITEM, None, None, lambda s: s)


def prompt_block():
    text = PROMPT.read_text(encoding="utf-8")
    i, j = text.index(LS.BEGIN), text.index(LS.END) + len(LS.END)
    return text[i:j]


class PromptMatchesGenerator(unittest.TestCase):
    def test_block_in_stage1_md_is_the_generator_output(self):
        self.assertEqual(prompt_block(), LS.block(), "regenerate: python -m tracker.extract.language_spec")

    def test_markers_once(self):
        text = PROMPT.read_text(encoding="utf-8")
        self.assertEqual((text.count(LS.BEGIN), text.count(LS.END)), (1, 1))

    def test_old_hand_written_line_is_gone(self):
        text = PROMPT.read_text(encoding="utf-8")
        self.assertNotIn("`expr` is in the expression language", text)
        self.assertNotIn("A part that fails a check is dropped", text)

    def test_the_plain_words_are_there(self):
        sec = LS.generate()
        for want in ("is not Python", "always-block stub", "not dropped", "x['k']", "the value that stops the step",
                     "no guard code", "exists(x)", "x is None", "only when the policy", "Helper items",
                     "pure Python", "(see Helper items)"):
            self.assertIn(want, sec)

    def test_generic(self):
        for w in ("airline", "retail", "flight", "reservation", "booking"):
            self.assertNotIn(w, LS.generate().lower())


class FromTheChecker(unittest.TestCase):
    def test_every_function_is_listed_with_a_note(self):
        sec = LS.generate()
        for name, (lo, hi, kws) in L.FUNCTIONS.items():
            self.assertIn(f"`{name}`", sec)
            self.assertIn(name, LS.FUNCTION_NOTES, f"add a one-line note for {name} in language_spec.FUNCTION_NOTES")
            for k in kws:
                self.assertIn(k, sec)

    def test_values_and_operators_are_listed(self):
        sec = LS.generate()
        for v in L.VALUES:
            self.assertIn(f"`{v}`", sec)
        for group in LS.operator_symbols().values():
            for sym in group:
                self.assertIn(f"`{sym}`", sec)
        self.assertEqual(set(LS.operator_symbols()["arithmetic"]), {"+", "-", "*", "/", "%", "//", "**"})

    def test_refused_operators_are_refused(self):
        for e in LS.REFUSED_OPERATORS:
            with self.assertRaises(L.LookupFormatError, msg=e):
                L.validate(e)

    def test_every_syntax_kind_has_a_sample(self):
        # kinds left out of the prompt on purpose (noise); the checker must refuse them
        left_out = {"FormattedValue": "f'{args}'", "Await": "await args", "Yield": "(yield)",
                    "YieldFrom": "(yield from args)"}
        missing = {c.__name__ for c in ast.expr.__subclasses__()} - set(LS.NODE_SAMPLES) - set(left_out)
        self.assertEqual(missing, set())
        for name, e in left_out.items():
            with self.assertRaises(L.LookupFormatError, msg=name):
                L.validate(e)

    def test_forms_come_from_the_validator(self):
        ok, bad = LS.accepted_forms()
        for label in ("list comprehension", "a name", "x[key], x[index], x[-1]"):
            self.assertIn(label, ok)
        for label in ("dict display {}", "a if c else b", "attribute access x.name", "lambda"):
            self.assertIn(label, bad)
        self.assertEqual(len(ok) + len(bad), len(LS.NODE_SAMPLES))


class Examples(unittest.TestCase):
    def test_good_examples_validate_and_give_true_or_false(self):
        for e, args, _what in LS.GOOD_EXAMPLES:
            L.validate(e)
            F.validate_expr(e)
            r = run(e, args)
            self.assertEqual(r["how"], "value", (e, r))
            self.assertIn(r["value"], (True, False), e)

    def test_banned_habits_are_rejected_and_shown_with_the_reason(self):
        sec = LS.generate()
        for e, _instead in LS.BANNED_HABITS:
            with self.assertRaises(L.LookupFormatError, msg=e):
                L.validate(e)
            with self.assertRaises(L.LookupFormatError, msg=e):
                F.validate_expr(e)
            self.assertIn(f"`{e}`: {LS._reason(e)}", sec)

    def test_banned_habits_cover_the_named_ones(self):
        exprs = " ".join(e for e, _ in LS.BANNED_HABITS)
        for frag in ("{}", " if ", "args.name"):
            self.assertIn(frag, exprs)

    def test_discouraged_habits_are_legal(self):
        for e in LS.DISCOURAGED:
            L.validate(e)
            self.assertIn(f"`{e}`", LS.generate())

    def test_none_compares_plain_and_fields_must_be_real(self):
        sec = LS.generate()
        for want in ("Field names must be real", "a field of that type in O", "always-block stub",
                     "x.get('m') != 'gold'` is True when `m` is absent", "plain None",
                     "never fails"):
            self.assertIn(want, sec)
        self.assertNotIn("with a None operand", sec)
        # the claims are true of the engine
        for e, want in (("args.get('m') != 'gold'", True), ("args.get('m') == 'gold'", False)):
            r = run(e, {})
            self.assertEqual((r["how"], r["value"]), ("value", want), e)
        r = run("args.get('m') > 1", {})
        self.assertEqual(r.get("problem"), "type_error")

    def test_missing_field_read_directly_blocks(self):
        r = run("args['k'] > 5", {})
        self.assertNotEqual(r["how"], "value")


class HelperLimits(unittest.TestCase):
    def test_every_limit_is_in_the_section(self):
        sec = LS.generate()
        for n in (H.MAX_CHARS, H.MAX_LINES, H.MAX_NODES):
            self.assertIn(str(n), sec)
        for m in H.ALLOWED_MODULES:
            self.assertIn(f"`{m}`", sec)
        for b in H.SAFE_BUILTINS:
            self.assertIn(b, sec)
        for n in H.DENY_NAMES:
            self.assertIn(f"`{n}`", sec)
        for p in H.DENY_ATTR_PREFIXES:
            self.assertIn(f"`{p}`", sec)
        for what in H.BAD_NODES.values():
            self.assertIn(what, sec)

    def test_limits_follow_the_constants(self):
        old = H.MAX_LINES
        try:
            H.MAX_LINES = 7
            self.assertIn("At most 7 lines", LS.generate())
        finally:
            H.MAX_LINES = old

    def test_banned_helper_sources_fail_the_check(self):
        for why, params, src in LS.HELPER_BANNED:
            self.assertTrue(H.check("h", params, src), why)

    def test_a_good_helper_passes(self):
        name, params, src = LS.CHECK_HELPER_GOOD
        self.assertEqual(H.check(name, params, src), [])


if __name__ == "__main__":
    unittest.main()
