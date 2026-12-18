"""Tests for tracker.extract.stage2_rules (P8a). Made-up library O, no LLM, no network."""
import copy
import json
import os
import re
import tempfile
import unittest

from tracker import env
from tracker.extract import draft as D
from tracker.extract import ontology as O
from tracker.extract import stage2_rules as S

SPEC = os.path.join(env.ROOT, "..", "v5_architechture", "rule_building", "specs", "draft_format.md")
with open(SPEC, encoding="utf-8") as _f:
    BLOCKS = {m.group(1): json.loads(m.group(2)) for m in re.finditer(r"```json (\S+)\n(.*?)```", _f.read(), re.S)}

SENTS = [{"id": f"S{i}", "text": f"Sentence {i}."} for i in range(1, 13)]


def build():
    """(O, rules): library O of the spec plus the spec draft (r1..r6, r5 = exception of r1) and one respond rule."""
    o = O.from_dict(copy.deepcopy(BLOCKS["o-library"]))
    d = copy.deepcopy(BLOCKS["draft-library"])
    d["rules"] = d["rules"][:5]                       # r1, r2, r3, r5 (exception of r1) + r4
    o2, rules = D.apply_draft(o, [], d)
    return o2, rules


def respond_rule(o, rid="C2.r9", cond="no_other_holds"):
    assert o.tool("respond") is not None
    return D.Rule(id=rid, action="respond", condition=cond, sentences=["S6"], chunk_id="C2", description="say it")


class Exceptions(unittest.TestCase):
    def test_rewrite_and_drop(self):
        o, rules = build()
        final = dict((r.id, c) for r, c in S.apply_exceptions(rules))
        self.assertNotIn("C2.r5", final)
        self.assertEqual(final["C2.r1"], "(under_renewal_limit) OR (staff_member AND (TRUE))")
        self.assertEqual(final["C2.r2"], "no_other_holds")

    def test_two_exceptions_nest(self):
        o, rules = build()
        extra = D.Rule(id="C2.r7", action="renew_loan", condition="no_other_holds", sentences=["S8"], chunk_id="C2",
                       exception_of="C2.r1", exception_subtype="staff_member")
        final = dict((r.id, c) for r, c in S.apply_exceptions(rules + [extra]))
        self.assertEqual(final["C2.r1"], "((under_renewal_limit) OR (staff_member AND (TRUE))) OR "
                                         "(staff_member AND (no_other_holds))")

    def test_bad_links(self):
        o, rules = build()
        exc = next(r for r in rules if r.exception_of)
        with self.assertRaises(S.CompileError):
            S.apply_exceptions([r for r in rules if r.id != "C2.r1"])          # parent missing
        chain = D.Rule(id="C2.r8", action="renew_loan", condition="TRUE", sentences=["S8"], chunk_id="C2",
                       exception_of=exc.id, exception_subtype="staff_member")
        with self.assertRaises(S.CompileError):
            S.apply_exceptions(rules + [chain])
        other = D.Rule(id="C2.r8", action="open_loan", condition="TRUE", sentences=["S8"], chunk_id="C2",
                       exception_of="C2.r1", exception_subtype="staff_member")
        with self.assertRaises(S.CompileError):
            S.apply_exceptions(rules + [other])


class Compile(unittest.TestCase):
    def setUp(self):
        self.o, self.rules = build()
        self.rules = self.rules + [respond_rule(self.o)]
        self.rs = S.compile_rules(self.o, self.rules, SENTS, "library")

    def test_shape(self):
        rs = self.rs
        self.assertEqual(rs["flags"]["a"], True)
        self.assertEqual(rs["flags"]["b"], True)
        self.assertEqual([r["id"] for r in rs["rules"]], ["C2.r1", "C2.r2", "C2.r3", "C2.r4", "C2.r9"])
        self.assertEqual(rs["circuits"]["renew_loan"], ["C2.r1", "C2.r2", "C2.r3", "C2.r4"])
        self.assertEqual(rs["circuits"]["respond"], ["C2.r9"])
        self.assertIn("respond", rs["action_names"])
        self.assertEqual(set(rs["predicates"]), {"under_renewal_limit", "staff_member", "no_other_holds",
                                                 "member_agreed_new_due_date", "fines_within_limit"})
        self.assertEqual(rs["predicates"]["member_agreed_new_due_date"]["source"], ["call_arguments", "user_messages"])
        self.assertEqual(rs["predicates"]["under_renewal_limit"]["source"], ["tool_outputs"])
        d = {x["sentence"]: x for x in rs["dispositions"]}
        self.assertEqual(d["S5"]["disposition"], "rule")
        self.assertEqual(d["S8"]["disposition"], "exception")
        self.assertEqual(d["S8"]["rule_ids"], ["C2.r1"])
        self.assertEqual(d["S1"]["disposition"], "no_rule")

    def test_logic_parses_and_atoms_are_predicates(self):
        for r in self.rs["rules"]:
            self.assertEqual(S.ltlf.syntax_errors(r["logic"]), [])
            atoms = set(S.ltlf.parse(r["logic"]).atoms) - set(self.rs["action_names"])
            self.assertTrue(atoms <= set(self.rs["predicates"]), r["id"])
        r1 = self.rs["rules"][0]
        self.assertEqual(r1["logic"],
                         "renew_loan IMPLIES ((under_renewal_limit) OR (staff_member AND (TRUE)))")

    def test_original_tool_names(self):
        o = copy.deepcopy(self.o)
        o.tool("renew_loan").original = "renew-loan"
        rs = S.compile_rules(o, self.rules, SENTS, "library")  # R2-7: not a valid atom -> the safe name is used
        self.assertEqual(rs["rules"][0]["action"], "renew_loan")
        self.assertEqual(rs["tool_originals"], {"renew_loan": "renew-loan"})
        o.tool("renew_loan").original = "renewloan"
        rs = S.compile_rules(o, self.rules, SENTS, "library")
        self.assertEqual(rs["rules"][0]["action"], "renewloan")
        self.assertIn("renewloan", rs["circuits"])

    def test_unknown_sentence(self):
        with self.assertRaises(S.CompileError):
            S.compile_rules(self.o, self.rules, SENTS[:5], "library")

    def test_write_and_rule_table(self):
        with tempfile.TemporaryDirectory() as td:
            paths = S.write_rule_files(self.rs, td, "library")
            with open(paths["rule_set"], encoding="utf-8") as f:
                self.assertEqual(json.load(f)["rules"][0]["rule_id"], "C2.r1")
            with open(paths["rule_table"], encoding="utf-8") as f:
                tab = json.load(f)
        self.assertEqual(tab["counts"]["rules"], 5)
        self.assertEqual(tab["skipped"], [])
        e = {x["id"]: x for x in tab["rules"]}
        self.assertEqual(e["1"]["facts"], ["staff_member", "under_renewal_limit"])
        self.assertEqual(e["1"]["actions"], ["renew_loan"])
        self.assertEqual(e["5"]["actions"], ["respond"])
        self.assertEqual(tab["counts"]["rules_in_no_circuit"], [])
        self.assertEqual(tab["counts"]["rules_with_missing_sentence_ids"], [])

    def test_integer_ids_in_files_and_vendor_sort(self):
        self.assertEqual(self.rs["rules"][0]["id"], "C2.r1")                 # memory keeps the readable id
        with tempfile.TemporaryDirectory() as td:
            paths = S.write_rule_files(self.rs, td, "library")
            with open(paths["rule_set"], encoding="utf-8") as f:
                rs = json.load(f)
            from tracker.guard.frozen_tgr import load_rule_set
            loaded = load_rule_set(paths["rule_set"])
        self.assertEqual([r["id"] for r in rs["rules"]], ["1", "2", "3", "4", "5"])
        self.assertEqual([r["rule_id"] for r in rs["rules"]], ["C2.r1", "C2.r2", "C2.r3", "C2.r4", "C2.r9"])
        self.assertEqual(rs["rule_ids"]["5"], "C2.r9")
        self.assertEqual(rs["circuits"]["renew_loan"], ["1", "2", "3", "4"])
        self.assertEqual(rs["circuits"]["respond"], ["5"])
        d = {x["sentence"]: x for x in rs["dispositions"]}
        self.assertEqual(d["S8"]["rule_ids"], ["1"])
        self.assertEqual(S.int_rule_ids(rs), rs)                              # idempotent
        self.assertTrue(loaded)
        from tracker.facts import rule_table as RT
        aspm = RT.to_aspm(rs)                                                 # the vendor sort key=int runs here
        self.assertEqual(aspm.circuit(["renew_loan"]), ["1", "2", "3", "4"])

    def test_v4_loader_checks(self):
        rs = self.rs
        self.assertTrue(rs["flags"]["a"] is True and rs["flags"]["b"] is True)
        self.assertTrue({"rules", "predicates", "action_names", "circuits", "sentences", "dispositions",
                         "background"} <= set(rs))


if __name__ == "__main__":
    unittest.main()
