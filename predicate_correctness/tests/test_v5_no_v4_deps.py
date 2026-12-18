"""Acceptance test of the rule "no dependency on hand-made per-domain v4 files on the v5 path" (study/0b_v4_deps.md s.2).

A made-up domain ("library", fixture folder tests/fixtures/v5_nodeps/) runs from Stage 0 through the tracker_v5 guard arm.
Stage 0 (package= the fixture env, tags from a tagger with a fake backend) -> Stage 1 (FakeBackend, canned draft per chunk)
-> Stage 2 rules and facts + the v4 validators -> arm built offline (live mode and offline mode) on the compiled folder ->
checks on a short made-up conversation (one allowed read, one blocked write, one question asked through the window rule).

Tripwire (class Tripwire): every v4 per-domain loader is patched to raise and open() / io.open / Path.open fail on any
read under predicate_correctness/data/ or under the tau_bench envs folder. No exception is allowed ("none" in the brief).
Standard library only; no network, no LLM call.

Run from predicate_correctness/:  ~/venvs/tau-bench/bin/python -B -m unittest tests.test_v5_no_v4_deps -v
"""
from __future__ import annotations

import builtins
import contextlib
import io
import json
import os
import pathlib
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tracker import env
env.setup_imports("tau")

from tracker.extract import draft as D                      # noqa: E402
from tracker.extract import ontology as ON                  # noqa: E402
from tracker.extract import stage0, stage1, tagger          # noqa: E402
from tracker.extract import stage2_facts as SF              # noqa: E402
from tracker.extract import stage2_rules as SR              # noqa: E402
from tracker.extract.splitter import split_policy           # noqa: E402
from tracker.facts import expr as EX                        # noqa: E402
from tracker.facts import fact_file as FF                   # noqa: E402
from tracker.facts import rule_table as RT                  # noqa: E402
from tracker.guard import arms                              # noqa: E402
from tracker.guard import block_memory as BM                # noqa: E402
from tracker.questions import questions as Q                # noqa: E402
from tracker.state import live_db                           # noqa: E402
from tracker.state import state as S                        # noqa: E402
from tracker.state import tau_copy                          # noqa: E402

FIX = Path(__file__).resolve().parent / "fixtures" / "v5_nodeps"
ENV_ROOT = FIX / "v5_nodeps_env"
PACKAGE = "v5_nodeps_env"
DOM = "library"                                              # made up: in no v4 file, not airline or retail
DATA_DIR = os.path.abspath(os.path.join(env.ROOT, "data"))
ENVS_DIR = os.path.abspath(tau_copy.ENVS_DIR)
FORBIDDEN = (DATA_DIR, ENVS_DIR)                             # a read under one of these is a v4 / tau-bench data read


# ------------------------------------------------------------------------------------------------ the tripwire
class V4Read(AssertionError):
    """A v4 per-domain loader or a v4 data file was touched."""


class Tripwire:
    """Context manager. Patches the v4 per-domain loaders to raise V4Read and watches file reads.
    `hits` lists every touch (a raise inside library code may be caught by it, so the test also asserts hits == [])."""

    def __init__(self, forbidden=FORBIDDEN, allowed=()):
        self.forbidden = tuple(os.path.abspath(p) for p in forbidden)
        self.allowed = tuple(os.path.abspath(p) for p in allowed)
        self.hits = []
        self.probes = []                                      # env-package lookups by domain name (not v4 data), see below
        self._stack = contextlib.ExitStack()

    def _bad(self, path):
        try:
            p = os.path.abspath(os.fspath(path))
        except TypeError:                                     # a file descriptor
            return False
        if any(p == a or p.startswith(a + os.sep) for a in self.allowed):
            return False
        return any(p == f or p.startswith(f + os.sep) for f in self.forbidden)

    def _loader(self, name):
        def raiser(*a, **k):
            self.hits.append(f"loader {name}")
            raise V4Read(f"v4 per-domain loader called: {name}")
        return raiser

    def __enter__(self):
        st = self._stack
        for obj, attr in ((S, "tool_table"), (BM, "tool_table"), (EX, "domain_kinds"), (stage0, "tag_write_tools"),
                          (tau_copy, "policy_text"), (tau_copy, "preload"),
                          (tau_copy, "tools"), (Q, "load_questions")):
            if hasattr(obj, attr):
                st.enter_context(mock.patch.object(obj, attr, self._loader(f"{obj.__name__}.{attr}")))

        def probe(domain, *a, **k):
            """arms.offline_v5_source (arms.py:96) asks for the env package of the domain and falls back when there is
            none. That is the env itself, not a hand-made v4 file: recorded, answered as "no such package"."""
            self.probes.append(domain)
            raise ModuleNotFoundError(f"no env package for {domain!r} (tripwire probe)")
        st.enter_context(mock.patch.object(tau_copy, "load_data_fresh", probe))
        missing = pathlib.Path("/nonexistent/v4/tool_table.json")
        st.enter_context(mock.patch.object(S, "TOOL_TABLE_PATH", str(missing)))
        st.enter_context(mock.patch.object(stage0, "TOOL_TABLE", missing))
        st.enter_context(mock.patch.object(S, "_TABLE", None))
        real_open, real_io_open, real_path_open = builtins.open, io.open, pathlib.Path.open
        me = self

        def guard(real):
            def spy(file, *a, **k):
                if me._bad(file):
                    me.hits.append(f"open {os.fspath(file)}")
                    raise V4Read(f"v4 data file opened: {os.fspath(file)}")
                return real(file, *a, **k)
            return spy

        def path_open(path, *a, **k):
            if me._bad(path):
                me.hits.append(f"open {path}")
                raise V4Read(f"v4 data file opened: {path}")
            return real_path_open(path, *a, **k)
        st.enter_context(mock.patch.object(builtins, "open", guard(real_open)))
        st.enter_context(mock.patch.object(io, "open", guard(real_io_open)))
        st.enter_context(mock.patch.object(pathlib.Path, "open", path_open))
        return self

    def __exit__(self, *exc):
        self._stack.close()
        return False


# ------------------------------------------------------------------------------------------------ the made-up pipeline
class TagBackend:
    """Fake backend of the tagger: returns the canned answer file."""
    name = "fake_tag"

    def __init__(self):
        self.keys = []

    def complete(self, key, messages, schema=None):
        self.keys.append(key)
        return (FIX / "tagger_answer.json").read_text(encoding="utf-8")


def compile_library(out: Path, wire: Tripwire):
    """Stage 0 -> Stage 1 -> Stage 2 -> files in out/<DOM>. Returns (O, rule_set, problems, tag_backend, stage1 summary)."""
    d = out / DOM
    d.mkdir(parents=True)
    tb = TagBackend()
    o0, log = stage0.build_domain(DOM, str(ENV_ROOT), PACKAGE, tagger=tagger.make_tagger(tb))
    policy = (FIX / "policy.txt").read_text(encoding="utf-8")
    s1 = stage1.run(DOM, stage1.FakeBackend(str(FIX / "drafts")), policy_text=policy, o0=o0, out_dir=d / "stage1",
                    log=lambda *_: None)
    o = ON.load(str(d / "stage1" / "O.json"))
    rules = [D.rule_from_dict(r) for r in json.loads((d / "stage1" / "rules.json").read_text())]
    _chunks, sentences = split_policy(policy)
    rule_set = SR.compile_rules(o, rules, sentences, DOM)
    used, pol = {n: [] for n in rule_set["predicates"]}, {}
    for r in rule_set["rules"]:
        for n in D.condition_atoms(r["condition"]):
            used[n] = sorted(set(used[n]) | {r["action"]})
            pol[n] = sorted(set(pol.get(n, [])) | set(r["sentences"]))
    info = FF.fact_rules(RT.build_table(rule_set))
    blocking = {n: {"blocking_value": (info.get(n, {}).get("blocking") or [False])[0], "policy": pol[n]} for n in used}
    facts, questions = SF.compile_facts(o, used, blocking, domain=DOM)
    rule_set, facts = SF.finalize(rule_set, facts)
    paths = SR.write_rule_files(rule_set, str(d), DOM)
    rule_table = json.loads(Path(paths["rule_table"]).read_text())
    problems = SF.fill_from_rule_table(facts, rule_table)
    problems += SF.check(facts, questions, DOM, o, rule_set, rule_table)           # the v4 validators, fed from O
    SF.write_files(facts, questions, str(d))
    shutil.copy(d / "stage1" / "O.json", d / "O.json")                              # the arm reads <dir>/O.json
    shutil.copy(FIX / "policy.txt", d / "policy.txt")
    return o, rule_set, problems, tb, s1, log


def load_db():
    """The live database: the tables of the fixture env (type table name -> id -> row)."""
    return {p.stem: json.loads(p.read_text()) for p in (ENV_ROOT / DOM / "data").glob("*.json")}


def msg_call(tool, args, cid):
    return {"role": "assistant", "content": None, "tool_calls": [
        {"id": cid, "type": "function", "function": {"name": tool, "arguments": json.dumps(args)}}]}


def history(*events):
    """A short chat. events: ("user"|"agent", text) or ("call", tool, args, output)."""
    h = [{"role": "system", "content": "You are a library agent."}]
    for i, ev in enumerate(events):
        if ev[0] == "user":
            h.append({"role": "user", "content": ev[1]})
        elif ev[0] == "agent":
            h.append({"role": "assistant", "content": ev[1]})
        else:
            h += [msg_call(ev[1], ev[2], f"c{i}"),
                  {"role": "tool", "tool_call_id": f"c{i}", "name": ev[1], "content": ev[3]}]
    return h


def check(guard, h, tool, args, n_exec=0):
    from method_tgr import runtime as RTm                                   # runner copy (path set by arms)
    from repro_online.guards import make_step
    return guard._step(RTm.Conversation(), make_step(h, msg_call(tool, args, "pending"), n_exec))


def fake_answers(qdoc, word):
    """The v5 answers hook on a fake backend that gives `word` to every question, quoting from the given doc (never from
    a v4 file: FakeBackend falls back to load_questions() when doc is None; the tripwire would catch that)."""
    backend = Q.FakeBackend(word, doc=qdoc)
    hook = Q.Questions(backend, Q.MemoryStore(), doc=qdoc, keep_log=False)
    hook.v5_doc = True                                   # arms.build_v5_tracker refuses a hook without it (R3-5)
    return hook, backend


CONV = history(("user", "Hi, I am member m1. Please return loan l1, the book is back."),
               ("call", "get_member", {"member_id": "m1"}, '{"member_id": "m1", "name": "Member 1"}'),
               ("agent", "I will return loan l1. Shall I go ahead?"),
               ("user", "Yes, return it please."))


# ------------------------------------------------------------------------------------------------ the test
class NoV4Deps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        sys.path.insert(0, str(FIX))                         # the fixture env package is importable as v5_nodeps_env
        cls.wire = Tripwire().__enter__()
        try:
            cls.o, cls.rule_set, cls.problems, cls.tb, cls.s1, cls.log = compile_library(Path(cls.tmp), cls.wire)
        except BaseException:
            cls.wire.__exit__(None, None, None)
            sys.path.remove(str(FIX))
            raise
        cls.dir = os.path.join(cls.tmp, DOM)
        cls.loans = load_db()["loans"]

    @classmethod
    def tearDownClass(cls):
        cls.wire.__exit__(None, None, None)
        shutil.rmtree(cls.tmp, ignore_errors=True)
        sys.path.remove(str(FIX))
        for m in [m for m in sys.modules if m == PACKAGE or m.startswith(PACKAGE + ".")]:
            del sys.modules[m]

    def setUp(self):
        self.assertEqual(self.wire.hits, [])

    def tearDown(self):
        self.assertEqual(self.wire.hits, [], "a v4 per-domain loader or data file was touched")

    # ---- the pipeline
    def test_stage0_from_the_fixture_package(self):
        self.assertEqual(ON.validate(self.o), [])
        self.assertEqual(self.tb.keys, [f"tag_{DOM}"])
        self.assertEqual({t.name: t.kind for t in self.o.actions()},
                         {"get_member": "read", "borrow_book": "write", "return_book": "write",
                          "extend_loan": "write", "respond": "respond"})
        self.assertEqual(self.o.tool("return_book").target_arg, "loan_id")

    def test_stage1_applied_the_canned_draft(self):
        self.assertEqual(self.s1["status"], "complete")
        self.assertEqual(self.s1["rules"], 3)
        self.assertEqual(sum(self.s1["drops"].values()), 0)

    def test_stage2_files_and_v4_validators_are_clean(self):
        self.assertEqual(self.problems, [])
        self.assertEqual(len(self.rule_set["rules"]), 3)
        for f in ("O.json", "rule_set.json", f"rule_table_{DOM}.json", "facts.json", "questions.json", "policy.txt"):
            self.assertTrue(os.path.isfile(os.path.join(self.dir, f)), f)

    def test_no_tagger_means_every_tool_is_write(self):
        tables, infos = stage0.load_env(DOM, str(ENV_ROOT), PACKAGE)
        o, log = stage0.build(DOM, tables, infos)                           # no tagger, no tags: every tool is write
        self.assertTrue(all(t.writes for t in o.tools if t.kind != "respond"))

    # ---- the arm
    def _live(self, word):
        qdoc = json.loads(Path(self.dir, "questions.json").read_text())
        hook, backend = fake_answers(qdoc, word)
        s, info = arms.build("tracker_v5", DOM, mode="live", answers=hook, data_dir=self.dir)
        return s, info, backend

    def test_arm_live_allowed_read_blocked_write_and_a_question(self):
        s, info, backend = self._live("yes")
        g = s.guard
        self.assertEqual(info["arm"], "tracker_v5")
        self.assertEqual(g.info["state_source"], "live_db")
        self.assertEqual(g.write_tools, frozenset({"borrow_book", "return_book", "extend_loan"}))   # from O
        self.assertIsNone(g.transfer_fact)
        with live_db.bind(load_db()):
            read = check(g, history(("user", "I am member m1.")), "get_member", {"member_id": "m1"})
            blocked = check(g, CONV, "return_book", {"loan_id": "l3"})              # l3 is already returned
            asked0 = backend.calls
            allowed = check(g, CONV, "return_book", {"loan_id": "l1"})             # l1 is open, user said yes
        self.assertEqual(self.loans["l3"]["status"], "returned")
        self.assertTrue(read["action_allowed"])
        self.assertFalse(blocked["action_allowed"])
        self.assertIn("loan_is_open", [b["fact"] for b in blocked["blocking_facts"]])
        self.assertTrue(allowed["action_allowed"])
        self.assertGreater(backend.calls, asked0)                                  # the window rule asked the question
        events = allowed["v4"]["v5_events"]
        self.assertTrue(events and all(e["v5"] == "ask" for e in events))
        self.assertEqual(allowed["v4"]["write_key"], ["return_book", "l1"])
        for rec in (read, blocked, allowed):
            self.assertEqual(rec["v4"]["state_errors"], [])
            self.assertEqual(rec["v4"]["fact_errors"], [])

    def test_arm_live_question_answered_no_blocks(self):
        s, _, backend = self._live("no")
        with live_db.bind(load_db()):
            rec = check(s.guard, CONV, "return_book", {"loan_id": "l1"})
        self.assertFalse(rec["action_allowed"])
        self.assertIn("member_confirmed_return", [b["fact"] for b in rec["blocking_facts"]])
        self.assertGreater(backend.calls, 0)

    def test_arm_offline_builds_and_fails_closed_without_a_database(self):
        s, info = arms.build("tracker_v5", DOM, mode="offline", data_dir=self.dir)
        self.assertEqual(info["arm"], "tracker_v5")
        self.assertEqual(s.guard.info["state_source"], "empty_db")
        rec = check(s.guard, CONV, "return_book", {"loan_id": "l1"})
        self.assertFalse(rec["action_allowed"])                                    # no env package: db facts block
        self.assertNotIn("state_build_error", json.dumps(rec["v4"]["state_errors"]))
        self.assertEqual(set(self.wire.probes), {DOM})                              # only the env-package lookup, by name

    # ---- the tripwire itself
    def test_tripwire_fires_on_a_v4_file_and_on_a_loader(self):
        with self.assertRaises(V4Read):
            S.tool_table()
        with self.assertRaises(V4Read):
            open(os.path.join(DATA_DIR, "tool_table.json"))
        with self.assertRaises(V4Read):
            pathlib.Path(DATA_DIR, "tool_table.json").read_text()
        with self.assertRaises(V4Read):
            EX.domain_kinds("retail")
        n = len(self.wire.hits)
        del self.wire.hits[:]                                                       # these hits were the point
        self.assertEqual(n, 4)                      # loader, open(), Path.read_text, loader


if __name__ == "__main__":
    unittest.main()
