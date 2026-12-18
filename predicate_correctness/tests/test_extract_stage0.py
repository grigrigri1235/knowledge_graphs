"""Tests for tracker.extract.stage0 (O layer 0 builder). stdlib unittest, no LLM, no network.

Run from predicate_correctness/:  ~/venvs/tau-bench/bin/python -B -m unittest tests.test_extract_stage0 -v
"""
import os
import sys
import tempfile
import unittest
from unittest import mock

from tracker.extract import ontology as O
from tracker.extract import stage0


def info(name, props, desc=""):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props, "required": list(props)}}}


def tg(tag, arg=None, typ=None):
    return {"tag": tag, "target_arg": arg, "target_type": typ}


def library():
    """A made-up domain, in memory: members (no id field in the record), books, loans."""
    tables = {
        "members": {f"m{i}": {"name": f"n{i}", "tier": "basic" if i % 2 else "plus"} for i in range(6)},
        "books": {f"b{i}": {"book_id": f"b{i}", "title": f"t{i}", "pages": 100 + i} for i in range(6)},
        "loans": {f"l{i}": {"loan_id": f"l{i}", "member_id": f"m{i % 6}", "book_id": f"b{i % 6}",
                            "status": "open" if i % 3 else "returned", "notes": [f"x{i}"]} for i in range(12)},
    }
    infos = [
        info("get_member", {"member_id": {"type": "string"}}),
        info("borrow_book", {"member_id": {"type": "string"}, "book_id": {"type": "string"},
                             "days": {"type": "integer"}}, "Create a loan."),
        info("return_book", {"loan_id": {"type": "string"},
                             "condition": {"type": "string", "enum": ["good", "bad"]}}),
    ]
    tags = {"get_member": tg("read"), "borrow_book": tg("create", None, "loan"),
            "return_book": tg("update", "loan_id", "loan")}
    return tables, infos, (lambda domain, infos: {i["function"]["name"]: tags[i["function"]["name"]] for i in infos})


class LibraryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tables, infos, tagger = library()
        cls.o, cls.log = stage0.build("library", tables, infos, tagger)

    def test_valid(self):
        self.assertEqual(O.validate(self.o), [])

    def test_types_and_keys(self):
        self.assertEqual({t.name for t in self.o.types}, {"member", "book", "loan"})
        member = self.o.type("member")
        self.assertEqual(member.id_field, "member_id")           # added: no record field held the key
        self.assertIn("member_id", [f.path for f in member.fields])
        self.assertEqual(self.o.type("loan").foreign_keys,
                         {"member_id": "member", "book_id": "book"})
        self.assertEqual(next(f for f in self.o.type("loan").fields if f.path == "status").enum, ["open", "returned"])
        self.assertIsNone(next(f for f in self.o.type("book").fields if f.path == "title").enum)

    def test_tools(self):
        borrow, ret = self.o.tool("borrow_book"), self.o.tool("return_book")
        self.assertEqual((borrow.effect, borrow.target_type, borrow.target_arg), ("create", "loan", None))
        self.assertEqual([a.path for a in borrow.args if a.owner], [])   # member and book are both single-id parents
        self.assertEqual((ret.effect, ret.target_type, ret.target_arg, ret.target_source),
                         ("update", "loan", "loan_id", "tagged"))
        self.assertFalse(self.o.tool("get_member").writes)
        self.assertEqual(next(a for a in ret.args if a.path == "condition").enum, ["good", "bad"])

    def test_items(self):
        names = {i.name for i in self.o.items}
        for n in ("loan__status", "loan__notes", "borrow_book__days", "return_book__target",
                  "get_member__member_id_ok_call", "borrow_book__ok_call"):
            self.assertIn(n, names)
        self.assertNotIn("borrow_book__target", names)

    def test_every_tool_is_an_action(self):          # F1a: read and write tools, plus respond(text)
        self.assertEqual({t.name: t.kind for t in self.o.actions()},
                         {"get_member": "read", "borrow_book": "write", "return_book": "write", "respond": "respond"})
        get = self.o.tool("get_member")
        self.assertEqual([(a.path, a.refers_to) for a in get.args], [("member_id", "member")])
        self.assertIsNone(get.effect)
        resp = self.o.tool("respond")
        self.assertEqual([(a.path, a.value_type) for a in resp.args], [("text", "string")])
        self.assertFalse(resp.writes)
        names = {i.name for i in self.o.items}
        for n in ("get_member__member_id", "respond__text"):         # call_arg items for read tools and respond
            self.assertEqual(self.o.item(n).kind, "call_arg")
        self.assertNotIn("respond__ok_call", names)                  # respond is not a tool call: no log event


def camel_domain():
    """A made-up domain with camelCase files, fields, tools and args."""
    tables = {
        "LibraryMembers": {f"m{i}": {"memberId": f"m{i}", "fullName": f"n{i}",
                                     "tierLevel": "basic" if i % 2 else "plus"} for i in range(6)},
        "bookLoans": {f"l{i}": {"loanId": f"l{i}", "memberId": f"m{i % 6}", "dueDate": f"2024-01-{i + 1:02d}",
                                "loanState": "open" if i % 3 else "closed"} for i in range(12)},
    }
    infos = [
        info("getMemberInfo", {"memberId": {"type": "string"}}),
        info("returnBook", {"loanId": {"type": "string"}, "bookCondition": {"type": "string"}}),
        info("extendLoan", {"loanId": {"type": "string"}, "extraDays": {"type": "integer"}}),
        info("respond", {"message": {"type": "string"}}),           # a domain tool that clashes with respond
        info("get_member_info", {"memberId": {"type": "string"}}),   # clashes with getMemberInfo once made safe
    ]
    tags = {"getMemberInfo": tg("read"), "returnBook": tg("update", "loanId", "book_loan"),
            "extendLoan": tg("update", "loanId", "book_loan"), "respond": tg("read"), "get_member_info": tg("read")}
    return tables, infos, (lambda domain, infos: {i["function"]["name"]: tags[i["function"]["name"]] for i in infos})


class CamelCaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tables, infos, tagger = camel_domain()
        cls.o, cls.log = stage0.build("camel", tables, infos, tagger)

    def test_valid(self):
        self.assertEqual(O.validate(self.o), [])
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "O0.json")
            O.save(self.o, p)
            self.assertEqual(O.validate(O.load(p)), [])

    def test_safe_name(self):
        for raw, want in (("getUserDetails", "get_user_details"), ("HTTPCode", "http_code"), ("user-id", "user_id"),
                          ("already_snake", "already_snake"), ("9lives", "n_9lives"), ("__x__", "x"), ("", "x")):
            self.assertEqual(stage0.safe_name(raw), want)

    def test_names_safe_and_originals_kept(self):
        self.assertEqual({t.name: t.original for t in self.o.types},
                         {"library_member": "LibraryMembers", "book_loan": "bookLoans"})
        self.assertEqual({t.name: t.original for t in self.o.tools},
                         {"get_member_info": "getMemberInfo", "return_book": "returnBook",
                          "extend_loan": "extendLoan", "respond_tool": "respond",
                          "get_member_info_2": "get_member_info", "respond": None})
        for n in [t.name for t in self.o.tools] + [i.name for i in self.o.items]:
            self.assertRegex(n, r"^[a-z][a-z0-9_]*$")
        loan = self.o.type("book_loan")
        self.assertIn("dueDate", [f.path for f in loan.fields])          # paths stay the real keys
        self.assertEqual(self.o.item("book_loan__due_date").path, "dueDate")

    def test_targets_and_refers_to_work(self):
        self.assertEqual(self.o.type("book_loan").foreign_keys, {"memberId": "library_member"})
        ret = self.o.tool("return_book")
        self.assertEqual((ret.kind, ret.effect, ret.target_type, ret.target_arg),
                         ("write", "update", "book_loan", "loanId"))
        self.assertEqual(next(a for a in ret.args if a.path == "loanId").refers_to, "book_loan")
        self.assertEqual(self.o.item("return_book__target").tool, "return_book")
        self.assertEqual(self.o.item("extend_loan__extra_days").path, "extraDays")
        get = self.o.tool("get_member_info")
        self.assertEqual((get.kind, get.args[0].refers_to), ("read", "library_member"))
        self.assertEqual(self.o.tool("respond").kind, "respond")
        self.assertEqual(self.o.tool("respond_tool").kind, "read")


CANNED = {   # what the LLM tagger answers for the two real tool sets (read from names and descriptions)
    "book_reservation": tg("create", None, "reservation"),
    **{n: tg("update", "reservation_id", "reservation") for n in (
        "cancel_reservation", "update_reservation_baggages", "update_reservation_flights", "update_reservation_passengers")},
    **{n: tg("update", "order_id", "order") for n in (
        "cancel_pending_order", "exchange_delivered_order_items", "modify_pending_order_address",
        "modify_pending_order_items", "modify_pending_order_payment", "return_delivered_order_items")},
    "modify_user_address": tg("update", "user_id", "user"),
    "send_certificate": tg("unclear"), "transfer_to_human_agents": tg("unclear"),
}


def canned_tagger(domain, infos):
    """Test stand-in for the LLM tagger. Not used by any non-test code."""
    return {i["function"]["name"]: CANNED.get(i["function"]["name"], tg("read")) for i in infos}


class EnvTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.built = {}
        for d in ("airline", "retail"):
            cls.built[d] = stage0.build_domain(d, tagger=canned_tagger)[0]

    def test_validate_and_roundtrip(self):
        for d, o in self.built.items():
            with self.subTest(domain=d):
                self.assertEqual(O.validate(o), [])
                with tempfile.TemporaryDirectory() as tmp:
                    p = os.path.join(tmp, "O0.json")
                    O.save(o, p)
                    self.assertEqual(O.validate(O.load(p)), [])
                self.assertTrue(o.write_tools())

    def test_airline_spot_checks(self):
        o = self.built["airline"]
        res = o.type("reservation")
        self.assertEqual(res.foreign_keys["user_id"], "user")
        self.assertEqual(res.foreign_keys["payment_history[].payment_id"], "payment_method")
        self.assertEqual(o.type("payment_method").nested_in, {"type": "user", "path": "payment_methods"})
        self.assertEqual(next(f for f in res.fields if f.path == "cabin").enum,
                         ["basic_economy", "business", "economy"])
        cancel, book = o.tool("cancel_reservation"), o.tool("book_reservation")
        self.assertEqual((cancel.effect, cancel.target_type, cancel.target_arg), ("update", "reservation", "reservation_id"))
        self.assertEqual((book.effect, book.target_type, book.target_arg), ("create", "reservation", None))
        self.assertEqual([a.path for a in book.args if a.owner], ["user_id"])
        self.assertIsNotNone(o.item("cancel_reservation__target"))

    def test_retail_spot_checks(self):
        o = self.built["retail"]
        self.assertEqual(o.type("order").foreign_keys["user_id"], "user")
        self.assertEqual(o.type("order").foreign_keys["items[].item_id"], "variant")
        self.assertEqual(o.tool("cancel_pending_order").effect, "update")
        self.assertEqual(next(a for a in o.tool("modify_pending_order_items").args
                              if a.path == "new_item_ids[]").refers_to, "variant")
        self.assertIn("pending", next(f for f in o.type("order").fields if f.path == "status").enum)

    def test_no_domain_names_in_code(self):
        src = open(stage0.__file__).read().lower()
        for word in ("airline", "retail", "reservation", "flight"):
            self.assertNotIn(word, src)
        from tracker.extract import helpers
        with open(helpers.__file__) as f:
            hsrc = f.read().lower()
        for word in ("airline", "retail", "reservation", "flight", "tau_bench"):
            self.assertNotIn(word, hsrc)

    def test_actions_in_real_domains(self):
        for d, o in self.built.items():
            with self.subTest(domain=d):
                kinds = {t.kind for t in o.tools}
                self.assertEqual(kinds, {"read", "write", "respond"})
                self.assertEqual([t.name for t in o.tools if t.kind == "respond"], ["respond"])
                self.assertIsNotNone(o.item("respond__text"))
                self.assertIsNotNone(o.item("get_user_details__user_id"))     # a read tool's call_arg
                self.assertEqual(o.tool("get_user_details").args[0].refers_to, "user")


class TagWiringTest(unittest.TestCase):
    def setUp(self):
        self.tables, self.infos, _ = library()

    def _no_table(self):
        def boom(*a, **k):
            raise AssertionError("tool table was read")
        return mock.patch.object(stage0, "tag_write_tools", boom), mock.patch.object(stage0, "TOOL_TABLE", "/nonexistent/x.json")

    def test_no_table_read_any_path(self):
        p1, p2 = self._no_table()
        with p1, p2:
            o, log = stage0.build("library", self.tables, self.infos)                       # no tags, no tagger
            self.assertTrue(all(t.kind == "write" for t in o.tools if t.kind != "respond"))
            self.assertTrue(any("every tool is write" in l for l in log))
            o, log = stage0.build("library", self.tables, self.infos, tags={
                "get_member": "read", "borrow_book": tg("create", None, "loan"), "return_book": tg("update", "loan_id", "loan")})
            self.assertEqual(o.tool("get_member").kind, "read")
            self.assertEqual(o.tool("borrow_book").effect, "create")
            self.assertEqual(o.tool("return_book").effect, "update")
            o, log = stage0.build("library", self.tables, self.infos,
                                  tags={"get_member": "read", "borrow_book": "write", "return_book": True})
            self.assertEqual((o.tool("borrow_book").effect, o.tool("return_book").effect), (None, None))   # no effect tag

    def test_no_default_tagger_bound(self):
        self.assertIsNone(stage0.build.__defaults__[0])
        self.assertNotIn(stage0.tag_write_tools, stage0.build.__defaults__)

    def test_tagger_called_at_call_time(self):
        seen = []

        def tg(domain, infos):
            seen.append((domain, [i["function"]["name"] for i in infos]))
            return {"get_member": "read"}                                                    # others missing -> write
        o, log = stage0.build("library", self.tables, self.infos, tagger=tg)
        self.assertEqual(seen, [("library", ["get_member", "borrow_book", "return_book"])])
        self.assertEqual([o.tool(n).kind for n in ("get_member", "borrow_book", "return_book")], ["read", "write", "write"])
        self.assertTrue(any("'borrow_book'" in l and "write" in l for l in log))

    def test_unclear_and_invalid_are_write(self):
        o, log = stage0.build("library", self.tables, self.infos,
                              tags={"get_member": "unclear", "borrow_book": "maybe", "return_book": None})
        self.assertTrue(all(o.tool(n).kind == "write" for n in ("get_member", "borrow_book", "return_book")))
        self.assertEqual(sum("tag fallback" in l for l in log), 3)

    def test_made_up_tool_set(self):
        tables = {"things": {f"t{i}": {"thing_id": f"t{i}", "color": "red" if i % 2 else "blue"} for i in range(6)}}
        infos = [info("list_things", {"color": {"type": "string"}}, "List things."),
                 info("paint_thing", {"thing_id": {"type": "string"}, "color": {"type": "string"}}, "Paint a thing.")]
        o, _ = stage0.build("g", tables, infos, tags={"list_things": "read", "paint_thing": tg("update", "thing_id", "thing")})
        self.assertEqual(O.validate(o), [])
        self.assertEqual((o.tool("list_things").kind, o.tool("paint_thing").effect), ("read", "update"))


class PackageTest(unittest.TestCase):
    def test_load_env_package_param(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = os.path.join(tmp, "fakeenv_pkg", "dom")
            os.makedirs(os.path.join(d, "data"))
            os.makedirs(os.path.join(d, "tools"))
            for p in (os.path.join(tmp, "fakeenv_pkg", "__init__.py"), os.path.join(d, "__init__.py"),
                      os.path.join(d, "tools", "__init__.py")):
                open(p, "w").close()
            with open(os.path.join(d, "data", "things.json"), "w") as f:
                f.write('{"a": {"thing_id": "a"}, "b": {"thing_id": "b"}}')
            with open(os.path.join(d, "tools", "get_thing.py"), "w") as f:
                f.write("class GetThing:\n    @staticmethod\n    def get_info():\n"
                        "        return {'type': 'function', 'function': {'name': 'get_thing', 'description': '', "
                        "'parameters': {'type': 'object', 'properties': {'thing_id': {'type': 'string'}}}}}\n")
            sys.path.insert(0, tmp)
            try:
                tables, infos = stage0.load_env("dom", tmp + "/fakeenv_pkg", package="fakeenv_pkg")
                self.assertEqual(list(tables), ["things"])
                self.assertEqual([i["function"]["name"] for i in infos], ["get_thing"])
                o, _ = stage0.build_domain("dom", tmp + "/fakeenv_pkg", "fakeenv_pkg", tags={"get_thing": "read"})
                self.assertEqual(o.tool("get_thing").kind, "read")
            finally:
                sys.path.remove(tmp)
                for m in [m for m in sys.modules if m.startswith("fakeenv_pkg")]:
                    del sys.modules[m]


def payments_domain():
    tables = {
        "orders": {f"o{i}": {"order_id": f"o{i}", "user_id": f"u{i % 3}", "status": "open"} for i in range(6)},
        "users": {f"u{i}": {"user_id": f"u{i}", "name": f"n{i}"} for i in range(3)},
        "methods": {f"pm{i}": {"payment_method_id": f"pm{i}", "kind": "card"} for i in range(6)},
        "payments": {f"p{i}": {"payment_id": f"p{i}", "order_id": f"o{i}", "payment_method_id": f"pm{i}"}
                     for i in range(6)},
    }
    infos = [
        info("modify_order_payment", {"order_id": {"type": "string"}, "payment_method_id": {"type": "string"}}),
        info("pay_order", {"order_id": {"type": "string"}, "payment_method_id": {"type": "string"}},
             "Create a payment."),
        info("ponder", {"note": {"type": "string"}}),
    ]
    return tables, infos


class ReviewFixesTest(unittest.TestCase):
    def test_effect_comes_from_the_tagger_not_the_schema(self):    # R1-5: the shape guess has no vote
        tables, infos = payments_domain()
        tags = {"modify_order_payment": tg("update", "order_id", "order"), "pay_order": tg("create", None, "payment"),
                "ponder": tg("unclear")}
        o, log = stage0.build("pay", tables, infos, tags=tags)
        mod = o.tool("modify_order_payment")
        self.assertEqual((mod.effect, mod.target_type, mod.target_arg, mod.target_source),
                         ("update", "order", "order_id", "tagged"))
        self.assertIsNotNone(o.item("modify_order_payment__target"))
        pay = o.tool("pay_order")
        self.assertEqual((pay.effect, pay.target_type, pay.target_arg), ("create", "payment", None))
        self.assertEqual(O.validate(o), [])
        flipped = dict(tags, modify_order_payment=tg("create", None, "payment"), pay_order=tg("update", "order_id", "order"))
        o2, _ = stage0.build("pay", tables, infos, tags=flipped)                  # the tagger decides, whatever the schema looks like
        self.assertEqual((o2.tool("modify_order_payment").effect, o2.tool("pay_order").effect), ("create", "update"))

    def test_update_checks_fall_to_unknown(self):
        tables, infos = payments_domain()
        bad = {
            "no arg named": tg("update", None, "order"),
            "arg not in tool": tg("update", "nope_id", "order"),
            "type mismatch": tg("update", "order_id", "payment"),
            "type missing": tg("update", "order_id", None),
            "arg has no refers_to": tg("update", "note", "order"),
            "create, unknown type": tg("create", None, "ghost"),
            "create, no type": tg("create"),
            "plain write": tg("write"),
            "unclear": tg("unclear"),
        }
        for why, e in bad.items():
            with self.subTest(why):
                tags = {"modify_order_payment": e, "pay_order": "read", "ponder": "read"}
                o, log = stage0.build("pay", tables, infos, tags=tags)
                t = o.tool("modify_order_payment")
                self.assertTrue(t.writes)
                self.assertEqual((t.effect, t.target_type, t.target_arg, t.target_source), (None, None, None, None))
                self.assertEqual(O.validate(o), [])
                self.assertTrue(any("modify_order_payment" in l and "effect unknown" in l for l in log))
                self.assertIn("effect unknown: 1 of 1 write tools: modify_order_payment", log)
                self.assertIsNone(o.item("modify_order_payment__target"))

    def test_update_arg_must_not_be_a_list(self):
        tables = {"things": {f"t{i}": {"thing_id": f"t{i}"} for i in range(4)}}
        infos = [info("drop_things", {"thing_ids": {"type": "array", "items": {"type": "string"}}})]
        o, log = stage0.build("g", tables, infos, tags={"drop_things": tg("update", "thing_ids[]", "thing")})
        self.assertIsNone(o.tool("drop_things").effect)
        self.assertTrue(any("is a list" in l for l in log))

    def test_no_hint_leaves_target_empty(self):                    # R1-8
        tables, infos = payments_domain()
        o, log = stage0.build("pay", tables, infos, tags={i["function"]["name"]: "write" for i in infos})
        t = o.tool("ponder")
        self.assertTrue(t.writes)
        self.assertEqual((t.effect, t.target_type, t.target_arg), (None, None, None))
        self.assertTrue(any("ponder" in l and "effect unknown" in l for l in log))
        self.assertIn("effect unknown: 3 of 3 write tools: modify_order_payment, pay_order, ponder", log)
        o2, _ = stage0.build("empty", {}, infos[2:], tags={"ponder": "write"})   # no types at all: no IndexError
        self.assertIsNone(o2.tool("ponder").target_type)

    def test_no_create_words_or_junction_guess(self):
        for name in ("CREATE_WORDS", "creates_row", "junction_type", "types_in_text"):
            self.assertFalse(hasattr(stage0, name), name)

    def _fake_env(self, tmp):
        d = os.path.join(tmp, "envroot", "dom")
        os.makedirs(os.path.join(d, "data"))
        os.makedirs(os.path.join(d, "tools"))
        with open(os.path.join(d, "data", "things.json"), "w") as f:
            f.write('{"a": {"thing_id": "a"}, "b": {"thing_id": "b"}}')
        with open(os.path.join(d, "data", "flat.json"), "w") as f:
            f.write('[{"id": 1}]')
        with open(os.path.join(d, "tools", "get_thing.py"), "w") as f:
            f.write("class GetThing:\n    @staticmethod\n    def get_info():\n"
                    "        return {'type': 'function', 'function': {'name': 'get_thing', 'description': '', "
                    "'parameters': {'type': 'object', 'properties': {'thing_id': {'type': 'string'}}}}}\n")
        return os.path.join(tmp, "envroot")

    def test_env_root_without_package(self):                       # R1-6
        with tempfile.TemporaryDirectory() as tmp:
            root = self._fake_env(tmp)
            tables, infos = stage0.load_env("dom", root)
            self.assertEqual([i["function"]["name"] for i in infos], ["get_thing"])

    def test_skipped_data_files_logged(self):                      # R1-9
        with tempfile.TemporaryDirectory() as tmp:
            root = self._fake_env(tmp)
            log = []
            tables, _ = stage0.load_env("dom", root, log=log)
            self.assertEqual(list(tables), ["things"])
            self.assertTrue(any("flat.json" in l for l in log))
            _, blog = stage0.build_domain("dom", root, tags={"get_thing": "read"})
            self.assertTrue(any("flat.json" in l for l in blog))


if __name__ == "__main__":
    unittest.main()
