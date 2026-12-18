"""The guard session (tracker/guard/session.py) and the arm registry (tracker/guard/arms.py), through their interface.

$0: no LLM call and no network. TGR's own judge and the runner's LLM call raise if reached; tiny questions get fake
answers only (questions.FakeBackend). Conversations are made up from τ-bench's own tool outputs; the fact file is the
real v4 retail fact file (data/facts/facts_retail.json).

Covered: construction per mode (switches, memory, capture); block memory per mode (live: on the conversation; offline:
per conversation; capture: none across checks); the transfer escape after 2 tiny blocks; the record shape; the
message inputs kept in capture mode and the per-check messages switch; the arm registry (unknown arms, offline
variants).
"""
from __future__ import annotations

import copy
import json
import sys
import unittest

sys.dont_write_bytecode = True

from tracker.guard import arms                                           # noqa: E402
from tracker.guard import tracker as TR                                  # noqa: E402
from tracker.guard import session as SN                                  # noqa: E402
from tracker.guard import offline_base as O                                # noqa: E402
from method_tgr import llm as tgr_llm                                    # noqa: E402  (runner copy)
from method_tgr import runtime as RT                                     # noqa: E402  (runner copy)
from tracker.state import state as S                                     # noqa: E402
from tracker.questions import questions as Q                             # noqa: E402
from tests.fixtures.conversations import fact_hook                     # noqa: E402

FIX = TR.default_facts_path("retail")                       # the real v4 fact file
EMAIL = "olivia.ito5204@example.com"
ORDER = "#W5442520"                       # Olivia's pending order
TRANSFER_FACT = "request_cannot_be_handled_within_scope"
CANCEL = {"order_id": ORDER, "reason": "no longer needed"}
TRANSFER = {"summary": "The user wants a human."}
BASE = [("user", "Hi, my email is " + EMAIL), ("call", "find_user_id_by_email", {"email": EMAIL}),
        ("user", f"Please cancel order {ORDER}, I no longer need it."),
        ("call", "get_order_details", {"order_id": ORDER}),
        ("agent", f"I will cancel order {ORDER} for the reason 'no longer needed'. Shall I go ahead?"),
        ("user", "Hmm, let me think.")]
_S: dict = {}


def _refuse(name):
    def f(*a, **k):
        raise AssertionError(f"{name} was called in a unit test")
    return f


def setUpModule():
    _S["judge"], RT.TGR._judge = RT.TGR._judge, _refuse("TGR._judge")
    _S["structured"], tgr_llm.structured = tgr_llm.structured, _refuse("method_tgr.llm.structured")
    Q.block_network()


def tearDownModule():
    RT.TGR._judge = _S["judge"]
    tgr_llm.structured = _S["structured"]


def history():
    if "hist" not in _S:
        db = S.load_db("retail")
        h = [{"role": "system", "content": "policy"}]
        for i, s in enumerate(BASE):
            if s[0] == "user":
                h.append({"role": "user", "content": s[1]})
            elif s[0] == "agent":
                h.append({"role": "assistant", "content": s[1], "tool_calls": None})
            else:
                out = S.run_tool("retail", db, s[1], copy.deepcopy(s[2]))
                cid = f"call_{i}"
                h.append({"role": "assistant", "content": None, "tool_calls": [
                    {"id": cid, "type": "function", "function": {"name": s[1], "arguments": json.dumps(s[2])}}]})
                h.append({"role": "tool", "tool_call_id": cid, "name": s[1], "content": out})
        _S["hist"] = h
    return list(_S["hist"])


def call(tool, args):
    return {"role": "assistant", "content": None, "tool_calls": [
        {"id": "c_pending", "type": "function", "function": {"name": tool, "arguments": json.dumps(args)}}]}


def hook(policy="no"):
    return fact_hook(policy)                               # every answer no: the cancel blocks are tiny


def session(mode, answers=None, **kw):
    return SN.open("retail", answers, mode, facts_path=FIX, **kw)


def run(s, tool, args, past):
    return s.check(history(), call(tool, args), past, n_exec=3)


def two_blocks_then_transfer(s, past):
    recs = [run(s, "cancel_pending_order", CANCEL, past) for _ in range(2)]
    return recs, run(s, "transfer_to_human_agents", TRANSFER, past)


# ----------------------------------------------------------------------------------------------- construction
class TestOpen(unittest.TestCase):
    def test_live_switches(self):
        s = session("live", hook())
        self.assertEqual(s.switches, dict(SN.LIVE_SWITCHES, facts_path=FIX))
        self.assertEqual(s.guard.switches, {"facts": "v4", "meaning": "tiny", "messages": "rule"})
        self.assertEqual((s.memory, s.capture), ("conversation", False))
        self.assertEqual(s.info["guard"], "tgr_tracker_v4")

    def test_offline_meaning_follows_answers(self):
        self.assertEqual(session("offline").guard.switches["meaning"], "saved_judge")
        s = session("offline", hook())
        self.assertEqual(s.guard.switches["meaning"], "tiny")
        self.assertEqual((s.guard.switches["messages"], s.guard.lazy), ("rule", True))
        self.assertEqual((s.memory, s.capture), ("conversation", False))
        self.assertTrue(session("offline", capture=True).capture)

    def test_capture_defaults(self):
        s = session("capture")
        self.assertEqual((s.memory, s.capture), ("call", True))
        self.assertEqual(s.guard.switches["meaning"], "saved_judge")

    def test_refusals(self):
        with self.assertRaises(ValueError):
            session("online")
        with self.assertRaises(ValueError):
            session("offline", memory="episode")
        with self.assertRaises(ValueError):
            session("live", hook(), memory="call")
        with self.assertRaises(ValueError):
            session("live", hook(), capture=True)
        with self.assertRaises(ValueError):                    # meaning tiny needs an answers hook
            session("live")


# ----------------------------------------------------------------------------------------------- block memory
class TestBlockMemory(unittest.TestCase):
    def test_offline_escape_after_two_tiny_blocks(self):
        s = session("offline", hook())
        mem = s.new_conversation()
        (b1, b2), tr = two_blocks_then_transfer(s, [])
        self.assertTrue(b1["v4"]["tiny_block"] and b2["v4"]["tiny_block"])
        self.assertEqual(len(mem), 2)
        self.assertTrue(tr["action_allowed"])
        self.assertEqual(tr["v4"]["escape"]["fact"], TRANSFER_FACT)
        self.assertEqual(tr["v4"]["escape"]["tiny_blocks"], 2)

    def test_offline_memory_is_per_conversation(self):
        s = session("offline", hook())
        s.new_conversation()
        run(s, "cancel_pending_order", CANCEL, [])
        self.assertEqual(s.new_conversation(), [])                 # a new conversation forgets the blocks
        run(s, "cancel_pending_order", CANCEL, [])
        tr = run(s, "transfer_to_human_agents", TRANSFER, [])      # 1 tiny block in this conversation: no escape
        self.assertFalse(tr["action_allowed"])
        self.assertIsNone(tr["v4"]["escape"])

    def test_capture_has_no_memory_across_checks(self):
        s = session("capture", hook())
        (b1, b2), tr = two_blocks_then_transfer(s, [])
        self.assertTrue(b2["v4"]["tiny_block"])
        self.assertEqual(b2["v4"]["memory"]["entries_before"], 0)
        self.assertFalse(tr["action_allowed"])
        self.assertIsNone(tr["v4"]["escape"])

    def test_live_memory_on_the_conversation(self):
        s = session("live", hook())
        conv = s.new_conversation()
        self.assertEqual(conv.v4_blocks, [])
        (b1, b2), tr = two_blocks_then_transfer(s, conv)
        self.assertEqual(len(conv.v4_blocks), 2)
        self.assertEqual((b2["trace_len_before"], tr["trace_len_before"]), (0, 0))   # blocks never enter the trace
        self.assertEqual(len(conv.trace), 1)                        # the allowed transfer did
        self.assertTrue(tr["action_allowed"])
        self.assertEqual(tr["v4"]["escape"]["tiny_blocks"], 2)
        other = s.new_conversation()                                # another episode: its own memory
        tr2 = run(s, "transfer_to_human_agents", TRANSFER, other)
        self.assertIsNone(tr2["v4"]["escape"])


# ----------------------------------------------------------------------------------------------- the record
class TestRecord(unittest.TestCase):
    def test_shape(self):
        s = session("offline")
        s.new_conversation()
        rec = s.check(history(), call("cancel_pending_order", CANCEL), [], n_exec=3, judged={})
        for k in ("action_allowed", "violated_rules", "judge", "tracker", "v3", "v4", "blocking_facts",
                  "trace_len_before"):
            self.assertIn(k, rec)
        self.assertEqual(rec["trace_len_before"], 0)
        self.assertEqual(rec["v3"]["switches"]["messages"], "rule")
        res = O.result_of(rec, "tgr_tracker_v4")
        self.assertEqual(res["decision"], "allow" if rec["action_allowed"] else "block")

    def test_capture_keeps_message_inputs(self):
        s = session("capture", hook())
        rec = run(s, "cancel_pending_order", CANCEL, [])
        self.assertFalse(rec["action_allowed"])
        cap = s.last_message_inputs
        self.assertEqual(set(cap), {"violated", "data", "text", "message"})
        self.assertEqual(cap["data"]["tool"], "cancel_pending_order")
        self.assertEqual(cap["message"]["mode"], "rule")
        self.assertEqual(cap["text"], rec["feedback_text"])
        run(s, "get_order_details", {"order_id": ORDER}, [])        # an allowed read: nothing kept
        self.assertIsNone(s.last_message_inputs)

    def test_messages_switch_per_check(self):
        s = session("capture", hook())
        r = s.check(history(), call("cancel_pending_order", CANCEL), [], n_exec=3, messages="frozen")
        self.assertEqual(r["v3"]["message"]["mode"], "frozen")
        self.assertEqual(s.guard.switches["messages"], "rule")       # back to the session's switch

    def test_offline_without_capture_keeps_nothing(self):
        s = session("offline", hook())
        s.new_conversation()
        run(s, "cancel_pending_order", CANCEL, [])
        self.assertIsNone(s.last_message_inputs)


# ----------------------------------------------------------------------------------------------- arm registry
class TestArms(unittest.TestCase):
    def test_names(self):
        self.assertEqual(arms.ARMS, ("none", "direct", "tgr_frozen", "tgr_tracker_v4", "tracker_v5"))
        self.assertEqual(set(arms.FACTORIES), set(arms.ARMS))

    def test_unknown_arm(self):
        for arm in ("tgr_tracker_v3", "direct_facts_v4", "x"):
            with self.assertRaises(ValueError) as cm:
                arms.build(arm, "retail")
            self.assertIn("unknown arm", str(cm.exception))

    def test_live_only_arms(self):
        for arm in ("none", "direct"):
            with self.assertRaises(ValueError):
                arms.build(arm, "retail", mode="offline")

    def test_tracker_arm_is_a_session(self):
        s, info = arms.build("tgr_tracker_v4", "retail", mode="offline", facts_path=FIX)
        self.assertIsInstance(s, SN.Session)
        self.assertEqual(info["arm"], "tgr_tracker_v4")
        with self.assertRaises(ValueError):                        # live needs the answers hook
            arms.build("tgr_tracker_v4", "retail", mode="live", facts_path=FIX)


if __name__ == "__main__":
    unittest.main()
