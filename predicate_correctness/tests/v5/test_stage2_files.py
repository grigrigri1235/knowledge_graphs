"""Stage 2 slice 3: questions, rule table, files, check, write, load (STG2-144..210)."""
import copy
import dataclasses
import hashlib
import json

import pytest
from g2_fakes import (chunk, code, compile_lib, lib_chunks, lib_o, non_code,
                      patch_g1, patch_o_io, rule, fake_numbered)
from v5 import stage2
from v5.ontology import OProblem


@pytest.fixture(autouse=True)
def _g1(monkeypatch):
    patch_g1(monkeypatch)


def R(cond, sents=("S5",), action="renew_loan", id="C2.r1", **kw):
    return rule(id, action, cond, list(sents), **kw)


def F(c, name):
    return c.facts["facts"][name]


def QS(c):
    return c.questions["questions"]


def Q(c, item):
    return [e for e in QS(c).values() if e["item"] == item]


def ok():
    return compile_lib([R("under_renewal_limit AND user_asked_renew", ("S5", "S6"))])


def rich():
    """Folded exception, twin, stub, question."""
    o = lib_o()
    o.items.append(code("broken_one", "loan__renewals < 9", ("S7",),
                        broken=True, broken_reason="bad expr"))
    rules = [
        R("under_renewal_limit AND user_asked_renew", ("S5", "S6")),
        rule("C2.r5", "renew_loan", "TRUE", ["S9"], exception_of="C2.r1",
             exception_subtype="staff_member"),
        rule("C2.r2", "renew_loan", "no_fines", ["S6"]),
        rule("C2.r3", "renew_loan", "NOT no_fines AND broken_one", ["S7"]),
    ]
    return compile_lib(rules, o=o)


def sha(entry):
    e = {k: v for k, v in entry.items() if k != "text_sha256"}
    return hashlib.sha256(json.dumps(e, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False).encode("utf-8")).hexdigest()


def two_q(o=None, cond="user_asked_renew AND user_confirmed"):
    return compile_lib([R(cond, ("S5", "S6", "S7"))], o=o)


# ---- questions (B44-B47) ----

def test_STG2_144():
    c = compile_lib([R("user_confirmed", ("S7",), id="C2.r1"),
                     R("user_asked_renew", ("S6",), id="C2.r2")])
    assert QS(c)["K1"]["item"] == "user_asked_renew"
    assert QS(c)["K2"]["item"] == "user_confirmed"


def test_STG2_145():
    o = lib_o()
    i = [x.name for x in o.items].index("user_confirmed")
    o.items.insert(i, non_code("mid_q", ("S6",), broken=True, broken_reason="x"))
    c = two_q(o, "user_asked_renew AND mid_q AND user_confirmed")
    assert set(QS(c)) == {"K1", "K2"}
    assert [QS(c)[k]["item"] for k in ("K1", "K2")] == ["user_asked_renew", "user_confirmed"]


def test_STG2_146():
    o = lib_o()
    o.items.append(code("needs_q", "user_asked_renew and loan__renewals < 2", ("S5",)))
    c = compile_lib([R("needs_q")], o=o)
    assert len(Q(c, "user_asked_renew")) == 1


def test_STG2_147():
    c = two_q()
    for k, e in QS(c).items():
        assert set(e) == {"id", "item", "facts", "question", "second", "quote_from",
                          "key_args", "on_unclear", "skip", "skip_value", "allow",
                          "text_sha256"}
        assert e["id"] == k


def test_STG2_148():
    o = lib_o()
    it = o.item("user_asked_renew")
    it.extra["key_args"] = ["renew_loan__loan_id"]
    c = two_q(o)
    e = Q(c, "user_asked_renew")[0]
    assert e["question"] == "Did the user ask to renew the loan?"
    for k in ("second", "quote_from", "key_args", "on_unclear", "skip"):
        assert e[k] == it.extra[k]


def test_STG2_149():
    c = two_q()
    assert Q(c, "user_asked_renew")[0]["skip_value"] is True


def test_STG2_150():
    o = lib_o()
    o.item("user_confirmed").extra["skip_value"] = True
    c = two_q(o)
    e = Q(c, "user_confirmed")[0]
    assert e["skip"] is None and e["skip_value"] is None


def test_STG2_151():
    c = compile_lib([R("user_asked_renew", ("S6",), id="C2.r1"),
                     R("NOT user_asked_renew", ("S6",), id="C2.r2")])
    e = Q(c, "user_asked_renew")[0]
    assert e["facts"] == sorted(["user_asked_renew", "user_asked_renew__bv_true"])


def test_STG2_152():
    o = lib_o()
    o.items.append(non_code("mid_q", ("S6",), broken=True, broken_reason="x"))
    c = compile_lib([R("user_asked_renew AND mid_q", ("S6",))], o=o)
    assert Q(c, "user_asked_renew")[0]["facts"] == ["user_asked_renew"]
    assert Q(c, "mid_q") == []


def test_STG2_153():
    o = lib_o()
    o.item("user_asked_renew").extra["question"] = "Did the user ask for caf\u00e9?"
    c = two_q(o)
    for e in QS(c).values():
        assert e["text_sha256"] == sha(e)
    assert "\u00e9" in Q(c, "user_asked_renew")[0]["question"]


def test_STG2_154():
    a = two_q()
    o = lib_o()
    o.item("user_asked_renew").extra["second"] = "Renewal asked?"
    b = two_q(o)
    assert Q(a, "user_asked_renew")[0]["text_sha256"] != Q(b, "user_asked_renew")[0]["text_sha256"]


def test_STG2_155():
    o = lib_o()
    it = o.item("user_asked_renew")
    it.derived_from = ["loan__renewals"]
    it.extra["key_args"] = ["renew_loan__loan_id"]
    c = two_q(o)
    for f in c.facts["facts"].values():
        assert "key_args" not in json.dumps(f["parts"])
        assert "renew_loan__loan_id" not in json.dumps(f["parts"])
    assert "derived_from" not in Q(c, "user_asked_renew")[0]


def test_STG2_156():
    o = lib_o()
    s = "events(tool='renew_loan')"
    o.item("user_asked_renew").extra["skip"] = s
    c = two_q(o)
    assert F(c, "user_asked_renew")["parts"]["b"]["expr"] == s
    assert Q(c, "user_asked_renew")[0]["skip"] == s


WORDING = [OProblem("user_confirmed", "second", "wording", "second not shorter")]


def test_STG2_157(monkeypatch):
    patch_g1(monkeypatch, wording=WORDING)
    c = two_q()
    w = [x for x in c.warnings if x["kind"] == "wording"]
    assert len(w) == 1
    assert set(w[0]) == {"stage", "chunk", "part", "kind", "detail"}
    assert "user_confirmed" in w[0]["detail"]
    assert len(Q(c, "user_confirmed")) == 1


def test_STG2_158(monkeypatch):
    patch_g1(monkeypatch, wording=WORDING)
    lst = []
    c = compile_lib([R("user_confirmed", ("S7",))], warnings=lst)
    assert [x for x in lst if x["kind"] == "wording"]
    assert [x for x in c.warnings if x["kind"] == "wording"]


def test_STG2_159():
    c = two_q()
    assert not [x for x in c.warnings if x["kind"] == "wording"]
    assert stage2.compile(lib_o(), [R("under_renewal_limit")], lib_chunks(), warnings=None)


def test_STG2_160(monkeypatch):
    patch_g1(monkeypatch, wording=WORDING)
    c = two_q()
    assert c.warnings
    for w in c.warnings:
        assert set(w) == {"stage", "chunk", "part", "kind", "detail"}
        assert w["stage"] == "stage2"


# ---- rule table, rule_set, files (B48-B50) ----

def test_STG2_161():
    c = compile_lib([R("under_renewal_limit AND no_fines", ("S5", "S6")),
                     rule("C2.r5", "renew_loan", "TRUE", ["S9"], exception_of="C2.r1",
                          exception_subtype="staff_member")])
    row = c.rule_table["rules"][0]
    assert set(row) == {"id", "rule_id", "action", "facts", "polarity",
                        "blocking_values", "cited_sentences"}
    assert row["facts"] == sorted(row["facts"])
    assert row["cited_sentences"] == c.rule_set["rules"][0]["sentences"] == ["S5", "S6", "S9"]


def test_STG2_162():
    c = rich()
    t = c.rule_table
    assert set(t) == {"version", "domain", "rules", "facts", "counts"}
    assert t["version"] == 1 and t["domain"] == "library"
    n = c.facts["facts"]
    assert t["counts"]["rules"] == len(t["rules"]) == len(c.rule_set["rules"])
    assert t["counts"]["facts"] == len(n)
    assert t["counts"]["twins"] == len([k for k in n if k.endswith("__bv_true")]) >= 1
    assert t["counts"]["stubs"] == len([f for f in n.values() if f["stub"] is not None]) >= 1


def test_STG2_163():
    o = lib_o()
    o.item("under_renewal_limit").about = "Under the limit"
    c = compile_lib([R("under_renewal_limit AND no_fines", ("S5", "S6"))], o=o)
    p = c.rule_set["predicates"]
    assert set(p["under_renewal_limit"]) == {"name", "description", "source"}
    assert p["under_renewal_limit"]["description"] == "Under the limit"
    assert p["no_fines"]["description"] == ""
    for k, v in p.items():
        assert v["name"] == k and v["source"] == F(c, k)["sources"]


def test_STG2_164():
    c = ok()
    rs = c.rule_set
    assert rs["flags"] == {"a": True, "b": True, "label": "v5"}
    assert rs["domain"] == "library"
    assert rs["sentences"] == [{"id": s.id, "text": s.text}
                               for ch in lib_chunks() for s in ch.sentences]


def test_STG2_165():
    assert set(ok().rule_set) == {"flags", "domain", "rules", "rule_ids", "predicates",
                                  "action_names", "circuits", "sentences", "dispositions"}


def test_STG2_166():
    f = ok().facts
    assert set(f) == {"schema_version", "domain", "facts"}
    assert f["schema_version"] == 1 and f["domain"] == "library"


def test_STG2_167():
    q = ok().questions
    assert set(q) == {"schema_version", "domain", "questions"}
    assert q["schema_version"] == 1 and q["domain"] == "library"


def P(**kw):
    d = {"source": "database", "expr": None, "question": None, "if_nonexistent": False,
         "about": None, "log_event": None}
    d.update(kw)
    return d


def test_STG2_168():
    ch = [chunk("C2", ("S5", "A loan may be renewed twice."),
                ("S9", "Staff may renew without limit."))]
    r1 = rule("C2.r1", "renew_loan", "under_renewal_limit", ["S5"])
    r5 = rule("C2.r5", "renew_loan", "TRUE", ["S9"], exception_of="C2.r1",
              exception_subtype="staff_member")
    c = compile_lib([r1, r5], chunks=ch)
    cond = "(under_renewal_limit) OR (staff_member AND (TRUE))"
    assert c.rule_set == {
        "flags": {"a": True, "b": True, "label": "v5"}, "domain": "library",
        "rules": [{"id": "1", "rule_id": "C2.r1", "model_id": "C2.r1", "chunk": "C2",
                   "description": "", "action": "renew_loan", "condition": cond,
                   "logic": "renew_loan IMPLIES (" + cond + ")",
                   "sentences": ["S5", "S9"], "actions": ["renew_loan"],
                   "folded": ["C2.r5"]}],
        "rule_ids": {"1": "C2.r1"},
        "predicates": {
            "under_renewal_limit": {"name": "under_renewal_limit", "description": "", "source": ["database"]},
            "staff_member": {"name": "staff_member", "description": "", "source": ["database"]}},
        "action_names": ["get_loan", "renew_loan", "open_loan", "respond"],
        "circuits": {"renew_loan": ["1"]},
        "sentences": [{"id": "S5", "text": "A loan may be renewed twice."},
                      {"id": "S9", "text": "Staff may renew without limit."}],
        "dispositions": [
            {"sentence": "S5", "disposition": "rule", "rule_ids": ["1"], "reason": "", "model_rule_ids": ["C2.r1"]},
            {"sentence": "S9", "disposition": "exception", "rule_ids": ["1"], "reason": "", "model_rule_ids": ["C2.r5"]}]}
    assert c.rule_table == {
        "version": 1, "domain": "library",
        "rules": [{"id": "1", "rule_id": "C2.r1", "action": "renew_loan",
                   "facts": ["staff_member", "under_renewal_limit"],
                   "polarity": {"staff_member": "positive", "under_renewal_limit": "positive"},
                   "blocking_values": {"staff_member": [False], "under_renewal_limit": [False]},
                   "cited_sentences": ["S5", "S9"]}],
        "facts": {"staff_member": {"blocking_value": False, "rules": ["1"], "sentences": ["S9"]},
                  "under_renewal_limit": {"blocking_value": False, "rules": ["1"], "sentences": ["S5"]}},
        "counts": {"rules": 1, "facts": 2, "twins": 0, "stubs": 0}}
    miss = "A missing or failed part takes the blocking value (false)."
    assert F(c, "under_renewal_limit") == {
        "item": "under_renewal_limit", "kind": "code", "sources": ["database"],
        "parts": {"a": P(expr="loan__renewals < 2")}, "combine": "a",
        "blocking_value": False, "rules": ["1"], "policy": ["S5"], "missing": miss, "stub": None}
    assert F(c, "staff_member") == {
        "item": "staff_member", "kind": "subtype", "sources": ["database"],
        "parts": {"a": P(expr="member__role == 'staff'")}, "combine": "a",
        "blocking_value": False, "rules": ["1"], "policy": ["S9"], "missing": miss, "stub": None}


def test_STG2_169():
    c = rich()
    assert c.facts["facts"]
    for f in c.facts["facts"].values():
        for k in ("rules", "policy", "blocking_value", "missing"):
            assert k in f


def test_STG2_170():
    o = lib_o()
    o.items.append(code("boom", "1/0", ("S5",)))
    c = compile_lib([R("boom")], o=o)
    assert "boom" in c.facts["facts"]


def test_STG2_171():
    assert stage2.check(ok()) == []


def test_STG2_172():
    assert stage2.check(rich()) == []


# ---- check (B54) ----

def tampered(fn, base=ok):
    c = copy.deepcopy(base())
    fn(c)
    return stage2.check(c)


def two_rules():
    return compile_lib([R("under_renewal_limit", id="C2.r1"),
                        R("no_fines", ("S6",), id="C2.r2")])


def _bad(problems):
    assert problems
    assert all(isinstance(p, str) for p in problems)


def test_STG2_173():
    p = tampered(lambda c: c.rule_set.update(zz_extra=1))
    assert any("zz_extra" in x for x in p)


def test_STG2_174():
    _bad(tampered(lambda c: c.rule_set["rules"][0].pop("logic")))


def test_STG2_175():
    _bad(tampered(lambda c: c.rule_set["rules"][0].__setitem__("id", 1)))


def test_STG2_176():
    _bad(tampered(lambda c: c.facts["facts"].pop("under_renewal_limit")))


def test_STG2_177_extra():
    def f(c):
        c.rule_set["predicates"]["ghost"] = {"name": "ghost", "description": "", "source": ["database"]}
    _bad(tampered(f))


def test_STG2_177_lacks():
    _bad(tampered(lambda c: c.rule_set["predicates"].pop("no_fines", None)
                  or c.rule_set["predicates"].pop("under_renewal_limit")))


@pytest.mark.parametrize("logic", [
    "renew_loan (under_renewal_limit)",
    "bogus_action IMPLIES (under_renewal_limit)",
    "renew_loan IMPLIES (under_renewal_limit AND ()",
], ids=["no_implies", "bad_action", "unparseable"])
def test_STG2_178(logic):
    _bad(tampered(lambda c: c.rule_set["rules"][0].__setitem__("logic", logic)))


def test_STG2_179_dup():
    def f(c):
        c.rule_set["rules"][1]["id"] = "1"
    _bad(tampered(f, two_rules))


def test_STG2_179_rule_ids():
    _bad(tampered(lambda c: c.rule_set["rule_ids"].pop("1")))


def test_STG2_179_circuits():
    _bad(tampered(lambda c: c.rule_set["circuits"].__setitem__("renew_loan", ["1", "9"])))


def test_STG2_180():
    _bad(tampered(lambda c: F(c, "under_renewal_limit").__setitem__("rules", [])))


def test_STG2_181():
    def f(c):
        x = F(c, "under_renewal_limit")
        x["blocking_value"] = not x["blocking_value"]
    _bad(tampered(f))


@pytest.mark.parametrize("pol", [[], ["S99"]], ids=["empty", "unknown_id"])
def test_STG2_182(pol):
    _bad(tampered(lambda c: F(c, "under_renewal_limit").__setitem__("policy", pol)))


def test_STG2_183():
    def f(c):
        c.rule_table["rules"][0]["blocking_values"]["under_renewal_limit"] = [False, True]
    _bad(tampered(f))


def test_STG2_184():
    _bad(tampered(lambda c: c.rule_set["rules"][0].__setitem__("sentences", ["S99"])))


def test_STG2_185_none():
    _bad(tampered(lambda c: c.rule_set["dispositions"].pop(0)))


def test_STG2_185_two():
    def f(c):
        c.rule_set["dispositions"].append(copy.deepcopy(c.rule_set["dispositions"][0]))
    _bad(tampered(f))


def test_STG2_186():
    _bad(tampered(lambda c: F(c, "under_renewal_limit").__setitem__("combine", "a AND z")))


def test_STG2_187():
    def f(c):
        F(c, "under_renewal_limit")["parts"]["q"] = P(expr="loan__renewals < 3")
    _bad(tampered(f))


def test_STG2_188():
    def f(c):
        F(c, "under_renewal_limit")["parts"]["a"]["source"] = "event"
    _bad(tampered(f))


def test_STG2_189():
    def f(c):
        F(c, "user_asked_renew")["parts"]["a"]["question"] = "K9"
    _bad(tampered(f))


def test_STG2_190_facts():
    _bad(tampered(lambda c: QS(c)["K1"].__setitem__("facts", ["ghost"])))


def test_STG2_190_allow():
    _bad(tampered(lambda c: QS(c)["K1"].__setitem__("allow", {"ghost": True})))


def test_STG2_191():
    def f(c):
        c.facts["facts"]["renew_loan"] = copy.deepcopy(F(c, "under_renewal_limit"))
    _bad(tampered(f))


def test_STG2_192():
    def f(c):
        c.facts["facts"]["Upper"] = copy.deepcopy(F(c, "under_renewal_limit"))
    _bad(tampered(f))


def test_STG2_193():
    _bad(tampered(lambda c: QS(c)["K1"].__setitem__("question", "Changed?")))


def test_STG2_194():
    _bad(tampered(lambda c: QS(c)["K1"].__setitem__("skip", "loan__renewals == 7")))


def test_STG2_195():
    c = copy.deepcopy(ok())
    c.rule_set["zz"] = 1
    c.rule_set["rules"][0]["id"] = 1
    F(c, "under_renewal_limit")["policy"] = []
    QS(c)["K1"]["question"] = "Changed?"
    p = stage2.check(c)
    assert isinstance(p, list) and len(p) >= 3 and all(isinstance(x, str) for x in p)
    d = copy.deepcopy(ok())
    d.rule_set = {}
    p = stage2.check(d)
    assert isinstance(p, list) and all(isinstance(x, str) for x in p)


# ---- write / load (B51-B53) ----

NAMES = {"rule_set.json", "facts.json", "questions.json", "rule_table_library.json",
         "O.json", "policy.txt"}
JSONS = ["rule_set.json", "facts.json", "questions.json", "rule_table_library.json"]


def dump(obj):
    return json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def test_STG2_196(monkeypatch, tmp_path):
    patch_o_io(monkeypatch)
    c = ok()
    out = tmp_path / "new" / "compiled"
    paths = stage2.write(c, out)
    assert len(paths) == 6
    assert {p.name for p in paths} == NAMES
    assert out.is_dir() and all(p.exists() for p in paths)


def test_STG2_197(monkeypatch, tmp_path):
    patch_o_io(monkeypatch)
    ch = [chunk("C2", ("S5", "A loan caf\u00e9 may be renewed."), ("S6", "Sentence 6."))]
    c = compile_lib([R("under_renewal_limit", ("S5",))], chunks=ch)
    stage2.write(c, tmp_path)
    objs = {"rule_set.json": c.rule_set, "facts.json": c.facts,
            "questions.json": c.questions, "rule_table_library.json": c.rule_table}
    for n, obj in objs.items():
        assert (tmp_path / n).read_text(encoding="utf-8") == dump(obj)
    t = (tmp_path / "rule_set.json").read_text(encoding="utf-8")
    assert "\u00e9" in t and "\\u00e9" not in t


def test_STG2_198(monkeypatch, tmp_path):
    patch_o_io(monkeypatch)
    c = rich()
    stage2.write(c, tmp_path / "a")
    stage2.write(c, tmp_path / "b")
    for n in JSONS + ["policy.txt"]:
        assert (tmp_path / "a" / n).read_bytes() == (tmp_path / "b" / n).read_bytes()


def test_STG2_199(monkeypatch, tmp_path):
    patch_o_io(monkeypatch)
    c = ok()
    stage2.write(c, tmp_path)
    assert (tmp_path / "policy.txt").read_text(encoding="utf-8") == c.policy_text + "\n"


def test_STG2_200(monkeypatch, tmp_path):
    patch_o_io(monkeypatch)
    c = copy.deepcopy(ok())
    c.rule_set["zz"] = 1
    assert stage2.check(c)
    paths = stage2.write(c, tmp_path)
    assert {p.name for p in paths} == NAMES
    assert all((tmp_path / n).exists() for n in NAMES)


def test_STG2_201(monkeypatch, tmp_path):
    patch_o_io(monkeypatch)
    (tmp_path / "other.txt").write_text("keep")
    stage2.write(ok(), tmp_path)
    assert (tmp_path / "other.txt").read_text() == "keep"


def roundtrip(monkeypatch, tmp_path, c=None):
    patch_o_io(monkeypatch)
    c = c or ok()
    stage2.write(c, tmp_path)
    return c


def test_STG2_202(monkeypatch, tmp_path):
    c = roundtrip(monkeypatch, tmp_path, rich())
    d = stage2.load(tmp_path)
    assert d.rule_set == c.rule_set and d.facts == c.facts
    assert d.questions == c.questions and d.rule_table == c.rule_table
    assert d.policy_text.rstrip("\n") == c.policy_text.rstrip("\n")
    assert d.o == c.o
    assert d.drops == [] and d.stubs == [] and d.warnings == []


@pytest.mark.parametrize("name", sorted(NAMES))
def test_STG2_203(monkeypatch, tmp_path, name):
    roundtrip(monkeypatch, tmp_path)
    (tmp_path / name).unlink()
    with pytest.raises(stage2.CompiledFormatError) as e:
        stage2.load(tmp_path)
    assert e.value.problems and all(isinstance(x, str) for x in e.value.problems)


def test_STG2_204(monkeypatch, tmp_path):
    roundtrip(monkeypatch, tmp_path)
    (tmp_path / "facts.json").write_text("{not json")
    with pytest.raises(stage2.CompiledFormatError):
        stage2.load(tmp_path)


def test_STG2_205(monkeypatch, tmp_path):
    roundtrip(monkeypatch, tmp_path)
    (tmp_path / "rule_set.json").write_text("[]\n")
    with pytest.raises(stage2.CompiledFormatError):
        stage2.load(tmp_path)


def test_STG2_206(monkeypatch, tmp_path):
    roundtrip(monkeypatch, tmp_path)
    p = tmp_path / "facts.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["facts"]["under_renewal_limit"]["rules"] = ["77"]
    p.write_text(dump(d), encoding="utf-8")
    assert stage2.load(tmp_path).facts["facts"]["under_renewal_limit"]["rules"] == ["77"]


def test_STG2_207(monkeypatch, tmp_path):
    roundtrip(monkeypatch, tmp_path)
    (tmp_path / "O.json").unlink()
    (tmp_path / "facts.json").write_text("{not json")
    with pytest.raises(stage2.CompiledFormatError) as e:
        stage2.load(tmp_path)
    assert "O.json" in e.value.problems[0]


def test_STG2_208(monkeypatch, tmp_path):
    patch_o_io(monkeypatch)
    with pytest.raises(stage2.CompiledFormatError):
        stage2.load(tmp_path / "nope")


def test_STG2_209():
    o = lib_o()
    o.items.append(copy.deepcopy(o.item("no_fines")))
    o.tool("get_loan").writes = True
    c = compile_lib([R("under_renewal_limit AND no_fines", ("S5", "S6"))], o=o)
    p = stage2.check(c)
    assert isinstance(p, list)
    assert not any("duplicate" in x.lower() or "writes" in x.lower() for x in p)


def test_STG2_210():
    c = ok()
    assert {f.name for f in dataclasses.fields(c)} == {
        "o", "policy_text", "rule_set", "facts", "questions", "rule_table",
        "drops", "stubs", "warnings"}
    d = stage2.Drop("C1.r1", "C1", "unknown action")
    with pytest.raises(dataclasses.FrozenInstanceError):
        d.reason = "x"
    s = stage2.Stub("n", "unknown name", False)
    with pytest.raises(dataclasses.FrozenInstanceError):
        s.name = "x"
    assert stage2.REASONS == ("unknown sentence id", "broken exception", "unknown action",
                              "respond rule names a Stage 2 stub",
                              "respond rule names a stub")
