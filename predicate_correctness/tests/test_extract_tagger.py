"""Tests for tracker.extract.tagger (LLM read/write tagger). Fake backend only: no network, no paid call.

Run from predicate_correctness/:  ~/venvs/tau-bench/bin/python -B -m unittest tests.test_extract_tagger -v
"""
import json
import unittest

from tracker.extract import stage0, tagger


def info(name, desc="", props=None):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props or {"x_id": {"type": "string"}}}}}


INFOS = [info("find_things", "Look up things."), info("make_thing", "Make a thing."), info("poke", "Does stuff.")]


class Fake:
    def __init__(self, answer):
        self.answer, self.calls = answer, []

    def complete(self, key, messages, schema=None):
        self.calls.append((key, messages, schema))
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer if isinstance(self.answer, str) else json.dumps(self.answer)


def rows(**tags):
    return {"tools": [{"tool": n, "tag": t, "reason": "r"} for n, t in tags.items()]}


class TaggerTest(unittest.TestCase):
    def test_good_answer(self):
        fb = Fake(rows(find_things="read", make_thing="write", poke="read"))
        log = []
        out = tagger.tag_tools(fb, "dom", INFOS, log)
        self.assertEqual(out, {"find_things": False, "make_thing": True, "poke": False})
        key, msg, schema = fb.calls[0]
        self.assertEqual(key, "tag_dom")
        self.assertIs(schema, tagger.SCHEMA)
        self.assertEqual(set(msg), {"system", "user"})
        self.assertFalse(any("fallback" in l for l in log))

    def test_prompt_shows_only_name_description_arguments(self):
        msg = tagger.build_messages(INFOS)
        for w in ("find_things", "Look up things.", "x_id"):
            self.assertIn(w, msg["user"])
        self.assertEqual(set(tagger.tool_view(INFOS[0])), {"name", "description", "arguments"})

    def test_unclear_and_missing_and_invalid_are_write(self):
        fb = Fake(rows(find_things="unclear", make_thing="banana"))      # poke missing
        log = []
        out = tagger.tag_tools(fb, "dom", INFOS, log)
        self.assertEqual(out, {"find_things": True, "make_thing": True, "poke": True})
        self.assertEqual(sum("fallback" in l for l in log), 3)

    def test_whole_answer_failed(self):
        for ans in ("not json", "{}", '{"tools": 3}', RuntimeError("boom")):
            with self.subTest(ans=str(ans)):
                log = []
                out = tagger.tag_tools(Fake(ans), "dom", INFOS, log)
                self.assertEqual(out, {n: True for n in ("find_things", "make_thing", "poke")})
                self.assertTrue(any("whole answer failed" in l for l in log))

    def test_junk_rows_and_unknown_tools_logged(self):
        ans = rows(find_things="read", make_thing="read", poke="read", ghost="read")
        ans["tools"].append("junk")
        ans["tools"].append({"tool": "find_things", "tag": "write", "reason": "dup"})
        log = []
        out = tagger.tag_tools(Fake(ans), "dom", INFOS, log)
        self.assertEqual(out["find_things"], False)                      # first answer wins
        self.assertNotIn("ghost", out)
        self.assertEqual(sum("fallback" in l for l in log), 3)

    def test_through_stage0(self):
        tables = {"things": {f"t{i}": {"thing_id": f"t{i}"} for i in range(4)}}
        infos = [info("find_things", "Look up.", {"thing_id": {"type": "string"}}),
                 info("make_thing", "Make.", {"thing_id": {"type": "string"}}), info("poke", "?")]
        tg = tagger.make_tagger(Fake(rows(find_things="read", make_thing="write", poke="unclear")))
        o, log = stage0.build("dom", tables, infos, tagger=tg)
        self.assertEqual([o.tool(n).kind for n in ("find_things", "make_thing", "poke")], ["read", "write", "write"])
        self.assertTrue(any("tagged unclear" in l for l in log))

    def test_no_domain_words(self):
        src = (tagger.PROMPT.read_text() + open(tagger.__file__).read()).lower()
        for w in ("airline", "retail", "tau", "flight", "order", "gold", "changes_db", "tool_table"):
            self.assertNotIn(w, src)


if __name__ == "__main__":
    unittest.main()
