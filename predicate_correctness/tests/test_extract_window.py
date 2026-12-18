"""Tests for tracker.extract.window (the v5 window rule). Made-up chats, no LLM, no network."""
import unittest

from tracker.extract import ontology as O
from tracker.extract import window as W


def _o():
    tools = [
        O.Tool("get_booking", False, [O.Arg("booking_id", "string", refers_to="booking")]),
        O.Tool("cancel_booking", True, [O.Arg("booking_id", "string", refers_to="booking")],
               effect="update", target_type="booking", target_arg="booking_id", target_source="foreign_key"),
        O.Tool("change_seat", True, [O.Arg("booking_id", "string", refers_to="booking"),
                                     O.Arg("seat", "string")],
               effect="update", target_type="booking", target_arg="booking_id", target_source="foreign_key"),
        O.Tool("open_booking", True, [O.Arg("user_id", "string", refers_to="user", owner=True),
                                      O.Arg("flight_id", "string", refers_to="flight"),
                                      O.Arg("note", "string")],
               effect="create", target_type="booking"),
        O.Tool("lend_book", True, [O.Arg("member_id", "string", refers_to="member", owner=True),
                                   O.Arg("copy_id", "string", refers_to="copy")],
               effect="create", target_type="loan"),
        O.Tool("extend_loan", True, [O.Arg("loan_id", "string", refers_to="loan")],
               effect="update", target_type="loan", target_arg="loan_id", target_source="foreign_key"),
    ]
    return O.Ontology(domain="toy", tools=tools)


def _o2():
    """Like _o, with a respond tool and a tool whose real name differs from its safe name."""
    o = _o()
    o.tools.append(O.Tool("respond", False, [O.Arg("text", "string")], kind="respond"))
    o.tools.append(O.Tool("modify_loan_due", True, [O.Arg("loan_id", "string", refers_to="loan")],
                          effect="update", target_type="loan", target_arg="loan_id", target_source="foreign_key",
                          original="modifyLoanDue"))
    return o


def U(t):
    return {"role": "user", "content": t}


def A(t):
    return {"role": "assistant", "content": t}


_n = [0]


def CALL(tool, args, out="ok"):
    """An executed call: the assistant tool-call message and its output."""
    _n[0] += 1
    cid = f"c{_n[0]}"
    import json
    return [{"role": "assistant", "content": None,
             "tool_calls": [{"id": cid, "type": "function",
                             "function": {"name": tool, "arguments": json.dumps(args)}}]},
            {"role": "tool", "tool_call_id": cid, "name": tool, "content": out}]


def P(tool, args):
    return {"tool": tool, "args": args}


def texts(win):
    return [m.text for m in win]


class WindowRule(unittest.TestCase):
    o = _o()

    def test_plain_confirm(self):
        h = [U("hi, I need help with my booking"), A("Sure, what is the id?"), U("it is BK7731"),
             *CALL("get_booking", {"booking_id": "BK7731"}),
             A("Booking BK7731: Paris to Rome on May 4, fare 120. Cancel it?"), U("sure")]
        r = W.pick_window(h, None, P("cancel_booking", {"booking_id": "BK7731"}), self.o)
        self.assertFalse(r.fallback_used)
        self.assertEqual(r.keys, ["BK7731"])
        # latest mention with a user reply after it is the agent proposal; padded one back = the user's "it is BK7731"
        self.assertEqual(texts(r.primary)[0], "it is BK7731")
        self.assertEqual(texts(r.primary)[-1], "sure")
        self.assertIsNotNone(r.retry)                 # earliest mention is the user's own line (padded to the agent q)
        self.assertEqual(texts(r.retry)[0], "Sure, what is the id?")

    def test_side_question_retry_is_earliest(self):
        h = [U("cancel BK7731 please"), A("BK7731 is Paris to Rome, fare 120. Cancel it?"),
             U("wait, is BK7731 refundable?"), A("Yes, fully refundable."), U("ok go ahead")]
        r = W.pick_window(h, None, P("cancel_booking", {"booking_id": "BK7731"}), self.o)
        # latest mention with a user reply after it: the agent's "Yes, fully refundable." has none of the id,
        # the user's side question is the latest mention and "ok go ahead" follows it
        self.assertEqual(texts(r.primary)[0], "BK7731 is Paris to Rome, fare 120. Cancel it?")
        self.assertIsNotNone(r.retry)
        self.assertEqual(texts(r.retry)[0], "cancel BK7731 please")
        self.assertEqual(texts(r.retry)[-1], "ok go ahead")
        self.assertGreater(len(r.retry), len(r.primary))

    def test_side_conversation_pushes_mention_out(self):
        h = [U("cancel BK7731"), A("BK7731 costs 120. Cancel it?")]
        for i in range(5):
            h += [U(f"unrelated question {i}"), A(f"unrelated answer {i}")]
        h += [U("ok do it")]
        r = W.pick_window(h, None, P("cancel_booking", {"booking_id": "BK7731"}), self.o)
        self.assertTrue(r.fallback_used)
        self.assertIsNone(r.retry)
        self.assertEqual(texts(r.primary)[-1], "ok do it")
        self.assertEqual(sum(m.role == "user" for m in r.primary), 2)
        self.assertEqual(sum(m.role == "agent" for m in r.primary), 1)
        self.assertEqual(texts(r.primary), ["unrelated question 4", "unrelated answer 4", "ok do it"])

    def test_floor_after_earlier_write_on_same_item(self):
        h = [U("change seat on BK7731"), A("BK7731 seat 3A to 4B ok?"), U("yes"),
             *CALL("change_seat", {"booking_id": "BK7731", "seat": "4B"}),
             A("Done. Anything else?"), U("now cancel it"), A("Cancel the booking?"), U("yes")]
        r = W.pick_window(h, None, P("change_seat", {"booking_id": "BK7731", "seat": "5C"}), self.o)
        self.assertIsNotNone(r.floor_index)
        # BK7731 is mentioned only before the floor: fallback inside the post-floor messages
        self.assertTrue(r.fallback_used)
        self.assertEqual(texts(r.primary), ["now cancel it", "Cancel the booking?", "yes"])

    def test_floor_matches_ids_case_and_hash_insensitively(self):
        h = [U("change seat on bk7731"), A("ok?"), U("yes"),
             *CALL("change_seat", {"booking_id": "bk7731", "seat": "4B"}),
             A("Done."), U("now seat 14C"), A("Change seat 14C?"), U("yes")]
        r = W.pick_window(h, None, P("change_seat", {"booking_id": "#BK7731", "seat": "14C"}), self.o)
        self.assertIsNotNone(r.floor_index)
        self.assertTrue(r.fallback_used)

    def test_two_items_floor_ignores_other_item(self):
        h = [U("change seat on BK1111 and cancel BK7731"),
             *CALL("change_seat", {"booking_id": "BK1111", "seat": "4B"}),
             A("BK7731 fare 120, cancel it?"), U("yes")]
        r = W.pick_window(h, None, P("cancel_booking", {"booking_id": "BK7731"}), self.o)
        self.assertIsNone(r.floor_index)               # the write on BK1111 is not the floor
        self.assertFalse(r.fallback_used)
        self.assertEqual(texts(r.retry)[0] if r.retry else texts(r.primary)[0],
                         "change seat on BK1111 and cancel BK7731")

    def test_create_with_foreign_key(self):
        h = [U("book flight FL2210 for me"), A("FL2210 leaves at 9, fare 80. Book it?"), U("yes please")]
        r = W.pick_window(h, None, P("open_booking", {"user_id": "mia_li_3468", "flight_id": "FL2210",
                                                       "note": "window"}), self.o)
        self.assertEqual(r.keys, ["FL2210"])           # owner arg and plain args are not keys
        self.assertFalse(r.fallback_used)
        self.assertEqual(texts(r.primary)[0], "book flight FL2210 for me")

    def test_create_floor_is_last_call_of_same_tool(self):
        h = [U("book FL2210"), A("ok?"), U("yes"),
             *CALL("open_booking", {"user_id": "u1x", "flight_id": "FL2210"}),
             A("Booked. More?"), U("book FL3300 too"), A("FL3300 fare 90. Book?"), U("yes")]
        r = W.pick_window(h, None, P("open_booking", {"user_id": "u1x", "flight_id": "FL3300"}), self.o)
        self.assertIsNotNone(r.floor_index)
        self.assertEqual(texts(r.primary)[0], "book FL3300 too")
        self.assertNotIn("book FL2210", texts(r.primary))

    def test_create_no_key_mentioned_falls_back(self):
        h = [U("I want to fly to Rome"), A("There is a morning flight at 9, fare 80. Book it?"), U("yes")]
        r = W.pick_window(h, None, P("open_booking", {"user_id": "mia_li_3468", "flight_id": "FL2210"}), self.o)
        self.assertTrue(r.fallback_used)
        self.assertEqual(texts(r.primary), ["I want to fly to Rome", "There is a morning flight at 9, fare 80. Book it?",
                                            "yes"])

    def test_agent_message_after_last_user_does_not_count(self):
        h = [U("hello, I need help"), A("Sure."), U("cancel my trip"), A("Do you mean BK7731?")]
        r = W.pick_window(h, None, P("cancel_booking", {"booking_id": "BK7731"}), self.o)
        self.assertTrue(r.fallback_used)

    def test_short_id_ignored(self):
        h = [U("cancel R1"), A("R1 costs 120. Cancel?"), U("yes")]
        r = W.pick_window(h, None, P("cancel_booking", {"booking_id": "R1"}), self.o)
        self.assertEqual(r.keys, [])
        self.assertTrue(r.fallback_used)

    def test_word_like_id_ignored_code_like_kept(self):
        self.assertFalse(W.usable_key("refund"))
        self.assertFalse(W.usable_key("Premium"))
        self.assertFalse(W.usable_key("#R1"))
        self.assertTrue(W.usable_key("ABCDEF"))
        self.assertTrue(W.usable_key("BK7731"))
        self.assertTrue(W.usable_key("#W2611340"))
        self.assertTrue(W.usable_key("mia_li_3468"))
        self.assertTrue(W.usable_key("loan-77"))

    def test_whole_token_only(self):
        h = [U("cancel BK77310"), A("BK77310 costs 120. Cancel?"), U("yes")]
        r = W.pick_window(h, None, P("cancel_booking", {"booking_id": "BK7731"}), self.o)
        self.assertTrue(r.fallback_used)

    def test_hash_prefix_matches(self):
        h = [U("cancel #W2611340"), A("ok?"), U("yes")]
        r = W.pick_window(h, None, P("cancel_booking", {"booking_id": "W2611340"}), self.o)
        self.assertFalse(r.fallback_used)

    def test_library_domain(self):
        h = [U("Hi, I would like to extend my loan"), A("Which loan?"), U("loan LN-5521"),
             *CALL("extend_loan", {"loan_id": "LN-4410"}),
             A("LN-4410 is extended. Anything else?"), U("yes, LN-5521 please"),
             A("LN-5521 (Dune) is due Friday, extending adds 14 days. Go ahead?"), U("what is the fine rate?"),
             A("0.5 per day."), U("fine, extend it")]
        r = W.pick_window(h, None, P("extend_loan", {"loan_id": "LN-5521"}), self.o)
        self.assertFalse(r.fallback_used)
        self.assertEqual(r.keys, ["LN-5521"])
        self.assertIsNone(r.floor_index)               # the earlier LN-4410 write is another loan: no floor
        self.assertEqual(texts(r.primary)[0], "yes, LN-5521 please")
        self.assertEqual(texts(r.primary)[-1], "fine, extend it")
        self.assertEqual(texts(r.retry)[0], "Which loan?")

    def test_library_create_owner_skipped(self):
        h = [U("I want to borrow Dune"), A("Copy CP-9001 is on the shelf. Borrow it?"), U("yes")]
        r = W.pick_window(h, None, P("lend_book", {"member_id": "member_7741", "copy_id": "CP-9001"}), self.o)
        self.assertEqual(r.keys, ["CP-9001"])
        self.assertFalse(r.fallback_used)
        h2 = [U("I am member_7741, borrow Dune"), A("Which copy?"), U("any")]
        r2 = W.pick_window(h2, None, P("lend_book", {"member_id": "member_7741", "copy_id": "CP-9001"}), self.o)
        self.assertTrue(r2.fallback_used)              # the owner id is not a key


class UntypedWrite(unittest.TestCase):
    """Unknown effect (effect None, council Q2): floor = last ok call of the same tool, keys = every non-list
    ref arg (owner included), no target item."""

    @staticmethod
    def _ou():
        o = _o()
        o.tools.append(O.Tool("misc_write", True, [O.Arg("booking_id", "string", refers_to="booking"),
                                                    O.Arg("user_id", "string", refers_to="user", owner=True),
                                                    O.Arg("ids[]", "string", refers_to="booking")]))
        return o

    def test_untyped_write_mention_of_any_id_starts_window(self):
        o = self._ou()
        h = [U("hello"), A("hi"), U("cancel BK7731"), A("BK7731 costs 120. Do it?"), U("ok do it")]
        r = W.pick_window(h, None, P("misc_write", {"booking_id": "BK7731"}), o)
        self.assertFalse(r.fallback_used)
        self.assertEqual(r.keys, ["BK7731"])
        self.assertIn("cancel BK7731", texts(r.retry or r.primary))

    def test_untyped_write_owner_arg_is_a_key(self):
        o = self._ou()
        h = [U("hello"), A("hi"), U("I am usr_4821"), A("Do the thing?"), U("yes")]
        r = W.pick_window(h, None, P("misc_write", {"booking_id": "BK7731", "user_id": "usr_4821"}), o)
        self.assertFalse(r.fallback_used)
        self.assertEqual(r.keys, ["BK7731", "usr_4821"])

    def test_untyped_write_list_arg_is_not_a_key(self):
        o = self._ou()
        r = W.pick_window([U("x"), A("y"), U("z")], None, P("misc_write", {"ids": ["BK7731"]}), o)
        self.assertEqual(r.keys, [])

    def test_untyped_write_back_to_back_needs_new_approval(self):
        o = self._ou()
        h = [U("do BK7731"), A("BK7731 ok?"), U("yes"), *CALL("misc_write", {"booking_id": "BK7731"}),
             A("Done."), U("again")]
        r = W.pick_window(h, None, P("misc_write", {"booking_id": "BK7731"}), o)
        self.assertIsNotNone(r.floor_index)
        self.assertNotIn("yes", texts(r.primary))
        self.assertNotIn("do BK7731", texts(r.primary))
        self.assertTrue(r.fallback_used)

    def test_untyped_write_floor_is_any_arguments(self):
        o = self._ou()
        h = [U("do BK1111"), A("BK1111 ok?"), U("yes"), *CALL("misc_write", {"booking_id": "BK1111"}),
             A("Done."), U("now BK7731"), A("BK7731 ok?"), U("yes")]
        r = W.pick_window(h, None, P("misc_write", {"booking_id": "BK7731"}), o)
        self.assertIsNotNone(r.floor_index)
        self.assertNotIn("do BK1111", texts(r.primary + (r.retry or [])))

    def test_untyped_write_nothing_reaches_back_past_floor(self):
        o = self._ou()
        h = [U("do BK7731"), A("ok?"), U("yes"), *CALL("misc_write", {"booking_id": "BK9999"}),
             A("Done."), U("thanks"), A("more?"), U("no")]
        r = W.pick_window(h, None, P("misc_write", {"booking_id": "BK7731"}), o)
        floor = r.floor_index
        self.assertIsNotNone(floor)
        for w in (r.primary, r.retry or []):
            self.assertTrue(all(m.ref > floor for m in w))
        self.assertNotIn("do BK7731", texts(r.primary + (r.retry or [])))

    def test_untyped_write_in_events_does_not_break_other_floors(self):
        o = _o()
        o.tools.append(O.Tool("misc_write", True, [O.Arg("booking_id", "string", refers_to="booking")]))
        h = [U("cancel BK7731"), *CALL("misc_write", {"booking_id": "BK7731"}), A("Done. Cancel it too?"), U("yes")]
        r = W.pick_window(h, None, P("cancel_booking", {"booking_id": "BK7731"}), o)
        self.assertEqual(r.keys, ["BK7731"])


class OtherActions(unittest.TestCase):
    o = _o2()

    def test_read_tool_keys_and_floor_is_last_write(self):
        h = [U("change seat on BK7731"), A("ok?"), U("yes"),
             *CALL("change_seat", {"booking_id": "BK7731", "seat": "4B"}),
             A("Done."), U("show me BK7731 again"), A("Looking it up."), U("thanks")]
        r = W.pick_window(h, None, P("get_booking", {"booking_id": "BK7731"}), self.o)
        self.assertEqual(r.keys, ["BK7731"])
        self.assertIsNotNone(r.floor_index)           # the write on the same id
        self.assertEqual(texts(r.primary)[0], "Done.")
        self.assertEqual(texts(r.primary)[-1], "thanks")
        self.assertFalse(r.fallback_used)

    def test_earlier_read_is_not_a_floor(self):
        h = [U("what is BK7731?"), *CALL("get_booking", {"booking_id": "BK7731"}), A("Paris to Rome."),
             U("and again BK7731?")]
        r = W.pick_window(h, None, P("get_booking", {"booking_id": "BK7731"}), self.o)
        self.assertIsNone(r.floor_index)

    def test_respond_with_id_in_reply(self):
        h = [U("cancel BK7731 please"), *CALL("get_booking", {"booking_id": "BK7731"}),
             A("Let me check."), U("ok")]
        r = W.pick_window(h, None, P("respond", {"text": "Booking BK7731 is refundable. Shall I cancel?"}), self.o)
        self.assertEqual(r.keys, ["BK7731"])
        self.assertFalse(r.fallback_used)
        self.assertEqual(texts(r.primary)[0], "cancel BK7731 please")
        self.assertNotIn("Booking BK7731 is refundable. Shall I cancel?", texts(r.primary))

    def test_respond_floor_is_last_write_on_id(self):
        h = [U("change seat on BK7731"), A("ok?"), U("yes"),
             *CALL("change_seat", {"booking_id": "BK7731", "seat": "4B"}),
             A("Done."), U("what is BK7731 now?"), A("checking"), U("ok")]
        r = W.pick_window(h, None, P("respond", {"text": "BK7731 now has seat 4B."}), self.o)
        self.assertIsNotNone(r.floor_index)
        self.assertEqual(texts(r.primary)[0], "Done.")

    def test_respond_without_id_falls_back(self):
        h = [U("cancel BK7731 please"), *CALL("get_booking", {"booking_id": "BK7731"}),
             A("Let me check."), U("ok")]
        r = W.pick_window(h, None, P("respond", {"text": "It is refundable. Shall I cancel?"}), self.o)
        self.assertEqual(r.keys, [])
        self.assertTrue(r.fallback_used)
        self.assertEqual(texts(r.primary), ["cancel BK7731 please", "Let me check.", "ok"])

    def test_respond_unknown_id_is_not_a_key(self):
        h = [U("cancel BK7731 please"), *CALL("get_booking", {"booking_id": "BK7731"}), A("hm"), U("ok")]
        r = W.pick_window(h, None, P("respond", {"text": "Did you mean BK9999?"}), self.o)
        self.assertEqual(r.keys, [])
        self.assertTrue(r.fallback_used)

    def test_original_name_maps_events_and_pending(self):
        h = [U("extend LN-5521"), A("ok?"), U("yes"),
             *CALL("modifyLoanDue", {"loan_id": "LN-5521"}),
             A("Done."), U("cancel it, LN-5521"), A("sure?"), U("yes")]
        r = W.pick_window(h, None, P("modify_loan_due", {"loan_id": "LN-5521"}), _o2())
        self.assertIsNotNone(r.floor_index)           # modifyLoanDue is modify_loan_due: same tool, same loan
        self.assertEqual(texts(r.primary)[0], "Done.")
        r1 = W.pick_window(h, None, P("extend_loan", {"loan_id": "LN-5521"}), _o2())
        self.assertIsNone(r1.floor_index)             # another tool: no floor
        r2 = W.pick_window(h, None, P("modifyLoanDue", {"loan_id": "LN-5521"}), self.o)
        self.assertEqual(r2.keys, ["LN-5521"])
        self.assertIsNotNone(r2.floor_index)

    def test_floor_uses_kind_not_writes_flag(self):
        o = _o2()
        for t in o.tools:
            if t.name == "change_seat":
                t.kind = "read"                       # kind wins over the writes flag
        h = [U("change seat on BK7731"), A("ok?"), U("yes"),
             *CALL("change_seat", {"booking_id": "BK7731", "seat": "4B"}), A("Done."), U("cancel BK7731"),
             A("sure?"), U("yes")]
        r = W.pick_window(h, None, P("cancel_booking", {"booking_id": "BK7731"}), o)
        self.assertIsNone(r.floor_index)

    def test_one_approval_covers_three_tools_on_one_id(self):
        o = _o()
        o.tools.append(O.Tool("upgrade_booking", True, [O.Arg("booking_id", "string", refers_to="booking")],
                              effect="update", target_type="booking", target_arg="booking_id",
                              target_source="foreign_key"))
        h = [U("fix BK7731: seat, upgrade and cancel"), A("BK7731: seat 4B, upgrade, then cancel. ok?"),
             U("yes to all")]
        calls = [P("change_seat", {"booking_id": "BK7731", "seat": "4B"}),
                 P("upgrade_booking", {"booking_id": "BK7731"}),
                 P("cancel_booking", {"booking_id": "BK7731"})]
        for c in calls:                                # each executed call is on a DIFFERENT tool: no floor
            r = W.pick_window(h, None, c, o)
            self.assertIsNone(r.floor_index)
            self.assertIn("yes to all", texts(r.primary))
            h = h + CALL(c["tool"], c["args"])

    def test_same_tool_repeat_needs_new_approval(self):
        h = [U("seat 4B on BK7731"), A("ok?"), U("yes"),
             *CALL("change_seat", {"booking_id": "BK7731", "seat": "4B"}),
             A("Done."), U("actually seat 5C"), A("BK7731 to 5C ok?"), U("yes")]
        r = W.pick_window(h, None, P("change_seat", {"booking_id": "BK7731", "seat": "5C"}), self.o)
        self.assertIsNotNone(r.floor_index)
        self.assertNotIn("seat 4B on BK7731", texts(r.primary))

    def test_failed_write_does_not_move_floor(self):
        h = [U("seat 4B on BK7731"), A("ok?"), U("yes"),
             *CALL("change_seat", {"booking_id": "BK7731", "seat": "4B"}, out="Error: seat taken"),
             A("Seat taken. Try 5C on BK7731?"), U("yes")]
        r = W.pick_window(h, None, P("change_seat", {"booking_id": "BK7731", "seat": "5C"}), self.o)
        self.assertIsNone(r.floor_index)
        self.assertIn("seat 4B on BK7731", texts(r.retry or r.primary))

    def test_user_naming_id_in_last_message_is_a_start(self):
        h = [U("hello"), A("How can I help?"), U("cancel BK7731 please")]
        r = W.pick_window(h, None, P("cancel_booking", {"booking_id": "BK7731"}), self.o)
        self.assertFalse(r.fallback_used)
        self.assertEqual(texts(r.primary), ["How can I help?", "cancel BK7731 please"])


if __name__ == "__main__":
    unittest.main()
