"""P9a: the tracker_v5 arm (tracker/guard/arms.py). No LLM call, no network. A tiny v5 data folder is made in a temp
dir from v4's retail rule set, fact file and rule table, with the real retail O0 and an empty v5 question file, so the
test checks the wiring (paths, bind_v5, live state source), not the rule content."""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from tests import test_guard as TG
from tracker import env
from tracker.guard import arms
from tracker.guard import tracker as G
from tracker.state import live_db
from method_tgr import runtime as RT

TG_setup, TG_tear = TG.setUpModule, TG.tearDownModule


def setUpModule():
    TG_setup()


def tearDownModule():
    TG_tear()


DOM = "crates"                                          # made up: in no v4 file, not airline or retail
FACT = "crate_is_sealed"
TOOL = "ship_crate"


def make_o():
    from tracker.extract import ontology as ON
    t = ON.Type(name="crate", id_field="id", fields=[ON.Field("id", "str"), ON.Field("state", "str")],
                foreign_keys={})
    tools = [ON.Tool(name="ship_crate", writes=True, effect="update", target_type="crate", target_arg="crate_id",
                     args=[ON.Arg("crate_id", "str", refers_to="crate")], kind="write"),
             ON.Tool(name="look_up_crate", writes=False, args=[ON.Arg("crate_id", "str", refers_to="crate")])]
    return ON.Ontology(domain=DOM, types=[t], tools=tools)


FACTS_DOC = {"_about": "test", "domain": DOM, "schema_version": 1, "facts": {FACT: {
    "blocking_value": False, "combine": "a", "evidence": "the crate state", "fixed": [], "missing": "no crate: false",
    "parts": {"a": {"about": None, "expr": "db('crate', args['crate_id'])['state'] == 'sealed'",
                    "plain": "the crate is sealed in the database", "question": None, "source": "database"}},
    "policy": ["S1"], "rules": ["1"], "reading": None, "v2": "none", "reason": "S1",
    "sources": ["database"], "start": False, "update": "at the check", "who": "none"}}}
RULE_SET = {"flags": {"a": True, "b": True}, "sentences": [{"id": "S1", "text": "Seal the crate before shipping."}],
            "rules": [{"id": "1", "action": TOOL, "condition": FACT, "description": "Seal first.",
                       "sentences": ["S1"], "logic": f"{TOOL} IMPLIES {FACT}", "actions": [TOOL]}],
            "predicates": {FACT: {"description": "The crate is sealed."}}, "action_names": [TOOL],
            "actions": {TOOL: "Ship a crate."}, "circuits": {TOOL: ["1"]}}
RULE_TABLE = {"rules": [{"id": "1", "actions": [TOOL], "facts": [FACT], "blocking_values": {FACT: [False]},
                         "rows": [{"action": TOOL, "values": {FACT: False}, "holds": False, "flip_sets": [[FACT]]},
                                  {"action": TOOL, "values": {FACT: True}, "holds": True, "flip_sets": []}]}]}
DB = {"crate": {"c1": {"id": "c1", "state": "sealed"}, "c2": {"id": "c2", "state": "open"}}}


def make_dir(root):
    """A v5 data folder of a made-up domain: O, rule set, rule table, facts, questions. No v4 file is copied."""
    from tracker.extract import ontology as ON
    d = os.path.join(root, DOM)
    os.makedirs(d)
    ON.save(make_o(), os.path.join(d, "O.json"))
    for name, doc in (("rule_set.json", RULE_SET), (f"rule_table_{DOM}.json", RULE_TABLE), ("facts.json", FACTS_DOC),
                      ("questions.json", {"questions": {}})):
        with open(os.path.join(d, name), "w") as f:
            json.dump(doc, f)
    return d


def v5hook():
    """A test hook marked as a v5 hook (make_v5_answers sets v5_doc = True on the real one)."""
    h = TG.hook(TG.P_DB)
    h.v5_doc = True
    return h


def history(*calls):
    h = [{"role": "system", "content": "policy"}, {"role": "user", "content": "ship crate c2"}]
    for i, (tool, args, out) in enumerate(calls):
        h.append(TG.call(tool, args, cid=f"c{i}"))
        h.append({"role": "tool", "tool_call_id": f"c{i}", "name": tool, "content": out})
    return h


def check(g, tool, args, h=None):
    return TG.check(g, RT.Conversation(), history() if h is None else h, tool, args)


class TestArmV5(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.dir = make_dir(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_registered(self):
        self.assertIn("tracker_v5", arms.ARMS)
        self.assertIs(arms.FACTORIES["tracker_v5"], arms._tracker_v5)
        self.assertEqual(arms.v5_files(DOM, self.dir)["o"], os.path.join(self.dir, "O.json"))

    def test_loads_and_blocks_on_the_live_database(self):
        s, info = arms.build("tracker_v5", DOM, mode="live", answers=v5hook(), data_dir=self.dir)
        self.assertEqual(info["arm"], "tracker_v5")
        self.assertIsNotNone(s.guard.v5)
        self.assertEqual(s.guard.info["state_source"], "live_db")
        self.assertTrue(callable(s.guard.state_source))
        with live_db.bind(DB):                              # a fake env: a plain data dict
            rec = check(s.guard, TOOL, {"crate_id": "c2"})
            ok = check(s.guard, TOOL, {"crate_id": "c1"})
        self.assertFalse(rec["action_allowed"])
        self.assertIn(FACT, [b["fact"] for b in rec["blocking_facts"]])
        self.assertTrue(ok["action_allowed"])
        self.assertEqual(rec["v4"]["state_errors"], [])
        self.assertEqual(rec["v4"]["fact_errors"], [])

    def test_made_up_domain_offline_check_reads_no_v4_file(self):
        """The v5 arm of a domain no v4 file knows: build and one check, offline."""
        import builtins
        real = builtins.open
        seen = []

        def spy(path, *a, **k):
            if isinstance(path, str) and os.path.abspath(path).startswith(os.path.join(env.ROOT, "data") + os.sep) \
                    and "questions.json" not in path and not os.path.abspath(path).startswith(
                        os.path.join(env.ROOT, "data", "v5")):
                seen.append(path)
            return real(path, *a, **k)
        builtins.open = spy
        try:
            s, info = arms.build("tracker_v5", DOM, mode="offline", data_dir=self.dir)
            rec = check(s.guard, TOOL, {"crate_id": "c2"})
        finally:
            builtins.open = real
        self.assertEqual(seen, [])
        self.assertEqual(info["arm"], "tracker_v5")
        self.assertIsNotNone(s.guard.v5)
        self.assertEqual(s.guard.info["state_source"], "empty_db")     # DOM has no env package
        self.assertFalse(rec["action_allowed"])             # no database offline: the fact takes its blocking value
        self.assertNotIn("state_build_error", json.dumps(rec["v4"]["state_errors"]))

    def test_write_tools_and_key_come_from_o(self):
        s, _ = arms.build("tracker_v5", DOM, mode="offline", data_dir=self.dir)
        g = s.guard
        self.assertEqual(g.write_tools, frozenset({TOOL}))
        self.assertIsNone(g.transfer_fact)
        rec = check(g, TOOL, {"crate_id": "c2"})
        self.assertEqual(rec["v4"]["write_key"], [TOOL, "c2"])

    def test_v5_ask_events_are_in_the_check_record(self):
        s, _ = arms.build("tracker_v5", DOM, mode="offline", data_dir=self.dir)
        g = s.guard
        g._tls.v5_events = []
        hook = g._hook(TG.hook(TG.P_DB))
        hook.push_event({"v5": "ask", "qid": "Q1", "branch": "window", "calls": []})
        hook.push_event({"v4": "reask"})
        self.assertEqual([e["qid"] for e in g._tls.v5_events], ["Q1"])
        rec = check(g, TOOL, {"crate_id": "c2"})
        self.assertEqual(rec["v4"]["v5_events"], [])

    def test_probe_pass_events_reach_the_record(self):
        """R3-6: an event pushed to the probe hook (empty_window) is in rec["v4"]["v5_events"]."""
        s, _ = arms.build("tracker_v5", DOM, mode="offline", data_dir=self.dir)
        g = s.guard
        real = g._run

        def run(n, entry, st, args, view, probe):
            probe.push_event({"v5": "ask", "qid": "Q9", "branch": "empty_window", "calls": []})
            return real(n, entry, st, args, view, probe)
        with mock.patch.object(g, "_run", run):
            rec = check(g, TOOL, {"crate_id": "c2"})
        self.assertIn("empty_window", [e["branch"] for e in rec["v4"]["v5_events"]])

    def test_v4_helper_in_a_v5_facts_file_is_refused(self):
        """R3-7: only O helpers and the v5 expression language; a v4 helper name is refused at build."""
        doc = json.loads(json.dumps(FACTS_DOC))
        doc["facts"][FACT]["parts"]["a"]["expr"] = "looked_up('crate')"
        with open(os.path.join(self.dir, "facts.json"), "w") as f:
            json.dump(doc, f)
        with self.assertRaises(G.FactFileProblem) as cm:
            arms.build("tracker_v5", DOM, mode="offline", data_dir=self.dir)
        self.assertIn("looked_up", str(cm.exception))

    def test_offline_source_label_and_broken_package(self):
        """R3-8: no package -> empty_db; a package that fails to import -> raises; a loaded one -> rebuilt."""
        from tracker.state import tau_copy
        s, _ = arms.build("tracker_v5", DOM, mode="offline", data_dir=self.dir)    # no env package for DOM
        self.assertEqual(s.guard.info["state_source"], "empty_db")
        with mock.patch.object(tau_copy, "load_data_fresh", side_effect=ImportError("bad dep")):
            with self.assertRaises(ImportError):
                arms.build("tracker_v5", DOM, mode="offline", data_dir=self.dir)
        with mock.patch.object(tau_copy, "load_data_fresh", side_effect=ModuleNotFoundError("no dep", name="numpy_x")):
            with self.assertRaises(ModuleNotFoundError):
                arms.build("tracker_v5", DOM, mode="offline", data_dir=self.dir)
        with mock.patch.object(tau_copy, "load_data_fresh", return_value=json.loads(json.dumps(DB))):
            s, _ = arms.build("tracker_v5", DOM, mode="offline", data_dir=self.dir)
        self.assertEqual(s.guard.info["state_source"], "rebuilt")

    def test_write_tag_comes_from_writes_only(self):
        """R3-10: kind "write" with writes false is not a write tool on any v5 path."""
        from tracker.extract import ontology as ON
        o = make_o()
        o.tools[1] = ON.Tool(name="look_up_crate", writes=False, kind="write", args=[])
        d = os.path.join(self.tmp, "m")
        os.makedirs(d)
        for n in os.listdir(self.dir):
            shutil.copy(os.path.join(self.dir, n), d)
        ON.save(o, os.path.join(d, "O.json"))
        s, _ = arms.build("tracker_v5", DOM, mode="offline", data_dir=d)
        self.assertEqual(s.guard.write_tools, frozenset({TOOL}))
        self.assertFalse(live_db.spec_from_o(o)["look_up_crate"]["changes_db"])

    def test_non_v5_hook_is_refused(self):                       # R3-5 (FU1): fail closed
        for bad in (TG.hook(TG.P_DB), object()):
            with self.assertRaises(ValueError) as cm:
                arms.build("tracker_v5", DOM, mode="live", answers=bad, data_dir=self.dir)
            self.assertIn("v5", str(cm.exception))

    def test_call_name_maps_to_the_rule_atom(self):               # FU9: a camelCase tool still matches its rules
        from tracker.guard import tracker as T
        g = object.__new__(T.Tracker)
        g.rule_set = {"tool_originals": {"change_booking": "changeBooking"}}
        self.assertEqual(g._rule_atom("changeBooking"), "change_booking")
        self.assertEqual(g._rule_atom("return_book"), "return_book")
        g.rule_set = {}                                           # v4 rule set: unchanged
        self.assertEqual(g._rule_atom("changeBooking"), "changeBooking")

    def test_camel_tool_circuit_is_found(self):                   # FU9, through the aspm of a real rule set
        from tracker.guard import tracker as T
        from method_tgr.rules import to_aspm
        rs = {"rules": [{"id": "1", "logic": "change_booking IMPLIES paid", "actions": ["change_booking"], "description": "d", "sentences": [], "action": "change_booking", "condition": "paid"}],
              "predicates": {"paid": {"description": "paid"}}, "action_names": ["change_booking"], "actions": {},
              "circuits": {"change_booking": ["1"]}, "tool_originals": {"change_booking": "changeBooking"}}
        g = object.__new__(T.Tracker)
        g.rule_set, g.aspm = rs, to_aspm(rs)
        atom = g._rule_atom("changeBooking")
        self.assertIn(atom, g.aspm.action_predicates)
        self.assertEqual(g.aspm.circuit([atom]), ["1"])

    def test_no_env_bound_is_a_state_error_not_a_silent_allow(self):
        s, _ = arms.build("tracker_v5", DOM, mode="live", answers=v5hook(), data_dir=self.dir)
        rec = check(s.guard, TOOL, {"crate_id": "c1"})
        self.assertFalse(rec["action_allowed"])
        errs = rec["v4"]["fact_errors"]
        self.assertTrue(errs)
        self.assertEqual({e["error"] for e in errs}, {"NoLiveDb"})
        self.assertTrue(all(e["kind"] == "fact_error" for e in errs))

    def test_policy_text_gives_today(self):
        with open(os.path.join(self.dir, "policy.txt"), "w") as f:
            f.write("The current time is 2024-05-15 15:00:00 EST.")
        with mock.patch.object(live_db, "live_source", wraps=live_db.live_source) as ls:
            arms.build("tracker_v5", DOM, mode="live", answers=v5hook(), data_dir=self.dir)
        self.assertIn("2024-05-15", ls.call_args.kwargs["policy_text"])
        with mock.patch.object(live_db, "live_source", wraps=live_db.live_source) as ls:
            os.remove(os.path.join(self.dir, "policy.txt"))
            arms.build("tracker_v5", DOM, mode="live", answers=v5hook(), data_dir=self.dir)
        self.assertIsNone(ls.call_args.kwargs["policy_text"])

    def test_v4_arm_is_unaffected(self):
        s, info = arms.build("tgr_tracker_v4", "retail", mode="offline")
        self.assertIsNone(s.guard.v5)
        self.assertIsNone(s.guard.state_source)
        self.assertEqual(info["arm"], "tgr_tracker_v4")
        self.assertEqual(G.load_rule_table("retail"), json.load(open(os.path.join(
            env.ROOT, "data", "rule_tables", "rule_table_retail.json"))))

    def test_v5_answers_hook_uses_the_v5_questions_file(self):
        from tracker.questions import questions as Q
        from tracker.runner import answers as RA
        base, _ = RA.make_answers_hook(True, None, "", 1.0, 10, lambda s: None, memory=True)
        with open(os.path.join(self.dir, "questions.json"), "w") as f:
            json.dump(dict(base.doc, _about="v5 marker"), f)
        h = RA.make_v5_answers(base, DOM, self.dir)
        self.assertIsInstance(h, Q.Questions)
        self.assertEqual(h.doc["_about"], "v5 marker")
        self.assertIsNot(h, base)
        self.assertIs(h.backend, base.backend)
        self.assertIs(h.store, base.store)

    def test_message_builder_runs_inside_bind_v5(self):
        from tracker.extract import runtime_v5 as R5
        seen = []
        real = R5.bind_v5

        import contextlib

        @contextlib.contextmanager
        def spy(*a, **k):
            seen.append("in")
            with real(*a, **k) as rt:
                yield rt
        s, _ = arms.build("tracker_v5", DOM, mode="live", answers=v5hook(), data_dir=self.dir)
        R5.bind_v5 = spy
        try:
            with live_db.bind(DB):
                check(s.guard, TOOL, {"crate_id": "c2"})
        finally:
            R5.bind_v5 = real
        self.assertGreaterEqual(len(seen), 2)               # the fact pass and the message builder

    def test_question_fact_with_no_answers_hook_blocks(self):         # FU12
        """answers=None offline: a v5 question fact has no hook, ctx.answers() raises MissingInput. The fact must
        take its blocking value, so the action is blocked (never allowed)."""
        doc = json.loads(json.dumps(FACTS_DOC))
        part = doc["facts"][FACT]["parts"]["a"]
        doc["facts"][FACT]["sources"] = ["question"]
        part.update({"source": "question", "expr": "ask_first_yes('K1', v5_window('K1'))", "question": "K1"})
        with open(os.path.join(self.dir, "facts.json"), "w") as f:
            json.dump(doc, f)
        s, _ = arms.build("tracker_v5", DOM, mode="offline", answers=None, data_dir=self.dir)
        rec = check(s.guard, TOOL, {"crate_id": "c1"})
        self.assertFalse(rec["action_allowed"])
        self.assertIn(FACT, [b["fact"] for b in rec["blocking_facts"]])

    def test_selectable_not_default(self):
        from tracker.runner import common as C, tasks as TK
        self.assertEqual(TK.parse_arms("tracker_v5"), ("tracker_v5",))
        self.assertEqual(TK.unit_arms(None, "retail", 0, ("tracker_v5",)), ("tracker_v5",))
        self.assertNotIn("tracker_v5", C.ARMS)
        self.assertTrue(all("tracker_v5" not in a for a in C.STEP_ARMS.values()))
        with self.assertRaises(C.RunRefused):
            TK.parse_arms("nope")

    def test_offline_variants(self):
        self.assertEqual(arms.register_offline(["v5"]), ["v5"])


if __name__ == "__main__":
    unittest.main()
