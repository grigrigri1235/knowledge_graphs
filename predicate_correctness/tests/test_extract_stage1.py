"""Tests for tracker.extract.stage1 (Stage 1 prompt + runner) on the fake backend. No LLM, no network, no paid call.

Uses the library O of specs/draft_format.md and a small made-up policy. Every run writes to a temp dir.
Run from predicate_correctness/:  ~/venvs/tau-bench/bin/python -B -m unittest tests.test_extract_stage1 -v
"""
import copy
import json
import os
import re
import tempfile
import unittest
from pathlib import Path

from tracker import env
from tracker.extract import ontology as O
from tracker.extract import stage1 as S

SPEC = os.path.join(os.path.dirname(env.ROOT), "v5_architechture", "rule_building", "specs", "draft_format.md")
LESSONS = os.path.join(os.path.dirname(env.ROOT), "v5_architechture", "rule_building", "lessons", "question_style.md")

POLICY = """# About

The library lends books to its members. Opening hours are posted at the desk.

# Renewals

A loan may be renewed only if the member's fines stay at or below 10.
A loan may be renewed at most twice.
Staff members may renew a loan any number of times.

# Opening loans

The same fine limit applies when a new loan is opened.
"""
# splitter ids: C1 About [S1 S2], C2 Renewals [S3 S4 S5], C3 Opening loans [S6]

NO_RULE = {"no_rule_reason": "Describes the library; no action is limited.", "rules": [], "code_items": [],
           "question_items": [], "subtypes": [], "helper_items": []}


def lib_o() -> O.Ontology:
    text = Path(SPEC).read_text(encoding="utf-8")
    blocks = {m.group(1): json.loads(m.group(2)) for m in re.finditer(r"```json (\S+)\n(.*?)```", text, re.S)}
    return O.from_dict(copy.deepcopy(blocks["o-library"]))


def rule(rid, action, cond, sents, exc=None, sub=None):
    return {"id": rid, "action": action, "condition": cond, "sentences": sents, "description": None,
            "exception_of": exc, "exception_subtype": sub}


def code(name, expr, derived, sents, vt="boolean"):
    return {"name": name, "expr": expr, "value_type": vt, "derived_from": derived, "sentences": sents, "about": None}


def c2_draft():
    return {"no_rule_reason": None,
            "rules": [rule("r1", "renew_loan", "fines_within_limit", ["S3"]),
                      rule("r2", "renew_loan", "under_renewal_limit", ["S4"]),
                      rule("r3", "renew_loan", "TRUE", ["S5"], "r2", "staff_member")],
            "code_items": [code("fines_within_limit", "member__fines <= 10", ["member__fines"], ["S3"]),
                           code("under_renewal_limit", "loan__renewals < 2", ["loan__renewals"], ["S4"])],
            "question_items": [],
            "subtypes": [{"name": "staff_member", "parent": "member", "test_expr": "member__role == 'staff'",
                          "test_item": None, "sentences": ["S5"], "about": None}],
            "helper_items": []}


def c3_draft():   # reuses fines_within_limit (added by C2) for another action, adds nothing
    return {"no_rule_reason": None, "rules": [rule("r1", "open_loan", "fines_within_limit", ["S6"])],
            "code_items": [], "question_items": [], "subtypes": [], "helper_items": []}


def drops_of(out):
    return [json.loads(x) for x in (Path(out) / "drops.jsonl").read_text().splitlines() if x.strip()]


class RunTests(unittest.TestCase):
    def run_stage1(self, canned):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.backend = S.FakeBackend(canned)
        self.summary = S.run("library", self.backend, policy_text=POLICY, o0=lib_o(), out_dir=Path(self.tmp.name),
                             log=lambda *_: None)
        return Path(self.tmp.name)

    def test_second_chunk_reuses_item_of_first(self):
        out = self.run_stage1({"C1": NO_RULE, "C2": c2_draft(), "C3": c3_draft()})
        rules = json.loads((out / "rules.json").read_text())
        self.assertEqual([r["id"] for r in rules], ["C2.r1", "C2.r2", "C2.r3", "C3.r1"])
        self.assertEqual(rules[2]["exception_of"], "C2.r2")
        self.assertEqual(rules[3]["condition"], "fines_within_limit")
        o = O.load(str(out / "O.json"))
        self.assertEqual([i.name for i in o.items if i.provenance == "added"],
                         ["fines_within_limit", "under_renewal_limit"])
        self.assertEqual(drops_of(out), [])
        self.assertEqual(self.summary["status"], "complete")
        self.assertEqual(self.summary["backend"], "fake")
        for cid in ("C1", "C2", "C3"):
            self.assertTrue((out / f"{cid}.raw.txt").exists())
            self.assertEqual(json.loads((out / f"{cid}.draft.json").read_text())["chunk_id"], cid)
        # the C3 prompt shows the C2 item and the C2 rule ids
        c3_prompt = dict(self.backend.prompts)["C3"]["user"]
        self.assertIn("fines_within_limit: code, boolean = member__fines <= 10", c3_prompt)
        self.assertIn("C2.r1", c3_prompt)
        self.assertIn("staff_member (kind of member)", c3_prompt)

    def test_no_rule_chunk(self):
        out = self.run_stage1({"C1": NO_RULE, "C2": NO_RULE, "C3": NO_RULE})
        self.assertEqual(json.loads((out / "rules.json").read_text()), [])
        self.assertEqual(drops_of(out), [])
        self.assertTrue(all(r["applied"] for r in self.summary["per_chunk"]))

    def test_bad_rule_dropped_and_logged(self):
        d = c2_draft()
        d["rules"].append(rule("r9", "renew_loan", "loan__renewals", ["S4"]))          # integer, not boolean
        d["code_items"].append(code("bad_item", "nope__x > 1", ["nope__x"], ["S3"]))   # unknown name
        d["rules"].append(rule("r10", "renew_loan", "bad_item", ["S3"]))               # uses the bad item
        out = self.run_stage1({"C1": NO_RULE, "C2": d, "C3": c3_draft()})
        drops = drops_of(out)
        got = {(x["kind"], x["name"]) for x in drops}
        self.assertEqual(got, {("rule", "r9"), ("stub", "bad_item")})     # r10 stays: write rule, stubbed fact
        self.assertTrue(all(x["chunk"] == "C2" for x in drops))
        r9 = next(x for x in drops if x["name"] == "r9")
        self.assertTrue(any("not boolean" in p for p in r9["problems"]))
        rules = [r["id"] for r in json.loads((out / "rules.json").read_text())]
        self.assertEqual(rules, ["C2.r1", "C2.r2", "C2.r3", "C2.r10", "C3.r1"])
        self.assertEqual(self.summary["drops"]["rule"], 1)
        self.assertEqual(self.summary["drops"]["stub"], 1)

    def test_all_rules_dropped_keeps_items(self):
        d = {"no_rule_reason": None, "rules": [rule("r1", "renew_loan", "loan__renewals", ["S4"])],
             "code_items": [code("fines_within_limit", "member__fines <= 10", ["member__fines"], ["S3"])],
             "question_items": [], "subtypes": [], "helper_items": []}
        out = self.run_stage1({"C2": d, "C3": c3_draft()})
        rules = [r["id"] for r in json.loads((out / "rules.json").read_text())]
        self.assertEqual(rules, ["C3.r1"])
        self.assertIn("runner", json.loads((out / "C2.draft.json").read_text())["no_rule_reason"])

    def test_bad_json_drops_chunk(self):
        out = self.run_stage1({"C1": NO_RULE, "C2": "{not json", "C3": NO_RULE})
        drops = drops_of(out)
        self.assertEqual([(x["kind"], x["name"]) for x in drops], [("chunk", "C2")])
        self.assertEqual(self.summary["drops"]["chunk"], 1)
        self.assertFalse((out / "C2.draft.json").exists())

    def test_chunk_level_problem_drops_chunk(self):
        d = dict(NO_RULE, no_rule_reason=None)                    # no rules and no reason: a top-level problem
        d["code_items"] = [code("fines_within_limit", "member__fines <= 10", ["member__fines"], ["S3"])]
        out = self.run_stage1({"C2": d})
        self.assertEqual([(x["kind"], x["name"]) for x in drops_of(out)], [("chunk", "C2")])
        o = O.load(str(out / "O.json"))
        self.assertIsNone(o.item("fines_within_limit"))

    def test_reason_next_to_rules_is_dropped_not_the_chunk(self):
        d = c2_draft()
        d["no_rule_reason"] = "S5 is only background"
        out = self.run_stage1({"C2": d})
        self.assertEqual([(x["kind"], x["name"]) for x in drops_of(out)], [("no_rule_reason", "no_rule_reason")])
        self.assertEqual(len(json.loads((out / "rules.json").read_text())), 3)
        self.assertEqual(self.summary["drops"]["no_rule_reason"], 1)

    def test_global_exception_link_survives_local_drop(self):
        c3 = {"no_rule_reason": None,
              "rules": [rule("r2", "open_loan", "loan__renewals", ["S6"]),               # bad: dropped
                        rule("r3", "renew_loan", "TRUE", ["S6"], "C2.r2", "staff_member")],  # names C2.r2, not r2
              "code_items": [], "question_items": [], "subtypes": [], "helper_items": []}
        out = self.run_stage1({"C2": c2_draft(), "C3": c3})
        self.assertEqual([(x["kind"], x["name"]) for x in drops_of(out)], [("rule", "r2")])
        rules = {r["id"]: r for r in json.loads((out / "rules.json").read_text())}
        self.assertEqual(rules["C3.r3"]["exception_of"], "C2.r2")

    def test_local_exception_of_dropped_rule_is_dropped(self):
        d = c2_draft()
        d["rules"][1]["condition"] = "loan__renewals"                 # r2 bad; r3 is its local exception
        out = self.run_stage1({"C2": d})
        got = {(x["name"], x["reason"]) for x in drops_of(out)}
        self.assertEqual({n for n, _ in got}, {"r2", "r3"})
        r3 = next(x for x in drops_of(out) if x["name"] == "r3")
        self.assertTrue(any("exception_of" in p for p in r3["problems"]))

    def test_fake_backend_reads_dir(self):
        with tempfile.TemporaryDirectory() as canned:
            (Path(canned) / "C2.json").write_text(json.dumps(c2_draft()))
            (Path(canned) / "C3.json").write_text(json.dumps(c3_draft()))
            out = self.run_stage1(canned)
        self.assertEqual(len(json.loads((out / "rules.json").read_text())), 4)
        self.assertIn("fake backend", json.loads((out / "C1.draft.json").read_text())["no_rule_reason"])

    def test_backend_error_aborts(self):
        class Boom(S.FakeBackend):
            def complete(self, chunk_id, prompt):
                raise S.BackendError("api down")
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(S.BackendError):
                S.run("library", Boom(), policy_text=POLICY, o0=lib_o(), out_dir=Path(t), log=lambda *_: None)
            self.assertTrue(json.loads((Path(t) / "summary.json").read_text())["status"].startswith("aborted"))
            self.assertFalse((Path(t) / "rules.json").exists())          # not final: partial names only
            self.assertTrue((Path(t) / "rules.partial.json").exists())


def qitem(name, **kw):
    q = {"name": name, "speaker": "user", "ask": "Does the member agree to renew the loan?", "definitions": [],
         "yes_forms": ["yes, ok"], "no": ["maybe"], "default": "Judge only what is written.", "key_args": [],
         "skip": None, "skip_value": None, "on_unclear": "block", "second": "Member agrees?",
         "sentences": ["S3"], "about": None}
    q.update(kw)
    return q


def draft_with(rules=(), questions=(), codes=(), subtypes=()):
    return {"no_rule_reason": None, "rules": list(rules), "code_items": list(codes),
            "question_items": list(questions), "subtypes": list(subtypes), "helper_items": []}


def lines(out, name):
    return [json.loads(x) for x in (Path(out) / name).read_text().splitlines() if x.strip()]


class FailedPartPolicyTests(RunTests):
    """One test per row of council_drops/agreed.md (failed draft parts, no fix loop)."""
    test_second_chunk_reuses_item_of_first = test_no_rule_chunk = test_bad_rule_dropped_and_logged = None
    test_all_rules_dropped_keeps_items = test_bad_json_drops_chunk = test_chunk_level_problem_drops_chunk = None
    test_reason_next_to_rules_is_dropped_not_the_chunk = test_global_exception_link_survives_local_drop = None
    test_local_exception_of_dropped_rule_is_dropped = test_fake_backend_reads_dir = test_backend_error_aborts = None

    def c2(self, d):
        return self.run_stage1({"C2": d})

    def test_wording_fault_is_a_warning_and_part_kept(self):
        q = qitem("member_agrees", ask="Member agrees to renew", second="a much longer second wording than the ask is")
        out = self.c2(draft_with([rule("r1", "renew_loan", "member_agrees", ["S3"])], [q]))
        w = lines(out, "warnings.jsonl")
        self.assertTrue(w and all(x["class"] == "wording" and x["part"] == "member_agrees" for x in w))
        self.assertEqual(self.summary["warnings"], {"wording": len(w), "field": 0})
        self.assertEqual(drops_of(out), [])
        self.assertEqual(self.summary["stubbed_items"], [])
        self.assertEqual([r["id"] for r in json.loads((out / "rules.json").read_text())], ["C2.r1"])
        self.assertEqual(self.summary["status"], "complete")

    def test_field_faults_get_code_defaults(self):
        q = qitem("member_agrees", speaker="robot", on_unclear="maybe", skip="nope__x > 1", skip_value=None)
        out = self.c2(draft_with([rule("r1", "renew_loan", "member_agrees", ["S3"])], [q]))
        got = json.loads((out / "C2.draft.json").read_text())["question_items"][0]
        self.assertEqual((got["speaker"], got["on_unclear"], got["skip"], got["skip_value"]),
                         ("user", "block", None, None))
        self.assertNotIn("broken", got)
        self.assertEqual({x["class"] for x in lines(out, "warnings.jsonl")}, {"field"})
        self.assertEqual(self.summary["warnings"]["field"], 3)
        self.assertEqual(self.summary["stubbed_items"], [])

    def test_name_clash_drops_the_copy(self):
        c = code("get_loan__loan_id_ok_call", "member__fines <= 10", ["member__fines"], ["S3"])   # name already in O
        out = self.c2(draft_with([rule("r1", "renew_loan", "get_loan__loan_id_ok_call", ["S3"])], codes=[c]))
        self.assertEqual(json.loads((out / "C2.draft.json").read_text())["code_items"], [])
        self.assertEqual(len(json.loads((out / "rules.json").read_text())), 1)
        c1 = code("dup_item", "member__fines <= 10", ["member__fines"], ["S3"])
        out = self.c2(draft_with([rule("r1", "renew_loan", "dup_item", ["S3"])], codes=[c1, dict(c1)]))
        self.assertEqual(len(json.loads((out / "C2.draft.json").read_text())["code_items"]), 1)
        self.assertEqual(len(json.loads((out / "rules.json").read_text())), 1)
        self.assertEqual(self.summary["warnings"]["field"], 1)

    def test_bad_key_args_not_defaulted_item_broken_rule_kept(self):
        q = qitem("member_agrees", key_args=["renew_loan__no_such_arg"])
        out = self.c2(draft_with([rule("r1", "renew_loan", "member_agrees", ["S3"])], [q]))
        item = next(i for i in json.loads((out / "O.json").read_text())["items"] if i["name"] == "member_agrees")
        self.assertTrue(item["broken"])
        self.assertIn("key_arg", item["broken_reason"])
        self.assertEqual(self.summary["warnings"]["field"], 0)
        st = self.summary["stubbed_items"]
        self.assertEqual([(x["name"], x["rules"]) for x in st], [("member_agrees", ["C2.r1"])])
        self.assertIn("key_arg", st[0]["reason"])
        self.assertEqual(self.summary["dropped_rules"], [])
        self.assertEqual(self.summary["status"], "complete")

    def test_read_rule_with_broken_fact_kept(self):
        q = qitem("member_agrees", key_args=["renew_loan__no_such_arg"])
        out = self.c2(draft_with([rule("r1", "get_loan", "member_agrees", ["S3"])], [q]))
        self.assertEqual([r["id"] for r in json.loads((out / "rules.json").read_text())], ["C2.r1"])
        self.assertEqual(self.summary["stubbed_items"][0]["rules"], ["C2.r1"])

    def test_respond_rule_with_broken_fact_dropped_and_listed(self):
        q = qitem("member_agrees", key_args=["renew_loan__no_such_arg"])
        out = self.c2(draft_with([rule("r1", "respond", "member_agrees", ["S4"]),
                                  rule("r2", "renew_loan", "member_agrees", ["S3"])], [q]))
        self.assertEqual([r["id"] for r in json.loads((out / "rules.json").read_text())], ["C2.r2"])
        self.assertEqual([(x["id"], x["action"], x["sentences"]) for x in self.summary["dropped_rules"]],
                         [("C2.r1", "respond", ["S4"])])
        self.assertEqual(self.summary["stubbed_items"][0]["rules"], ["C2.r2"])

    def test_broken_rule_dropped_and_listed(self):
        out = self.c2(draft_with([rule("r1", "renew_loan", "loan__renewals", ["S4"]),
                                  rule("r2", "no_such_tool", "TRUE", ["S5"])]))
        got = {x["id"]: (x["action"], x["sentences"]) for x in self.summary["dropped_rules"]}
        self.assertEqual(got, {"C2.r1": ("renew_loan", ["S4"]), "C2.r2": ("no_such_tool", ["S5"])})
        self.assertEqual(json.loads((out / "rules.json").read_text()), [])
        self.assertEqual(self.summary["status"], "complete")

    def test_broken_exception_dropped_parent_stays(self):
        d = c2_draft()
        d["rules"][2]["condition"] = "loan__renewals"             # r3, the exception: bad
        out = self.c2(d)
        self.assertEqual([r["id"] for r in json.loads((out / "rules.json").read_text())], ["C2.r1", "C2.r2"])
        self.assertEqual([x["id"] for x in self.summary["dropped_rules"]], ["C2.r3"])

    def test_model_broken_flag_never_drops_a_safety_rule(self):
        q = qitem("member_agrees")
        q["broken"] = True                                         # the model sets the runner's flag, no reason
        out = self.c2(draft_with([rule("r1", "renew_loan", "member_agrees", ["S3"])], [q]))
        self.assertEqual([r["id"] for r in json.loads((out / "rules.json").read_text())], ["C2.r1"])
        self.assertEqual(self.summary["dropped_rules"], [])
        item = next(i for i in json.loads((out / "O.json").read_text())["items"] if i["name"] == "member_agrees")
        self.assertFalse(item.get("broken"))
        self.assertTrue(any("set by the runner only" in x.get("problem", "") for x in lines(out, "warnings.jsonl")))

    def test_whole_chunk_failure_is_incomplete_and_run_continues(self):
        c3 = draft_with([rule("r1", "open_loan", "TRUE", ["S6"])])
        out = self.run_stage1({"C2": "this is not json", "C3": c3})
        self.assertEqual(self.summary["status"], "incomplete")
        self.assertEqual(self.summary["lost_sentences"], ["S3", "S4", "S5"])
        self.assertEqual([r["id"] for r in json.loads((out / "rules.json").read_text())], ["C3.r1"])
        self.assertEqual(json.loads((out / "summary.json").read_text())["status"], "incomplete")

    def test_no_second_model_call(self):
        q = qitem("member_agrees", key_args=["renew_loan__no_such_arg"])
        self.run_stage1({"C2": draft_with([rule("r1", "renew_loan", "member_agrees", ["S3"])], [q]),
                         "C3": "not json"})
        self.assertEqual(sorted(c for c, _ in self.backend.prompts), ["C1", "C2", "C3"])


class PromptTests(unittest.TestCase):
    def test_prompt_has_o_items_rules_and_chunk(self):
        from tracker.extract import draft as D
        from tracker.extract.splitter import split_policy
        o = lib_o()
        chunks, sents = split_policy(POLICY)
        prior = [D.Rule(id="C2.r1", action="renew_loan", condition="fines_within_limit", sentences=["S3"],
                        chunk_id="C2")]
        p = S.build_prompt(o, prior, chunks[2], sents)
        for name in ("member__fines", "renew_loan__new_due_date", "renew_loan__target",
                     "get_loan__loan_id_ok_call", "respond [respond]"):
            self.assertIn(name, p["user"])
        self.assertIn("C2.r1: renew_loan needs (fines_within_limit)", p["user"])
        self.assertIn("S6: The same fine limit applies", p["user"])
        self.assertNotIn("{{", p["user"])

    def test_render_o_shows_added_question_and_helper(self):
        from tracker.extract import draft as D
        text = Path(SPEC).read_text(encoding="utf-8")
        blocks = {m.group(1): json.loads(m.group(2)) for m in re.finditer(r"```json (\S+)\n(.*?)```", text, re.S)}
        o2, _ = D.apply_draft(lib_o(), [], blocks["draft-library"])
        view = S.render_o(o2)
        self.assertIn("- member_agreed_new_due_date: question, boolean, quote_from user; key_args "
                      "['renew_loan__new_due_date']: Does the member agree", view)
        self.assertIn("- hours_between(start, end): helper function. Hours from start to end.", view)
        self.assertNotIn("def hours_between", view)
        self.assertIn("- staff_member (kind of member): test_expr member__role == 'staff' [S8]", view)

    def test_template_has_lessons_and_no_domain_words(self):
        system, user = S.load_template()
        # the prompt pastes lessons lines 1-93 minus the bracket pointers the model cannot follow, with the
        # key-args-only wording for rule 9 and the judge's inputs
        skip = ("Pointers in brackets", "Code attaches the call", "Why: showing a whole call", "You add a non-code item", "The judge sees only the chat span")
        for ln in Path(LESSONS).read_text(encoding="utf-8").splitlines()[:93]:
            if ln.strip() and not any(k in ln for k in skip):
                want = re.sub(r"\s*\[(?:docs|code|council|plan)[^\]]*\]", "", ln).rstrip()
                self.assertIn(want, system, ln)
        self.assertNotIn("[docs", system)
        self.assertNotIn("agreed3", system)
        self.assertNotIn("plan window", system)
        self.assertIn("only the arguments you list in `key_args`", system)
        self.assertIn("The judge sees a span of chat that code picks, the key arguments of the pending call", system)
        self.assertNotIn("full arguments", system)
        self.assertNotIn("the pending call's arguments", system)
        text = (system + user).lower()
        for w in ("airline", "retail", "flight", "reservation", "baggage", "tau", "τ"):
            self.assertIsNone(re.search(rf"\b{w}\b", text), w)

    def test_schema_loads(self):
        s = S.draft_schema()
        self.assertNotIn("$schema", s)
        self.assertIn("rules", s["required"])


class RealBackendGuardTests(unittest.TestCase):
    def test_refuses_without_flag(self):
        with self.assertRaises(S.RealRunRefused):
            S.RealBackend(approve_paid_run=False, approved="the user approved this paid step", max_usd=1,
                          max_calls=1, price_in_per_m=1, price_out_per_m=1, effort="low")

    def test_refuses_without_guards(self):
        with self.assertRaises(S.RealRunRefused):
            S.RealBackend(approve_paid_run=True, approved=None, max_usd=1, max_calls=1, price_in_per_m=1,
                          price_out_per_m=1, effort="low")

    def test_cli_refuses_without_flag(self):
        self.assertEqual(S.main(["--domain", "airline", "--backend", "real"]), 2)


if __name__ == "__main__":
    unittest.main()
