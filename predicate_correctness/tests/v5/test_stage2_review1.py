"""Stage 2 review-1 follow-up cases (STG2-218..)."""
import copy
import pytest

from g2_fakes import (chunk, code, compile_lib, lib_o, non_code, patch_g1,
                      patch_o_io, rule, fake_numbered)
from v5 import stage2
from v5.ontology import Arg
from v5.stage2 import Stage2Error


@pytest.fixture(autouse=True)
def _g1(monkeypatch):
    patch_g1(monkeypatch)


def R(cond, sents=("S5",), action="renew_loan", id="C2.r1", **kw):
    return rule(id, action, cond, list(sents), **kw)


def F(c, name):
    return c.facts["facts"][name]


def QS(c):
    return c.questions["questions"]


def ok():
    return compile_lib([R("under_renewal_limit AND user_asked_renew", ("S5", "S6"))])


def full():
    o = lib_o()
    o.items.append(code("broken_one", "loan__renewals < 9", ("S7",),
                        broken=True, broken_reason="bad expr"))
    return compile_lib([R("get_loan__ok_call AND under_renewal_limit AND user_asked_renew AND broken_one",
                          ("S5", "S6", "S7"))], o=o)


def tampered(fn, base=ok):
    c = copy.deepcopy(base())
    fn(c)
    return stage2.check(c)


def _bad(problems):
    assert problems
    assert all(isinstance(p, str) for p in problems)


# ---- 1. stubs monotone ----

def test_STG2_218():
    c = compile_lib([R("loan__active", id="C2.r1"),
                     R("loan__active", action="respond", id="C2.r2")])
    assert "loan__active" in [s.name for s in c.stubs]
    assert F(c, "loan__active")["stub"] is not None
    assert [d.rule_id for d in c.drops] == ["C2.r2"]


def test_STG2_219():
    c = compile_lib([R("under_renewal_limit", id="C2.r1"),
                     R("zzz_unknown", action="respond", id="C2.r2")])
    assert [d.rule_id for d in c.drops] == ["C2.r2"]
    st = [s for s in c.stubs if s.name == "zzz_unknown"]
    assert len(st) == 1 and st[0].reason.startswith("unknown name")
    assert "zzz_unknown" not in c.facts["facts"]


# ---- 2. kind keys as attributes ----

def _attr_o():
    o = lib_o()
    o.items.append(code("bad_item", "loan__renewals < 9", ("S7",),
                        broken=True, broken_reason="bad expr"))
    for it in o.items:
        for k, v in list(it.extra.items()):
            object.__setattr__(it, k, v)
        it.extra = {}
    return o


def _extra_o():
    o = lib_o()
    o.items.append(code("bad_item", "loan__renewals < 9", ("S7",),
                        broken=True, broken_reason="bad expr"))
    return o


def _rules():
    return [R("under_renewal_limit AND user_asked_renew AND bad_item", ("S5", "S6", "S7"))]


def test_STG2_220(monkeypatch, tmp_path):
    patch_o_io(monkeypatch)
    a = compile_lib(_rules(), o=_attr_o())
    e = compile_lib(_rules(), o=_extra_o())
    assert a.facts == e.facts and a.questions == e.questions
    assert a.rule_set == e.rule_set and a.rule_table == e.rule_table
    assert F(a, "bad_item")["stub"] is not None
    assert F(a, "under_renewal_limit")["parts"]["a"]["expr"] is not None
    assert "b" in F(a, "user_asked_renew")["parts"]
    stage2.write(a, tmp_path / "a")
    stage2.write(e, tmp_path / "e")
    for n in ("rule_set.json", "facts.json", "questions.json", "rule_table_library.json"):
        assert (tmp_path / "a" / n).read_bytes() == (tmp_path / "e" / n).read_bytes()


# ---- 3. stub rule for non-code items ----

def test_STG2_221():
    o = lib_o()
    o.items.append(non_code("q_skipq", ("S7",), skip="user_confirmed", skip_value=False))
    c = compile_lib([R("q_skipq AND under_renewal_limit", ("S5", "S7"))], o=o)
    assert "q_skipq" in [s.name for s in c.stubs]
    assert F(c, "q_skipq")["stub"] is not None
    assert all(e["item"] != "q_skipq" for e in QS(c).values())
    assert not any("q_skipq" in p for p in stage2.check(c))


# ---- 4. check validates types and nested key sets ----

def _set(path_fn, value):
    def f(c):
        parent, key = path_fn(c)
        parent[key] = value
    return f


def _pop(path_fn):
    def f(c):
        parent, key = path_fn(c)
        parent.pop(key)
    return f


def _add(path_fn):
    def f(c):
        parent, key = path_fn(c)
        parent["zz_extra"] = 1
    return f


URL = "under_renewal_limit"
P_FLAGS = lambda c: (c.rule_set["flags"], "a")
P_FLAGS_LABEL = lambda c: (c.rule_set["flags"], "label")
P_SV = lambda c: (c.facts, "schema_version")
P_QSV = lambda c: (c.questions, "schema_version")
P_VER = lambda c: (c.rule_table, "version")
P_DOM = lambda c: (c.rule_set, "domain")
P_PRED = lambda c: (c.rule_set["predicates"][URL], "name")
P_SENT = lambda c: (c.rule_set["sentences"][0], "id")
P_DISP = lambda c: (c.rule_set["dispositions"][0], "disposition")
P_TF = lambda c: (c.rule_table["facts"][URL], "rules")
P_CNT = lambda c: (c.rule_table["counts"], "twins")
P_STUB = lambda c: (c.facts["facts"]["broken_one"]["stub"], "reason")
P_STUBBY = lambda c: (c.facts["facts"]["broken_one"]["stub"], "by")
P_LOGEV = lambda c: (c.facts["facts"]["get_loan__ok_call"]["parts"]["a"]["log_event"], "ok")
P_BV = lambda c: (F(c, URL), "blocking_value")
P_TBV = lambda c: (c.rule_table["facts"][URL], "blocking_value")
P_INE = lambda c: (F(c, URL)["parts"]["a"], "if_nonexistent")
P_ALLOW = lambda c: (QS(c)["K1"]["allow"], "user_asked_renew")
P_SKIPV = lambda c: (QS(c)["K1"], "skip_value")
P_PQ = lambda c: (F(c, "user_asked_renew")["parts"]["a"], "question")
P_KIND = lambda c: (F(c, URL), "kind")
P_QF = lambda c: (QS(c)["K1"], "quote_from")
P_UNC = lambda c: (QS(c)["K1"], "on_unclear")
P_PSRC = lambda c: (F(c, URL)["parts"]["a"], "source")

BAD = [
    ("flags_value", _set(P_FLAGS, "true")),
    ("flags_label", _set(P_FLAGS_LABEL, 5)),
    ("facts_sv_str", _set(P_SV, "1")),
    ("facts_sv_2", _set(P_SV, 2)),
    ("facts_sv_bool", _set(P_SV, True)),
    ("questions_sv", _set(P_QSV, 2)),
    ("table_version", _set(P_VER, "1")),
    ("domain_int", _set(P_DOM, 5)),
    ("pred_extra", _add(P_PRED)),
    ("pred_missing", _pop(P_PRED)),
    ("sentence_extra", _add(P_SENT)),
    ("sentence_missing", _pop(P_SENT)),
    ("disp_extra", _add(P_DISP)),
    ("disp_missing", _pop(P_DISP)),
    ("disp_enum", _set(P_DISP, "maybe")),
    ("table_fact_extra", _add(P_TF)),
    ("table_fact_missing", _pop(P_TF)),
    ("counts_extra", _add(P_CNT)),
    ("counts_missing", _pop(P_CNT)),
    ("stub_extra", _add(P_STUB)),
    ("stub_missing", _pop(P_STUB)),
    ("stub_by_enum", _set(P_STUBBY, "stage9")),
    ("logev_extra", _add(P_LOGEV)),
    ("logev_missing", _pop(P_LOGEV)),
    ("bv_string", _set(P_BV, "false")),
    ("table_bv_string", _set(P_TBV, "false")),
    ("if_nonexistent_string", _set(P_INE, "false")),
    ("allow_string", _set(P_ALLOW, "false")),
    ("skip_value_string", _set(P_SKIPV, "false")),
    ("part_question_form", _set(P_PQ, "Q1")),
    ("part_question_text", _set(P_PQ, "1")),
    ("kind_enum", _set(P_KIND, "weird")),
    ("quote_from_enum", _set(P_QF, "nobody")),
    ("on_unclear_enum", _set(P_UNC, "maybe")),
]


@pytest.mark.parametrize("name,fn", BAD, ids=[b[0] for b in BAD])
def test_STG2_222(name, fn):
    _bad(tampered(fn, full))


def test_STG2_222_valid():
    assert stage2.check(full()) == []


# ---- 5. table vs facts ----

def test_STG2_223_unaltered():
    assert stage2.check(ok()) == []


def test_STG2_223_rules():
    _bad(tampered(lambda c: c.rule_table["facts"][URL].__setitem__("rules", ["9"])))


def test_STG2_223_sentences():
    _bad(tampered(lambda c: c.rule_table["facts"][URL].__setitem__("sentences", ["S1"])))


def test_STG2_223_fact_removed():
    _bad(tampered(lambda c: c.rule_table["facts"].pop(URL)))


def test_STG2_223_fact_added():
    def f(c):
        c.rule_table["facts"]["ghost"] = {"blocking_value": False, "rules": ["1"], "sentences": ["S5"]}
    _bad(tampered(f))


# ---- 6. policy text exact ----

@pytest.mark.parametrize("tail", ["\n", "\n\n", ""])
def test_STG2_224(monkeypatch, tmp_path, tail):
    patch_o_io(monkeypatch)
    monkeypatch.setattr("v5.splitter.numbered", lambda chunks: fake_numbered(chunks) + tail)
    c = compile_lib([R("under_renewal_limit")])
    assert c.policy_text.endswith(tail)
    stage2.write(c, tmp_path)
    assert stage2.load(tmp_path).policy_text == c.policy_text


# ---- 7. internal faults ----

def test_STG2_225_parse():
    with pytest.raises(Stage2Error):
        compile_lib([R("under_renewal_limit AND AND (")])


def test_STG2_225_polarity(monkeypatch):
    monkeypatch.setattr("v5.formula.polarity", lambda tree: "sideways")
    with pytest.raises(Stage2Error):
        compile_lib([R("under_renewal_limit")])


# ---- 8. converge ----

def test_STG2_226():
    c = compile_lib([R("under_renewal_limit AND user_asked_renew", ("S5", "S6")),
                     R("loan__active", action="respond", id="C2.r2"),
                     R("no_fines", id="C2.r3")])
    assert c.drops and c.rule_set["rules"]


# ---- 9. respond by kind ----

def test_STG2_227_kind_respond_other_name():
    o = lib_o()
    o.tools.append(type(o.tool("respond"))(name="reply", writes=False, kind="respond", args=[]))
    c = compile_lib([R("loan__active", action="reply", id="C2.r2"),
                     R("under_renewal_limit")], o=o)
    assert [(d.rule_id, d.reason) for d in c.drops] == [("C2.r2", "respond rule names a Stage 2 stub")]


def test_STG2_227_named_respond_not_respond_kind():
    o = lib_o()
    t = o.tool("respond")
    t.kind = "read"
    t.args = [Arg("loan_id", "string", refers_to="loan")]
    c = compile_lib([R("loan__active", action="respond", id="C2.r2")], o=o)
    assert c.drops == [] and c.stubs == []
    assert len(c.rule_set["rules"]) == 1


# ---- 10. stub-only reach gives no question ----

def test_STG2_228():
    o = lib_o()
    o.items.append(code("bq", "user_confirmed", ("S7",), broken=True, broken_reason="bad"))
    c = compile_lib([R("bq AND user_asked_renew", ("S5", "S6", "S7"))], o=o)
    assert [e["item"] for e in QS(c).values()] == ["user_asked_renew"]
    assert all(e["facts"] for e in QS(c).values())


# ---- R1, R2 ----

def test_STG2_229_part_if_nonexistent():
    def f(c):
        x = F(c, URL)["parts"]["a"]
        x["if_nonexistent"] = not x["if_nonexistent"]
    _bad(tampered(f))


def test_STG2_229_skip_part_true():
    _bad(tampered(lambda c: F(c, "user_asked_renew")["parts"]["b"].__setitem__("if_nonexistent", True)))


def test_STG2_230():
    _bad(tampered(lambda c: QS(c)["K1"]["allow"].__setitem__(
        "user_asked_renew", not QS(c)["K1"]["allow"]["user_asked_renew"])))
