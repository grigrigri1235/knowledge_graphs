"""Stage 2 slice 1: rules, ids, sentence checks, exceptions, folding, dispositions."""
import copy

import pytest

from g2_fakes import (FakeChunk, chunk, code, compile_lib, lib_chunks, lib_o,
                      non_code, patch_g1, rule, subtype, fake_numbered)
from v5 import stage2
from v5.stage2 import Drop, Stage2Error


@pytest.fixture(autouse=True)
def _g1(monkeypatch):
    patch_g1(monkeypatch)


def R1(cond="under_renewal_limit", **kw):
    return rule("C2.r1", "renew_loan", cond, ["S5"], **kw)


def EXC(rid="C2.r5", cond="TRUE", sub="staff_member", sents=("S9",), parent="C2.r1", **kw):
    return rule(rid, "renew_loan", cond, list(sents), exception_of=parent,
                exception_subtype=sub, **kw)


def reasons(c):
    return {d.rule_id: d.reason for d in c.drops}


def disp(c, sid):
    return next(d for d in c.rule_set["dispositions"] if d["sentence"] == sid)


def test_STG2_1():
    r = R1()
    c = compile_lib([r])
    e = c.rule_set["rules"][0]
    assert e["logic"] == "renew_loan IMPLIES (under_renewal_limit)"
    assert e["condition"] == "under_renewal_limit"


def test_STG2_2():
    c = compile_lib([R1("under_renewal_limit  AND   no_fines")])
    assert c.rule_set["rules"][0]["logic"] == "renew_loan IMPLIES (under_renewal_limit  AND   no_fines)"


def test_STG2_3():
    c = compile_lib([R1("under_renewal_limit AND no_fines")])
    assert set(c.facts["facts"]) == {"under_renewal_limit", "no_fines"}
    for f in c.facts["facts"].values():
        assert f["parts"]["a"] is not None
    assert "TRUE" not in c.facts["facts"] and "FALSE" not in c.facts["facts"]


def test_STG2_4():
    c = compile_lib([R1("TRUE")])
    assert c.facts["facts"] == {}
    assert len(c.rule_set["rules"]) == 1
    assert c.rule_set["rules"][0]["logic"] == "renew_loan IMPLIES (TRUE)"


def test_STG2_5():
    c = compile_lib([R1("FALSE")])
    assert len(c.rule_set["rules"]) == 1
    assert c.facts["facts"] == {} and c.drops == [] and c.stubs == []


def test_STG2_6():
    rs = [rule("C1.r1", "renew_loan", "TRUE", ["S1"]), rule("C1.r2", "renew_loan", "TRUE", ["S2"]),
          R1()]
    c = compile_lib(rs)
    ids = [e["id"] for e in c.rule_set["rules"]]
    assert ids == ["1", "2", "3"] and all(type(i) is str for i in ids)
    assert c.rule_set["rule_ids"] == {"1": "C1.r1", "2": "C1.r2", "3": "C2.r1"}


def test_STG2_7():
    rs = [rule("C1.r1", "renew_loan", "TRUE", ["S1"]), rule("C1.r2", "nonexistent_tool", "TRUE", ["S2"]),
          R1()]
    c = compile_lib(rs)
    assert [e["id"] for e in c.rule_set["rules"]] == ["1", "2"]
    assert c.rule_set["rule_ids"]["2"] == "C2.r1"


def test_STG2_8():
    rs = [R1(), rule("C1.r1", "renew_loan", "TRUE", ["S1"])]
    c = compile_lib(rs)
    assert c.rule_set["rule_ids"] == {"1": "C2.r1", "2": "C1.r1"}


def test_STG2_9():
    c = compile_lib([rule("C3.r5", "renew_loan", "TRUE", ["S1"])], chunks=lib_chunks())
    e = c.rule_set["rules"][0]
    assert set(e) == {"id", "rule_id", "model_id", "chunk", "description", "action", "condition",
                      "logic", "sentences", "actions", "folded"}
    assert e["rule_id"] == e["model_id"] == "C3.r5"
    assert e["chunk"] == "C3"
    assert e["actions"] == ["renew_loan"]


def test_STG2_10():
    c = compile_lib([rule("C3.r-5_a", "renew_loan", "TRUE", ["S1"])])
    assert c.rule_set["rule_ids"] == {"1": "C3.r-5_a"}


def test_STG2_11():
    r = rule("C1.r1", "nonexistent_tool", "TRUE", ["S1"])
    c = compile_lib([r])
    assert c.rule_set["rules"] == []
    assert Drop("C1.r1", "C1", "unknown action") in c.drops


def test_STG2_12():
    c = compile_lib([rule("C1.r1", "respond", "TRUE", ["S1"])])
    assert len(c.rule_set["rules"]) == 1
    assert c.rule_set["circuits"]["respond"] == ["1"]


def test_STG2_13():
    rs = [rule("C1.r1", "renew_loan", "TRUE", ["S1"]), rule("C1.r2", "get_loan", "TRUE", ["S2"])]
    c = compile_lib(rs)
    assert c.rule_set["action_names"] == ["get_loan", "renew_loan", "open_loan", "respond"]
    assert c.rule_set["circuits"] == {"renew_loan": ["1"], "get_loan": ["2"]}


def test_STG2_14():
    rs = [rule(f"C1.r{i}", "renew_loan", "TRUE", ["S1"]) for i in (1, 2, 3)]
    c = compile_lib(rs)
    assert c.rule_set["circuits"]["renew_loan"] == ["1", "2", "3"]


def test_STG2_15():
    rs = [rule("C1.r1", "renew_loan", "TRUE", ["S1"], description=None),
          rule("C1.r2", "renew_loan", "TRUE", ["S2"], description="x")]
    c = compile_lib(rs)
    assert [e["description"] for e in c.rule_set["rules"]] == ["", "x"]


def test_STG2_16():
    c = compile_lib([rule("C1.r1", "renew_loan", "TRUE", ["S99"])])
    assert c.rule_set["rules"] == []
    assert Drop("C1.r1", "C1", "unknown sentence id") in c.drops


def test_STG2_17():
    c = compile_lib([R1()] and [rule("C2.r1", "renew_loan", "TRUE", ["S5", "S99"])])
    assert c.rule_set["rules"] == []
    assert reasons(c) == {"C2.r1": "unknown sentence id"}


def test_STG2_18():
    c = compile_lib([R1(), EXC(sents=("S99",))])
    assert reasons(c) == {"C2.r5": "unknown sentence id"}
    e = c.rule_set["rules"][0]
    assert e["condition"] == "under_renewal_limit" and e["folded"] == []


def test_STG2_19():
    c = compile_lib([R1(), EXC(sents=("S99",))])
    d = [d for d in c.drops if d.rule_id == "C2.r5"]
    assert len(d) == 1 and d[0].reason == "unknown sentence id"


def test_STG2_20():
    c = compile_lib([rule("C1.r1", "renew_loan", "TRUE", ["S5"])])
    assert len(c.rule_set["rules"]) == 1 and c.drops == []


def test_STG2_21():
    c = compile_lib([R1(), EXC()])
    assert len(c.rule_set["rules"]) == 1
    e = c.rule_set["rules"][0]
    assert e["condition"] == "(under_renewal_limit) OR (staff_member AND (TRUE))"
    assert e["logic"] == "renew_loan IMPLIES ((under_renewal_limit) OR (staff_member AND (TRUE)))"
    assert e["folded"] == ["C2.r5"]


def test_STG2_22():
    c = compile_lib([R1(), EXC()])
    assert "C2.r5" not in c.rule_set["rule_ids"].values()
    assert all(e["rule_id"] != "C2.r5" for e in c.rule_set["rules"])


def test_STG2_23():
    c = compile_lib([R1(), EXC(cond="no_fines")])
    assert c.rule_set["rules"][0]["condition"] == \
        "(under_renewal_limit) OR (staff_member AND (no_fines))"


def test_STG2_24():
    rs = [R1(), EXC("C2.r5", "no_fines", "staff_member", ("S9",)),
          EXC("C2.r6", "TRUE", "senior_staff", ("S10",))]
    c = compile_lib(rs)
    assert c.rule_set["rules"][0]["condition"] == \
        "((under_renewal_limit) OR (staff_member AND (no_fines))) OR (senior_staff AND (TRUE))"


def test_STG2_25():
    e1 = EXC("C2.r5", "no_fines", "staff_member", ("S9",))
    e2 = EXC("C2.r6", "TRUE", "senior_staff", ("S10",))
    c = compile_lib([R1(), e2, e1])
    e = c.rule_set["rules"][0]
    assert e["condition"] == \
        "((under_renewal_limit) OR (senior_staff AND (TRUE))) OR (staff_member AND (no_fines))"
    assert e["folded"] == ["C2.r6", "C2.r5"]


def test_STG2_26():
    c = compile_lib([R1(), EXC(cond="TRUE")])
    assert "(staff_member AND (TRUE))" in c.rule_set["rules"][0]["condition"]


def test_STG2_27():
    c = compile_lib([R1()])
    e = c.rule_set["rules"][0]
    assert e["folded"] == [] and e["condition"] == "under_renewal_limit"


def test_STG2_28():
    c = compile_lib([R1(), EXC()])
    assert c.rule_set["rules"][0]["sentences"] == ["S5", "S9"]


def test_STG2_29():
    p = rule("C2.r1", "renew_loan", "under_renewal_limit", ["S9", "S5"])
    c = compile_lib([p, EXC(sents=("S5", "S2"))])
    assert c.rule_set["rules"][0]["sentences"] == ["S2", "S5", "S9"]
    p2 = rule("C2.r1", "renew_loan", "under_renewal_limit", ["S10"])
    c2 = compile_lib([p2, EXC(sents=("S9",))])
    assert c2.rule_set["rules"][0]["sentences"] == ["S9", "S10"]


def test_STG2_30():
    c = compile_lib([R1(), EXC(cond="no_fines")])
    assert c.facts["facts"]["staff_member"]["rules"] == ["1"]
    assert c.facts["facts"]["no_fines"]["rules"] == ["1"]


def test_STG2_31():
    c = compile_lib([R1(), EXC(parent="C9.r9")])
    assert reasons(c) == {"C2.r5": "broken exception"}


def test_STG2_32():
    c = compile_lib([EXC(), R1()])
    assert reasons(c) == {"C2.r5": "broken exception"}


def test_STG2_33():
    e2 = EXC("C2.r6", "TRUE", "senior_staff", ("S10",), parent="C2.r5")
    c = compile_lib([R1(), EXC(), e2])
    assert reasons(c) == {"C2.r6": "broken exception"}


def test_STG2_34():
    e = rule("C2.r5", "get_loan", "TRUE", ["S9"], exception_of="C2.r1", exception_subtype="staff_member")
    c = compile_lib([R1(), e])
    assert reasons(c) == {"C2.r5": "broken exception"}
    assert c.rule_set["rules"][0]["folded"] == []


def test_STG2_35():
    c = compile_lib([R1(), EXC(sub="nope")])
    assert reasons(c) == {"C2.r5": "broken exception"}
    assert c.rule_set["rules"][0]["condition"] == "under_renewal_limit"


def test_STG2_36():
    c = compile_lib([R1(), EXC(sub="member")])
    assert reasons(c) == {"C2.r5": "broken exception"}


# ar_rulings_part4 R2: still holds, renew_loan is record-bound; only record-free actions may fold a subtype-free exception.
def test_STG2_37():
    c = compile_lib([R1(), EXC(sub=None)])
    assert reasons(c) == {"C2.r5": "broken exception"}


def test_STG2_38():
    p = rule("C2.r1", "nonexistent_tool", "TRUE", ["S5"])
    c = compile_lib([p, EXC()])
    assert reasons(c) == {"C2.r1": "unknown action", "C2.r5": "broken exception"}


def test_STG2_39():
    p = rule("C2.r1", "renew_loan", "TRUE", ["S99"])
    c = compile_lib([p, EXC()])
    assert reasons(c) == {"C2.r1": "unknown sentence id", "C2.r5": "broken exception"}


def test_STG2_40():
    good = EXC("C2.r5", "TRUE", "staff_member", ("S9",))
    bad = EXC("C2.r6", "TRUE", "nope", ("S10",))
    c = compile_lib([R1(), good, bad])
    assert reasons(c) == {"C2.r6": "broken exception"}
    assert c.rule_set["rules"][0]["folded"] == ["C2.r5"]


def test_STG2_41():
    chunks = [chunk("C1", ("S1", "a."), ("S2", "b."), ("S3", "c."))]
    rs = [rule("C1.r1", "renew_loan", "TRUE", ["S1"]),
          rule("C1.r2", "renew_loan", "TRUE", ["S2"], exception_of="C1.r1",
               exception_subtype="staff_member")]
    c = compile_lib(rs, chunks=chunks)
    ds = c.rule_set["dispositions"]
    assert [d["sentence"] for d in ds] == ["S1", "S2", "S3"]
    assert [d["disposition"] for d in ds] == ["rule", "exception", "no_rule"]


def test_STG2_42():
    c = compile_lib([R1()])
    d = disp(c, "S5")
    assert d["disposition"] == "rule" and d["rule_ids"] == ["1"]
    assert d["model_rule_ids"] == ["C2.r1"] and d["reason"] == ""


def test_STG2_43():
    c = compile_lib([R1(), EXC()])
    d9, d5 = disp(c, "S9"), disp(c, "S5")
    assert d9["disposition"] == "exception" and d9["rule_ids"] == ["1"]
    assert d9["model_rule_ids"] == ["C2.r5"]
    assert d5["disposition"] == "rule" and d5["rule_ids"] == ["1"]
    assert d5["model_rule_ids"] == ["C2.r1"]


def test_STG2_44():
    c = compile_lib([rule("C2.r1", "nonexistent_tool", "TRUE", ["S5"])])
    d = disp(c, "S5")
    assert d["disposition"] == "no_rule" and d["reason"] == "rule dropped: unknown action"
    assert d["rule_ids"] == [] and d["model_rule_ids"] == ["C2.r1"]


def test_STG2_45():
    rs = [rule("C2.r1", "renew_loan", "TRUE", ["S5"]),
          rule("C2.r2", "nonexistent_tool", "TRUE", ["S5"])]
    d = disp(compile_lib(rs), "S5")
    assert d["disposition"] == "rule" and d["reason"] == ""


def test_STG2_46():
    rs = [rule("C2.r1", "renew_loan", "TRUE", ["S5", "S6"]),
          rule("C2.r2", "renew_loan", "TRUE", ["S7"]),
          rule("C2.r3", "renew_loan", "TRUE", ["S6"], exception_of="C2.r2",
               exception_subtype="staff_member")]
    assert disp(compile_lib(rs), "S6")["disposition"] == "rule"


def test_STG2_47():
    c = compile_lib([])
    assert c.rule_set["rules"] == [] and c.rule_set["circuits"] == {}
    assert c.rule_set["rule_ids"] == {}
    assert all(d["disposition"] == "no_rule" and d["reason"] == ""
               for d in c.rule_set["dispositions"])
    assert len(c.rule_set["dispositions"]) == 10
    assert c.facts["facts"] == {} and c.questions["questions"] == {} and c.drops == []


@pytest.mark.parametrize("bad", [None, [{"id": "C1.r1"}]], ids=["none", "dicts"])
def test_STG2_48(bad):
    with pytest.raises(Stage2Error):
        compile_lib(bad)


def test_STG2_49():
    rs = [R1("under_renewal_limit AND user_asked_renew"), EXC()]
    a, b = compile_lib(rs), compile_lib(rs)
    assert a.rule_set == b.rule_set and a.facts == b.facts
    assert a.questions == b.questions and a.rule_table == b.rule_table


def test_STG2_50():
    o = lib_o()
    before = copy.deepcopy(o)
    compile_lib([R1(), EXC()], o=o)
    assert o == before


def test_STG2_212():
    rs = [rule("C2.r1", "renew_loan", "TRUE", ["S5", "S99"]),
          rule("C2.r2", "renew_loan", "TRUE", ["S6"]),
          rule("C2.r3", "renew_loan", "TRUE", ["S8"], exception_of="C2.r2",
               exception_subtype="nope")]
    c = compile_lib(rs)
    d5, d8 = disp(c, "S5"), disp(c, "S8")
    assert d5["disposition"] == "no_rule" and d5["reason"] == "rule dropped: unknown sentence id"
    assert d8["disposition"] == "no_rule" and d8["reason"] == "rule dropped: broken exception"
    assert "C2.r3" in d8["model_rule_ids"]


def test_STG2_213():
    rs = [rule("C2.r1", "respond", "mystery", ["S6"])]
    d = disp(compile_lib(rs), "S6")
    assert d["disposition"] == "no_rule"
    assert d["reason"] == "rule dropped: respond rule names a Stage 2 stub"


def test_STG2_214():
    rs = [rule("C1.r1", "nonexistent_tool", "TRUE", ["S1"]),
          rule("C1.r2", "renew_loan", "TRUE", ["S99"]),
          R1(), EXC(sub="nope"),
          rule("C2.r7", "respond", "mystery", ["S6"])]
    c = compile_lib(rs)
    assert {d.rule_id for d in c.drops} == {"C1.r1", "C1.r2", "C2.r5", "C2.r7"}
    for d in c.drops:
        assert d.chunk == d.rule_id.split(".")[0]
        assert d.reason in stage2.REASONS
