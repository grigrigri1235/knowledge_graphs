"""Session C R12 (AR-C4-R12): fact_eval B19b maps key_args item names to arg paths; questions B28 stays a plain lookup.

Real stage2 compile + real FactBook. Only `questions.ask` is faked (records the entry it gets).
"""
import copy

import pytest

from g2_fakes import call_arg, compile_lib, lib_o, non_code, patch_g1, rule, target_id
from test_fact_eval_a import FakeHelpers
from test_fact_eval_sc_review import Db, qres
from v5.fact_eval import EvalContext, FactBook
from v5.ontology import Arg
from v5.questions import ask as real_ask
from v5.window import Pending

import test_questions_a as QA


@pytest.fixture(autouse=True)
def _g1(monkeypatch):
    patch_g1(monkeypatch)


def build(monkeypatch, key_args, *, set_k_directly=None):
    o = lib_o()
    for t in o.tools:
        if t.name == "renew_loan":
            t.args = [Arg("loan_id", "string", refers_to="loan"), Arg("new_due_date", "string")]
    o.items.append(call_arg("renew_loan", "new_due_date"))
    o.items = [i for i in o.items if i.name != "user_confirmed"]
    o.items.append(non_code("user_confirmed", ("S7",), key_args=key_args))
    c = compile_lib([rule("C2.r1", "renew_loan", "user_confirmed", ["S7"])], o=o)
    qid = next(iter(c.questions["questions"]))
    if set_k_directly is not None:
        c.questions["questions"][qid]["key_args"] = list(set_k_directly)
    before = copy.deepcopy(c.questions)
    seen = []

    def fake_ask(entry, pending, windows, backend, *, set_answer=None, cache=None):
        seen.append(entry)
        return qres("yes", qid)

    monkeypatch.setattr("v5.fact_eval.ask", fake_ask, raising=False)
    monkeypatch.setattr("v5.questions.ask", fake_ask, raising=False)
    book = FactBook(c, o, FakeHelpers())
    return c, qid, book, seen, before


def evaluate(book, set_answers=None):
    ctx = EvalContext(db=Db(7), pending=Pending("renew_loan", {"loan_id": "L1", "new_due_date": "d"}, None),
                      windows=lambda: object(), backend="b", set_answers=set_answers or {})
    return book.evaluate(["user_confirmed"], ctx)["user_confirmed"]


def test_r12_call_arg_mapped_compiled_unchanged(monkeypatch):
    c, qid, book, seen, before = build(monkeypatch, ["renew_loan__loan_id"])
    evaluate(book)
    assert seen[0]["key_args"] == ["loan_id"]
    assert c.questions == before
    assert c.questions["questions"][qid]["key_args"] == ["renew_loan__loan_id"]


def test_r12_target_id_mapped_to_target_arg(monkeypatch):
    _, _, book, seen, _ = build(monkeypatch, ["renew_loan__target"])
    evaluate(book)
    assert seen[0]["key_args"] == ["loan_id"]


def test_r12_duplicate_path_kept_once(monkeypatch):
    _, _, book, seen, _ = build(monkeypatch, ["renew_loan__target", "renew_loan__loan_id"])
    evaluate(book)
    assert seen[0]["key_args"] == ["loan_id"]


def test_r12_order_kept(monkeypatch):
    _, _, book, seen, _ = build(monkeypatch, ["renew_loan__loan_id", "renew_loan__new_due_date"])
    evaluate(book)
    assert seen[0]["key_args"] == ["loan_id", "new_due_date"]


def test_r12_empty_stays_empty(monkeypatch):
    _, _, book, seen, _ = build(monkeypatch, [])
    evaluate(book)
    assert seen[0]["key_args"] == []


def test_r12_unmapped_name_unchanged_no_fault(monkeypatch):
    _, _, book, seen, _ = build(monkeypatch, [], set_k_directly=["no_such_item"])
    res = evaluate(book)
    assert seen[0]["key_args"] == ["no_such_item"]
    assert res.fault is None and res.value is True


def test_r12_other_keys_unchanged(monkeypatch):
    c, qid, book, seen, _ = build(monkeypatch, ["renew_loan__loan_id"])
    evaluate(book)
    k = c.questions["questions"][qid]
    assert {x: v for x, v in seen[0].items() if x != "key_args"} == {x: v for x, v in k.items() if x != "key_args"}


def test_r12_set_answer_path_makes_no_ask(monkeypatch):
    c, qid, book, seen, _ = build(monkeypatch, ["renew_loan__loan_id"])
    evaluate(book, {qid: "allow"})
    assert seen == []


# ---- questions B28: ask is a plain lookup
def _lines(key_args, args):
    entry = QA.entry(key_args=key_args)
    b = QA.FakeB([QA.Y(QA.FIRST_OK)])
    real_ask(entry, Pending("renew_loan", args, None), QA.wins(), b)
    return b.requests[0]["user"].splitlines()


def test_r12_ask_shows_arg_path_value():
    assert "Action: renew_loan loan_id=L1" in _lines(["loan_id"], {"loan_id": "L1"})


def test_r12_ask_does_no_item_name_mapping():
    assert "Action: renew_loan renew_loan__loan_id=<missing>" in _lines(["renew_loan__loan_id"], {"loan_id": "L1"})
