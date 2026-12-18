"""P9a: the tracker_v5 arm (tracker/guard/arms.py). No LLM call, no network. A tiny v5 data folder is made in a temp
dir from v4's retail rule set, fact file and rule table, with the real retail O0 and an empty v5 question file, so the
test checks the wiring (paths, bind_v5, live state source), not the rule content."""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest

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


def make_dir(root):
    d = os.path.join(root, "retail")
    os.makedirs(d)
    shutil.copy(os.path.join(env.data("rules"), "retail", "rule_set.json"), d)
    shutil.copy(os.path.join(env.ROOT, "data", "rule_tables", "rule_table_retail.json"), d)
    shutil.copy(G.default_facts_path("retail"), os.path.join(d, "facts.json"))
    shutil.copy(os.path.join(env.ROOT, "data", "v5", "retail", "O0.json"), os.path.join(d, "O0.json"))
    with open(os.path.join(d, "questions.json"), "w") as f:
        json.dump({"questions": {}}, f)
    return d


class TestArmV5(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.dir = make_dir(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_registered(self):
        self.assertIn("tracker_v5", arms.ARMS)
        self.assertIs(arms.FACTORIES["tracker_v5"], arms._tracker_v5)
        self.assertEqual(arms.v5_files("retail", self.dir)["o"], os.path.join(self.dir, "O0.json"))

    def test_loads_and_blocks_on_the_live_database(self):
        s, info = arms.build("tracker_v5", "retail", mode="live", answers=TG.hook(TG.P_DB), data_dir=self.dir)
        self.assertEqual(info["arm"], "tracker_v5")
        self.assertIsNotNone(s.guard.v5)
        self.assertEqual(s.guard.info["state_source"], "live_db")
        self.assertTrue(callable(s.guard.state_source))
        h = TG.delivered_history()
        with live_db.bind(TG.S.load_db("retail")):          # a fake env: a plain data dict
            rec = TG.check(s.guard, RT.Conversation(), h, "cancel_pending_order", TG.DELIVERED_CALL)
        self.assertFalse(rec["action_allowed"])
        self.assertIn("order_status_checked_pending", [b["fact"] for b in rec["blocking_facts"]])

    def test_no_env_bound_is_a_state_error_not_a_silent_allow(self):
        s, _ = arms.build("tracker_v5", "retail", mode="live", answers=TG.hook(TG.P_DB), data_dir=self.dir)
        rec = TG.check(s.guard, RT.Conversation(), TG.delivered_history(), "cancel_pending_order", TG.DELIVERED_CALL)
        self.assertFalse(rec["action_allowed"])
        errs = rec["v4"]["fact_errors"]
        self.assertTrue(errs)
        self.assertEqual({e["error"] for e in errs}, {"NoLiveDb"})
        self.assertTrue(all(e["kind"] == "fact_error" for e in errs))

    def test_offline_uses_the_rebuilt_database(self):
        s, info = arms.build("tracker_v5", "retail", mode="offline", data_dir=self.dir)
        self.assertIsNone(s.guard.state_source)
        self.assertEqual(s.guard.info["state_source"], "rebuilt")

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
        h = RA.make_v5_answers(base, "retail", self.dir)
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
        s, _ = arms.build("tracker_v5", "retail", mode="live", answers=TG.hook(TG.P_DB), data_dir=self.dir)
        R5.bind_v5 = spy
        try:
            with live_db.bind(TG.S.load_db("retail")):
                TG.check(s.guard, RT.Conversation(), TG.delivered_history(), "cancel_pending_order", TG.DELIVERED_CALL)
        finally:
            R5.bind_v5 = real
        self.assertGreaterEqual(len(seen), 2)               # the fact pass and the message builder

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
