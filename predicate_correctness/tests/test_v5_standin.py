"""scripts/v5_standin.py on the made-up domain tests/fixtures/v5_nodeps/: PENDING step by step, then compiled files.
The stand-in answers are the fixture's canned ones, written as answer files. $0: no LLM call, no network."""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from tracker import env
from tracker.guard import arms

SPEC = importlib.util.spec_from_file_location("v5_standin", os.path.join(env.ROOT, "scripts", "v5_standin.py"))
SI = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SI)

FIX = Path(__file__).resolve().parent / "fixtures" / "v5_nodeps"
DOM = "library"
NO_RULE = {"no_rule_reason": "stand-in: no rule here", "rules": [], "code_items": [], "question_items": [],
           "subtypes": [], "helper_items": []}


class StandIn(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.dir = Path(self.tmp) / "run"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def go(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code, summary = SI.run(DOM, self.dir, str(FIX / "policy.txt"), str(FIX / "v5_nodeps_env"), "v5_nodeps_env")
        return code, summary, buf.getvalue()

    def pending(self, key, where):
        code, summary, out = self.go()
        self.assertEqual(code, 3, out)
        self.assertIsNone(summary)
        lines = out.strip().splitlines()
        self.assertEqual(len(lines), 1)
        req = self.dir / where / f"{key}.request.json"
        self.assertEqual(lines[0], f"PENDING {req.resolve()}")
        self.assertTrue(req.is_file())
        self.assertFalse((self.dir / "compiled").exists())          # nothing that looks final
        return req

    def answer(self, req, text):
        Path(str(req).replace(".request.json", ".answer.json")).write_text(text, encoding="utf-8")

    def run_to_end(self, break_expr=False, c3_edit=None):
        req = self.pending(f"tag_{DOM}", "tagger")
        self.assertIn("json_schema", json.loads(req.read_text()))
        self.answer(req, (FIX / "tagger_answer.json").read_text())
        for _ in range(20):
            code, summary, out = self.go()
            if code != 3:
                return code, summary, out
            key = Path(out.split()[1]).name.split(".")[0]
            canned = FIX / "drafts" / f"{key}.json"
            text = canned.read_text() if canned.exists() else json.dumps(NO_RULE)
            if break_expr and key == "C3":
                text = text.replace("loan__status == 'open'", "loan__status ==")      # a syntax error: a stub
            if c3_edit and key == "C3":
                text = text.replace(*c3_edit)
            self.answer(Path(out.split()[1]), text)
        self.fail("never completed")

    def test_pending_steps_then_compiled_and_arm_builds(self):
        code, s, out = self.run_to_end()
        self.assertEqual(code, 0, out)
        self.assertEqual(s["rules"], 3)
        self.assertEqual(s["problems"], [])
        self.assertEqual(s["unexpected_drops"], 0)
        self.assertEqual(s["lost_sentences"], [])
        self.assertEqual(json.loads((self.dir / "summary.json").read_text())["rules"], 3)
        c = self.dir / "compiled"
        for f in ("O.json", "rule_set.json", f"rule_table_{DOM}.json", "facts.json", "questions.json", "policy.txt"):
            self.assertTrue((c / f).is_file(), f)
        self.assertTrue((self.dir / "O0.json").is_file())
        sys.path.insert(0, str(FIX))
        try:
            st, info = arms.build("tracker_v5", DOM, mode="offline", data_dir=str(c))
        finally:
            sys.path.remove(str(FIX))
        self.assertEqual(info["arm"], "tracker_v5")

    def test_fixture_lists_no_dropped_rules_and_the_uncited_sentences(self):
        code, s, out = self.run_to_end()
        self.assertEqual(s["dropped_rules"], [])
        self.assertEqual(s["uncited_sentences"], {"C2": ["S1", "S2"]})
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            SI.main(["--domain", DOM, "--dir", str(self.dir), "--policy", str(FIX / "policy.txt"),
                     "--env-root", str(FIX / "v5_nodeps_env"), "--package", "v5_nodeps_env"])
        self.assertIn("dropped_rules=[]", buf.getvalue())
        self.assertIn("uncited_sentences={'C2': ['S1', 'S2']}", buf.getvalue())

    def test_forced_drop_is_listed_with_reason_and_its_sentence_becomes_uncited(self):
        for edit in (('"borrow_book"', '"no_such_action"'),
                     ('"condition": "get_member__member_id_ok_call"', '"condition": "no_such_predicate"')):
            with self.subTest(edit=edit):
                shutil.rmtree(self.dir, ignore_errors=True)
                code, s, out = self.run_to_end(c3_edit=edit)
                self.assertEqual(code, 0, out)
                self.assertEqual([x["id"] for x in s["dropped_rules"]], ["C3.r1"])
                d = s["dropped_rules"][0]
                self.assertTrue(d["reason"], d)
                self.assertEqual(d["sentences"], ["S3"])
                self.assertEqual(s["uncited_sentences"], {"C2": ["S1", "S2"], "C3": ["S3"]})
                self.assertEqual(json.loads((self.dir / "summary.json").read_text())["dropped_rules"], s["dropped_rules"])

    def test_stub_rate_under_limit_is_reported(self):
        code, s, out = self.run_to_end()
        self.assertEqual(code, 0, out)
        self.assertEqual((s["stub_rate"], s["rules_reaching_stub"], s["failed"]), (0.0, 0.0, False))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = SI.main(["--domain", DOM, "--dir", str(self.dir), "--policy", str(FIX / "policy.txt"),
                          "--env-root", str(FIX / "v5_nodeps_env"), "--package", "v5_nodeps_env"])
        self.assertEqual(rc, 0)
        self.assertIn("stub_rate=0.0%", buf.getvalue())
        self.assertNotIn("STUB RATE", buf.getvalue())

    def test_forced_stub_over_limit_exits_5_and_keeps_files(self):
        code, s, out = self.run_to_end(break_expr=True)
        self.assertEqual(code, 5, out)
        self.assertEqual(len(s["stubs"]), 1)
        self.assertGreater(s["stub_rate"], 10.0)
        self.assertGreater(s["rules_reaching_stub"], 0.0)
        self.assertTrue(s["failed"])
        self.assertTrue(json.loads((self.dir / "summary.json").read_text())["failed"])
        self.assertTrue((self.dir / "compiled" / "rule_set.json").is_file())
        err = io.StringIO()
        out2 = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(out2):
            rc = SI.main(["--domain", DOM, "--dir", str(self.dir), "--policy", str(FIX / "policy.txt"),
                          "--env-root", str(FIX / "v5_nodeps_env"), "--package", "v5_nodeps_env"])
        self.assertEqual(rc, 5)
        self.assertIn("STUB RATE", out2.getvalue())
        self.assertIn("above limit 10%", out2.getvalue())
        with contextlib.redirect_stdout(io.StringIO()):                # a looser limit passes
            rc = SI.main(["--domain", DOM, "--dir", str(self.dir), "--policy", str(FIX / "policy.txt"),
                          "--env-root", str(FIX / "v5_nodeps_env"), "--package", "v5_nodeps_env",
                          "--max-stub-rate", "100"])
        self.assertEqual(rc, 0)

    def test_rerun_is_idempotent(self):
        self.run_to_end()
        before = (self.dir / "summary.json").read_text()
        code, s, _ = self.go()
        self.assertEqual(code, 0)
        self.assertEqual((self.dir / "summary.json").read_text(), before)

    def test_stale_answer_is_refused(self):
        req = self.pending(f"tag_{DOM}", "tagger")
        self.answer(req, (FIX / "tagger_answer.json").read_text())
        code, _, out = self.go()                                     # now at stage 1, C1
        self.assertEqual(code, 3)
        # change the tagger request (an earlier answer changed): the saved tagger answer no longer matches
        rq = json.loads(req.read_text())
        rq["sha256"] = "0" * 64
        req.write_text(json.dumps(rq))
        with self.assertRaises(SI.StaleAnswer):
            self.go()
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            rc = SI.main(["--domain", DOM, "--dir", str(self.dir), "--policy", str(FIX / "policy.txt"),
                          "--env-root", str(FIX / "v5_nodeps_env"), "--package", "v5_nodeps_env"])
        self.assertEqual(rc, 4)
        self.assertIn("STALE", err.getvalue())


if __name__ == "__main__":
    unittest.main()
