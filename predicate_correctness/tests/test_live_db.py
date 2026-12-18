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


# ---------------------------------------------------------------------------------- v5: state from O (2-B1)

from tracker.extract import ontology as ONT


def library_o():
    """A made-up domain: no type or tool name is in tool_table.json."""
    f = lambda p, t="string": ONT.Field(path=p, value_type=t)
    return ONT.Ontology(domain="library", types=[
        ONT.Type(name="member", id_field="member_id", fields=[f("member_id"), f("name"), f("cards")],
                 foreign_keys={}, original="members"),
        ONT.Type(name="book", id_field="isbn", fields=[f("isbn"), f("title")], foreign_keys={}),
        ONT.Type(name="card", id_field="card_id", fields=[f("card_id"), f("member_id")],
                 foreign_keys={"member_id": "member"}, nested_in={"type": "member", "path": "cards"}),
    ], tools=[
        ONT.Tool(name="lend_book", writes=True, args=[], original="lendBook"),
        ONT.Tool(name="find_book", writes=False, args=[]),
    ])


LIB_DB = {"members": {"m1": {"name": "Ann", "cards": {"c9": {"card_id": "c9"}}}},
          "book": {"b1": {"isbn": "b1", "title": "T"}}}


class StateFromOTest(unittest.TestCase):
    def setUp(self):
        self.o = library_o()

    def test_kinds_from_o(self):
        k = L.kinds_from_o(self.o)
        self.assertEqual(k["member"]["table"], "members")
        self.assertEqual(k["book"]["table"], "book")
        self.assertEqual(k["card"]["nested_in"], ["member", "cards"])
        self.assertEqual(k["card"]["parent_id_as"], "member_id")

    def test_spec_from_o(self):
        sp = L.spec_from_o(self.o)
        self.assertTrue(sp["lend_book"]["changes_db"])
        self.assertTrue(sp["lendBook"]["changes_db"])            # the real name too
        self.assertFalse(sp["find_book"]["changes_db"])
        self.assertEqual(sp["find_book"]["output"], "text")

    def test_unknown_domain_reads_db_rows_without_v4_table(self):
        with L.bind(LIB_DB):
            st = L.build_live_state([], None, domain="library", o=self.o)
            self.assertEqual(st.db_get("member", "m1")["name"], "Ann")
            self.assertEqual(st.db_get("book", "b1")["title"], "T")
            self.assertEqual(len(st.db_all("book")), 1)
            self.assertEqual(st.db_get("card", "c9")["member_id"], "m1")
            self.assertIsNone(st.db_get("book", "nope"))
            self.assertEqual(st.today, None)
            with self.assertRaises(KeyError):
                st.db_get("loan", "x")

    def test_without_o_new_domain_still_fails_like_v4(self):
        with L.bind(LIB_DB):
            with self.assertRaises((KeyError, FileNotFoundError)):
                L.build_live_state([], None, domain="library")

    def test_unknown_tool_is_no_parse_problem_and_shown_stays_empty(self):
        hist = [{"role": "assistant", "content": None, "tool_calls": [
                    {"id": "c1", "type": "function", "function": {"name": "find_book", "arguments": "{}"}}]},
                {"role": "tool", "tool_call_id": "c1", "name": "find_book", "content": '{"isbn": "b1"}'},
                {"role": "assistant", "content": None, "tool_calls": [
                    {"id": "c2", "type": "function", "function": {"name": "mystery", "arguments": "{}"}}]},
                {"role": "tool", "tool_call_id": "c2", "name": "mystery", "content": "[1]"}]
        with L.bind(LIB_DB):
            st = L.live_source("library", o=self.o)(hist, "respond", {"content": "x"})
        self.assertEqual(st.parse_problems, [])
        self.assertEqual(st.shown, {})
        self.assertEqual([e["changes_db"] for e in st.events], [False, False])

    def test_changes_db_from_o(self):
        hist = [{"role": "assistant", "content": None, "tool_calls": [
                    {"id": "c1", "type": "function", "function": {"name": "lend_book", "arguments": "{}"}}]},
                {"role": "tool", "tool_call_id": "c1", "name": "lend_book", "content": "ok"}]
        with L.bind(LIB_DB):
            st = L.build_live_state(hist, None, domain="library", o=self.o)
        self.assertTrue(st.events[0]["changes_db"])

    def test_changes_db_is_writes_only(self):
        """R3-10: `writes` is the one write tag; a tool with kind "write" and writes false is not a db change."""
        o = ONT.Ontology(domain="x", types=[], tools=[ONT.Tool(name="t", writes=False, kind="write", args=[])])
        self.assertFalse(L.spec_from_o(o)["t"]["changes_db"])

    def test_today_from_policy_text(self):
        with L.bind(LIB_DB):
            st = L.build_live_state([], None, domain="library", o=self.o,
                                    policy_text="Rules. The current time is 2030-01-02 03:04:05 UTC.")
        self.assertEqual(str(st.today), "2030-01-02 03:04:05")
        self.assertEqual(st.today_text, "2030-01-02 03:04:05 UTC")
        self.assertEqual(L.today_from_text(None), (None, None))

    def test_v4_defaults_unchanged(self):
        env = fake_env()
        with L.bind(env):
            st = L.build_live_state([], None, domain="retail")
        self.assertEqual(st._kinds, S.tool_table()["domains"]["retail"]["kinds"])
        self.assertEqual(st.today, S.policy_today("retail")[0])
        self.assertIsNotNone(S.Tracker("retail")._spec.get("cancel_pending_order"))
        out, prob = S.parse_output("retail", "mystery", {}, "x")
        self.assertEqual(prob, "unknown tool")                    # v4: still a parse problem


if __name__ == "__main__":
    unittest.main()
