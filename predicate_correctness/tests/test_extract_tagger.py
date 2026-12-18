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


def erows(**tags):
    """tags: name -> (tag, target_arg, target_type)"""
    return {"tools": [{"tool": n, "tag": t[0], "target_arg": t[1], "target_type": t[2], "reason": "r"}
                      for n, t in tags.items()]}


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

    def test_effects_come_back_per_tool(self):
        fb = Fake(erows(find_things=("read", None, None), make_thing=("update", "x_id", "thing"),
                        poke=("create", None, "thing")))
        log = []
        out = tagger.tag_effects(fb, "dom", INFOS, log)
        self.assertEqual(out["find_things"], {"tag": "read", "target_arg": None, "target_type": None})
        self.assertEqual(out["make_thing"], {"tag": "update", "target_arg": "x_id", "target_type": "thing"})
        self.assertEqual(out["poke"]["tag"], "create")
        self.assertEqual(len(fb.calls), 1)                                  # one call
        enum = tagger.SCHEMA["properties"]["tools"]["items"]["properties"]["tag"]["enum"]
        self.assertEqual(enum, ["read", "update", "create", "unclear"])
        self.assertEqual(tagger.tag_tools(Fake(erows(find_things=("read", None, None), make_thing=("update", "x_id", "thing"),
                                                     poke=("create", None, "thing"))), "dom", INFOS, []),
                         {"find_things": False, "make_thing": True, "poke": True})
        self.assertFalse(any("fallback" in l for l in log))

    def test_bad_or_missing_effect_tag_is_unclear(self):
        out = tagger.tag_effects(Fake(rows(find_things="banana", make_thing="unclear")), "dom", INFOS, [])
        self.assertEqual([out[n]["tag"] for n in ("find_things", "make_thing", "poke")], ["unclear"] * 3)

    def test_prompt_has_the_parent_line_and_no_domain_words(self):
        low = tagger.PROMPT.read_text().lower()
        self.assertIn("adding a record under a parent is \"create\", even if the parent's id is an argument", low)
        for w in ("target_arg", "target_type"):
            self.assertIn(w, low)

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
        for ans in ("not json", "{}", '{"tools": 3}', "null", "[]"):
            with self.subTest(ans=str(ans)):
                log = []
                out = tagger.tag_tools(Fake(ans), "dom", INFOS, log)
                self.assertEqual(out, {n: True for n in ("find_things", "make_thing", "poke")})
                self.assertTrue(any("whole answer failed" in l for l in log))

    def test_backend_errors_propagate(self):
        from tracker.extract import backends
        for exc in (RuntimeError("boom"), backends.AnswerPending("k", "r", "a"), backends.StaleAnswer("s")):
            with self.subTest(exc=type(exc).__name__):
                with self.assertRaises(type(exc)):
                    tagger.tag_tools(Fake(exc), "dom", INFOS, [])

    def test_file_backend_no_answer_aborts(self):
        import tempfile
        from tracker.extract import backends
        with tempfile.TemporaryDirectory() as d:
            fb = backends.FileBackend(d)
            with self.assertRaises(backends.AnswerPending):
                tagger.tag_tools(fb, "zz", INFOS, [])

    def test_duplicate_conflict_is_write(self):
        for order in (("read", "write"), ("write", "read")):
            ans = rows(find_things="read", make_thing="write", poke="read")
            ans["tools"] += [{"tool": "poke", "tag": order[1], "reason": "x"}]
            ans["tools"][2]["tag"] = order[0]
            log = []
            out = tagger.tag_tools(Fake(ans), "dom", INFOS, log)
            self.assertEqual(out["poke"], True)
            self.assertTrue(any("twice" in l for l in log))
        ans = rows(find_things="read", make_thing="write", poke="read")
        ans["tools"].append({"tool": "poke", "tag": "read", "reason": "again"})
        self.assertEqual(tagger.tag_tools(Fake(ans), "dom", INFOS, [])["poke"], False)

    def test_only_exact_read_is_read(self):
        for bad in (False, True, "READ", " read", "Read ", None, 0):
            with self.subTest(tag=bad):
                ans = rows(find_things="read", make_thing="write")
                ans["tools"].append({"tool": "poke", "tag": bad, "reason": "r"})
                self.assertEqual(tagger.tag_tools(Fake(ans), "dom", INFOS, [])["poke"], True)

    def test_prompt_has_no_benchmark_tool_names(self):
        low = tagger.PROMPT.read_text().lower()
        for w in (r"\bget_", "details", "calculate", "think", "transfer"):
            self.assertIsNone(__import__("re").search(w, low), w)

    def test_junk_rows_and_unknown_tools_logged(self):
        ans = rows(find_things="read", make_thing="read", poke="read", ghost="read")
        ans["tools"].append("junk")
        ans["tools"].append({"tool": "find_things", "tag": "write", "reason": "dup"})
        log = []
        out = tagger.tag_tools(Fake(ans), "dom", INFOS, log)
        self.assertEqual(out["find_things"], True)                       # conflicting duplicate: write
        self.assertNotIn("ghost", out)
        self.assertEqual(sum("fallback" in l for l in log), 4)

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
