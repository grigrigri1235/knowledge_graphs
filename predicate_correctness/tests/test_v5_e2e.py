"""scripts/v5_e2e.py: the tracker_v5 arm offline on saved v4 conversations, fake backend, $0. Standard library only."""
import importlib.util
import os
import tempfile
import unittest
from pathlib import Path

from tracker import env

_spec = importlib.util.spec_from_file_location("v5_e2e", os.path.join(env.ROOT, "scripts", "v5_e2e.py"))
E2E = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(E2E)

RETAIL = "stage_a.luna.tgr_frozen|retail/4/0"
AIRLINE = "ours.p10_luna_train|airline/12/0"


class V5E2E(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.td.name)
        E2E.compile_smoke(E2E.DOMAINS, cls.folder)

    @classmethod
    def tearDownClass(cls):
        cls.td.cleanup()

    def run_one(self, domain, key, **kw):
        return E2E.run_conversation(domain, self.folder, E2E.find_conv(key), **kw)

    def test_compiled_o_is_at_the_folder_root(self):
        self.assertTrue((self.folder / "airline" / "O.json").is_file())

    def test_retail_every_action_checked_and_asks(self):
        r = self.run_one("retail", RETAIL)
        self.assertTrue(r["loaded"])
        self.assertEqual(r["exceptions"], [])
        self.assertEqual(r["checks"], r["actions"])
        self.assertGreater(r["blocks"], 0)
        self.assertGreater(r["asks"], 0)
        self.assertGreater(r["window_events"], 0)
        self.assertEqual(r["state_source"], "rebuilt")                 # offline: not LiveState
        self.assertEqual(r["fake_backend"], "tracker.questions.questions.FakeBackend")

    def test_no_workarounds_left(self):
        for name in ("workarounds", "patch_sorted", "_natural", "_find_v5_events"):
            self.assertFalse(hasattr(E2E, name), name)

    def test_yes_path_resolves_and_rule_ids_are_readable(self):
        r = self.run_one("retail", RETAIL)
        self.assertGreater(r["results"].get("yes", 0), 0)                # the allow path runs
        self.assertGreater(r["quote_ok"], 0)
        self.assertTrue(all("." in k for k in r["fired"]), dict(r["fired"]))   # "C1.r2", not "1"

    def test_make_v5_answers_sets_backend_doc(self):
        from tracker.runner import answers as A
        from tracker.scoring.offline import offline_eval as OE
        backend = E2E.make_v5_fake("yes")
        hook = OE.make_questions(backend, OE._Q().MemoryStore())
        ans = A.make_v5_answers(hook, "retail", data_dir=str(self.folder / "retail"))
        self.assertIsNone(backend.doc)                                  # the shared backend is not changed (R3-4)
        self.assertIn("questions", ans.doc)

    def test_fake_quotes_latest_message_of_required_speaker(self):
        b = E2E.make_v5_fake("yes")
        b.doc = {"questions": {"Q": {"quote_speaker": "agent"}}}
        span = ["user: hello there", "agent: first reply", "user: thanks a lot", "agent: second reply here"]
        out = b.answer(qid="Q", inputs={"span": span}, norm={}, key="k")
        self.assertEqual((out["answer"], out["quote"]), ("yes", "second reply here"))
        out = b.answer(qid="Q", inputs={"span": ["user: only the user"]}, norm={}, key="k2")
        self.assertEqual(out["answer"], "no")

    def test_airline_loads_with_added_helper(self):
        r = self.run_one("airline", AIRLINE)
        self.assertTrue(r["loaded"], r["exceptions"])
        self.assertEqual(r["checks"], r["actions"])

    def test_judge_and_zero_paid_calls(self):
        rs = [self.run_one("retail", RETAIL)]
        v = E2E.judge(rs)
        self.assertTrue(all(list(v.values())[:4]), v)
        ev = E2E.evidence()
        self.assertEqual(ev["network_events"], 0)

    def test_judge_fails_on_no_result(self):
        self.assertFalse(any(list(E2E.judge([]).values())[:4]))


if __name__ == "__main__":
    unittest.main()
