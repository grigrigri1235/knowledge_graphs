"""Unit tests for tracker.extract.ontology (O, the v5 type tree). stdlib unittest, no LLM, no network.

Run from predicate_correctness/:  ~/venvs/tau-bench/bin/python -B -m unittest tests.test_extract_ontology -v
"""
import copy
import json
import os
import tempfile
import unittest

from tracker.extract import ontology as O


def fixture() -> dict:
    """A small hand-made O: a user type, a booking type, a vip-member subtype (names with "gold" trip the no-gold
    scan), a derived fare check, a non-code "user approved" item. Same example as specs/O_format.md."""
    return {
        "schema_version": 1,
        "domain": "toy",
        "types": [
            {"name": "user", "id_field": "user_id",
             "fields": [{"path": "user_id", "value_type": "string"},
                        {"path": "membership", "value_type": "string", "enum": ["regular", "vip"]},
                        {"path": "cards[].card_id", "value_type": "string"}],
             "foreign_keys": {}},
            {"name": "booking", "id_field": "booking_id",
             "fields": [{"path": "booking_id", "value_type": "string"},
                        {"path": "user_id", "value_type": "string"},
                        {"path": "fare", "value_type": "number"}],
             "foreign_keys": {"user_id": "user"}},
        ],
        "subtypes": [
            {"name": "vip_member", "parent": "user", "test": {"expr": "user__membership == 'vip'"},
             "provenance": "added", "sentences": ["S2"]},
        ],
        "tools": [
            {"name": "get_booking", "writes": False,
             "args": [{"path": "booking_id", "value_type": "string", "refers_to": "booking"}]},
            {"name": "change_booking", "writes": True,
             "args": [{"path": "booking_id", "value_type": "string", "refers_to": "booking"},
                      {"path": "new_fare", "value_type": "number"}],
             "effect": "update", "target_type": "booking", "target_arg": "booking_id",
             "target_source": "foreign_key"},
            {"name": "open_booking", "writes": True,
             "args": [{"path": "user_id", "value_type": "string", "refers_to": "user", "owner": True},
                      {"path": "fare", "value_type": "number"}],
             "effect": "create", "target_type": "booking", "target_arg": None, "target_source": None},
        ],
        "items": [
            {"name": "user__membership", "kind": "db_field", "provenance": "layer0",
             "type": "user", "path": "membership"},
            {"name": "booking__fare", "kind": "db_field", "provenance": "layer0", "type": "booking", "path": "fare"},
            {"name": "change_booking__booking_id", "kind": "call_arg", "provenance": "layer0",
             "tool": "change_booking", "path": "booking_id"},
            {"name": "change_booking__new_fare", "kind": "call_arg", "provenance": "layer0",
             "tool": "change_booking", "path": "new_fare"},
            {"name": "change_booking__target", "kind": "target_id", "provenance": "layer0",
             "tool": "change_booking"},
            {"name": "get_booking__booking_id_ok_call", "kind": "log_event", "provenance": "layer0",
             "tool": "get_booking", "arg": "booking_id", "ok": True},
            {"name": "fare_goes_up", "kind": "code", "provenance": "added", "sentences": ["S3"],
             "derived_from": ["change_booking__new_fare", "booking__fare"],
             "expr": "change_booking__new_fare > booking__fare", "value_type": "boolean"},
            {"name": "user_approved_fare_increase", "kind": "non_code", "provenance": "added",
             "sentences": ["S3", "S4"], "derived_from": ["fare_goes_up"],
             "question": "Did the user approve paying the higher fare?",
             "second": "Did the user OK the higher fare?", "quote_from": "user", "key_args": [],
             "skip": "not fare_goes_up", "skip_value": True, "on_unclear": "block"},
        ],
    }


def problems(d: dict):
    return O.validate_dict(d)


def item(d: dict, name: str) -> dict:
    return next(i for i in d["items"] if i["name"] == name)


class GoodFixture(unittest.TestCase):
    def test_fixture_is_valid(self):
        self.assertEqual(problems(fixture()), [])

    def test_edges_are_derived(self):
        o = O.from_dict(fixture())
        e = o.edges()
        self.assertIn(("subtype_of", "vip_member", "user"), e)
        self.assertIn(("derived_from", "fare_goes_up", "booking__fare"), e)
        self.assertIn(("derived_from", "user_approved_fare_increase", "fare_goes_up"), e)
        self.assertEqual({k for k, _, _ in e}, set(O.EDGE_KINDS))

    def test_value_types(self):
        o = O.from_dict(fixture())
        self.assertEqual(o.value_type("user__membership"), "string")
        self.assertEqual(o.value_type("change_booking__new_fare"), "number")
        self.assertEqual(o.value_type("change_booking__target"), "string")
        self.assertEqual(o.value_type("vip_member"), "boolean")
        self.assertEqual(o.value_type("user_approved_fare_increase"), "boolean")
        self.assertIsNone(o.value_type("nope"))

    def test_round_trip_and_stable_output(self):
        d = fixture()
        with tempfile.TemporaryDirectory() as tmp:
            p1, p2 = os.path.join(tmp, "a.json"), os.path.join(tmp, "b.json")
            O.save(O.from_dict(d), p1)
            O.save(O.load(p1), p2)
            with open(p1) as f1, open(p2) as f2:
                t1, t2 = f1.read(), f2.read()
        self.assertEqual(t1, t2)
        self.assertTrue(t1.endswith("\n"))
        self.assertEqual(O.validate_dict(json.loads(t1)), [])
        self.assertEqual(O.to_dict(O.from_dict(json.loads(t1))), json.loads(t1))

    def test_on_unclear_defaults_to_block(self):
        d = fixture()
        del item(d, "user_approved_fare_increase")["on_unclear"]
        o = O.from_dict(d)
        self.assertEqual(o.item("user_approved_fare_increase").on_unclear, "block")
        self.assertEqual(O.validate(o), [])

    def test_unused_added_items_are_fine(self):
        d = fixture()
        d["items"].append({"name": "never_used", "kind": "code", "provenance": "added", "sentences": ["S9"],
                           "derived_from": [], "expr": "len(args) > 0", "value_type": "boolean"})
        self.assertEqual(problems(d), [])

    def test_db_kind_and_subtype_in_expr(self):
        d = fixture()
        d["items"].append({"name": "owner_is_vip", "kind": "code", "provenance": "added", "sentences": ["S2"],
                           "derived_from": ["vip_member", "change_booking__booking_id"],
                           "expr": "vip_member and db('booking', change_booking__booking_id) is not None",
                           "value_type": "boolean"})
        self.assertEqual(problems(d), [])

    def test_subtype_with_non_code_test(self):
        d = fixture()
        d["subtypes"].append({"name": "approved_user", "parent": "vip_member",
                              "test": {"item": "user_approved_fare_increase"}, "provenance": "added",
                              "sentences": ["S4"]})
        self.assertEqual(problems(d), [])


class Shape(unittest.TestCase):
    def test_unknown_field(self):
        d = fixture()
        d["types"][0]["colour"] = "x"
        with self.assertRaises(O.OntologyFormatError) as cm:
            O.from_dict(d)
        self.assertTrue(any("unknown field 'colour'" in x for x in cm.exception.problems))

    def test_missing_field(self):
        d = fixture()
        del item(d, "fare_goes_up")["expr"]
        self.assertTrue(any("missing field 'expr'" in x for x in problems(d)))

    def test_kind_field_on_wrong_kind(self):
        d = fixture()
        item(d, "booking__fare")["question"] = "?"
        self.assertTrue(any("unknown field 'question'" in x for x in problems(d)))

    def test_bad_kind(self):
        d = fixture()
        item(d, "booking__fare")["kind"] = "magic"
        self.assertTrue(any("kind must be one of" in x for x in problems(d)))

    def test_schema_version(self):
        d = fixture()
        d["schema_version"] = 2
        self.assertTrue(any("schema_version" in x for x in problems(d)))

    def test_test_needs_exactly_one_key(self):
        d = fixture()
        d["subtypes"][0]["test"] = {"expr": "True", "item": "user_approved_fare_increase"}
        self.assertTrue(any("exactly one of" in x for x in problems(d)))


class WrongTypesNeverRaise(unittest.TestCase):
    """validate_dict gets LLM output: a wrong JSON type anywhere is a problem, never an exception."""

    def records(self, d):
        for k in ("types", "subtypes", "tools", "items"):
            for n, r in enumerate(d[k]):
                yield (k, n), r
                for sub in ("fields", "args"):
                    for m, x in enumerate(r.get(sub, [])):
                        yield (k, n, sub, m), x
                for sub in ("test", "nested_in"):
                    if isinstance(r.get(sub), dict):
                        yield (k, n, sub), r[sub]

    def test_every_key_with_bad_values(self):
        base = fixture()
        for where, rec in self.records(base):
            for key in list(rec):
                for bad in ([1], {"a": 1}, 7, None, ""):
                    d = fixture()
                    target = d[where[0]][where[1]]
                    if len(where) == 4:
                        target = target[where[2]][where[3]]
                    elif len(where) == 3:
                        target = target[where[2]]
                    if target.get(key) == bad:
                        continue
                    target[key] = bad
                    with self.subTest(where=where, key=key, bad=bad):
                        p = O.validate_dict(d)          # must not raise
                        self.assertIsInstance(p, list)

    def test_name_as_list_is_a_problem(self):
        d = fixture()
        d["subtypes"][0]["parent"] = ["user"]
        self.assertTrue(any("parent must be a text" in x for x in problems(d)))
        d = fixture()
        d["tools"][1]["target_type"] = {"x": 1}
        self.assertTrue(any("target_type must be a text or null" in x for x in problems(d)))


class Names(unittest.TestCase):
    def test_duplicate_across_namespaces(self):
        d = fixture()
        item(d, "booking__fare")["name"] = "user"
        self.assertTrue(any("already used by a type" in x for x in problems(d)))

    def test_reserved_and_bad_names(self):
        for bad in ("args", "today", "db", "item", "get", "for", "1x", "a.b", "_x"):
            d = fixture()
            d["subtypes"][0]["name"] = bad
            self.assertTrue(problems(d), bad)

    def test_duplicate_tool(self):
        d = fixture()
        d["tools"].append(copy.deepcopy(d["tools"][0]))
        self.assertTrue(any("name used twice" in x for x in problems(d)))

    def test_tool_lookup_by_safe_or_original_name(self):
        d = fixture()
        t = copy.deepcopy(d["tools"][0])
        t["name"], t["original"] = "get_user_details", "getUserDetails"
        d["tools"].append(t)
        o = O.from_dict(d)
        self.assertIs(o.tool("get_user_details"), o.tool("getUserDetails"))
        self.assertEqual(o.tool("getUserDetails").name, "get_user_details")
        self.assertIsNone(o.tool("nope"))


class References(unittest.TestCase):
    def test_subtype_parent_unknown(self):
        d = fixture()
        d["subtypes"][0]["parent"] = "ghost"
        self.assertTrue(any("is not a type or subtype" in x for x in problems(d)))

    def test_derived_from_unknown(self):
        d = fixture()
        item(d, "user_approved_fare_increase")["derived_from"].append("ghost")
        self.assertTrue(any("unknown 'ghost'" in x for x in problems(d)))

    def test_subtype_cycle(self):
        d = fixture()
        d["subtypes"] += [
            {"name": "a_sub", "parent": "b_sub", "test": {"expr": "True"}, "provenance": "added", "sentences": ["S1"]},
            {"name": "b_sub", "parent": "a_sub", "test": {"expr": "True"}, "provenance": "added", "sentences": ["S1"]},
        ]
        self.assertTrue(any(x.startswith("cycle:") for x in problems(d)))

    def test_derived_cycle(self):
        d = fixture()
        d["items"] += [
            {"name": "x1", "kind": "code", "provenance": "added", "sentences": ["S1"], "derived_from": ["x2"],
             "expr": "x2", "value_type": "boolean"},
            {"name": "x2", "kind": "code", "provenance": "added", "sentences": ["S1"], "derived_from": ["x1"],
             "expr": "x1", "value_type": "boolean"},
        ]
        self.assertTrue(any(x.startswith("cycle:") for x in problems(d)))

    def test_subtype_test_item_must_be_non_code(self):
        d = fixture()
        d["subtypes"][0]["test"] = {"item": "fare_goes_up"}
        self.assertTrue(any("is not a non_code item" in x for x in problems(d)))

    def test_db_field_path_unknown(self):
        d = fixture()
        item(d, "booking__fare")["path"] = "price"
        self.assertTrue(any("is not a field of 'booking'" in x for x in problems(d)))

    def test_call_arg_unknown(self):
        d = fixture()
        item(d, "change_booking__new_fare")["path"] = "fare"
        self.assertTrue(any("is not an arg of 'change_booking'" in x for x in problems(d)))

    def test_log_event_arg_unknown(self):
        d = fixture()
        item(d, "get_booking__booking_id_ok_call")["arg"] = "order_id"
        self.assertTrue(any("is not an arg of 'get_booking'" in x for x in problems(d)))


class Expressions(unittest.TestCase):
    def _expr_problems(self, expr, derived=None):
        d = fixture()
        i = item(d, "fare_goes_up")
        i["expr"] = expr
        if derived is not None:
            i["derived_from"] = derived
        return problems(d)

    def test_syntax_error(self):
        self.assertTrue(any("not a Python expression" in x for x in self._expr_problems("a >")))

    def test_arithmetic_allowed_but_not_matmul(self):
        for ok in ("change_booking__new_fare - booking__fare > 0", "change_booking__new_fare ** 2 > 0"):
            self.assertFalse(any("arithmetic" in x for x in self._expr_problems(ok)), ok)
        p = self._expr_problems("change_booking__new_fare @ 2 > 0")
        self.assertTrue(any("arithmetic" in x for x in p))
        self.assertTrue(any("not allowed" in x for x in self._expr_problems("change_booking__new_fare & 2 > 0")))

    def test_unknown_name(self):
        p = self._expr_problems("ghost_item > 0")
        self.assertTrue(any("unknown name 'ghost_item'" in x for x in p))

    def test_v4_helper_not_allowed(self):
        p = self._expr_problems("user_typed(change_booking__booking_id)", derived=["change_booking__booking_id"])
        self.assertTrue(any("unknown name 'user_typed'" in x for x in p))

    def test_unknown_kind(self):
        p = self._expr_problems("db('order', change_booking__booking_id) is None",
                                derived=["change_booking__booking_id"])
        self.assertTrue(any("unknown kind 'order'" in x for x in p))

    def test_stored_derived_from_not_compared_to_expr(self):          # derived_from is computed by code now
        p = self._expr_problems("change_booking__new_fare > 100", derived=["change_booking__new_fare",
                                                                            "booking__fare"])
        self.assertFalse(any("must equal" in x for x in p), p)

    def test_computed_derived_from_args_not_mapped(self):
        # args[k] is the calling context: it is resolved per rule, never mapped to the call_arg / target_id items
        # of the tools that have an argument k (D2; D1 did, and dropped rules of other tools)
        o = O.from_dict(fixture())
        self.assertEqual(O.computed_derived_from("args['new_fare'] > 100", o), [])
        self.assertEqual(O.computed_derived_from("args.get('booking_id') is None", o), [])
        self.assertEqual(O.computed_derived_from("args['nope'] > 1", o), [])
        self.assertEqual(O.computed_derived_from("change_booking__new_fare > args['new_fare']", o),
                         ["change_booking__new_fare"])        # the bare O name stays
        self.assertEqual(O.computed_derived_from("booking__fare > args['new_fare']", o), ["booking__fare"])
        self.assertEqual(O.computed_derived_from("a >", o), [])

    def test_computed_derived_from_lists_no_other_tools_items(self):
        d = fixture()                                           # booking_id is an argument of three tools here
        d["tools"].append({"name": "cancel_booking", "writes": True,
                           "args": [{"path": "booking_id", "value_type": "string", "refers_to": "booking"}],
                           "effect": "update", "target_type": "booking", "target_arg": "booking_id",
                           "target_source": "foreign_key"})
        d["items"].append({"name": "cancel_booking__booking_id", "kind": "call_arg", "provenance": "layer0",
                           "tool": "cancel_booking", "path": "booking_id"})
        d["items"].append({"name": "cancel_booking__target", "kind": "target_id", "provenance": "layer0",
                           "tool": "cancel_booking"})
        o = O.from_dict(d)
        self.assertEqual(O.computed_derived_from("args['booking_id'] == 'x'", o), [])

    def test_policy_constant_literal_ok(self):
        self.assertEqual(self._expr_problems("change_booking__new_fare > 100",
                                             derived=["change_booking__new_fare"]), [])

    def test_subtype_test_expr_checked(self):
        d = fixture()
        d["subtypes"][0]["test"] = {"expr": "membership == 'vip'"}
        self.assertTrue(any("unknown name 'membership'" in x for x in problems(d)))

    def test_bad_value_type(self):
        d = fixture()
        item(d, "fare_goes_up")["value_type"] = "float"
        self.assertTrue(any("value_type must be one of" in x for x in problems(d)))


class NonCode(unittest.TestCase):
    def test_question_required(self):
        d = fixture()
        item(d, "user_approved_fare_increase")["question"] = "  "
        self.assertTrue(any("question must be a non-empty text" in x for x in problems(d)))

    def test_on_unclear_values(self):
        d = fixture()
        item(d, "user_approved_fare_increase")["on_unclear"] = "maybe"
        self.assertTrue(any("on_unclear must be one of" in x for x in problems(d)))

    def test_skip_needs_skip_value(self):
        d = fixture()
        item(d, "user_approved_fare_increase")["skip_value"] = None
        self.assertTrue(any("skip needs skip_value" in x for x in problems(d)))

    def test_skip_value_without_skip(self):
        d = fixture()
        item(d, "user_approved_fare_increase")["skip"] = None
        self.assertTrue(any("skip_value without skip" in x for x in problems(d)))

    def test_skip_names_in_derived_from(self):
        d = fixture()
        item(d, "user_approved_fare_increase")["derived_from"] = []
        self.assertTrue(any("must include the O names the skip uses" in x for x in problems(d)))

    def test_skip_expr_checked(self):
        d = fixture()
        item(d, "user_approved_fare_increase")["skip"] = "fare_goes_up +"
        self.assertTrue(any("skip" in x and "not a Python expression" in x for x in problems(d)))


class Provenance(unittest.TestCase):
    def test_added_needs_sentences(self):
        d = fixture()
        item(d, "fare_goes_up")["sentences"] = []
        self.assertTrue(any("must name the policy sentences" in x for x in problems(d)))

    def test_bad_sentence_id(self):
        d = fixture()
        item(d, "fare_goes_up")["sentences"] = ["sentence 3"]
        self.assertTrue(any("must look like S<n>" in x for x in problems(d)))

    def test_layer0_has_no_sentences(self):
        d = fixture()
        item(d, "booking__fare")["sentences"] = ["S1"]
        self.assertTrue(any("layer0 record has no sentences" in x for x in problems(d)))

    def test_kind_fixes_provenance(self):
        d = fixture()
        item(d, "fare_goes_up")["provenance"] = "layer0"
        self.assertTrue(any("has provenance 'added'" in x for x in problems(d)))


class TypesAndTools(unittest.TestCase):
    def test_foreign_key_unknown_type(self):
        d = fixture()
        d["types"][1]["foreign_keys"]["user_id"] = "ghost"
        self.assertTrue(any("points to unknown type" in x for x in problems(d)))

    def test_foreign_key_not_a_field(self):
        d = fixture()
        d["types"][1]["foreign_keys"]["owner_id"] = "user"
        self.assertTrue(any("foreign key 'owner_id' is not one of its fields" in x for x in problems(d)))

    def test_id_field_must_exist(self):
        d = fixture()
        d["types"][0]["id_field"] = "uid"
        self.assertTrue(any("id_field 'uid'" in x for x in problems(d)))

    def test_nested_in(self):
        d = fixture()
        d["types"].append({"name": "card", "id_field": "card_id",
                           "fields": [{"path": "card_id", "value_type": "string"}], "foreign_keys": {},
                           "nested_in": {"type": "user", "path": "cards[].card_id"}})
        self.assertEqual(problems(d), [])
        d["types"][-1]["nested_in"]["path"] = "wallet"
        self.assertTrue(any("nested_in path" in x for x in problems(d)))

    def test_update_target_must_refer_to_target_type(self):
        d = fixture()
        d["tools"][1]["args"][0]["refers_to"] = "user"
        self.assertTrue(any("must refer to target_type" in x for x in problems(d)))

    def test_update_needs_target_source(self):
        d = fixture()
        d["tools"][1]["target_source"] = None
        self.assertTrue(any("target_source must be one of" in x for x in problems(d)))

    def test_create_has_no_target_arg(self):
        d = fixture()
        d["tools"][2]["target_arg"] = "user_id"
        self.assertTrue(any("a create has no target_arg" in x for x in problems(d)))

    def test_untyped_write_tool_is_valid(self):
        """FU6: Stage 0 makes a write tool with no type hint: effect, target_type, target_arg all None."""
        d = fixture()
        d["tools"].append({"name": "misc_write", "writes": True, "args": [{"path": "note", "value_type": "string"}],
                           "effect": None, "target_type": None, "target_arg": None, "target_source": None})
        self.assertEqual(problems(d), [])
        d["tools"][-1]["target_type"] = "booking"                       # half typed is still wrong
        self.assertTrue(any("no effect" in x for x in problems(d)))
        d["tools"][-1]["target_type"] = None
        d["tools"][-1]["target_arg"] = "note"
        self.assertTrue(any("no effect" in x for x in problems(d)))

    def test_target_id_on_untyped_write_is_a_problem(self):
        d = fixture()
        d["tools"].append({"name": "misc_write", "writes": True, "args": [{"path": "note", "value_type": "string"}]})
        d["items"].append({"name": "misc_write__target", "kind": "target_id", "provenance": "layer0",
                           "tool": "misc_write"})
        self.assertTrue(any("target_id needs a write tool" in x for x in problems(d)))

    def test_read_tool_has_no_effect(self):
        d = fixture()
        d["tools"][0]["effect"] = "update"
        self.assertTrue(any("a read tool has no effect" in x for x in problems(d)))

    def test_target_id_needs_update_tool(self):
        d = fixture()
        d["items"].append({"name": "open_booking__target", "kind": "target_id", "provenance": "layer0",
                           "tool": "open_booking"})
        self.assertTrue(any("target_id needs a write tool" in x for x in problems(d)))

    def test_one_owner_arg(self):
        d = fixture()
        d["tools"][2]["args"][1]["owner"] = True
        d["tools"][2]["args"][1]["refers_to"] = "user"
        self.assertTrue(any("at most one arg is the owner" in x for x in problems(d)))

    def test_bad_enum_and_path(self):
        d = fixture()
        d["types"][0]["fields"][1]["enum"] = []
        self.assertTrue(any("enum must be null or a non-empty list" in x for x in problems(d)))
        d = fixture()
        d["types"][0]["fields"][0]["path"] = "user id"
        self.assertTrue(any("is not a dotted path" in x for x in problems(d)))


# ----------------------------------------------------------------------------------------------- F1a: actions, non_code

class ActionsAndKinds(unittest.TestCase):
    def test_kind_defaults_from_writes(self):
        o = O.from_dict(fixture())
        self.assertEqual({t.name: t.kind for t in o.tools},
                         {"get_booking": "read", "change_booking": "write", "open_booking": "write"})
        self.assertEqual(O.to_dict(o)["tools"][0]["kind"], "read")

    def test_kind_must_match_writes(self):
        d = fixture()
        d["tools"][0]["kind"] = "write"
        self.assertTrue(any("writes must be true exactly when kind is 'write'" in x for x in problems(d)))
        d["tools"][0]["kind"] = "other"
        self.assertTrue(any("kind must be one of" in x for x in problems(d)))

    def test_respond_action(self):
        d = fixture()
        d["tools"].append({"name": "respond", "writes": False, "kind": "respond",
                           "args": [{"path": "text", "value_type": "string"}]})
        d["items"].append({"name": "respond__text", "kind": "call_arg", "provenance": "layer0",
                           "tool": "respond", "path": "text"})
        self.assertEqual(problems(d), [])
        d["tools"][-1]["args"].append({"path": "extra", "value_type": "string"})
        self.assertTrue(any("exactly one arg 'text'" in x for x in problems(d)))

    def test_call_arg_of_read_tool_ok(self):
        d = fixture()
        d["items"].append({"name": "get_booking__booking_id", "kind": "call_arg", "provenance": "layer0",
                           "tool": "get_booking", "path": "booking_id"})
        self.assertEqual(problems(d), [])

    def test_action_names_lower_case_and_original(self):
        d = fixture()
        d["tools"][0]["name"] = "getBooking"
        self.assertTrue(any("must be lower case" in x for x in problems(d)))
        d = fixture()
        d["tools"][0]["original"] = "getBooking"
        d["types"][0]["original"] = "Users"
        o = O.from_dict(d)
        self.assertEqual((o.tool("get_booking").original, o.type("user").original), ("getBooking", "Users"))
        self.assertEqual(O.validate(o), [])
        self.assertEqual(O.to_dict(o)["tools"][0]["original"], "getBooking")


class NonCodeF1(unittest.TestCase):
    NAME = "user_approved_fare_increase"

    def test_second_required_shorter_different(self):
        d = fixture()
        del item(d, self.NAME)["second"]
        self.assertTrue(any("missing field 'second'" in x for x in problems(d)))
        d = fixture()
        item(d, self.NAME)["second"] = " "
        self.assertTrue(any("second (the second wording) must be a non-empty text" in x for x in problems(d)))
        d = fixture()
        item(d, self.NAME)["second"] = "did the user  approve paying the higher fare?"
        self.assertEqual(problems(d), [])                       # wording: a warning, not a problem
        self.assertTrue(any("second should differ" in x for x in O.wording_warnings(O.from_dict(d))))
        d = fixture()
        item(d, self.NAME)["second"] = "Did the user approve paying the higher fare, yes or no?"
        self.assertEqual(problems(d), [])
        self.assertTrue(any("second should be shorter" in x for x in O.wording_warnings(O.from_dict(d))))
        self.assertEqual(O.wording_warnings(O.from_dict(fixture())), [])

    def test_quote_from(self):
        for v in ("user", "agent", "either"):
            d = fixture()
            item(d, self.NAME)["quote_from"] = v
            self.assertEqual(problems(d), [], v)
        d = fixture()
        item(d, self.NAME)["quote_from"] = "both"
        self.assertTrue(any("quote_from must be one of" in x for x in problems(d)))

    def test_key_args(self):
        d = fixture()
        item(d, self.NAME)["key_args"] = ["change_booking__new_fare", "change_booking__target"]
        self.assertEqual(problems(d), [])
        item(d, self.NAME)["key_args"] = ["change_booking__new_fare", "change_booking__target",
                                          "change_booking__booking_id"]
        self.assertTrue(any("at most 2" in x for x in problems(d)))
        item(d, self.NAME)["key_args"] = ["booking__fare"]
        self.assertTrue(any("must be a call_arg or target_id item" in x for x in problems(d)))
        d["items"].append({"name": "get_booking__booking_id", "kind": "call_arg", "provenance": "layer0",
                           "tool": "get_booking", "path": "booking_id"})
        item(d, self.NAME)["key_args"] = ["get_booking__booking_id", "change_booking__target"]
        self.assertTrue(any("arguments of one action" in x for x in problems(d)))
        item(d, self.NAME)["key_args"] = "change_booking__target"
        self.assertTrue(any("key_args must be a list of texts" in x for x in problems(d)))

    def test_missing_key_args_is_empty(self):
        d = fixture()
        del item(d, self.NAME)["key_args"]
        o = O.from_dict(d)
        self.assertEqual(o.item(self.NAME).key_args, [])
        self.assertEqual(O.to_dict(o)["items"][-1]["key_args"], [])


# ----------------------------------------------------------------------------------------------- F1a: helpers

HOURS = (
    "from datetime import datetime\n"
    "\n"
    "\n"
    "def hours_between(start, end):\n"
    "    \"\"\"Hours from start to end (ISO 8601 texts).\"\"\"\n"
    "    a = datetime.fromisoformat(start)\n"
    "    b = datetime.fromisoformat(end)\n"
    "    return (b - a).total_seconds() / 3600\n"
)


def helper_item(name="hours_between", params=("start", "end"), python=HOURS):
    return {"name": name, "kind": "helper", "provenance": "added", "sentences": ["S5"],
            "params": list(params), "docstring": "Hours from start to end (ISO 8601 texts).", "python": python}


def with_helper(**kw) -> dict:
    d = fixture()
    d["items"].append(helper_item(**kw))
    return d


def body(code: str, params=("x",)) -> str:
    """A helper named f around a body (each line indented 4 spaces)."""
    return "def f(" + ", ".join(params) + "):\n" + "\n".join("    " + ln for ln in code.splitlines()) + "\n"


class HelperStatic(unittest.TestCase):
    def test_good_helper_valid_and_usable(self):
        d = with_helper()
        d["items"].append({"name": "late_change", "kind": "code", "provenance": "added", "sentences": ["S5"],
                           "derived_from": [], "value_type": "boolean",
                           "expr": "hours_between(args['start'], args['end']) > 24"})
        self.assertEqual(problems(d), [])
        o = O.from_dict(d)
        info = O.expr_names("hours_between(args['a'], args['b']) > 24", o)
        self.assertEqual((info["helpers"], info["names"]), (["hours_between"], []))
        self.assertIsNone(o.value_type("hours_between"))

    def test_round_trip(self):
        o = O.from_dict(with_helper())
        self.assertEqual(O.to_dict(o)["items"][-1], {**helper_item(), "derived_from": []})
        self.assertEqual(O.to_dict(O.from_dict(O.to_dict(o))), O.to_dict(o))

    def test_helper_arity_and_bare_use(self):
        o = O.from_dict(with_helper())
        with self.assertRaises(O.L.LookupFormatError):
            O.expr_names("hours_between(args['a']) > 1", o)
        with self.assertRaises(O.L.LookupFormatError):
            O.expr_names("hours_between > 1", o)

    def test_unknown_helper_rejected(self):
        d = fixture()
        d["items"].append({"name": "x_late", "kind": "code", "provenance": "added", "sentences": ["S5"],
                           "derived_from": [], "value_type": "boolean", "expr": "hours_between(1, 2) > 24"})
        self.assertTrue(any("unknown name 'hours_between'" in x for x in problems(d)))

    def test_helper_fields(self):
        d = with_helper()
        item(d, "hours_between")["docstring"] = ""
        self.assertTrue(any("docstring must be a non-empty text" in x for x in problems(d)))
        d = with_helper()
        item(d, "hours_between")["derived_from"] = ["booking__fare"]
        self.assertTrue(any("no derived_from" in x for x in problems(d)))
        d = with_helper()
        item(d, "hours_between")["sentences"] = []
        self.assertTrue(any("must name the policy sentences" in x for x in problems(d)))
        d = with_helper(params=("start",))
        self.assertTrue(any("must equal params" in x for x in problems(d)))
        d = with_helper(name="other_name")
        self.assertTrue(any("is named 'hours_between', not 'other_name'" in x for x in problems(d)))

    def test_name_of_v4_helper_refused(self):
        from tracker.facts import fact_eval as FE
        FE.register_all()
        name = sorted(FE.registered_names())[0]
        d = with_helper(name=name, python=HOURS.replace("hours_between", name))
        self.assertTrue(any("registered v4 helper" in x for x in problems(d)))

    def bad(self, code, text, params=("x",)):
        from tracker.extract import helpers as H
        p = H.check("f", list(params), code)
        self.assertTrue(any(text in x for x in p), (code, p))

    def test_forbidden_constructs(self):
        imports = "only ['datetime', 'math'] may be imported"
        cases = [
            ("import os\n" + body("return 1"), imports),
            (body("import subprocess\nreturn 1"), imports),
            ("from os import path\n" + body("return 1"), imports),
            ("from . import x\n" + body("return 1"), imports),
            (body("return open(x).read()"), "name 'open' is not allowed"),
            (body("return eval(x)"), "name 'eval' is not allowed"),
            (body("exec(x)\nreturn 1"), "name 'exec' is not allowed"),
            (body("return compile(x, 'a', 'eval')"), "name 'compile' is not allowed"),
            (body("return __import__('os')"), "name '__import__' is not allowed"),
            (body("return globals()"), "name 'globals' is not allowed"),
            (body("return getattr(x, 'y')"), "name 'getattr' is not allowed"),
            (body("return x.__class__"), "attribute '__class__' is not allowed"),
            (body("return x._secret"), "attribute '_secret' is not allowed"),
            (body("return __builtins__"), "name '__builtins__' is not allowed"),
            (body("return math.sys"), "attribute 'sys' is not allowed"),
            (body("return os.getcwd()"), "name 'os' is not allowed"),
            (body("return x.subprocess"), "attribute 'subprocess' is not allowed"),
            (body("return '{0.__class__}'.format(x)"), "attribute 'format' is not allowed"),
            (body("while x:\n    x = x - 1\nreturn x"), "while loop"),
            (body("def g():\n    return 1\nreturn g()"), "nested function"),
            (body("return (lambda y: y)(x)"), "lambda"),
            (body("class A:\n    pass\nreturn 1"), "class definition"),
            (body("with x:\n    pass\nreturn 1"), "with statement"),
            (body("global y\nreturn 1"), "global statement"),
            (body("yield x"), "yield"),
            (body("return f(x)"), "may not call itself"),
            (body("return undefined_thing + x"), "unknown name 'undefined_thing'"),
            ("@decorate\n" + body("return 1"), "decorators are not allowed"),
            ("def f(x=1):\n    return x\n", "no defaults"),
            ("def f(*x):\n    return x\n", "no defaults, *args"),
            ("x = 1\n" + body("return 1"), "only imports and one function definition"),
            (body("return 1") + body("return 2").replace("def f", "def g"), "exactly one function"),
            ("def f(x):\n  return (\n", "does not parse"),
            (body("x = x + 1\n" * 2000 + "return x"), "too long"),
        ]
        for code, text in cases:
            self.bad(code, text)

    def test_allowed_constructs(self):
        from tracker.extract import helpers as H
        ok = ("import math\nimport datetime as dt\n" +
              body("total = 0\nfor v in x:\n    total = total + math.floor(v)\n"
                   "ys = [v * 2 for v in x if v > 0]\n"
                   "try:\n    d = dt.date.fromisoformat('2024-01-02')\nexcept ValueError:\n    d = None\n"
                   "return total + len(ys) + (0 if d is None else d.day)"))
        self.assertEqual(H.check("f", ["x"], ok), [])
        fn = H.compile_helper("f", ["x"], ok)
        self.assertEqual(fn([1.5, 2.5]), 3 + 2 + 2)

    def test_check_never_raises(self):
        from tracker.extract import helpers as H
        for code in (None, 5, "", "\x00", "def f(:\n", "(" * 500):
            self.assertIsInstance(H.check("f", ["x"], code), list)
        self.assertTrue(H.check("f", "x", "def f(x):\n    return x\n"))


class HelperRuntime(unittest.TestCase):
    """Loader + v4 evaluator: scoped per O, never in the global registry, errors -> type_error."""

    class Stub:
        domain, today, pending, _kinds, reads = "toy", None, None, {"booking": 1}, []

        def db_get(self, kind, oid):
            return None

    def run_part(self, expr, args):
        from tracker.facts import fact_eval as FE
        code, info = FE.compile_expr(expr)
        entry = {"parts": {"p": {"source": "arguments"}}, "who": "agent"}
        return FE._run_part("t", "p", entry, code, info, self.Stub(), FE.wrap_args(args), FE._NO_ITEM,
                            None, None, lambda s: s)

    def test_good_helper_called_from_expression(self):
        from tracker.extract import helpers as H
        from tracker.facts import fact_eval as FE
        o = O.from_dict(with_helper())
        before, version = FE.registered_names(), FE._STATE["version"]
        expr = "hours_between(args['start'], args['end']) > 24"
        with H.bound(o):
            r = self.run_part(expr, {"start": "2024-05-01T10:00:00", "end": "2024-05-02T12:00:00"})
            self.assertEqual((r["how"], r["value"]), ("value", True))
            r = self.run_part(expr, {"start": "2024-05-01T10:00:00", "end": "2024-05-01T12:00:00"})
            self.assertEqual(r["value"], False)
        self.assertEqual((FE.registered_names(), FE._STATE["version"]), (before, version))
        self.assertNotIn("hours_between", FE.registered_names())
        with self.assertRaises(FE.UnknownName):              # outside the scope: v4 does not know it
            FE.validate_expr(expr)
        self.assertIs(H.scope_for(o), H.scope_for(o))       # compiled once per O

    def test_runtime_error_takes_type_error_path(self):
        from tracker.extract import helpers as H
        o = O.from_dict(with_helper())
        with H.bound(o):                                     # ValueError inside the helper (bad ISO text)
            r = self.run_part("hours_between(args['start'], args['end']) > 24",
                              {"start": "not a date", "end": "2024-05-02T12:00:00"})
        self.assertEqual((r["how"], r.get("problem")), ("problem", "type_error"))
        self.assertIn("ValueError", r["detail"])

    def test_runtime_error_gives_blocking_value(self):
        from tracker.extract import helpers as H
        from tracker.facts import fact_eval as FE
        o = O.from_dict(with_helper())
        entry = {"blocking_value": False, "combine": "p", "who": "agent",
                 "parts": {"p": {"source": "arguments", "expr": "hours_between(args['s'], args['e']) > 24"}}}
        with H.bound(o):
            r = FE.evaluate(entry, self.Stub(), {"s": "bad", "e": "2024-05-02T12:00:00"})
        self.assertEqual((r["value"], r["how"]), (False, "blocking_value"))
        self.assertEqual([p["kind"] for p in r["problems"]], ["type_error"])

    def test_zero_division_and_key_error_are_type_errors(self):
        from tracker.extract import helpers as H
        d = fixture()
        d["items"].append(helper_item(name="ratio", params=("a", "b"),
                                      python="def ratio(a, b):\n    return a / b\n"))
        d["items"].append(helper_item(name="pick", params=("d",), python="def pick(d):\n    return d['nope']\n"))
        o = O.from_dict(d)
        with H.bound(o):
            r = self.run_part("ratio(args['a'], args['b']) > 1", {"a": 1, "b": 0})
            self.assertEqual(r.get("problem"), "type_error")
            r = self.run_part("pick(args['d']) == 1", {"d": {}})
            self.assertEqual(r.get("problem"), "type_error")

    def test_helper_cannot_change_its_arguments(self):
        from tracker.extract import helpers as H
        d = fixture()
        d["items"].append(helper_item(name="grow", params=("xs",),
                                      python="def grow(xs):\n    xs.append(1)\n    return len(xs)\n"))
        o = O.from_dict(d)
        args = {"xs": [5]}
        with H.bound(o):
            r = self.run_part("grow(args['xs']) == 2", args)
        self.assertEqual(r["value"], True)
        self.assertEqual(args["xs"], [5])

    def test_bad_helper_not_loaded(self):
        from tracker.extract import helpers as H
        o = O.from_dict(with_helper(python=HOURS.replace("datetime.fromisoformat(start)", "open(start)")))
        with self.assertRaises(H.HelperError):
            H.scope_for(o)

    def test_scope_is_per_thread(self):
        import threading
        from tracker.extract import helpers as H
        from tracker.facts import fact_eval as FE
        o = O.from_dict(with_helper())
        seen = {}

        def other():
            try:
                FE.validate_expr("hours_between('a', 'b') > 1")
                seen["other"] = "visible"
            except FE.UnknownName:
                seen["other"] = "hidden"
        with H.bound(o):
            FE.validate_expr("hours_between('a', 'b') > 1")
            t = threading.Thread(target=other)
            t.start()
            t.join()
        self.assertEqual(seen["other"], "hidden")


class Broken(unittest.TestCase):
    """Council 2026-12-18: a broken item/subtype skips its content checks; structure stays checked."""

    def test_broken_items_skip_content(self):
        d = fixture()
        d["items"] += [
            {"name": "bad_code", "kind": "code", "provenance": "added", "sentences": ["S3"], "derived_from": [],
             "broken": True, "broken_reason": "expr did not parse", "expr": "((", "value_type": "boolean"},
            {"name": "bad_nc", "kind": "non_code", "provenance": "added", "sentences": ["S3"], "derived_from": [],
             "broken": True, "broken_reason": "no question"},
        ]
        d["subtypes"].append({"name": "bad_sub", "parent": "user", "provenance": "added", "sentences": ["S3"],
                              "broken": True, "broken_reason": "no test"})
        self.assertEqual(problems(d), [])
        o = O.from_dict(d)
        self.assertTrue(o.item("bad_nc").broken and o.subtype("bad_sub").broken)
        o2 = O.from_dict(O.to_dict(o))                                   # round trip
        self.assertEqual(O.validate(o2), [])
        self.assertEqual(o2.item("bad_code").broken_reason, "expr did not parse")

    def test_structure_still_checked(self):
        d = fixture()
        d["items"].append({"name": "bad_code", "kind": "code", "provenance": "added", "sentences": [],
                           "derived_from": ["nope"], "broken": True, "broken_reason": "x"})
        ps = problems(d)
        self.assertTrue(any("derived_from names unknown" in x for x in ps))
        self.assertTrue(any("must name the policy sentences" in x for x in ps))
        d = fixture()
        d["items"].append({"name": "bad_code", "kind": "code", "provenance": "added", "sentences": ["S3"],
                           "derived_from": [], "broken": True})
        self.assertTrue(any("broken_reason" in x for x in problems(d)))
        d = fixture()
        item(d, "fare_goes_up")["broken_reason"] = "x"
        self.assertTrue(any("broken_reason without broken" in x for x in problems(d)))


class FieldCheck(unittest.TestCase):
    """B5: every literal field a code item reads from db()/db_all()/shown()/shown_all() must be a field of that type."""

    def probs(self, expr, derived=None):
        d = fixture()
        i = item(d, "fare_goes_up")
        i["expr"] = expr
        i["derived_from"] = derived or []
        return [x for x in problems(d) if "field" in x and "is not a field of" in x]

    def test_real_fields_pass(self):
        for e in ("db('user', 'u1')['membership'] == 'vip'", "db('user', 'u1').get('membership') == 'vip'",
                  "db('user', 'u1').get('membership', 'regular') == 'vip'",
                  "any(c['card_id'] == 'x' for c in db('user', 'u1')['cards'])",
                  "db('user', 'u1')['cards'][0]['card_id'] == 'x'",
                  "db('user', 'u1')['cards']['k1']['card_id'] == 'x'",       # a map keyed by data
                  "sum([b['fare'] for b in db_all('booking')]) > 3",
                  "len(shown_all('booking')) > 0 and shown('booking', 'b')['fare'] > 1"):
            self.assertEqual(self.probs(e), [], e)

    def test_typo_is_a_problem(self):
        for e, key in (("db('user', 'u1')['membrship'] == 'vip'", "membrship"),
                       ("db('user', 'u1').get('membrship') == 'vip'", "membrship"),
                       ("db('user', 'u1').get('membrship', 'x') == 'vip'", "membrship"),
                       ("any(c['cardid'] == 'x' for c in db('user', 'u1')['cards'])", "cardid"),
                       ("db('user', 'u1')['cards'][0]['nope'] == 'x'", "nope"),
                       ("sum([b['fares'] for b in db_all('booking')]) > 3", "fares"),
                       ("shown('booking', 'b')['faree'] > 1", "faree"),
                       ("db('booking', 'b')['fare'] > 1 and db('booking', 'b')['user'] == 'u'", "user")):
            p = self.probs(e)
            self.assertEqual(len(p), 1, (e, p))
            self.assertIn(repr(key), p[0])

    def test_the_other_type_is_not_searched(self):
        self.assertEqual(len(self.probs("db('user', 'u1')['fare'] > 1")), 1)     # fare is a booking field

    def test_unknown_type_is_left_to_the_kind_check(self):
        self.assertEqual(self.probs("db('order', 'o1')['zz'] == 1"), [])

    def test_skipped_when_type_unknown_and_logged(self):
        d = fixture()
        o = O.from_dict(d)
        for e in ("args['a']['zz'] == 1", "[x['zz'] for x in args['a']] == []"):
            self.assertEqual(O.field_problems(e, o), ([], []), e)         # args are not data: nothing to log
        pr, sk = O.field_problems("[r['zz'] for r in [db('user', 'u1')]] == []", o)       # list display: not tracked
        self.assertEqual(pr, [])
        self.assertTrue(sk and "not known statically" in sk[0])
        with self.assertLogs("tracker.extract.ontology", level="INFO") as cm:
            d["items"][-1:] = []
            i = item(d, "fare_goes_up")
            i["expr"] = "[r['zz'] for r in [db('user', 'u1')]] == []"
            i["derived_from"] = []
            problems(d)
        self.assertTrue(any("field check skipped" in m for m in cm.output))

    def test_skip_and_subtype_test_are_checked_too(self):
        d = fixture()
        d["subtypes"][0]["test"]["expr"] = "db('user', 'u1')['membrship'] == 'vip'"
        self.assertTrue(any("'membrship'" in x and "is not a field of" in x for x in problems(d)))


if __name__ == "__main__":
    unittest.main()
