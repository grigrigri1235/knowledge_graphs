"""Tests for tracker.extract.stage0 (O layer 0 builder). stdlib unittest, no LLM, no network.

Run from predicate_correctness/:  ~/venvs/tau-bench/bin/python -B -m unittest tests.test_extract_stage0 -v
"""
import os
import tempfile
import unittest

from tracker.extract import ontology as O
from tracker.extract import stage0


def info(name, props, desc=""):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props, "required": list(props)}}}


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
    writes = {"get_member": False, "borrow_book": True, "return_book": True}
    return tables, infos, (lambda domain, names: {n: writes[n] for n in names})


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
                         ("update", "loan", "loan_id", "foreign_key"))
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
    writes = {"getMemberInfo": False, "returnBook": True, "extendLoan": True, "respond": False,
              "get_member_info": False}
    return tables, infos, (lambda domain, names: {n: writes[n] for n in names})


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


class EnvTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.built = {}
        for d in ("airline", "retail"):
            cls.built[d] = stage0.build_domain(d)[0]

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


if __name__ == "__main__":
    unittest.main()
