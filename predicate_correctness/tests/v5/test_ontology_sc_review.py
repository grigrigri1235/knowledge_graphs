"""ontology, Session C review tests FX-ON: O3-1..4, O4-1..4 (R1 amended B16/B39)."""
from __future__ import annotations

import pytest

from v5.ontology import OntologyFormatError, from_dict, load, save, validate, validate_dict
from test_ontology_f import B


def _no_respond(d):
    d["tools"] = [t for t in d["tools"] if t["kind"] != "respond"]
    return d


def _tool(name, kind, original=None):
    t = {"name": name, "kind": kind, "writes": kind == "write", "args": []}
    if kind == "write":
        t.update({"effect": None, "target_type": None, "target_arg": None, "target_source": None})
    if original:
        t["original"] = original
    return t


def _rejected(d):
    """True when the file is refused by from_dict or by validate_dict (any problem)."""
    try:
        return bool(validate_dict(d, content_check=None))
    except OntologyFormatError:
        return True


# ---- O3 ----
@pytest.mark.parametrize("bad", [None, 5, ["x"]])
def test_O3_1_subtype_test_expr_must_be_text(bad):
    d = B()
    d["subtypes"].append({"name": "big", "parent": "booking", "test": {"expr": bad},
                          "provenance": "added", "sentences": ["S1"]})
    assert _rejected(d)


def test_O3_2_subtype_test_unknown_key():
    d = B()
    d["subtypes"].append({"name": "big", "parent": "booking",
                          "test": {"expr": "booking__fare > 1", "foo": 1},
                          "provenance": "added", "sentences": ["S1"]})
    with pytest.raises(OntologyFormatError) as e:
        from_dict(d)
    assert any("foo" in p for p in e.value.problems)


def test_O3_3_foreign_keys_value_must_be_text():
    d = B()
    d["types"][1]["foreign_keys"] = {"fare": ["x"]}
    assert _rejected(d)
    try:
        ps = validate_dict(d, content_check=None)
    except OntologyFormatError:
        return
    assert not any("could not run" in p.text for p in ps)


def test_O3_3_nested_in_value_must_be_text():
    d = B()
    d["types"][1]["nested_in"] = {"type": ["user"], "path": ["cards[]"]}
    assert _rejected(d)


@pytest.mark.parametrize("extra", [{"broken": False}, {"broken_reason": "x"}])
def test_O3_4_roundtrip_with_inert_broken_keys(tmp_path, extra):
    d = B()
    next(i for i in d["items"] if i["name"] == "user__membership").update(extra)
    o = from_dict(d)
    if validate(o, content_check=None):
        return  # validate flags it: B8 does not apply
    p = tmp_path / "o.json"
    save(o, p)
    assert load(p) == o


# ---- O4 ----
def test_O4_1_write_tool_named_respond_vs_respond_tool_original():
    d = _no_respond(B())
    d["tools"] += [_tool("respond", "write"), _tool("respond_tool", "read", original="respond")]
    ps = [p for p in validate_dict(d, content_check=None) if p.code == "namespace"]
    assert ps and all("respond" in str(p) for p in ps)


def test_O4_1_generic_respond_tool_alone_is_fine():
    ps = validate_dict(B(), content_check=None)
    assert not [p for p in ps if p.code == "namespace"]


def test_O4_1_non_generic_respond_with_generic_present_is_checked():
    d = B()  # generic respond present; add a write tool also named respond
    d["tools"].append(_tool("respond", "write"))
    assert [p for p in validate_dict(d, content_check=None) if p.code == "namespace"]


def test_O4_2_log_event_ok_must_be_bool_or_null():
    d = B()
    next(i for i in d["items"] if i["kind"] == "log_event").update({"ok": 1})
    ps = validate_dict(d, content_check=None)
    assert len([p for p in ps if p.code == "reference" and p.field == "ok"]) == 1


def test_O4_3_duplicate_real_name_fails_closed():
    d = B()
    d["tools"] += [_tool("a", "read", original="X"), _tool("b", "write", original="X")]
    ps = [p for p in validate_dict(d, content_check=None) if p.code == "namespace"]
    assert len(ps) == 1
    t = str(ps[0])
    assert "X" in t and "a" in t and "b" in t


def test_O4_4_provenance_text_names_actual_value():
    d = B()
    d["items"].append({"name": "c", "kind": "code", "provenance": "layer0", "sentences": ["S1"],
                       "derived_from": [], "expr": "True", "value_type": "boolean"})
    ps = [p for p in validate_dict(d, content_check=None) if p.code == "item" and p.record == "c"]
    assert ps
    assert any("layer0" in p.text for p in ps)
