"""Unit tests for tracker.extract.draft (the Stage 1 draft: one chunk's rules and O additions). stdlib unittest
(+ jsonschema when installed), no LLM, no network.

The example drafts and the library O come from the spec (v5_architechture/rule_building/specs/draft_format.md), so the
spec's JSON stays valid.

Run from predicate_correctness/:  ~/venvs/tau-bench/bin/python -B -m unittest tests.test_extract_draft -v
"""
import copy
import json
import os
import re
import unittest

from tracker import env
from tracker.extract import draft as D
from tracker.extract import ontology as O

SPEC = os.path.join(os.path.dirname(env.ROOT), "v5_architechture", "rule_building", "specs", "draft_format.md")
SCHEMA = os.path.join(env.ROOT, "tracker", "extract", "draft_schema.json")
AIRLINE_O0 = os.path.join(env.ROOT, "data", "v5", "airline", "O0.json")


def spec_blocks() -> dict:
    with open(SPEC, encoding="utf-8") as f:
        text = f.read()
    return {m.group(1): json.loads(m.group(2)) for m in re.finditer(r"```json (\S+)\n(.*?)```", text, re.S)}


BLOCKS = spec_blocks()
CHUNK2 = {"id": "C2", "sentence_ids": ["S5", "S6", "S7", "S8", "S9", "S12"]}
CHUNK3 = {"id": "C3", "sentence_ids": ["S10", "S11"]}


def lib_o() -> O.Ontology:
    return O.from_dict(copy.deepcopy(BLOCKS["o-library"]))


def good() -> dict:
    return copy.deepcopy(BLOCKS["draft-library"])


def has(problems, text):
    return any(text in p for p in problems)


class SpecExamples(unittest.TestCase):
    def test_library_o_is_valid(self):
        self.assertEqual(O.validate(lib_o()), [])

    def test_good_draft(self):
        self.assertEqual(D.validate_draft(good(), lib_o(), CHUNK2, rules=[]), [])

    def test_round_trip(self):
        d = good()
        self.assertEqual(D.to_dict(D.from_dict(d)), d)

    def test_airline_example_on_real_o0(self):
        o = O.load(AIRLINE_O0)
        chunk = {"id": "C5", "sentence_ids": [f"S{n}" for n in range(41, 49)]}
        d = BLOCKS["draft-airline"]
        self.assertEqual(D.validate_draft(d, o, chunk, rules=[]), [])
        o2, rules = D.apply_draft(o, [], d)
        self.assertEqual(O.validate(o2), [])
        self.assertEqual([r.id for r in rules], ["C5.r1", "C5.r2"])

    def test_schema_accepts_examples(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema not installed")
        with open(SCHEMA, encoding="utf-8") as f:
            schema = json.load(f)
        for name in ("draft-library", "draft-airline", "draft-library-none"):
            d = {k: v for k, v in BLOCKS[name].items() if k != "chunk_id"}   # chunk_id is set by the runner
            jsonschema.validate(d, schema)
        bad = {k: v for k, v in BLOCKS["draft-library"].items() if k != "chunk_id"}
        bad["rules"][0]["extra"] = 1
        with self.assertRaises(jsonschema.ValidationError):
            jsonschema.validate(bad, schema)

    def test_condition_grammar_matches_rule_logic_parser(self):
        env.setup_imports("tgr")
        from repro_core import ltlf
        d = good()
        conds = [r["condition"] for r in d["rules"]]
        conds.append(D.exception_rewrite("under_renewal_limit", "staff_member", "TRUE"))
        conds.append("NOT (a_b AND c) OR d1")
        for c in conds:
            self.assertEqual(ltlf.syntax_errors(f"renew_loan IMPLIES ({c})"), [], c)
            D.condition_atoms(c)


class ProblemClasses(unittest.TestCase):
    """Every problem carries a class: wording / field (with its default) / structural."""

    def classes(self, d):
        return {(p.cls, p.fix) for p in D.validate_draft(d, lib_o(), CHUNK2, rules=[])}

    def test_wording(self):
        d = good()
        d["question_items"][0]["ask"] = "Member agrees"
        self.assertEqual({c for c, _ in self.classes(d)}, {"wording"})
        self.assertEqual(D.blocking(D.validate_draft(d, lib_o(), CHUNK2, rules=[])), [])
        D.apply_draft(lib_o(), [], dict(d, chunk_id="C2"))          # a wording problem does not stop apply_draft

    def test_field_defaults(self):
        for key, val, fix in (("speaker", "robot", ("set", "speaker", "user")),
                              ("on_unclear", "maybe", ("set", "on_unclear", "block")),
                              ("skip_value", True, ("clear_skip",))):
            d = good()
            d["question_items"][0][key] = val
            got = self.classes(d)
            self.assertIn(("field", fix), got, got)

    def test_bad_key_args_is_structural(self):
        d = good()
        d["question_items"][0]["key_args"] = ["nope__x"]
        got = self.classes(d)
        self.assertEqual({c for c, _ in got}, {"structural"})

    def test_placeholder_is_structural(self):
        d = good()
        d["question_items"][0]["default"] = "Answer for {the member}."
        self.assertEqual({c for c, _ in self.classes(d)}, {"structural"})

    def test_broken_stub_content_not_checked(self):
        d = good()
        q = d["question_items"][0]
        q.update(key_args=["nope__x"], speaker="robot", broken=True, broken_reason="x")
        self.assertEqual(D.validate_draft(d, lib_o(), CHUNK2, rules=[]), [])
        self.assertEqual(D.to_dict(D.from_dict(d))["question_items"][0]["broken"], True)


class Rules(unittest.TestCase):
    """One failing case per validation rule (spec, "Validation rules")."""

    def check(self, d, text, chunk=CHUNK2, rules=()):
        p = D.validate_draft(d, lib_o(), chunk, rules=list(rules))
        self.assertTrue(has(p, text), p)

    # 1 no rule here
    def test_no_rules_needs_reason(self):
        d = good()
        d["rules"] = []
        self.check(d, "no_rule_reason must give")

    def test_rules_with_reason(self):
        d = good()
        d["no_rule_reason"] = "nothing"
        self.check(d, "no_rule_reason must be null")

    # 2 sentences
    def test_sentence_outside_chunk(self):
        d = good()
        d["rules"][0]["sentences"] = ["S40"]
        self.check(d, "not in this chunk")

    def test_no_sentences(self):
        d = good()
        d["code_items"][0]["sentences"] = []
        self.check(d, "must cite at least one")

    def test_bad_sentence_id(self):
        d = good()
        d["subtypes"][0]["sentences"] = ["sentence 8"]
        self.check(d, "must look like S<n>")

    def test_chunk_id_mismatch(self):
        d = good()
        d["chunk_id"] = "C9"
        self.check(d, "is not the chunk's id")

    # 3 names
    def test_name_upper_case(self):
        d = good()
        d["code_items"][0]["name"] = "UnderLimit"
        d["rules"][0]["condition"] = "UnderLimit"
        self.check(d, "name must be lower case")

    def test_name_already_in_o(self):
        d = good()
        d["code_items"][0]["name"] = "loan__renewals"
        self.check(d, "name already in O")

    def test_name_is_tool(self):
        d = good()
        d["code_items"][0]["name"] = "get_loan"
        self.check(d, "name is a tool name")

    def test_name_twice(self):
        d = good()
        d["code_items"][1]["name"] = "under_renewal_limit"
        self.check(d, "name used twice in this draft")

    # 4 code items
    def test_bad_value_type(self):
        d = good()
        d["code_items"][0]["value_type"] = "bool"
        self.check(d, "value_type must be one of")

    def test_bad_expr(self):
        d = good()
        d["code_items"][0]["expr"] = "loan__renewals < limit_unknown"
        self.check(d, "unknown name")

    def test_derived_from_mismatch(self):
        d = good()
        d["code_items"][0]["derived_from"] = []
        self.check(d, "derived_from")

    def test_derived_from_is_a_field_warning_and_computed(self):
        d = good()
        d["code_items"][0]["derived_from"] = []
        pr = [x for x in D.validate_draft(d, lib_o(), CHUNK2, rules=[]) if "differs from the computed" in x]
        self.assertEqual([(x.cls, x.fix[:2]) for x in pr], [("field", ("set", "derived_from"))])
        o2, _ = D.apply_draft(lib_o(), [], d)
        self.assertTrue(o2.item(d["code_items"][0]["name"]).derived_from)

    # 5 question items
    def test_bad_speaker(self):
        d = good()
        d["question_items"][0]["speaker"] = "member"
        self.check(d, "speaker must be one of")

    def test_ask_not_question(self):
        d = good()
        d["question_items"][0]["ask"] = "The member agrees."
        self.check(d, "ending in '?'")

    def test_empty_no_list(self):
        d = good()
        d["question_items"][0]["no"] = []
        self.check(d, "no must be a non-empty list")

    def test_empty_yes_forms(self):
        d = good()
        d["question_items"][0]["yes_forms"] = [""]
        self.check(d, "yes_forms must be a non-empty list")

    def test_empty_default(self):
        d = good()
        d["question_items"][0]["default"] = " "
        self.check(d, "default must be a non-empty text")

    def test_too_many_key_args(self):
        d = good()
        d["question_items"][0]["key_args"] = ["renew_loan__new_due_date", "renew_loan__loan_id", "renew_loan__target"]
        self.check(d, "at most 2")

    def test_key_arg_not_an_arg(self):
        d = good()
        d["question_items"][0]["key_args"] = ["loan__renewals"]
        self.check(d, "must be a call_arg or target_id item")

    def test_key_args_two_tools(self):
        d = good()
        d["question_items"][0]["key_args"] = ["renew_loan__new_due_date", "open_loan__book_id"]
        self.check(d, "arguments of one tool")

    def test_bad_on_unclear(self):
        d = good()
        d["question_items"][0]["on_unclear"] = "maybe"
        self.check(d, "on_unclear must be one of")

    def test_skip_without_value(self):
        d = good()
        d["question_items"][0]["skip"] = "not under_renewal_limit"
        self.check(d, "skip_value must be true/false")

    def test_bad_skip_expr(self):
        d = good()
        d["question_items"][0]["skip"] = "nope_name"
        d["question_items"][0]["skip_value"] = False
        self.check(d, "unknown name")

    def test_second_equal_to_ask(self):
        d = good()
        q = d["question_items"][0]
        q["second"] = q["ask"]
        self.check(d, "second must differ")

    def test_second_is_required(self):           # F1a: O requires `second` on every non_code item
        d = good()
        d["question_items"][0]["second"] = None
        self.check(d, "second")
        del d["question_items"][0]["second"]
        self.check(d, "second")

    def test_empty_definition(self):
        d = good()
        d["question_items"][0]["definitions"] = [""]
        self.check(d, "definitions must be non-empty")

    def test_key_args_repeat(self):
        d = good()
        d["question_items"][0]["key_args"] = ["renew_loan__new_due_date", "renew_loan__new_due_date"]
        self.check(d, "key_args has repeats")

    def test_empty_second(self):
        d = good()
        d["question_items"][0]["second"] = " "
        self.check(d, "second (the shorter second wording) must be a non-empty text")

    def test_second_longer_than_question(self):      # O's check, reached through the merge
        d = good()
        d["question_items"][0]["second"] = "x" * 3000
        self.check(d, "second must be shorter than ask")

    def test_speaker_either_ok_both_refused(self):
        d = good()
        d["question_items"][0]["speaker"] = "either"
        self.assertEqual(D.validate_draft(d, lib_o(), CHUNK2, rules=[]), [])
        o2, _ = D.apply_draft(lib_o(), [], d)
        self.assertEqual(o2.item("member_agreed_new_due_date").quote_from, "either")
        d["question_items"][0]["speaker"] = "both"
        self.check(d, "speaker must be one of")

    def test_empty_skip(self):
        d = good()
        d["question_items"][0]["skip"] = ""
        d["question_items"][0]["skip_value"] = True
        self.check(d, "skip must be a code expression")

    # 6 subtypes
    def test_subtype_two_tests(self):
        d = good()
        d["subtypes"][0]["test_item"] = "member_agreed_new_due_date"
        self.check(d, "exactly one of test_expr / test_item")

    # 7 O after merge
    def test_subtype_bad_parent(self):
        d = good()
        d["subtypes"][0]["parent"] = "patron"
        self.check(d, "O after merge")

    def test_subtype_test_item_not_question(self):
        d = good()
        d["subtypes"][0]["test_expr"] = None
        d["subtypes"][0]["test_item"] = "under_renewal_limit"
        self.check(d, "O after merge")

    # 8 rules
    def test_rule_id_with_dot(self):
        d = good()
        d["rules"][1]["id"] = "C2.r2"
        self.check(d, "no '.'")

    def test_rule_id_twice(self):
        d = good()
        d["rules"][1]["id"] = "r1"
        self.check(d, "id used twice")

    def test_global_id_exists(self):
        d = good()
        prior = [{"id": "C2.r1", "action": "renew_loan", "condition": "TRUE", "sentences": ["S5"], "chunk_id": "C2"}]
        self.check(d, "already exists", rules=prior)

    def test_action_read_and_respond_allowed(self):
        o = lib_o()
        o.tools.append(O.Tool(name="respond", writes=False, kind="respond",
                              args=[O.Arg(path="text", value_type="string")]))
        for action in ("get_loan", "respond"):
            d = good()
            d["rules"] = [{"id": "r1", "action": action, "condition": "under_renewal_limit", "sentences": ["S5"],
                           "description": None, "exception_of": None, "exception_subtype": None}]
            self.assertEqual(D.validate_draft(d, o, CHUNK2, rules=[]), [], action)
        d["rules"][0]["action"] = "no_such_tool"
        self.assertTrue(has(D.validate_draft(d, o, CHUNK2, rules=[]), "must be a tool of O"))

    def test_binding_on_read_action(self):           # a question about renew_loan's arg cannot gate a read tool
        d = good()
        d["rules"][2]["action"] = "get_loan"
        self.check(d, "an argument of 'renew_loan', but the action is 'get_loan'")

    def test_binding_follows_key_args_only(self):    # key_args are no longer in derived_from; binding still sees them
        d = good()
        q = d["question_items"][0]
        self.assertEqual(q["key_args"], ["renew_loan__new_due_date"])
        d["rules"][2]["action"] = "open_loan"
        self.check(d, "'renew_loan__new_due_date', an argument of 'renew_loan'")
        # a question with no key_args is free to gate any action
        q["key_args"] = []
        d["rules"][2]["action"] = "open_loan"
        self.assertEqual(D.validate_draft(d, lib_o(), CHUNK2, rules=[]), [])

    def test_action_upper_case(self):
        o = lib_o()
        o.tools[1].name = "renewLoan"
        d = good()
        p = D.validate_draft(d, o, CHUNK2, rules=[])
        self.assertTrue(has(p, "must be lower case to be a rule-logic name") or has(p, "must be a tool of O"), p)
        for r in d["rules"]:
            r["action"] = "renewLoan"
        p = D.validate_draft(d, o, CHUNK2, rules=[])
        self.assertTrue(has(p, "must be lower case to be a rule-logic name"), p)

    def test_condition_syntax(self):
        d = good()
        d["rules"][0]["condition"] = "under_renewal_limit AND"
        self.check(d, "condition:")

    def test_condition_lower_case_operator(self):
        d = good()
        d["rules"][0]["condition"] = "under_renewal_limit and no_other_holds"
        self.check(d, "must be upper case")

    def test_condition_implies(self):
        d = good()
        d["rules"][0]["condition"] = "under_renewal_limit IMPLIES no_other_holds"
        self.check(d, "not allowed in a condition")

    def test_condition_comparison(self):
        d = good()
        d["rules"][0]["condition"] = "loan__renewals < 2"
        self.check(d, "unexpected character")

    def test_condition_unknown_name(self):
        d = good()
        d["rules"][0]["condition"] = "renewal_ok"
        self.check(d, "is not an O item or subtype")

    def test_condition_not_boolean(self):
        d = good()
        d["rules"][0]["condition"] = "loan__renewals"
        self.check(d, "not boolean")

    def test_exception_half_link(self):
        d = good()
        d["rules"][4]["exception_subtype"] = None
        self.check(d, "go together")

    def test_exception_unknown_parent(self):
        d = good()
        d["rules"][4]["exception_of"] = "r9"
        self.check(d, "is not an earlier rule")

    def test_exception_parent_later(self):
        d = good()
        d["rules"].insert(0, d["rules"].pop(4))
        self.check(d, "is not an earlier rule")

    def test_exception_unknown_subtype(self):
        d = good()
        d["rules"][4]["exception_subtype"] = "night_reader"
        self.check(d, "is not a subtype")

    def test_exception_other_action(self):
        d = good()
        d["rules"][4]["action"] = "open_loan"
        self.check(d, "parent has")

    def test_exception_chain(self):
        d = good()
        r6 = dict(d["rules"][4], id="r6", exception_of="r5")
        d["rules"].append(r6)
        self.check(d, "no chains")

    # 9 binding
    def test_binding_other_tool_argument(self):
        d = good()
        d["rules"][2]["action"] = "open_loan"
        self.check(d, "an argument of 'renew_loan', but the action is 'open_loan'")


class ArgsPerRule(unittest.TestCase):
    """A code item that reads args['k'] is checked per rule against the rule's own action (D2)."""

    def setUp(self):
        self.o = lib_o()

    def draft(self, actions):
        d = good()
        d["question_items"], d["rules"] = [], []
        d["code_items"] = [{"name": "loan_id_given", "expr": "args.get('loan_id') is not None",
                            "value_type": "boolean", "derived_from": [], "sentences": ["S5"], "about": None}]
        for n, a in enumerate(actions):
            d["rules"].append({"id": f"a{n}", "action": a, "condition": "loan_id_given", "sentences": ["S5"],
                               "description": None, "exception_of": None, "exception_subtype": None})
        return d

    def test_shared_code_item_passes_for_every_tool_with_the_arg(self):
        d = self.draft(["renew_loan", "get_loan"])          # both tools have loan_id
        self.assertEqual(D.validate_draft(d, self.o, CHUNK2, rules=[]), [])
        o2, rules = D.apply_draft(self.o, [], dict(d, chunk_id="C2"))
        self.assertEqual(len(rules), 2)

    def test_rule_on_tool_without_the_arg_gets_a_problem(self):
        d = self.draft(["renew_loan", "open_loan"])         # open_loan has no loan_id
        p = D.validate_draft(d, self.o, CHUNK2, rules=[])
        self.assertTrue(has(p, "rule 'a1': uses args['loan_id'] (in 'loan_id_given'), but the action 'open_loan' "
                               "has no such argument"), p)
        self.assertFalse(has([x for x in p if "'a0'" in x], "args["), p)
        self.assertEqual([x for x in D.blocking(p)], list(p))   # structural: the rule is dropped (failed-part policy)

    def test_derived_from_has_no_call_arg_items(self):
        d = self.draft(["renew_loan"])
        o2, _ = D.apply_draft(self.o, [], dict(d, chunk_id="C2"))
        self.assertEqual(o2.item("loan_id_given").derived_from, [])

    def test_reached_through_a_chain(self):
        d = self.draft(["open_loan"])
        d["code_items"].append({"name": "chained", "expr": "loan_id_given and loan__renewals < 2",
                                "value_type": "boolean", "derived_from": [], "sentences": ["S5"], "about": None})
        d["rules"][0]["condition"] = "chained"
        self.assertTrue(has(D.validate_draft(d, self.o, CHUNK2, rules=[]), "uses args['loan_id'] (in 'loan_id_given')"))

    def test_original_tool_name_and_nested_arg_path(self):
        o = O.from_dict(dict(O.to_dict(self.o)))
        o.tools[1].original = "renewLoan"
        o.tools[1].args.append(O.Arg(path="lines[].qty", value_type="number"))
        d = self.draft(["renewLoan"])
        d["code_items"][0]["expr"] = "args['lines'] is not None"
        self.assertEqual(D.validate_draft(d, o, CHUNK2, rules=[]), [])


class WrongTypes(unittest.TestCase):
    def test_never_raises(self):
        o = lib_o()
        for bad in (None, [], "text", 3, {"rules": "r1"}, {"rules": [None]}, {"rules": [{"id": 1}]},
                    {"question_items": [{"name": "x", "speaker": "user", "ask": "?", "yes_forms": "yes", "no": [],
                                         "default": "d", "sentences": ["S5"]}]},
                    {"code_items": [{"name": "x", "expr": 5, "value_type": "boolean", "derived_from": [],
                                     "sentences": ["S5"]}]},
                    {"subtypes": [{"name": "x", "parent": "member", "sentences": "S5"}]},
                    {"no_rule_reason": 7}, {"surprise": 1},
                    {"question_items": [dict(good()["question_items"][0], skip_value="yes")]}):
            p = D.validate_draft(bad, o, CHUNK2)
            self.assertTrue(p, bad)

    def test_from_dict_raises_format_error(self):
        with self.assertRaises(D.DraftFormatError):
            D.from_dict({"rules": [{"id": "r1"}]})

    def test_apply_refuses_bad_json(self):
        with self.assertRaises(D.DraftError):
            D.apply_draft(lib_o(), [], {"rules": 5})


class Helpers(unittest.TestCase):
    def check(self, d, text):
        p = D.validate_draft(d, lib_o(), CHUNK2, rules=[])
        self.assertTrue(has(p, text), p)

    def test_expression_calls_helper_and_evaluates(self):
        from tracker.extract import helpers as H
        o2, _ = D.apply_draft(lib_o(), [], good())
        with H.bound(o2):
            from tracker.facts import fact_eval as FE
            v = FE.compile_expr("hours_between('2026-01-01', '2026-01-02') <= 14 * 24")
            self.assertTrue(v)

    def test_helper_unsafe_python(self):
        d = good()
        d["helper_items"][0]["python"] = "import os\n\n\ndef hours_between(start, end):\n    return os.getpid()\n"
        self.check(d, "hours_between")

    def test_helper_params_mismatch(self):
        d = good()
        d["helper_items"][0]["params"] = ["start"]
        self.check(d, "hours_between")

    def test_helper_empty_docstring(self):
        d = good()
        d["helper_items"][0]["docstring"] = " "
        self.check(d, "docstring")

    def test_helper_name_clash(self):
        d = good()
        d["helper_items"][0]["name"] = "member__fines"
        d["helper_items"][0]["python"] = d["helper_items"][0]["python"].replace("hours_between", "member__fines")
        self.check(d, "name already in O")

    def test_helper_needs_sentence_and_lower_case(self):
        d = good()
        d["helper_items"][0]["sentences"] = []
        d["helper_items"][0]["name"] = "Hours"
        self.check(d, "helper item 'Hours': must cite at least one sentence")
        self.check(d, "name must be lower case")

    def test_unknown_helper_call(self):
        d = good()
        d["helper_items"] = []
        self.check(d, "hours_between")

    def test_helper_arity(self):
        d = good()
        d["code_items"][3]["expr"] = "hours_between(loan__due_date) <= 336"
        self.check(d, "hours_between")

    def test_helper_not_in_derived_from(self):
        d = good()
        d["code_items"][3]["derived_from"].append("hours_between")
        self.check(d, "derived_from")

    def test_helper_items_optional_in_from_dict(self):
        d = good()
        del d["helper_items"]
        self.assertEqual(D.from_dict(d).helper_items, [])


class Apply(unittest.TestCase):
    def test_no_rule_here(self):
        d = copy.deepcopy(BLOCKS["draft-library-none"])
        self.assertEqual(D.validate_draft(d, lib_o(), {"id": "C1", "sentence_ids": ["S1"]}), [])
        d["chunk_id"] = "C1"
        o2, rules = D.apply_draft(lib_o(), [], d)
        self.assertEqual(rules, [])
        self.assertEqual(O.to_dict(o2), O.to_dict(lib_o()))

    def test_no_rule_here_may_add_definitions(self):
        d = {"chunk_id": "C1", "no_rule_reason": "Defines member tiers only.", "rules": [], "code_items": [],
             "question_items": [],
             "subtypes": [{"name": "staff_member", "parent": "member", "test_expr": "member__role == 'staff'",
                           "test_item": None, "sentences": ["S2"], "about": None}]}
        self.assertEqual(D.validate_draft(d, lib_o(), {"id": "C1", "sentence_ids": ["S1", "S2"]}), [])
        o2, _ = D.apply_draft(lib_o(), [], d)
        self.assertIsNotNone(o2.subtype("staff_member"))

    def test_apply_needs_chunk_id(self):
        d = good()
        del d["chunk_id"]
        with self.assertRaises(D.DraftError):
            D.apply_draft(lib_o(), [], d)

    def test_apply_grows_o_and_rules(self):
        o = lib_o()
        before = O.to_dict(o)
        o2, rules = D.apply_draft(o, [], good())
        self.assertEqual(O.to_dict(o), before)                  # input untouched
        self.assertEqual(O.validate(o2), [])
        self.assertEqual([r.id for r in rules], ["C2.r1", "C2.r2", "C2.r3", "C2.r4", "C2.r5", "C2.r6"])
        q = o2.item("member_agreed_new_due_date")
        self.assertEqual(q.kind, "non_code")
        self.assertEqual(q.derived_from, [])                    # key_args are their own field
        self.assertEqual(q.key_args, ["renew_loan__new_due_date"])
        self.assertEqual(q.quote_from, "user")
        self.assertTrue(q.second and len(q.second) < len(q.question))
        self.assertIn("The arguments that matter: new_due_date.", q.question)
        self.assertIn("No: only asking", q.question)
        self.assertEqual(q.on_unclear, "block")
        self.assertEqual(o2.item("fines_within_limit").provenance, "added")
        self.assertEqual(rules[0].logic(), "renew_loan IMPLIES (under_renewal_limit)")
        h = o2.item("hours_between")
        self.assertEqual((h.kind, h.params, h.derived_from), ("helper", ["start", "end"], []))

    def test_exception_link_local(self):
        _, rules = D.apply_draft(lib_o(), [], good())
        r5 = rules[4]
        self.assertEqual((r5.exception_of, r5.exception_subtype), ("C2.r1", "staff_member"))
        parent = next(r for r in rules if r.id == r5.exception_of)
        self.assertEqual(D.exception_rewrite(parent.condition, r5.exception_subtype, r5.condition),
                         "(under_renewal_limit) OR (staff_member AND (TRUE))")

    def test_two_chunks_convergence_and_cross_chunk_exception(self):
        o2, rules = D.apply_draft(lib_o(), [], good())
        second = {
            "chunk_id": "C3", "no_rule_reason": None,
            "rules": [
                {"id": "r1", "action": "open_loan", "condition": "fines_within_limit", "sentences": ["S10"],
                 "description": None, "exception_of": None, "exception_subtype": None},
                {"id": "r2", "action": "renew_loan", "condition": "NOT book_is_reserved_for_class",
                 "sentences": ["S11"], "description": None, "exception_of": "C2.r2",
                 "exception_subtype": "staff_member"}],
            "code_items": [{"name": "book_is_reserved_for_class", "expr": "book__hold_count > 5 * 2",
                            "value_type": "boolean", "derived_from": ["book__hold_count"], "sentences": ["S11"],
                            "about": None}],
            "question_items": [], "subtypes": []}
        self.assertEqual(D.validate_draft(second, o2, CHUNK3, rules), [])
        o3, rules3 = D.apply_draft(o2, rules, second)
        self.assertEqual(O.validate(o3), [])
        self.assertEqual(len(o3.items), len(o2.items) + 1)       # fines_within_limit reused, not re-added
        self.assertEqual([r.id for r in rules3][-2:], ["C3.r1", "C3.r2"])
        self.assertEqual(rules3[-1].exception_of, "C2.r2")
        # re-adding the first chunk's item is a clash
        again = copy.deepcopy(second)
        again["code_items"][0]["name"] = "fines_within_limit"
        again["code_items"][0]["expr"] = "member__fines <= 10"
        again["code_items"][0]["derived_from"] = ["member__fines"]
        again["rules"][1]["condition"] = "fines_within_limit"
        self.assertTrue(has(D.validate_draft(again, o2, CHUNK3, rules), "name already in O"))
        # apply refuses a link to a rule that does not exist
        bad = copy.deepcopy(second)
        bad["rules"][1]["exception_of"] = "C7.r1"
        with self.assertRaises(D.DraftError) as cm:
            D.apply_draft(o2, rules, bad)
        self.assertTrue(has(cm.exception.problems, "is not an earlier rule"))
        # applying the same chunk twice clashes on global ids and names
        with self.assertRaises(D.DraftError):
            D.apply_draft(o2, rules, good())

    def test_rule_dicts_round_trip(self):
        _, rules = D.apply_draft(lib_o(), [], good())
        self.assertEqual([D.rule_from_dict(D.rule_to_dict(r)) for r in rules], rules)



class F3bFixes(unittest.TestCase):
    """Wave 4 fix F3b: R2-2 bad skip equal to the blocking value, R2-3 runner-only keys, R1-7 tool original name."""
    CH = {"id": "C2", "sentence_ids": ["S%d" % n for n in range(1, 20)]}

    def q(self, d):
        return next(x for x in d["question_items"] if x["name"] == "member_agreed_new_due_date")

    def skip_problems(self, skip_value, skip="nope_name"):
        d = good()
        q = self.q(d)
        q["skip"], q["skip_value"] = skip, skip_value
        return D.validate_draft(d, lib_o(), self.CH)

    def test_bad_skip_at_blocking_value_stubs_item(self):
        # r3 names the item positively: it blocks with False, so skip_value False is a forced block
        ps = self.skip_problems(False)
        hard = [p for p in D.blocking(ps) if "skip" in p]
        self.assertTrue(hard)
        self.assertTrue(all(p.cls == "structural" and p.fix is None for p in hard))
        self.assertTrue(any("always blocks" in p for p in hard))

    def test_bad_skip_other_value_is_cleared(self):
        ps = self.skip_problems(True)          # skip would say "the fact is True": allowing, not a block
        hard = [p for p in D.blocking(ps) if "skip" in p]
        self.assertTrue(hard)
        self.assertTrue(all(p.cls == "field" and p.fix == ("clear_skip",) for p in hard))

    def test_bad_skip_negated_atom(self):
        d = good()
        d["rules"][2]["condition"] = "NOT member_agreed_new_due_date"      # blocks with True
        q = self.q(d)
        q["skip"], q["skip_value"] = "nope_name", True
        hard = [p for p in D.blocking(D.validate_draft(d, lib_o(), self.CH)) if "skip" in p]
        self.assertTrue(all(p.cls == "structural" for p in hard))
        q["skip_value"] = False
        hard = [p for p in D.blocking(D.validate_draft(d, lib_o(), self.CH)) if "skip" in p]
        self.assertTrue(all(p.cls == "field" for p in hard))

    def test_bad_skip_unknown_use_fails_closed(self):
        d = good()
        d["rules"] = [r for r in d["rules"] if r["id"] not in ("r3",)]
        q = self.q(d)
        q["skip"], q["skip_value"] = "nope_name", True
        hard = [p for p in D.blocking(D.validate_draft(d, lib_o(), self.CH)) if "skip" in p]
        self.assertTrue(all(p.cls == "structural" for p in hard))

    def test_bad_skip_without_value_is_cleared(self):
        hard = [p for p in D.blocking(self.skip_problems(None)) if "skip" in p]
        self.assertTrue(hard)
        self.assertTrue(all(p.cls == "field" for p in hard))

    def test_strip_runner_keys(self):
        d = good()
        d["question_items"][0]["broken"] = True
        d["question_items"][0]["broken_reason"] = "x"
        d["code_items"][0]["broken"] = True
        notes = D.strip_runner_keys(d)
        self.assertEqual(len(notes), 3)
        for k in ("code_items", "question_items", "subtypes"):
            for rec in d.get(k) or []:
                self.assertNotIn("broken", rec)
                self.assertNotIn("broken_reason", rec)
        self.assertEqual(D.strip_runner_keys(d), [])
        self.assertEqual(D.strip_runner_keys("not a dict"), [])

    def test_action_by_original_name_is_applied_as_safe_name(self):
        o = lib_o()
        t = o.tool("renew_loan")
        t.original = "renewLoan"
        d = good()
        for r in d["rules"]:
            r["action"] = "renewLoan"
        self.assertEqual(D.blocking(D.validate_draft(d, o, self.CH)), [])
        _, rules = D.apply_draft(o, [], d)
        self.assertEqual({r.action for r in rules}, {"renew_loan"})


class FieldCheckStub(unittest.TestCase):
    """B5: a code item reading a field that is not on its O type is a structural problem, so the item becomes a stub."""
    CH = {"id": "C2", "sentence_ids": ["S%d" % n for n in range(1, 20)]}

    def draft(self, expr):
        d = good()
        c = d["code_items"][0]
        c["expr"], c["derived_from"] = expr, []
        return d, c["name"]

    def test_real_field_passes(self):
        d, _ = self.draft("db('loan', 'l1')['renewals'] < 2")
        self.assertEqual([p for p in D.blocking(D.validate_draft(d, lib_o(), self.CH)) if "renewals" in p], [])

    def test_typo_field_is_structural(self):
        d, _ = self.draft("db('loan', 'l1')['renewls'] < 2")
        hard = [p for p in D.blocking(D.validate_draft(d, lib_o(), self.CH)) if "'renewls'" in p]
        self.assertEqual(len(hard), 1)
        self.assertEqual((hard[0].cls, hard[0].fix), ("structural", None))

    def test_typo_field_becomes_a_stub(self):
        from types import SimpleNamespace
        from tracker.extract import stage1
        d, name = self.draft("db('loan', 'l1')['renewls'] < 2")
        out, drops = stage1.prune(d, lib_o(), SimpleNamespace(**self.CH), [])
        self.assertIsNotNone(out)
        c = next(x for x in out["code_items"] if x["name"] == name)
        self.assertTrue(c["broken"])
        self.assertIn(("stub", name), {(x["kind"], x["name"]) for x in drops})


if __name__ == "__main__":
    unittest.main()
