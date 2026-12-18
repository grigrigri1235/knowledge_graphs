"""Tests for the file stand-in backend (tracker.extract.backends) and its stage1 pending/resume branch.
No LLM, no network. Run: ~/venvs/tau-bench/bin/python -B -m unittest tests.test_extract_backends -v"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

from tracker.extract import backends as B
from tracker.extract import ontology as O
from tracker.extract import stage1 as S
from tracker.extract.splitter import split_policy
from tests.test_extract_stage1 import POLICY, NO_RULE, c2_draft, lib_o, rule, drops_of


class StandinTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name) / "standin"
        self.out = Path(self.tmp.name) / "out"

    def go(self):
        return S.run("library", B.FileBackend(self.d, S.draft_schema()), policy_text=POLICY, o0=lib_o(),
                     out_dir=self.out, log=lambda *_: None)

    def answer(self, cid, obj):
        self.d.mkdir(parents=True, exist_ok=True)
        (self.d / f"{cid}.answer.json").write_text(json.dumps(obj))

    def req(self, cid):
        return json.loads((self.d / f"{cid}.request.json").read_text())

    def test_missing_answer_is_pending_not_error(self):
        s = self.go()
        self.assertEqual(s["status"], "pending at C1")
        r = self.req("C1")
        self.assertEqual({"system", "user", "json_schema", "answer_file", "sha256", "key"}, set(r))
        self.assertTrue(r["answer_file"].endswith("C1.answer.json"))

    def test_request_equals_prompt_and_schema(self):
        self.go()
        prompt = json.loads((self.out / "C1.prompt.json").read_text())
        r = self.req("C1")
        self.assertEqual((r["system"], r["user"]), (prompt["system"], prompt["user"]))
        self.assertEqual(r["json_schema"], S.draft_schema())

    def test_resume_applies_answer_and_grows_o(self):
        self.go()
        self.answer("C1", NO_RULE)
        self.assertEqual(self.go()["status"], "pending at C2")
        self.answer("C2", c2_draft())
        self.assertEqual(self.go()["status"], "pending at C3")
        self.assertIn("fines_within_limit", self.req("C3")["user"])
        self.assertEqual(len(json.loads((self.out / "rules.partial.json").read_text())), 3)

    def test_bad_answer_dropped_by_real_checks(self):
        bad = dict(NO_RULE, no_rule_reason=None, rules=[rule("r1", "no_such_action_tool", "TRUE", ["S3"])])
        self.go()
        self.answer("C1", NO_RULE)
        self.go()
        self.answer("C2", bad)
        s = self.go()
        self.assertEqual(s["status"], "pending at C3")
        self.assertTrue([x for x in drops_of(self.out) if x["chunk"] == "C2"])
        self.assertEqual(json.loads((self.out / "rules.partial.json").read_text()), [])

    def test_stale_answer_refused(self):
        self.go()
        self.answer("C1", NO_RULE)
        self.go()
        self.answer("C2", NO_RULE)
        self.go()
        self.assertTrue((self.d / "C3.request.json").exists())
        self.answer("C3", NO_RULE)
        self.go()                                   # all complete, shas stored
        self.answer("C2", c2_draft())              # an earlier answer changes: C3 was made for another O
        with self.assertRaises(B.StaleAnswer):
            self.go()

    def test_answer_without_request_refused(self):
        self.answer("C1", NO_RULE)                 # no request file: the answer was not made for this request
        with self.assertRaises(B.StaleAnswer):
            self.go()

    def test_answer_with_request_missing_sha_refused(self):
        self.go()
        r = self.req("C1")
        r.pop("sha256")
        (self.d / "C1.request.json").write_text(json.dumps(r))
        self.answer("C1", NO_RULE)
        with self.assertRaises(B.StaleAnswer):
            self.go()

    def test_answer_not_reused_for_another_prompt(self):
        fb = B.FileBackend(self.d)
        with self.assertRaises(B.AnswerPending):
            fb.complete("k", {"system": "s", "user": "A"})
        self.answer("k", {"x": 1})
        fb.complete("k", {"system": "s", "user": "A"})
        with self.assertRaises(B.StaleAnswer):
            fb.complete("k", {"system": "s", "user": "B"})

    def test_pending_run_writes_partial_files_only(self):
        s = self.go()
        self.assertEqual(s["status"], "pending at C1")
        for n in ("O.json", "rules.json"):
            self.assertFalse((self.out / n).exists(), n)
        self.assertTrue((self.out / "O.partial.json").exists())
        self.assertTrue((self.out / "rules.partial.json").exists())
        self.answer("C1", NO_RULE)
        self.go()
        self.answer("C2", NO_RULE)
        self.go()
        self.answer("C3", NO_RULE)
        s = self.go()
        self.assertEqual(s["status"], "complete")
        self.assertTrue((self.out / "O.json").exists())
        self.assertFalse((self.out / "O.partial.json").exists())

    def test_any_key_schema_and_no_network(self):
        fb = B.FileBackend(self.d)
        sch = {"type": "object"}
        with self.assertRaises(B.AnswerPending):
            fb.complete("tag_demo", {"system": "s", "user": "u"}, schema=sch)
        self.assertEqual(self.req("tag_demo")["json_schema"], sch)
        self.answer("tag_demo", {"a": "read"})
        self.assertEqual(json.loads(fb.complete("tag_demo", {"system": "s", "user": "u"}, schema=sch)), {"a": "read"})
        self.assertNotIn("openai", sys.modules)

    def test_cli_renders_request(self):
        rc = S.main(["--domain", "library", "--backend", "standin", "--standin-dir", str(self.d),
                     "--policy", str(Path(self.tmp.name) / "p.txt"), "--o0", str(Path(self.tmp.name) / "o.json"),
                     "--out", str(self.out)]) if self._prep() else 1
        self.assertEqual(rc, 0)
        self.assertTrue((self.d / "C1.request.json").exists())

    def _prep(self):
        (Path(self.tmp.name) / "p.txt").write_text(POLICY)
        O.save(lib_o(), str(Path(self.tmp.name) / "o.json"))
        return True


if __name__ == "__main__":
    unittest.main()
