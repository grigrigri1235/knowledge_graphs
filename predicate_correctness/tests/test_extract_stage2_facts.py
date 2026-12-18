"""Tests for tracker.extract.stage2_facts (P8b: O -> v4 facts file + questions file). No LLM, no network.

Run from predicate_correctness/:  ~/venvs/tau-bench/bin/python -B -m unittest tests.test_extract_stage2_facts -v
"""
import copy
import os
import tempfile
import unittest

from tests.test_extract_ontology import fixture
from tracker.extract import ontology as O
from tracker.extract import stage2_facts as SF
from tracker.facts import fact_eval as FE
from tracker.facts import fact_file as FF
from tracker.questions import questions as Q

HOURS = ("from datetime import datetime\n\n\ndef hours_between(start, end):\n"
         "    a = datetime.fromisoformat(start)\n    b = datetime.fromisoformat(end)\n"
         "    return (b - a).total_seconds() / 3600\n")

USED = ["fare_goes_up", "fare_jump_big", "booked_long_ago", "vip_member", "user_approved_fare_increase",
        "get_booking__booking_id_ok_call"]
RULES = [{"id": "1", "facts": USED, "blocking_values": {n: [False] for n in USED}}]


def make_o():
    d = fixture()
    d["items"][-1]["key_args"] = ["change_booking__new_fare"]
    d["items"] += [
        {"name": "hours_between", "kind": "helper", "provenance": "added", "sentences": ["S5"], "derived_from": [],
         "params": ["start", "end"], "docstring": "Hours from start to end (ISO 8601 texts).", "python": HOURS},
        {"name": "booked_long_ago", "kind": "code", "provenance": "added", "sentences": ["S5"], "derived_from": [],
         "expr": "hours_between(args['booked_at'], today) > 24", "value_type": "boolean"},
        {"name": "fare_jump_big", "kind": "code", "provenance": "added", "sentences": ["S3"],
         "derived_from": ["change_booking__new_fare", "booking__fare"],
         "expr": "change_booking__new_fare - booking__fare > 100", "value_type": "boolean"},
    ]
    o = O.from_dict(d)
    assert O.validate(o) == [], O.validate(o)
    return o


def blocking():
    b = {n: False for n in USED}
    b["get_booking__booking_id_ok_call"] = {"blocking_value": False, "policy": ["S3"]}
    return b


def compile_all(o=None):
    o = o or make_o()
    return o, SF.compile_facts(o, {n: (["change_booking"] if n in ("vip_member", "get_booking__booking_id_ok_call")
                                       else []) for n in USED}, blocking())


class Stub:
    domain = "toy"
    today = "2025-01-03T00:00:00"
    pending = None
    _kinds = {"booking": 1, "user": 1}

    def __init__(self, rows, events=()):
        self.rows, self.events = rows, list(events)

    def db_get(self, kind, oid):
        return self.rows.get((kind, oid))

    def events_where(self, tool=None, ok=None):
        return [e for e in self.events if (tool is None or e["tool"] == tool) and (ok is None or e["ok"] is ok)]


class Compile(unittest.TestCase):
    def test_validate_passes_and_questions_load(self):
        o, (facts, qs) = compile_all()
        rs = {"predicates": USED, "sentences": [{"id": f"S{i}", "text": "x"} for i in range(1, 7)]}
        rt = {"rules": RULES}
        self.assertEqual(SF.fill_from_rule_table(facts, rt), [])
        self.assertEqual(SF.check(facts, qs, "toy", o, rs, rt), [])
        self.assertEqual(facts["facts"]["fare_goes_up"]["rules"], ["1"])

    def test_bindings(self):
        o, (facts, qs) = compile_all()
        f = facts["facts"]
        self.assertEqual(f["fare_goes_up"]["parts"]["a"]["expr"],
                         "args['new_fare'] > db('booking', args['booking_id'])['fare']")
        self.assertEqual(f["fare_jump_big"]["parts"]["a"]["expr"],
                         "args['new_fare'] - db('booking', args['booking_id'])['fare'] > 100")
        self.assertEqual(f["vip_member"]["parts"]["a"]["expr"],
                         "db('user', db('booking', args['booking_id'])['user_id'])['membership'] == 'vip'")
        self.assertEqual(f["booked_long_ago"]["parts"]["a"]["expr"], "hours_between(args['booked_at'], today) > 24")
        self.assertEqual(f["get_booking__booking_id_ok_call"]["parts"]["a"]["expr"],
                         "any(ev['args'].get('booking_id') == args['booking_id'] "
                         "for ev in events(tool='get_booking', ok=True))")
        self.assertEqual(f["fare_goes_up"]["parts"]["a"]["source"], "database")
        self.assertEqual(f["booked_long_ago"]["parts"]["a"]["source"], "arguments")

    def test_non_code_with_skip(self):
        o, (facts, qs) = compile_all()
        e = facts["facts"]["user_approved_fare_increase"]
        self.assertEqual(e["combine"], "a OR b")
        self.assertEqual(e["parts"]["b"]["question"], "K1")
        self.assertEqual(e["parts"]["b"]["expr"], "ask_first_yes('K1', v5_window('K1'))")
        self.assertIn("not", e["parts"]["a"]["expr"])
        self.assertEqual(e["sources"], ["database", "question"])
        q = qs["questions"]["K1"]
        self.assertEqual(q["window"], "generic_v5")
        self.assertEqual(q["few_shot"], [])
        self.assertEqual(q["key_arg_paths"], [{"item": "change_booking__new_fare", "tool": "change_booking",
                                               "path": "new_fare"}])
        self.assertEqual(q["quote_speaker"], "user")
        self.assertEqual(q["text_sha256"], Q.question_hash(q))
        self.assertEqual(q["second"]["text_sha256"], Q.question_hash(q["second"]))
        self.assertEqual(q["facts"], {"toy": ["user_approved_fare_increase"]})

    def test_skip_false_combine(self):
        d = fixture()
        d["items"][-1]["skip_value"] = False
        o = O.from_dict(d)
        facts, _ = SF.compile_facts(o, ["user_approved_fare_increase"], {"user_approved_fare_increase": False})
        self.assertEqual(facts["facts"]["user_approved_fare_increase"]["combine"], "NOT a AND b")

    def test_non_code_inside_code_and_subtype_of_non_code(self):
        d = fixture()
        d["items"].append({"name": "needs_ok", "kind": "code", "provenance": "added", "sentences": ["S4"],
                           "derived_from": ["user_approved_fare_increase", "fare_goes_up"],
                           "expr": "user_approved_fare_increase and fare_goes_up", "value_type": "boolean"})
        d["subtypes"].append({"name": "approved_booking", "parent": "booking",
                              "test": {"item": "user_approved_fare_increase"}, "provenance": "added",
                              "sentences": ["S4"]})
        o = O.from_dict(d)
        self.assertEqual(O.validate(o), [])
        facts, qs = SF.compile_facts(o, ["needs_ok", "approved_booking"], {"needs_ok": False,
                                                                           "approved_booking": False})
        self.assertEqual(facts["facts"]["needs_ok"]["sources"], ["question"])
        self.assertEqual(list(qs["questions"]), ["K1"])
        self.assertEqual(sorted(qs["questions"]["K1"]["facts"]["toy"]), ["approved_booking", "needs_ok"])

    def test_problems_are_reported(self):
        o = make_o()
        w = []
        f, _ = SF.compile_facts(o, ["vip_member"], {"vip_member": False}, warnings=w)   # cannot bind: stubbed (R2-6)
        self.assertIn("v5_broken", f["facts"]["vip_member"]["parts"]["a"]["expr"])
        self.assertTrue(any("vip_member" in x for x in w))
        with self.assertRaises(SF.CompileError):
            SF.compile_facts(o, ["booking__fare"], {"booking__fare": False})  # not boolean
        with self.assertRaises(SF.CompileError):
            SF.compile_facts(o, ["fare_goes_up"], {})                         # no blocking value
        with self.assertRaises(SF.CompileError):
            SF.compile_facts(o, ["ghost"], {"ghost": False})

    def test_write_files(self):
        o, (facts, qs) = compile_all()
        with tempfile.TemporaryDirectory() as d:
            a, b = SF.write_files(facts, qs, os.path.join(d, "toy"))
            self.assertTrue(os.path.isfile(a) and os.path.isfile(b))
            self.assertEqual(Q.load_questions(b)["questions"]["K1"]["window"], "generic_v5")


class AllowValue(unittest.TestCase):
    """2-B5: the allow value is computed per question site (polarity under `not`)."""
    def _compile(self, expr, bv):
        d = fixture()
        d["items"].append({"name": "needs_ok", "kind": "code", "provenance": "added", "sentences": ["S4"],
                           "derived_from": sorted(n for n in ("user_approved_fare_increase", "fare_goes_up")
                                                  if n in expr),
                           "expr": expr, "value_type": "boolean"})
        o = O.from_dict(d)
        self.assertEqual(O.validate(o), [])
        return SF.compile_facts(o, ["needs_ok"], {"needs_ok": bv})

    def test_plain_site_allow_is_not_blocking_value(self):
        for bv in (False, True):
            _, qs = self._compile("user_approved_fare_increase and fare_goes_up", bv)
            self.assertEqual(qs["questions"]["K1"]["allow"], {"needs_ok": not bv})

    def test_site_under_not_is_flipped(self):
        for bv in (False, True):
            _, qs = self._compile("(not user_approved_fare_increase) and fare_goes_up", bv)
            self.assertEqual(qs["questions"]["K1"]["allow"], {"needs_ok": bv})

    def test_double_not_and_mixed_sites(self):
        _, qs = self._compile("not (not user_approved_fare_increase)", False)
        self.assertEqual(qs["questions"]["K1"]["allow"], {"needs_ok": True})
        _, qs = self._compile("user_approved_fare_increase or (not user_approved_fare_increase)", False)
        self.assertNotIn("needs_ok", qs["questions"]["K1"]["allow"])        # opposite polarities: no allow

    def test_unknown_context_gets_no_allow(self):
        _, qs = self._compile("user_approved_fare_increase == fare_goes_up", False)
        self.assertNotIn("needs_ok", qs["questions"]["K1"]["allow"])


class QuestionsBase(unittest.TestCase):
    def test_default_base_is_v5_owned_and_v4_file_not_read(self):
        orig = Q.QUESTIONS_PATH
        Q.QUESTIONS_PATH = "/nonexistent/v4/questions.json"
        try:
            _, (_, qs) = compile_all()
        finally:
            Q.QUESTIONS_PATH = orig
        self.assertEqual(sorted(qs["systems"]), [str(SF.SYSTEM_VERSION)])
        self.assertTrue(qs["model"] and qs["effort"] and qs["price"])
        self.assertTrue(os.path.isfile(SF.BASE_QUESTIONS_PATH))
        self.assertEqual(Q.check_doc(qs), [])


class Eval(unittest.TestCase):
    def test_code_facts_evaluate(self):
        o, (facts, qs) = compile_all()
        rows = {("booking", "B1"): {"booking_id": "B1", "user_id": "U1", "fare": 100},
                ("user", "U1"): {"user_id": "U1", "membership": "vip"}}
        st = Stub(rows, [{"tool": "get_booking", "ok": True, "args": {"booking_id": "B1"}, "index": 0}])
        with SF.bound(o):
            def run(name, args):
                return FE.evaluate(facts["facts"][name], st, args, name=name)
            a = {"booking_id": "B1", "new_fare": 250, "booked_at": "2025-01-01T00:00:00"}
            self.assertIs(run("fare_goes_up", a)["value"], True)
            self.assertIs(run("fare_jump_big", a)["value"], True)
            self.assertIs(run("fare_jump_big", dict(a, new_fare=150))["value"], False)
            self.assertIs(run("vip_member", a)["value"], True)
            self.assertIs(run("booked_long_ago", a)["value"], True)
            self.assertIs(run("get_booking__booking_id_ok_call", a)["value"], True)
            self.assertIs(run("get_booking__booking_id_ok_call", dict(a, booking_id="B2"))["value"], False)
            r = run("fare_goes_up", {"booking_id": "B1"})                 # missing argument: blocking value
            self.assertIs(r["value"], False)
            self.assertEqual(r["problems"][0]["kind"], "missing_argument")


class Splits(unittest.TestCase):
    """Bug 1: one fact bound differently on two actions. Bug 2: one fact with both blocking values."""

    def test_action_split_compiles(self):
        o = make_o()
        facts, _ = SF.compile_facts(o, {"vip_member": ["change_booking", "open_booking"]}, {"vip_member": False})
        f = facts["facts"]
        self.assertEqual(sorted(f), ["vip_member__at_change_booking", "vip_member__at_open_booking"])
        self.assertIn("db('booking', args['booking_id'])", f["vip_member__at_change_booking"]["parts"]["a"]["expr"])
        self.assertIn("args['user_id']", f["vip_member__at_open_booking"]["parts"]["a"]["expr"])

    def _rules(self, o, conds):
        from tracker.extract import draft as D
        from tracker.extract import stage2_rules as SR
        rules = [D.Rule(id=f"C1.r{i}", action=a, condition=c, sentences=["S1"], chunk_id="C1")
                 for i, (a, c) in enumerate(conds, 1)]
        sents = [{"id": f"S{i}", "text": "x."} for i in range(1, 7)]
        return SR.compile_rules(o, rules, sents, "toy")

    def test_finalize_renames_per_action(self):
        o = make_o()
        rs = self._rules(o, [("change_booking", "vip_member OR fare_goes_up"), ("open_booking", "vip_member")])
        facts, _ = SF.compile_facts(o, {"vip_member": ["change_booking", "open_booking"], "fare_goes_up": []},
                                    {"vip_member": False, "fare_goes_up": False})
        rs2, facts2 = SF.finalize(rs, facts)
        self.assertEqual(rs2["rules"][0]["condition"], "vip_member__at_change_booking OR fare_goes_up")
        self.assertEqual(rs2["rules"][1]["logic"], "open_booking IMPLIES (vip_member__at_open_booking)")
        self.assertEqual(sorted(rs2["predicates"]), ["fare_goes_up", "vip_member__at_change_booking",
                                                     "vip_member__at_open_booking"])
        self.assertEqual(rs["rules"][1]["condition"], "vip_member")               # input untouched

    def test_polarity_split_fills_without_problems(self):
        from tracker.facts import rule_table as RT
        o = make_o()
        rs = self._rules(o, [("change_booking", "fare_goes_up OR vip_member"),     # vip blocks with False
                             ("change_booking", "NOT vip_member OR fare_goes_up")])  # vip blocks with True
        facts, qs = SF.compile_facts(o, {"vip_member": ["change_booking"], "fare_goes_up": []},
                                     {"vip_member": False, "fare_goes_up": False})
        rs2, facts2 = SF.finalize(rs, facts)
        rt = RT.build_table(rs2)
        self.assertEqual(SF.fill_from_rule_table(facts2, rt), [])
        f = facts2["facts"]
        self.assertIs(f["vip_member"]["blocking_value"], False)
        self.assertIs(f["vip_member__bv_true"]["blocking_value"], True)
        strip = lambda parts: {k: {a: b for a, b in v.items() if a != "if_nonexistent"} for k, v in parts.items()}
        self.assertEqual(strip(f["vip_member__bv_true"]["parts"]), strip(f["vip_member"]["parts"]))
        self.assertEqual(SF.check(facts2, qs, "toy", o, rs2, rt), [])


class Broken(unittest.TestCase):
    """A broken item always blocks; a broken name nested in another fact blocks that fact too."""

    def _o(self, nested=False):
        d = fixture()
        d["items"][-1]["key_args"] = ["change_booking__new_fare"]
        d["items"].append({"name": "bad_code", "kind": "code", "provenance": "added", "sentences": ["S3"],
                           "derived_from": [], "broken": True, "broken_reason": "expr did not parse",
                           "expr": "((", "value_type": "boolean"})
        d["items"].append({"name": "outer", "kind": "code", "provenance": "added", "sentences": ["S3"],
                           "derived_from": ["fare_goes_up", "bad_code"],
                           "expr": "fare_goes_up and bad_code", "value_type": "boolean"})
        d["subtypes"].append({"name": "bad_sub", "parent": "booking", "provenance": "added", "sentences": ["S3"],
                              "broken": True, "broken_reason": "no test"})
        o = O.from_dict(d)
        self.assertEqual(O.validate(o), [])
        return o

    def _run(self, o, bv, name, args):
        facts, qs = SF.compile_facts(o, {"bad_code": ["change_booking"], "outer": ["change_booking"],
                                         "bad_sub": ["change_booking"]}, {n: bv for n in ("bad_code", "outer", "bad_sub")})
        rows = {("booking", "B1"): {"booking_id": "B1", "user_id": "U1", "fare": 100},
                ("user", "U1"): {"user_id": "U1", "membership": "vip"}}
        with SF.bound(o):
            return facts, FE.evaluate(facts["facts"][name], Stub(rows), args, name=name)

    def test_broken_item_always_blocks(self):
        o = self._o()
        a = {"booking_id": "B1", "new_fare": 250}
        for bv in (False, True):
            for n in ("bad_code", "bad_sub"):
                facts, r = self._run(o, bv, n, a)
                self.assertIs(r["value"], bv, (n, bv))
                self.assertEqual(r["problems"][0]["kind"], "broken_item")
                self.assertEqual(facts["facts"][n]["parts"]["a"]["source"], "structure")

    def test_nested_broken_blocks_outer_even_when_other_side_decides(self):
        o = self._o()
        a = {"booking_id": "B1", "new_fare": 50}          # fare_goes_up is False: `and` would skip the stub
        for bv in (False, True):
            facts, r = self._run(o, bv, "outer", a)
            self.assertIs(r["value"], bv)
            self.assertEqual(r["problems"][0]["kind"], "broken_item")

    def test_stub_asks_no_question_and_wording_warns(self):
        o = self._o()
        facts, qs = SF.compile_facts(o, {"outer": ["change_booking"]}, {"outer": False})
        self.assertEqual(qs["questions"], {})
        d = O.to_dict(o)
        nc = next(i for i in d["items"] if i["kind"] == "non_code")
        nc["second"] = nc["question"]
        o2 = O.from_dict(d)
        w = []
        facts, qs = SF.compile_facts(o2, {"user_approved_fare_increase": []}, {"user_approved_fare_increase": False},
                                     warnings=w)
        self.assertEqual(len(w), 1)
        self.assertIn("second should", w[0])
        self.assertEqual(len(qs["questions"]), 1)


if __name__ == "__main__":
    unittest.main()


class FailClosed(unittest.TestCase):
    """R2-1/R3-1: a missing row (or an id of the wrong type) gives the fact its BLOCKING value."""

    def _facts(self, bv):
        o = make_o()
        facts, qs = SF.compile_facts(o, {"vip_member": ["change_booking"]}, {"vip_member": bv})
        return o, facts, qs

    def _eval(self, o, facts, name, rows, args):
        with SF.bound(o):
            return FE.evaluate(facts["facts"][name], Stub(rows), args, name=name)

    def test_missing_row_gives_blocking_value_both_polarities(self):
        for bv in (True, False):
            o, facts, _ = self._facts(bv)
            self.assertIs(facts["facts"]["vip_member"]["parts"]["a"]["if_nonexistent"], bv)
            for args in ({"booking_id": "B9"}, {"booking_id": 123}):          # no row; an int id reads None
                r = self._eval(o, facts, "vip_member", {}, args)
                self.assertIs(r["value"], bv, (bv, args, r))

    def test_untyped_write_db_field_takes_blocking_value(self):
        """FU6: a write tool with no target cannot bind a db field on its target: the fact is stubbed (blocks)."""
        for bv in (True, False):
            o = make_o()
            o.tools.append(O.Tool("misc_write", True, [O.Arg("note", "string")]))
            self.assertEqual(O.validate(o), [])
            warns = []
            facts, _ = SF.compile_facts(o, {"vip_member": ["misc_write"]}, {"vip_member": bv}, warnings=warns)
            self.assertTrue(any("vip_member" in w and "stubbed" in w for w in warns), warns)
            self.assertIs(self._eval(o, facts, "vip_member", {}, {"note": "x"})["value"], bv)

    def test_row_one_hop_away_missing(self):
        o, facts, _ = self._facts(True)
        rows = {("booking", "B1"): {"booking_id": "B1", "user_id": "U9", "fare": 100}}      # the user row is absent
        self.assertIs(self._eval(o, facts, "vip_member", rows, {"booking_id": "B1"})["value"], True)

    def test_skip_part_of_not_a_and_b_takes_the_opposite(self):
        d = fixture()
        d["items"][-1]["key_args"] = ["change_booking__new_fare"]
        d["items"].append({"name": "asked", "kind": "non_code", "provenance": "added", "sentences": ["S3"],
                           "derived_from": ["vip_member"], "question": "Did the user say yes?", "second": "Yes?",
                           "quote_from": "user", "skip": "vip_member", "skip_value": False,
                           "on_unclear": "block", "key_args": ["change_booking__new_fare"]})
        o = O.from_dict(d)
        self.assertEqual(O.validate(o), [])
        for bv in (True, False):
            facts, _ = SF.compile_facts(o, {"asked": ["change_booking"]}, {"asked": bv})
            e = facts["facts"]["asked"]
            self.assertEqual(e["combine"], "NOT a AND b")
            self.assertIs(e["parts"]["a"]["if_nonexistent"], not bv)
            self.assertIs(e["parts"]["b"]["if_nonexistent"], bv)

    def test_fill_from_rule_table_and_twin_recompute(self):
        from tracker.facts import rule_table as RT
        o = make_o()
        rs = Splits._rules(None, o, [("change_booking", "fare_goes_up OR vip_member"),
                                     ("change_booking", "NOT vip_member OR fare_goes_up")])
        facts, _ = SF.compile_facts(o, {"vip_member": ["change_booking"], "fare_goes_up": []},
                                    {"vip_member": False, "fare_goes_up": False})
        rs2, facts2 = SF.finalize(rs, facts)
        self.assertEqual(SF.fill_from_rule_table(facts2, RT.build_table(rs2)), [])
        f = facts2["facts"]
        self.assertIs(f["vip_member"]["parts"]["a"]["if_nonexistent"], False)
        self.assertIs(f["vip_member__bv_true"]["parts"]["a"]["if_nonexistent"], True)
        r = self._eval(o, facts2, "vip_member__bv_true", {}, {"booking_id": "B9"})
        self.assertIs(r["value"], True)
        r = self._eval(o, facts2, "vip_member", {}, {"booking_id": "B9"})
        self.assertIs(r["value"], False)


class AllowAfterSplits(unittest.TestCase):
    """R2-5: allow values come from the final facts (twins and splits)."""

    def test_twin_gets_its_own_allow_and_is_listed(self):
        from tracker.facts import rule_table as RT
        o = make_o()
        rs = Splits._rules(None, o, [("change_booking", "user_approved_fare_increase OR fare_goes_up"),
                                     ("change_booking", "NOT user_approved_fare_increase OR fare_goes_up")])
        facts, qs = SF.compile_facts(o, {"user_approved_fare_increase": ["change_booking"], "fare_goes_up": []},
                                     {"user_approved_fare_increase": False, "fare_goes_up": False})
        rs2, facts2 = SF.finalize(rs, facts)
        self.assertEqual(SF.fill_from_rule_table(facts2, RT.build_table(rs2)), [])
        SF.refresh_questions(facts2, qs)
        q = qs["questions"]["K1"]
        twin = "user_approved_fare_increase__bv_true"
        self.assertEqual(q["facts"]["toy"], sorted(["user_approved_fare_increase", twin]))
        self.assertEqual(q["allow"], {"user_approved_fare_increase": True, twin: False})
        self.assertEqual(q["text_sha256"], Q.question_hash(q))

    def test_action_split_allow_uses_each_sites_blocking_value(self):
        from tracker.facts import rule_table as RT
        d = fixture()
        d["items"][-1]["key_args"] = ["change_booking__new_fare"]
        d["items"].append({"name": "asked", "kind": "non_code", "provenance": "added", "sentences": ["S3"],
                           "derived_from": ["vip_member"], "question": "Did the user say yes?", "second": "Yes?",
                           "quote_from": "user", "skip": "vip_member", "skip_value": True,
                           "on_unclear": "allow", "key_args": ["change_booking__new_fare"]})
        o = O.from_dict(d)
        rs = Splits._rules(None, o, [("change_booking", "asked"), ("open_booking", "NOT asked")])
        facts, qs = SF.compile_facts(o, {"asked": ["change_booking", "open_booking"]}, {"asked": False})
        rs2, facts2 = SF.finalize(rs, facts)
        problems = SF.fill_from_rule_table(facts2, RT.build_table(rs2))
        self.assertEqual(problems, [])
        SF.refresh_questions(facts2, qs)
        a = qs["questions"]["K1"]["allow"]
        for fname, e in facts2["facts"].items():
            self.assertIn(fname, a)
            self.assertIs(a[fname], not e["blocking_value"], fname)         # the value that clears the block


class UnboundStub(unittest.TestCase):
    """R2-6: a fact that cannot bind is stubbed and the rest of the domain compiles."""

    def test_unbindable_fact_is_stubbed_and_listed(self):
        o = make_o()
        warns = []
        facts, qs = SF.compile_facts(o, {"vip_member": [], "fare_goes_up": []},
                                     {"vip_member": True, "fare_goes_up": False}, warnings=warns)
        f = facts["facts"]
        self.assertIn("v5_broken", f["vip_member"]["parts"]["a"]["expr"])
        self.assertIn("cannot be bound", f["vip_member"]["parts"]["a"]["plain"])
        self.assertNotIn("v5_broken", f["fare_goes_up"]["parts"]["a"]["expr"])
        self.assertTrue(any("vip_member" in w and "stubbed" in w for w in warns), warns)
        with SF.bound(o):
            r = FE.evaluate(f["vip_member"], Stub({}), {"booking_id": "B1"}, name="vip_member")
        self.assertIs(r["value"], True)                                # the blocking value


class OriginalToolNames(unittest.TestCase):
    """R2-7: a tool whose original name is not snake_case compiles end to end."""

    def test_camel_case_original(self):
        from tracker.extract import stage2_rules as SR
        from tracker.facts import rule_table as RT
        o = make_o()
        o.tool("change_booking").original = "changeBooking"
        rs = Splits._rules(None, o, [("change_booking", "vip_member OR fare_goes_up"),
                                     ("open_booking", "vip_member")])
        self.assertEqual(rs["rules"][0]["logic"], "change_booking IMPLIES (vip_member OR fare_goes_up)")
        self.assertEqual(rs["tool_originals"], {"change_booking": "changeBooking"})
        facts, qs = SF.compile_facts(o, {"vip_member": ["changeBooking", "open_booking"], "fare_goes_up": []},
                                     {"vip_member": False, "fare_goes_up": False})
        self.assertIn("vip_member__at_change_booking", facts["facts"])
        rs2, facts2 = SF.finalize(rs, facts)
        self.assertEqual(rs2["rules"][0]["condition"], "vip_member__at_change_booking OR fare_goes_up")
        rt = RT.build_table(rs2)
        self.assertEqual(SF.fill_from_rule_table(facts2, rt), [])
        self.assertEqual(SF.check(facts2, qs, "toy", o, rs2, rt), [])
        with tempfile.TemporaryDirectory() as td:
            SR.write_rule_files(rs2, td, "toy")
