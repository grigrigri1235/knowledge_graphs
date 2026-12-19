"""Session C review tests FX-DC: O7-1..O7-5, O8-1..O8-4."""
import copy

from test_draft_checks_a import CF, H0, Q0, d0, make_o
from v5.draft_checks.field_check import field_check

KINDS = {"derived_from_replaced", "name_in_o", "name_duplicate", "bad_speaker", "bad_on_unclear",
         "unchecked_read", "skip_cleared", "part_stubbed", "part_dropped"}


def _ok_no_raise(out):
    assert out.lost is None
    assert out.applied is not None
    assert [d for d in out.dropped if d.part.kind == "rule"] == []


def _code_null_name():
    return {"name": None, "expr": "1 > 0", "value_type": "boolean", "derived_from": [],
            "sentences": ["S3"], "about": None}


def test_O7_1_code_item_null_name_dropped():
    out = CF(d0(code_items=d0()["code_items"] + [_code_null_name()]))
    _ok_no_raise(out)
    assert any(d.reason == "no usable name" for d in out.dropped)
    assert out.stubs == []


def test_O7_1_question_item_null_name_dropped():
    q = copy.deepcopy(Q0)
    q["name"] = None
    out = CF(d0(question_items=[q]))
    _ok_no_raise(out)
    assert any(d.reason == "no usable name" for d in out.dropped)


def test_O7_1_helper_null_name_dropped():
    h = copy.deepcopy(H0)
    h["name"] = None
    out = CF(d0(helper_items=[h]))
    _ok_no_raise(out)
    assert any(d.reason == "no usable name" for d in out.dropped)


def test_O7_2_subtype_null_parent_dropped_structure():
    st = {"name": "elite", "parent": None, "test_items": [], "test_expr": "True",
          "sentences": ["S5"], "about": None}
    out = CF(d0(subtypes=[st]))
    _ok_no_raise(out)
    assert any(d.part.name == "elite" and d.reason == "stub still broken in structure"
               for d in out.dropped)


def test_O7_3_code_expr_wrong_type_no_raise():
    c = d0()["code_items"][0]
    c["expr"] = 5
    out = CF(d0(code_items=[c]))
    assert out.lost is None
    assert out.applied is not None


def test_O7_3_question_second_wrong_type_no_raise():
    q = copy.deepcopy(Q0)
    q["second"] = 7
    out = CF(d0(question_items=[q]))
    assert out.lost is None
    assert out.applied is not None


def test_O7_3_question_skip_wrong_type_no_raise():
    q = copy.deepcopy(Q0)
    q["skip"] = 7
    out = CF(d0(question_items=[q]))
    assert out.lost is None
    assert out.applied is not None


def test_O7_3_code_about_wrong_type_no_raise():
    c = d0()["code_items"][0]
    c["about"] = 5
    out = CF(d0(code_items=[c]))
    assert out.lost is None
    assert out.applied is not None


def test_O7_4_no_rule_reason_wrong_type_is_lost():
    out = CF(d0(no_rule_reason=5))
    assert out.lost
    assert out.applied is None


def test_O7_5_bad_name_helper_without_docstring_is_no_usable_name():
    for bad in ("Bad-Name", "respond", "if"):
        h = copy.deepcopy(H0)
        h["name"] = bad
        h["docstring"] = None
        out = CF(d0(helper_items=[h]))
        assert out.lost is None
        hits = [d for d in out.dropped if d.part.kind == "helper"]
        assert hits and all(d.reason == "no usable name" for d in hits), (bad, out.dropped)


def _sub(name, parent):
    return {"name": name, "parent": parent, "test_items": ["fare_positive"], "test_expr": None,
            "sentences": ["S5"], "about": None}


def test_O8_1_subtype_cycle_no_raise_and_dropped():
    out = CF(d0(subtypes=[_sub("elite_a", "elite_b"), _sub("elite_b", "elite_a")]))
    assert out.lost is None
    assert out.applied is not None
    names = {d.part.name for d in out.dropped if d.part.kind == "subtype"}
    assert names == {"elite_a", "elite_b"}


def test_O8_1_subtype_self_parent_no_raise():
    out = CF(d0(subtypes=[_sub("elite_a", "elite_a")]))
    assert out.lost is None
    assert out.applied is not None
    assert any(d.part.name == "elite_a" for d in out.dropped)


def test_O8_2_leading_newline_helper_arg_still_unchecked():
    c = d0()["code_items"][0]
    c["expr"] = "\ndays_between(db('booking', args['booking_id']), 1) > 0"
    out = CF(d0(code_items=[c]))
    assert out.unchecked_reads == 1
    assert any(w.kind == "unchecked_read" for w in out.warnings)


def test_O8_3_loop_over_data_map_not_typed_pass():
    r = field_check("any(d['status'] == 'x' for d in db('flight','F1')['dates'])", make_o())
    assert r.problems or r.unchecked


def test_O8_4_warning_kinds_in_contract_set():
    out = CF(d0(chunk_id="C9"))
    assert {w.kind for w in out.warnings} <= KINDS
