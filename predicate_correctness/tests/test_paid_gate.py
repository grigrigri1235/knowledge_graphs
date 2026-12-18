"""W0-A: tests of the paid-call gate (tracker/guard/paid_gate.py).

$0. The network is blocked on the first line, before any vendor import. A tripwire sits below the gate: the copy's
repro_runtime.calls.shared_llm (the LLM object every wrapped site asks for) counts and raises. So a test that gets
past the gate fails on the tripwire, never on a socket.

Covered: the base vendor TGR._step on a one-rule set is refused before any socket (the 2026-12-18 incident); the
three wrapped sites (judge, explain, extract) and the vocabulary call of a non-grounded TGR; approve opens the gate in
this process only; the offline counters that replace `structured` are not wrapped again; a sandbox run and a dry run
never approve; offline_eval approves only after its real-mode check passed.

Run from predicate_correctness/:
    ~/venvs/tau-bench/bin/python -B -m unittest -v tests.test_paid_gate
"""
from __future__ import annotations

from tracker.questions import questions as Q

Q.block_network()                                                        # first: no socket from here on

import collections                                                       # noqa: E402
import importlib                                                         # noqa: E402
import json                                                              # noqa: E402
import os                                                                # noqa: E402
import subprocess                                                        # noqa: E402
import sys                                                               # noqa: E402
import unittest                                                          # noqa: E402
from unittest import mock                                                # noqa: E402

import tracker.guard                                                     # noqa: E402,F401  (installs the gate)
from tracker.guard import paid_gate as PG                                # noqa: E402
from tracker import env                                                  # noqa: E402

env.setup_imports("tgr")

from method_tgr import llm as tgr_llm                                    # noqa: E402  (runner copy)
from method_tgr import runtime as RT                                     # noqa: E402  (runner copy)
from repro_core.taubench_steps import Step                               # noqa: E402  (runner copy)
from repro_runtime import calls as CALLS                                 # noqa: E402  (runner copy)

TRIP: collections.Counter = collections.Counter()
_S: dict = {}

# A made-up one-rule set: the action ship_crate needs the condition crate_is_sealed.
RULE_SET = {
    "flags": {"a": True},
    "action_names": ["ship_crate"],
    "actions": {"ship_crate": "ship a crate"},
    "predicates": {"crate_is_sealed": {"name": "crate_is_sealed", "description": "The crate is sealed.",
                                       "source": ["call_arguments"]}},
    "rules": [{"id": "1", "description": "Ship a crate only when it is sealed.",
               "logic": "ship_crate IMPLIES crate_is_sealed"}],
    "circuits": {"ship_crate": ["1"]},
    "background": [],
}
TOOLS = [{"type": "function", "function": {"name": "ship_crate", "description": "Ship a crate.",
                                           "parameters": {"type": "object", "properties": {
                                               "crate_id": {"type": "string"}}, "required": ["crate_id"]}}}]
WORDS = "the user approved this test step in their own words"


def _trip(*a, **k):
    TRIP["shared_llm"] += 1
    raise AssertionError("the LLM object was reached: the gate let a call through")


def setUpModule():
    _S["shared_llm"], CALLS.shared_llm = CALLS.shared_llm, _trip
    PG.shut()


def tearDownModule():
    CALLS.shared_llm = _S["shared_llm"]
    PG.shut()


def step():
    return Step(0, 0, "tool_call", "ship_crate", {"crate_id": "C1"}, "", None, False, "call_1", [])


def rule_set(grounded=True):
    return dict(RULE_SET, flags={"a": grounded})


class GateCase(unittest.TestCase):
    def setUp(self):
        PG.shut()
        TRIP.clear()
        self.net0 = len(Q.network_events())

    def tearDown(self):
        PG.shut()

    def assertNoCall(self):
        self.assertEqual(TRIP["shared_llm"], 0)
        self.assertEqual(len(Q.network_events()), self.net0)


class TestRefusedSites(GateCase):
    """Every wrapped site refuses before the LLM object while the gate is shut."""

    def test_base_step_judge_is_refused_before_any_socket(self):
        """The 2026-12-18 incident: the base vendor TGR._step on a one-rule set reaches the judge."""
        tgr = RT.TGR(rule_set(), TOOLS)
        with self.assertRaises(PG.PaidCallRefused) as cm:
            RT.TGR._step(tgr, RT.Conversation(), step())
        self.assertIn("method_tgr.llm.structured", str(cm.exception))
        self.assertNoCall()

    def test_explain_is_refused(self):
        """Not-C feedback: a blocked action asks the explain call (RT.aux_structured, imported by name)."""
        tgr = RT.TGR(rule_set(), TOOLS, RT.TGRConfig(actionable_feedback=False))
        tgr._judge = lambda *a, **k: {"crate_is_sealed": {"value": False, "evidence": "the crate is open"}}
        self.assertTrue(PG.is_gated(RT.aux_structured))
        with self.assertRaises(PG.PaidCallRefused) as cm:
            RT.TGR._step(tgr, RT.Conversation(), step())
        self.assertIn("repro_runtime.calls.structured", str(cm.exception))
        self.assertNoCall()

    def test_extract_is_refused(self):
        """Not-A: the non-grounded _actions asks EXTRACT (repro_runtime.calls.structured, imported by name)."""
        tgr = RT.TGR(rule_set(), TOOLS)
        tgr.grounded = False
        tgr.vocab = {"ship_crate": {"candidates": ["ship_crate"]}}
        with self.assertRaises(PG.PaidCallRefused):
            RT.TGR._step(tgr, RT.Conversation(), step())
        extract = importlib.import_module("repro_runtime.extract")
        self.assertTrue(PG.is_gated(extract.structured))
        self.assertNoCall()

    def test_vocabulary_of_a_non_grounded_tgr_is_refused(self):
        """A non-grounded TGR asks for its vocabulary when it is built (the same structured call)."""
        with self.assertRaises(PG.PaidCallRefused):
            RT.TGR(rule_set(grounded=False), TOOLS)
        self.assertNoCall()

    def test_the_three_sites_are_gated(self):
        self.assertTrue(PG.is_gated(tgr_llm.structured))
        self.assertTrue(PG.is_gated(RT.llm.structured))
        self.assertTrue(PG.is_gated(RT.aux_structured))
        self.assertTrue(PG.is_gated(CALLS.structured))


class TestApprove(GateCase):
    """approve opens the gate for this process only. A wrapped fake shows the pass-through."""

    def fake(self):
        seen = []

        def f(*a, **k):
            seen.append((a, k))
            return {"ok": True}
        return PG.gated(f, "test.fake"), seen

    def test_shut_then_open_then_shut(self):
        g, seen = self.fake()
        with self.assertRaises(PG.PaidCallRefused):
            g(1, x=2)
        self.assertEqual(seen, [])
        self.assertFalse(PG.is_open())
        PG.approve("tests.test_paid_gate", WORDS)
        self.assertTrue(PG.is_open())
        self.assertEqual(g(1, x=2), {"ok": True})
        self.assertEqual(seen, [((1,), {"x": 2})])
        self.assertEqual(PG.approval()["entry"], "tests.test_paid_gate")
        PG.shut()
        with self.assertRaises(PG.PaidCallRefused):
            g()
        self.assertNoCall()

    def test_another_process_is_refused(self):
        """An approval is for the process that gave it: a forked child is refused."""
        g, seen = self.fake()
        PG.approve("tests.test_paid_gate", WORDS)
        child = os.getpid() + 1
        with mock.patch.object(PG.os, "getpid", lambda: child):
            self.assertFalse(PG.is_open())
            with self.assertRaises(PG.PaidCallRefused):
                g()
        self.assertEqual(seen, [])

    def test_approve_needs_an_entry_and_the_words(self):
        for entry, words in (("", WORDS), (None, WORDS), ("tests", ""), ("tests", None), ("tests", "   ")):
            with self.assertRaises(PG.PaidCallRefused):
                PG.approve(entry, words)
            self.assertFalse(PG.is_open())

    def test_gated_is_not_wrapped_twice(self):
        g, _ = self.fake()
        self.assertIs(PG.gated(g, "again"), g)


_VENDOR_FIRST = r'''
import json, sys
from tracker.questions import answer_backends as AB
AB.block_network()
from tracker import env
env.setup_imports("tgr")
from method_tgr import runtime as RT
from repro_runtime import calls as CALLS
from repro_runtime import extract as EX
from repro_core.taubench_steps import Step
guard_before = "tracker.guard" in sys.modules
hit = []
def trip(*a, **k):
    hit.append(1)
    raise AssertionError("tripwire")
CALLS.shared_llm = trip
import tracker.guard
from tracker.guard import paid_gate as PG
tgr = RT.TGR(json.loads(sys.argv[1]), [])
try:
    RT.TGR._step(tgr, RT.Conversation(), Step(0, 0, "tool_call", "ship_crate", {"crate_id": "C1"}, "", None, False,
                                              "call_1", []))
    got = "no error"
except PG.PaidCallRefused:
    got = "refused"
except BaseException as e:
    got = type(e).__name__
print(json.dumps({"guard_before": guard_before, "got": got, "tripwire": len(hit), "net": AB.network_events(),
                  "judge": PG.is_gated(RT.llm.structured), "explain": PG.is_gated(RT.aux_structured),
                  "extract": PG.is_gated(EX.structured)}))
'''


class TestVendorFirst(unittest.TestCase):
    """A snippet that imports the vendor code first and tracker.guard after: the loaded names are wrapped too."""

    def test_vendor_imported_before_the_gate(self):
        r = subprocess.run([env.python("tau"), "-B", "-c", _VENDOR_FIRST, json.dumps(RULE_SET)], capture_output=True,
                           text=True, cwd=env.ROOT, env=env.child_env(), timeout=300)
        self.assertEqual(r.returncode, 0, r.stderr[-3000:])
        got = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(got, {"guard_before": False, "got": "refused", "tripwire": 0, "net": [], "judge": True,
                               "explain": True, "extract": True})


class TestCounters(GateCase):
    """The offline scorers replace `structured` with a counter: the gate leaves the counter in place."""

    def test_counter_is_not_wrapped_again(self):
        saved = (RT.TGR._judge, tgr_llm.structured)
        from tracker.scoring.offline import walk
        try:
            walk.install_judge_counters()
            counter = tgr_llm.structured
            self.assertFalse(PG.is_gated(counter))
            PG.install()                                                 # a second install changes nothing
            sys.modules.pop("repro_runtime.direct", None)
            importlib.import_module("repro_runtime.direct")              # a later vendor import changes nothing
            self.assertIs(tgr_llm.structured, counter)
            self.assertIs(RT.llm.structured, counter)
        finally:
            RT.TGR._judge, tgr_llm.structured = saved
        self.assertTrue(PG.is_gated(tgr_llm.structured))
        self.assertNoCall()


class TestEntryPoints(GateCase):
    """Only the real path of a paid entry point approves, after its own real-mode check."""

    def test_sandbox_and_dry_runs_never_approve(self):
        from tracker.runner import run as RR
        for sandbox, dry in ((True, False), (False, True), (True, True)):
            self.assertFalse(RR.open_paid_gate(sandbox, dry, "B1v4", "B1v4_x", WORDS))
            self.assertFalse(PG.is_open())

    def test_real_path_approves(self):
        from tracker.runner import run as RR
        self.assertTrue(RR.open_paid_gate(False, False, "B1v4", "B1v4_x", WORDS))
        self.assertTrue(PG.is_open())
        self.assertIn("B1v4_x", PG.approval()["entry"])

    def test_offline_eval_approves_after_its_real_check_only(self):
        from tracker.scoring.offline import offline_eval as OE

        class Stop(Exception):
            pass

        def stop():
            raise Stop()
        # a refused real check: no approval (the real check_real_flags refuses here: no main chat, network blocked)
        self.assertEqual(OE.main(["--backend", "real"]), 2)
        self.assertFalse(PG.is_open())
        # a $0 backend: no approval
        with mock.patch("tracker.guard.data_manifest.check_manifest", stop), \
                mock.patch.dict(os.environ, {"PYTHONHASHSEED": "0"}):
            with self.assertRaises(Stop):
                OE.main(["--backend", "fake", "--policy", "yes"])
        self.assertFalse(PG.is_open())
        # a passed real check (mocked; no real flag is given): approved before anything else runs
        with mock.patch.object(OE, "check_real_flags", lambda *a, **k: (WORDS, 1.0, 5)), \
                mock.patch("tracker.guard.data_manifest.check_manifest", stop), \
                mock.patch.dict(os.environ, {"PYTHONHASHSEED": "0"}):
            with self.assertRaises(Stop):
                OE.main(["--backend", "real"])
        self.assertTrue(PG.is_open())
        self.assertIn("offline_eval", PG.approval()["entry"])
        self.assertNoCall()


if __name__ == "__main__":
    unittest.main()
