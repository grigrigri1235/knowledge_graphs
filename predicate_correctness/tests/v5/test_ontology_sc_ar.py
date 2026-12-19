"""ontology, Session C AR tests: T2 (B64), T3 (B8), T4 (B59)."""
from __future__ import annotations

import pytest

from v5.ontology import from_dict, load, save, validate, validate_dict
from test_ontology_f import B, item_of


def _broken(name):
    d = B()
    item_of(d, name).update({"broken": True, "broken_reason": "x"})
    return d


@pytest.mark.parametrize("name", ["hours_between", "booking__fare"])
def test_ONT_sc_T2_broken_on_helper_and_layer0(name):
    d = _broken(name)
    from_dict(d)  # must not raise
    ps = validate_dict(d, content_check=None)
    assert not [p for p in ps if p.code == "shape"]
    assert len([p for p in ps if p.code == "broken"]) == 1


def test_ONT_sc_T3_save_load_may_drop_tool_problem(tmp_path):
    d = B()
    t = next(t for t in d["tools"] if t["name"] == "get_booking")
    t.update({"effect": "update", "target_type": "booking", "target_arg": "booking_id",
              "target_source": "foreign_key"})
    o = from_dict(d)
    assert any(p.code == "tool" for p in validate(o, content_check=None))
    p = tmp_path / "o.json"
    save(o, p)
    assert not any(p2.code == "tool" for p2 in validate(load(p), content_check=None))


def test_ONT_sc_T4_edges_subtype_test_kind():
    d = B()
    d["subtypes"][0]["test"] = {"item": "user_approved_fare_increase"}
    assert ("subtype_test", "vip_member", "user_approved_fare_increase") in from_dict(d).edges()
