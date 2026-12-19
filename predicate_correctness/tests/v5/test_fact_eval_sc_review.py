"""Session C FX-FE: O14-1 (FactResult.inner, B22a) and R6 (B19a: code/subtype part reading a question).

Real stage2 compile + real formula + real FactBook. Only `questions.ask` is faked.
"""
import pytest

from g2_fakes import code, compile_lib, lib_o, non_code, patch_g1, rule, subtype
from test_fact_eval_a import FakeHelpers
from v5.fact_eval import EvalContext, FactBook
from v5.questions import QResult
from v5.window import Pending


@pytest.fixture(autouse=True)
def _g1(monkeypatch):
    patch_g1(monkeypatch)


class Db:
    label = "live"
    today = None

    def __init__(self, tenure):
        self.rows = {("loan", "L1"): {"loan_id": "L1", "member_id": "m1", "renewals": 0},
                     ("member", "m1"): {"member_id": "m1", "tenure": tenure, "role": "staff"}}

    def db(self, kind, oid):
        return self.rows.get((kind, oid))

    def db_all(self, kind):
        return [v for (k, _), v in self.rows.items() if k == kind]

    def shown(self, kind, oid):
        return None

    def shown_all(self, kind):
        return []

    def events(self, tool=None, ok=None):
        return []


def qres(outcome, qid):
    return QResult(qid=qid, outcome=outcome, answer=None, branch="yes_first", calls=(),
                   quote=None, window_kind="talk", detail="")


def R(name):
    return rule("C2.r1", "renew_loan", name, ["S5"])


class Rig:
    def __init__(self, monkeypatch, o, fact_name, *, on_unclear="allow"):
        self.c = compile_lib([R(fact_name)], o=o)
        self.qid = next(e["id"] if "id" in e else k
                        for k, e in self.c.questions["questions"].items())
        self.book = FactBook(self.c, o, FakeHelpers())
        self.asks = []
        self.windows = 0
        self.outcome = "yes"
        monkeypatch.setattr("v5.fact_eval.ask", self._ask, raising=False)
        monkeypatch.setattr("v5.questions.ask", self._ask, raising=False)

    def _ask(self, entry, pending, windows, backend, *, set_answer=None, cache=None):
        self.asks.append(set_answer)
        return qres(self.outcome, self.qid)

    def run(self, name, tenure, outcome="yes", set_answers=None, backend="b"):
        self.outcome = outcome

        def windows():
            self.windows += 1
            return object()
        ctx = EvalContext(db=Db(tenure), pending=Pending("renew_loan", {"loan_id": "L1"}, None),
                          windows=windows, backend=backend, set_answers=set_answers or {})
        return self.book.evaluate([name], ctx)[name]


def _o(expr="member__tenure > 5 and user_confirmed", name="senior_ok", on_unclear="allow"):
    o = lib_o()
    o.items = [i for i in o.items if i.name != "user_confirmed"]
    o.items.append(non_code("user_confirmed", ("S7",), on_unclear=on_unclear))
    o.items.append(code(name, expr, ("S5", "S7")))
    return o


def rig(mp, expr="member__tenure > 5 and user_confirmed", name="senior_ok"):
    return Rig(mp, _o(expr, name), name)


# ---------------- R2 tenure case
def test_r2_tenure_3_false_no_ask(monkeypatch):
    r = rig(monkeypatch)
    res = r.run("senior_ok", 3)
    assert res.value is False and res.how == "combine"
    assert r.asks == [] and r.windows == 0 and res.question is None


# ---------------- R6 yes / no / unclear
def test_r6_yes(monkeypatch):
    r = rig(monkeypatch)
    res = r.run("senior_ok", 7, "yes")
    assert res.value is True and res.question.outcome == "yes"


def test_r6_no(monkeypatch):
    r = rig(monkeypatch)
    assert r.run("senior_ok", 7, "no").value is False


def test_r6_unclear_allow_blocks_code_fact(monkeypatch):
    r = rig(monkeypatch)
    res = r.run("senior_ok", 7, "unclear_allow")
    assert res.value is False and res.how == "blocking_value"
    assert res.fault.kind == "unclear" and res.allowed_unclear is False


def test_r6_unclear_block(monkeypatch):
    r = rig(monkeypatch)
    res = r.run("senior_ok", 7, "unclear_block")
    assert res.value is False and res.fault.kind == "unclear"


def test_r6_no_backend(monkeypatch):
    r = rig(monkeypatch)
    res = r.run("senior_ok", 7, backend=None)
    assert res.value is False and res.fault.kind == "no_backend"


def test_r6_not_q(monkeypatch):
    r = rig(monkeypatch, "member__tenure > 5 and not user_confirmed", "not_q")
    assert r.run("not_q", 7, "yes").value is False
    assert r.run("not_q", 7, "no").value is True


# ---------------- R6 set answers
def test_r6_set_block_no_ask(monkeypatch):
    r = rig(monkeypatch)
    res = r.run("senior_ok", 7, set_answers={r.qid: "block"})
    assert res.value is False and r.asks == []


def test_r6_set_allow_keeps_code_test(monkeypatch):
    r = rig(monkeypatch)
    sa = {r.qid: "allow"}
    assert r.run("senior_ok", 3, set_answers=sa).value is False
    assert r.run("senior_ok", 7, set_answers=sa).value is True
    assert r.asks == []


def test_r6_set_allow_not_q(monkeypatch):
    r = rig(monkeypatch, "member__tenure > 5 and not user_confirmed", "not_q")
    assert r.run("not_q", 7, set_answers={r.qid: "allow"}).value is True


# ---------------- R6 subtype
def test_r6_subtype_item_test(monkeypatch):
    o = lib_o()
    o.items = [i for i in o.items if i.name != "user_confirmed"]
    o.items.append(non_code("user_confirmed", ("S7",), on_unclear="allow"))
    o.subtypes.append(subtype("conf_member", "member", item="user_confirmed"))
    r = Rig(monkeypatch, o, "conf_member")
    assert r.run("conf_member", 7, "yes").value is True
    res = r.run("conf_member", 7, "unclear_allow")
    assert res.value is False and res.fault.kind == "unclear"


# ---------------- non_code item's own fact keeps B20 allow
def test_r6_own_fact_still_allows(monkeypatch):
    o = _o()
    r = Rig(monkeypatch, o, "user_confirmed")
    res = r.run("user_confirmed", 7, "unclear_allow")
    assert res.how == "allow" and res.allowed_unclear is True


# ---------------- O14-1 inner
def _o14(monkeypatch):
    o = lib_o()
    o.items = [i for i in o.items if i.name != "user_confirmed"]
    o.items.append(non_code("user_confirmed", ("S7",), on_unclear="allow"))
    o.items.append(code("f", "member__tenure > 5 and user_confirmed", ("S5", "S9")))
    return o


def test_o14_1_inner_carries_nested_question_fact(monkeypatch):
    # g is a code fact with its own question part (reads user_confirmed bare, R2/R6).
    # f reads g as a bare fact name, so g lands in f.inner with its question kept.
    o = _o14(monkeypatch)
    o.items = [i for i in o.items if i.name != "f"]
    o.items.append(code("g", "member__tenure > 1 and user_confirmed", ("S5", "S7")))
    o.items.append(code("f", "member__tenure > 5 and g", ("S5", "S9")))
    c = compile_lib([R("f"), rule("C2.r2", "renew_loan", "g", ["S9"])], o=o)
    qid = next(iter(c.questions["questions"]))
    book = FactBook(c, o, FakeHelpers())
    monkeypatch.setattr("v5.fact_eval.ask", lambda *a, **k: qres("yes", qid), raising=False)
    monkeypatch.setattr("v5.questions.ask", lambda *a, **k: qres("yes", qid), raising=False)
    ctx = EvalContext(db=Db(7), pending=Pending("renew_loan", {"loan_id": "L1"}, None),
                      windows=lambda: object(), backend="b", set_answers={})
    res = book.evaluate(["f"], ctx)
    assert list(res) == ["f"]
    assert res["f"].allowed_unclear is False
    inner = res["f"].inner
    assert [i.name for i in inner] == ["g"]
    assert inner[0].question is not None
    assert inner[0].question.outcome == "yes"
    assert inner[0].allowed_unclear is False


def test_o14_1_no_nested_names_inner_empty(monkeypatch):
    o = lib_o()
    o.items.append(code("plain_t", "member__tenure > 5", ("S5",)))
    c = compile_lib([R("plain_t")], o=o)
    book = FactBook(c, o, FakeHelpers())
    ctx = EvalContext(db=Db(7), pending=Pending("renew_loan", {"loan_id": "L1"}, None),
                      windows=lambda: object(), backend="b", set_answers={})
    assert book.evaluate(["plain_t"], ctx)["plain_t"].inner == ()
