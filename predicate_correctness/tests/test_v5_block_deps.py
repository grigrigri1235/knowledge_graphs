"""v5 block message and block memory built from O only (brief 2-B2): a made-up domain ("zorbland") whose names are in
no v4 file. v4 behaviour unchanged. No LLM call, no network, no v4 data file.

Run from predicate_correctness/:
    PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 ~/venvs/tau-bench/bin/python -B -m unittest tests.test_v5_block_deps
"""
from __future__ import annotations

import sys
import unittest
from unittest import mock

sys.dont_write_bytecode = True

from tracker.extract import ontology as ON                       # noqa: E402
from tracker.guard import block_memory as BM                     # noqa: E402
from tracker.guard import block_message as BMSG                  # noqa: E402

DOM = "zorbland"
FACT = "crate_is_sealed"
TOOL = "ship_crate"
FACTS_DOC = {"facts": {FACT: {"combine": "a", "who": "agent", "blocking_value": False, "sources": ["structure"],
                              "parts": {"a": {"source": "structure", "expr": "True"}}}}}
RULE_TABLE = {"rules": [{"id": "1", "actions": [TOOL], "facts": [FACT], "blocking_values": {FACT: [False]},
                         "rows": [{"action": TOOL, "values": {FACT: False}, "holds": False,
                                   "flip_sets": [[FACT]]},
                                  {"action": TOOL, "values": {FACT: True}, "holds": True, "flip_sets": []}]}]}
RULE_SET = {"sentences": [{"id": "S1", "text": "Seal the crate before shipping."}],
            "rules": [{"id": "1", "action": TOOL, "condition": FACT, "description": "Seal first.",
                       "sentences": ["S1"], "logic": f"{TOOL} IMPLIES {FACT}", "actions": [TOOL]}],
            "predicates": {FACT: {"description": "The crate is sealed."}}, "action_names": [TOOL],
            "actions": {TOOL: "Ship a crate."}, "circuits": {TOOL: ["1"]}}
FACTS = {FACT: {"fact": FACT, "value": False, "how": "value", "source": ["structure"], "problems": [], "evidence": {},
                "parts": {"a": {"value": False, "source": "structure", "who": "agent", "how": "value",
                                "notes": [], "reads": [], "detail": None}}}}


class View:
    def user_refs(self):
        return []

    def norm(self, ref):
        return ""

    def text(self, ref):
        return ""


class State:
    def db_get(self, kind, oid):
        return None

    def events_where(self, tool=None, ok=None):
        return []


def onto():
    tools = [ON.Tool(name="ship_crate", writes=True, args=[], target_arg="crate.id", kind="write"),
             ON.Tool(name="Mint-Coin", writes=True, args=[], effect="create", kind="write", original="mintCoin"),
             ON.Tool(name="look_up_crate", writes=False, args=[]),
             ON.Tool(name="clear_manifest", writes=True, args=[], target_arg="manifest_ref")]
    return ON.Ontology(domain=DOM, tools=tools)


class TestMessage(unittest.TestCase):
    def call(self, **kw):
        a = dict(domain=DOM, tool=TOOL, args={}, violated_rules=["1"], facts=FACTS, state=State(), view=View(),
                 rule_table=RULE_TABLE, rule_set=RULE_SET)
        a.update(kw)
        return a

    def test_v4_still_refuses_a_made_up_domain(self):
        with self.assertRaisesRegex(BMSG.MessageInputError, "unknown domain"):
            BMSG.explain(**self.call())

    def test_fact_defs_lifts_the_domain_refusal_and_reads_no_v4_file(self):
        with mock.patch.object(BMSG.FF, "load_facts", side_effect=AssertionError("v4 fact file read")), \
                mock.patch.object(BMSG.tau_copy, "tools_info", side_effect=AssertionError("v4 tool schemas")):
            plan = BMSG.explain(**self.call(), fact_defs=FACTS_DOC)
            text = BMSG.render(plan)
            self.assertIn(FACT.replace("_", " "), text)
            self.assertIn(TOOL, text)
            # the fact_defs dict itself works too
            BMSG.explain(**self.call(), fact_defs=FACTS_DOC["facts"])
        self.assertNotIn(DOM, BMSG._DEFS)               # no global state

    def test_build_message_v5_returns_a_message(self):
        text = BMSG.build("rule", fact_defs=FACTS_DOC, **self.call())
        self.assertIsInstance(text, str)
        self.assertTrue(text)

    def test_falls_back_to_the_generic_message_when_the_rich_one_fails(self):
        with mock.patch.object(BMSG, "explain", side_effect=RuntimeError("boom")):
            text = BMSG.build_message(fact_defs=FACTS_DOC, **self.call())
        self.assertIn(TOOL, text)
        self.assertNotIn("boom", text)

    def test_fails_with_message_input_error_when_even_the_generic_fails(self):
        with self.assertRaises(BMSG.MessageInputError):
            BMSG.build_message(fact_defs=FACTS_DOC, **self.call(violated_rules=[]))
        with self.assertRaises(BMSG.MessageInputError):
            BMSG.build_message(fact_defs=FACTS_DOC, **self.call(rule_table=None))

    def test_v5_helpers_do_not_use_per_domain_tables(self):
        self.assertEqual(BMSG.request_tools("retail", View(), True), ([], None))
        self.assertEqual(BMSG.called_tools("retail", object(), True), [])
        self.assertEqual(BMSG._required_args("retail", "cancel_pending_order", True), [])
        self.assertEqual(BMSG.action_text("retail", "cancel_pending_order", {"order_id": "#W1"}, True),
                         "this cancel pending order call")
        # v4 defaults unchanged
        self.assertIn("cancelling order #W1", BMSG.action_text("retail", "cancel_pending_order",
                                                               {"order_id": "#W1"}))

    def test_bad_fact_defs(self):
        with self.assertRaises(BMSG.MessageInputError):
            BMSG.fact_definitions(DOM, [])  # type: ignore


class TestMemory(unittest.TestCase):
    def test_write_tools_from_o(self):
        self.assertEqual(BM.write_tools_from(onto()),
                         frozenset({"ship_crate", "Mint-Coin", "mintCoin", "clear_manifest"}))

    def test_write_tools_from_uses_writes_only(self):             # R3-10
        o = ON.Ontology(domain=DOM, tools=[ON.Tool(name="a_tool", writes=False, args=[], kind="write"),
                                           ON.Tool(name="b_tool", writes=True, args=[])])
        self.assertEqual(BM.write_tools_from(o), frozenset({"b_tool"}))
        self.assertEqual(set(BM.object_id_paths_from(o)), {"b_tool"})

    def test_object_id_paths_from_o(self):
        p = BM.object_id_paths_from(onto())
        self.assertEqual(p["ship_crate"], "crate.id")
        self.assertIsNone(p["mintCoin"])
        self.assertNotIn("look_up_crate", p)

    def test_write_key_uses_the_target_arg(self):
        o = onto()
        w, p = BM.write_tools_from(o), BM.object_id_paths_from(o)
        self.assertEqual(BM.write_key(DOM, "ship_crate", {"crate": {"id": "C9"}, "order_id": "X"}, w, p),
                         ["ship_crate", "C9"])
        self.assertEqual(BM.write_key(DOM, "clear_manifest", {"manifest_ref": "M1"}, w, p), ["clear_manifest", "M1"])
        self.assertEqual(BM.write_key(DOM, "ship_crate", {"order_id": "X"}, w, p), ["ship_crate", None])
        self.assertEqual(BM.write_key(DOM, "mintCoin", {"order_id": "X"}, w, p), ["mintCoin", None])
        self.assertIsNone(BM.write_key(DOM, "look_up_crate", {}, w, p))
        self.assertIsNone(BM.write_key(DOM, "unknown_tool", {}, w, p))     # not a write tool: fail closed elsewhere

    def test_no_v4_table_read(self):
        o = onto()
        with mock.patch.object(BM, "tool_table", side_effect=AssertionError("v4 tool table")):
            w, p = BM.write_tools_from(o), BM.object_id_paths_from(o)
            self.assertEqual(BM.write_key(DOM, "ship_crate", {"crate": {"id": "C1"}}, w, p), ["ship_crate", "C1"])

    def test_transfer_fact_default_none(self):
        self.assertIsNone(BM.transfer_fact_from(onto()))

    def test_escape_candidate_with_id_paths(self):
        o = onto()
        w, p = BM.write_tools_from(o), BM.object_id_paths_from(o)
        key = ["ship_crate", "C9"]
        blocks = [{"write_key": key, "tiny": True, "blocked": True, "executed": False, "hist_len": 2},
                  {"write_key": key, "tiny": True, "blocked": True, "executed": False, "hist_len": 4}]
        self.assertEqual(BM.escape_candidate(DOM, blocks, [], w, id_paths=p)["write_key"], key)
        hist = [{}] * 5 + [{"role": "assistant", "tool_calls": [{"function": {
            "name": "ship_crate", "arguments": '{"crate": {"id": "C9"}}'}}]}]
        self.assertIsNone(BM.escape_candidate(DOM, blocks, hist, w, id_paths=p))

    def test_v4_write_key_unchanged(self):
        w = frozenset({"cancel_pending_order"})
        self.assertEqual(BM.write_key("retail", "cancel_pending_order", {"order_id": "#W1", "user_id": "u"}, w),
                         ["cancel_pending_order", "#W1"])
        self.assertIn("cancel_pending_order", BM.write_tools("retail"))


if __name__ == "__main__":
    unittest.main()
