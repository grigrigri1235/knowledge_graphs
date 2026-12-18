"""Tests for tracker.state.live_db: the live database as a state source. Fake env, no LLM, no network."""
import json
import threading
import types
import unittest

from tracker.state import live_db as L
from tracker.state import state as S


def fake_env():
    data = S.load_db("retail")
    return types.SimpleNamespace(data=data)


def an_order_id(data):
    return next(iter(data["orders"]))


class LiveDbTest(unittest.TestCase):
    def test_reads_are_live(self):
        env = fake_env()
        oid = an_order_id(env.data)
        with L.bind(env):
            st = L.build_live_state([], {"tool": "x", "args": {}}, domain="retail")
            self.assertEqual(st.db_get("order", oid)["status"], env.data["orders"][oid]["status"])
            env.data["orders"][oid]["status"] = "cancelled"          # the env changes after the state was built
            self.assertEqual(st.db_get("order", oid)["status"], "cancelled")
            self.assertEqual(len(st.db_all("order")), len(env.data["orders"]))

    def test_reset_is_seen(self):
        env = fake_env()
        oid = an_order_id(env.data)
        with L.bind(env):
            st = L.build_live_state([], None, domain="retail")
            env.data = S.load_db("retail")                           # Env.reset() swaps the dict
            env.data["orders"][oid]["status"] = "reset-seen"
            self.assertEqual(st.db_get("order", oid)["status"], "reset-seen")

    def test_nested_kind_and_missing(self):
        env = fake_env()
        with L.bind(env):
            st = L.build_live_state([], None, domain="retail")
            self.assertIsNone(st.db_get("order", "#nope"))
            uid, user = next(iter(env.data["users"].items()))
            pm = next(iter(user["payment_methods"]))
            got = st.db_get("payment_method", pm)
            self.assertEqual(got["user_id"], uid)

    def test_unbound_thread_raises(self):
        st = L.LiveState("retail")
        with self.assertRaises(L.NoLiveDb):
            st.db_all("order")

    def test_binding_is_per_thread(self):
        env = fake_env()
        seen = {}

        def other():
            try:
                L.current_db()
                seen["err"] = None
            except L.NoLiveDb as e:
                seen["err"] = e

        with L.bind(env):
            t = threading.Thread(target=other)
            t.start()
            t.join()
            self.assertIs(L.current_db(), env.data)
        self.assertIsInstance(seen["err"], L.NoLiveDb)

    def test_no_replay_does_not_write_the_db(self):
        env = fake_env()
        oid = an_order_id(env.data)
        before = json.dumps(env.data, sort_keys=True)
        hist = [
            {"role": "system", "content": "retail policy"},
            {"role": "assistant", "content": None, "tool_calls": [
                {"id": "c1", "type": "function", "function": {"name": "cancel_pending_order",
                 "arguments": json.dumps({"order_id": oid, "reason": "no longer needed"})}}]},
            {"role": "tool", "tool_call_id": "c1", "name": "cancel_pending_order", "content": "{}"},
        ]
        with L.bind(env):
            st = L.live_source("retail")(hist, "respond", {"content": "hi"})
        self.assertEqual(json.dumps(env.data, sort_keys=True), before)     # nothing replayed into the live data
        self.assertEqual(len(st.events), 1)
        self.assertEqual(st.events[0]["tool"], "cancel_pending_order")
        self.assertIsNone(st.events[0]["match"])
        self.assertEqual(st.pending["tool"], "respond")
        self.assertEqual(st.mismatches, [])

    def test_open_call_gets_a_note(self):
        env = fake_env()
        hist = [{"role": "assistant", "content": None, "tool_calls": [
            {"id": "c1", "type": "function", "function": {"name": "get_order_details",
             "arguments": json.dumps({"order_id": an_order_id(env.data)})}}]}]
        with L.bind(env):
            st = L.build_live_state(hist, None, domain="retail")
        self.assertEqual(len(st.events), 1)
        self.assertTrue(st.problems)

    def test_offline_source_is_the_default(self):
        self.assertIsNone(L.offline_source())


if __name__ == "__main__":
    unittest.main()
