"""End to end v5 smoke: stage0 -> stage1 (fake backend) -> stage2 rules -> stage2 facts -> v4 validators, both domains.
No LLM call, no guard, no network. Output goes to a temp folder."""
import importlib.util
import json
import os
import tempfile
import unittest

from tracker import env

_spec = importlib.util.spec_from_file_location("v5_smoke", os.path.join(env.ROOT, "scripts", "v5_smoke.py"))
SMOKE = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(SMOKE)


class V5Smoke(unittest.TestCase):
    def run_domain(self, domain):
        with tempfile.TemporaryDirectory() as td:
            r = SMOKE.run_domain(domain, SMOKE.Path(td))
            self.assertEqual(r["drop_list"], [])
            self.assertEqual(r["drops"], 0)
            self.assertEqual(r["problems"], [])          # fact_file.validate + questions.check_doc + rule-table fill
            rtp = os.path.join(td, f"rule_table_{domain}.json")
            self.assertTrue(os.path.exists(rtp))
            with open(rtp, encoding="utf-8") as fh:
                rt = json.load(fh)                     # v4's rule table was built
            self.assertTrue(rt["rules"])
            for f in ("rule_set.json", "facts.json", "questions.json", "O.json", "policy.txt"):
                self.assertTrue(os.path.exists(os.path.join(td, f)), f)
            self.assertEqual(r["tagger_calls"], ["tag_" + domain])          # tags came through the real tagger path
            with open(os.path.join(td, "O.json"), encoding="utf-8") as fh:
                o = json.load(fh)
            writes = {t["name"]: t["writes"] for t in o["tools"]}
            self.assertFalse(writes["get_user_details"])
            self.assertTrue(writes["transfer_to_human_agents"])
            with open(os.path.join(td, "policy.txt"), encoding="utf-8") as fh:
                self.assertIn("policy", fh.read().lower())
        return r

    def test_tags_file_is_valid(self):
        for d in SMOKE.DOMAINS:
            with open(os.path.join(SMOKE.FIXTURES, d, "tags.json"), encoding="utf-8") as fh:
                rows = json.load(fh)["tools"]
            self.assertTrue(all(r["tag"] in ("read", "write") for r in rows))

    def test_airline(self):
        r = self.run_domain("airline")
        self.assertEqual((r["rules"], r["questions"], r["helpers"]), (5, 3, 1))   # r3 of C5 is folded as an exception

    def test_retail(self):
        r = self.run_domain("retail")
        self.assertEqual((r["rules"], r["questions"], r["helpers"]), (6, 2, 0))


if __name__ == "__main__":
    unittest.main()
