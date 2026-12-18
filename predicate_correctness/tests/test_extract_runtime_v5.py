"""Tests for tracker.extract.runtime_v5 (P9b: v5 question runtime). Fake answer backend, no LLM, no network.

Run from predicate_correctness/:  ~/venvs/tau-bench/bin/python -B -m unittest tests.test_extract_runtime_v5 -v
"""
import unittest

from tests.test_extract_stage2_facts import Stub, compile_all
from tracker.extract import runtime_v5 as R5
from tracker.facts import fact_eval as FE
from tracker.questions import questions as Q
from tracker.view import message_view as MV

PEND = {"tool": "change_booking", "args": {"booking_id": "BK7731", "new_fare": 300}}
FACT = "user_approved_fare_increase"


def U(t):
    return {"role": "user", "content": t}


def A(t):
    return {"role": "assistant", "content": t}


# one mention only: no wide window
CHAT1 = [U("Hi, I want to change booking BK7731."), A("The new fare is 300 dollars. Shall I go ahead?"),
         U("Yes, please go ahead and change it.")]
# an earlier mention (wide window exists)
CHAT2 = [U("Hi, I want to change booking BK7731."), A("Sure. Anything else about it?"),
         U("Actually, about BK7731 again, change it please."), A("The new fare is 300 dollars. Shall I go ahead?"),
         U("Yes, do it.")]


def answer(word, quote="", missing=""):
    return {"answer": word, "quote": quote, "missing": missing}


class Script:
    """Fake backend policy: answers in order, remembers each prompt's input."""
    def __init__(self, *outs):
        self.outs, self.seen = list(outs), []

    def __call__(self, qid, inputs, norm):
        self.seen.append(inputs)
        return self.outs[len(self.seen) - 1]


class Case(unittest.TestCase):
    def setUp(self):
        self.o, (self.facts, self.qs) = compile_all()
        FE.register_all()

    def run_q(self, chat, *outs, mode="block", pend=PEND, speaker=None):
        qs = self.qs
        q = qs["questions"]["K1"]
        q["on_unclear"] = mode
        if speaker:
            q["quote_speaker"] = speaker
        script = Script(*outs)
        backend = Q.FakeBackend(policy=script, doc=qs)
        hook = Q.Questions(backend, doc=qs)
        view = MV.build_view(chat, pending=pend)
        with R5.bind_v5(self.o, qs, self.facts) as rt:
            ctx = FE.CheckContext(fact=FACT, part_id="b", state=Stub({}), args=pend["args"], view=view, answers=hook)
            act = FE._active()
            cands = act["v5_window"].func(ctx, "K1")
            try:
                val = act["ask_first_yes"].func(ctx, "K1", cands)
            except FE.UseBlockingValue as e:
                val = e
        return val, rt, script, backend

    def test_yes_first_call(self):
        val, rt, sc, be = self.run_q(CHAT2, answer("yes", "yes, do it"))
        self.assertIs(val, True)
        self.assertEqual(be.calls, 1)
        self.assertEqual(rt.events[0]["branch"], "yes")
        self.assertEqual(rt.events[0]["calls"][0]["window"], "primary")

    def test_no_without_wide_blocks_after_one_call(self):
        val, rt, sc, be = self.run_q(CHAT1, answer("no"))
        self.assertIs(val, False)
        self.assertEqual(be.calls, 1)

    def test_no_then_wide_window_yes(self):
        val, rt, sc, be = self.run_q(CHAT2, answer("no"), answer("yes", "change it please"))
        self.assertIs(val, True)
        self.assertEqual(be.calls, 2)
        ev = rt.events[0]
        self.assertEqual(ev["branch"], "no_wide_retry")
        self.assertEqual([c["window"] for c in ev["calls"]], ["primary", "wide"])
        self.assertEqual([c["wording"] for c in ev["calls"]], [1, 1])
        self.assertGreater(len(sc.seen[1]["span"]), len(sc.seen[0]["span"]))

    def test_no_then_no_is_no(self):
        val, rt, sc, be = self.run_q(CHAT2, answer("no"), answer("no"))
        self.assertIs(val, False)
        self.assertEqual(be.calls, 2)

    def test_unclear_then_second_wording_yes(self):
        val, rt, sc, be = self.run_q(CHAT1, answer("unclear"), answer("yes", "go ahead and change it"))
        self.assertIs(val, True)
        self.assertEqual(be.calls, 2)
        ev = rt.events[0]
        self.assertEqual(ev["branch"], "unresolved_retry")
        self.assertEqual([c["wording"] for c in ev["calls"]], [1, 2])
        self.assertEqual(ev["calls"][1]["window"], "primary")        # no wide window: same window

    def test_unclear_uses_wide_window_when_it_exists(self):
        val, rt, sc, be = self.run_q(CHAT2, answer("unclear"), answer("yes", "change it please"))
        self.assertIs(val, True)
        self.assertEqual([c["window"] for c in rt.events[0]["calls"]], ["primary", "wide"])
        self.assertEqual(be.wordings[2], 1)

    def test_unclear_twice_blocks(self):
        val, rt, sc, be = self.run_q(CHAT2, answer("unclear"), answer("unclear"))
        self.assertIsInstance(val, FE.UseBlockingValue)
        self.assertEqual(be.calls, 2)

    def test_unclear_twice_allow_is_logged(self):
        val, rt, sc, be = self.run_q(CHAT1, answer("unclear"), answer("unclear"), mode="allow")
        self.assertEqual(be.calls, 2)
        want = not self.facts["facts"][FACT]["blocking_value"]
        self.assertIs(val, want)
        kinds = [e["v5"] for e in rt.events]
        self.assertIn("unclear_allowed", kinds)
        ask = [e for e in rt.events if e["v5"] == "ask"][0]
        self.assertTrue(ask["allowed"])
        self.assertEqual(ask["on_unclear"], "allow")

    def test_allow_uses_the_stored_per_site_value(self):
        # a site under `not`: the compiler stored the opposite value; the runtime must use it, not facts_doc
        bv = self.facts["facts"][FACT]["blocking_value"]
        for stored in (bv, not bv):
            self.qs["questions"]["K1"]["allow"] = {FACT: stored}
            val, rt, sc, be = self.run_q(CHAT1, answer("unclear"), answer("unclear"), mode="allow")
            self.assertIs(val, stored)

    def test_block_question_never_allows(self):
        self.qs["questions"]["K1"]["allow"] = {FACT: True}
        val, rt, sc, be = self.run_q(CHAT1, answer("unclear"), answer("unclear"), mode="block")
        self.assertIsInstance(val, FE.UseBlockingValue)

    def test_empty_window_is_no_and_logged(self):
        val, rt, sc, be = self.run_q([U("hello")][:0], answer("yes", "x"))
        self.assertIs(val, False)
        self.assertEqual(be.calls, 0)
        self.assertEqual([(e["v5"], e["branch"]) for e in rt.events], [("ask", "empty_window")])

    def test_allow_without_stored_value_blocks(self):
        q = self.qs["questions"]["K1"]
        q["on_unclear"] = "allow"
        q.pop("allow", None)
        backend = Q.FakeBackend(policy=Script(answer("unclear"), answer("unclear")), doc=self.qs)
        hook = Q.Questions(backend, doc=self.qs)
        view = MV.build_view(CHAT1, pending=PEND)
        with R5.bind_v5(self.o, self.qs, self.facts):
            ctx = FE.CheckContext(fact=FACT, part_id="b", state=Stub({}), args=PEND["args"], view=view, answers=hook)
            act = FE._active()
            with self.assertRaises(FE.UseBlockingValue):
                act["ask_first_yes"].func(ctx, "K1", act["v5_window"].func(ctx, "K1"))

    def test_wrong_speaker_quote_is_unresolved(self):
        # the quote is in the AGENT's message, but the question wants the user's words
        val, rt, sc, be = self.run_q(CHAT1, answer("yes", "Shall I go ahead"), answer("unclear"), speaker="user")
        self.assertIsInstance(val, FE.UseBlockingValue)
        self.assertEqual(be.calls, 2)
        c = rt.events[0]["calls"]
        self.assertEqual(c[0]["status"], "quote_failed")
        self.assertIs(c[0]["quote_ok"], False)

    def test_right_speaker_quote_passes_and_agent_speaker(self):
        val, rt, sc, be = self.run_q(CHAT1, answer("yes", "Shall I go ahead"), speaker="agent")
        self.assertIs(val, True)
        self.assertEqual(be.calls, 1)

    def test_quote_in_no_message_is_unresolved(self):
        val, rt, sc, be = self.run_q(CHAT1, answer("yes", "zz nowhere zz"), answer("yes", "go ahead and change it"))
        self.assertIs(val, True)
        self.assertEqual(rt.events[0]["calls"][0]["status"], "quote_failed")

    def test_respond_rendering(self):
        pend = {"tool": "respond", "args": {"text": "Your booking BK7731 costs 300 dollars."}}
        txt = R5.render_call("respond", pend["args"], [], "respond")
        self.assertIn("Reply text:\nYour booking BK7731 costs 300 dollars.", txt)
        self.assertIn("not quotable", txt)
        self.assertTrue(txt.startswith("The change being checked"))

    def test_call_key_args_first(self):
        keys = [{"item": "x", "tool": "change_booking", "path": "new_fare"}]
        txt = R5.render_call("change_booking", PEND["args"], keys)
        lines = txt.splitlines()
        self.assertEqual(lines[1], "Key arguments:")
        self.assertEqual(lines[2], "  new_fare: 300")
        self.assertNotIn("booking_id", txt)
        self.assertNotIn("Other arguments", txt)

    def test_call_without_key_args_is_name_only(self):
        txt = R5.render_call("change_booking", PEND["args"], [])
        self.assertTrue(txt.endswith(": change_booking"))
        self.assertNotIn("booking_id", txt)

    def test_call_input_reaches_the_question(self):
        val, rt, sc, be = self.run_q(CHAT1, answer("yes", "go ahead and change it"))
        self.assertIn("Key arguments:", sc.seen[0]["call"])
        self.assertTrue(all(m.startswith(("user: ", "agent: ")) for m in sc.seen[0]["span"]))

    def test_max_two_calls_everywhere(self):
        words = ["yes", "no", "unclear", "bad_output"]
        for chat in (CHAT1, CHAT2):
            for a in words:
                for b in words:
                    outs = [answer(a, "go ahead and change it" if a == "yes" else ""),
                            answer(b, "go ahead and change it" if b == "yes" else "")]
                    for mode in ("block", "allow"):
                        _, rt, sc, be = self.run_q(chat, *outs, mode=mode)
                        self.assertLessEqual(be.calls, 2, (a, b, mode))

    def test_scope_is_one_merged_scope(self):
        with R5.bind_v5(self.o, self.qs):
            act = FE._active()
            self.assertIn("v5_window", act)
            self.assertIn("hours_between", act)
            self.assertIsNot(act["ask_first_yes"].func, Q.h_ask_first_yes_once)
        self.assertIs(FE._active()["ask_first_yes"].func, Q.h_ask_first_yes_once)



class ScopeReuseAndStandin(Case):
    def test_scope_key_stable_across_binds(self):
        keys = []
        for _ in range(3):
            with R5.bind_v5(self.o, self.qs, self.facts):
                keys.append(FE._SCOPE.get().key)
        self.assertEqual(len(set(keys)), 1)

    def test_events_stay_per_bind(self):
        a = self.run_q(CHAT2, answer("yes", "yes, do it"))[1]
        b = self.run_q(CHAT2, answer("yes", "yes, do it"))[1]
        self.assertIsNot(a, b)
        self.assertEqual(len(a.events), 1)
        self.assertEqual(len(b.events), 1)

    def test_standin_yes_passes_without_quote(self):
        qs = self.qs
        hook = Q.StandInAnswers(qs) if hasattr(Q, "StandInAnswers") else None
        self.assertIsNotNone(hook)
        hook.ask = lambda qid, inputs, **kw: {"key": None, "qid": qid, "answer": "yes", "quote": "", "status": "yes",
                                              "source": "standin"}
        view = MV.build_view(CHAT2, pending=PEND)
        with R5.bind_v5(self.o, qs, self.facts) as rt:
            ctx = FE.CheckContext(fact=FACT, part_id="b", state=Stub({}), args=PEND["args"], view=view, answers=hook)
            act = FE._active()
            val = act["ask_first_yes"].func(ctx, "K1", act["v5_window"].func(ctx, "K1"))
        self.assertIs(val, True)
        self.assertEqual(rt.events[0]["result"], "yes")

if __name__ == "__main__":
    unittest.main()