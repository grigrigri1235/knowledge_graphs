"""stage0, slice b: ST0-41..70 (type names, nested types, map keys, field types, id_field, foreign keys)."""
from __future__ import annotations

import re

from v5.envload import DomainInputs
from v5.stage0 import build_o
from v5.tagger import TagResult


def inp(tables, schemas=(), domain="dom"):
    return DomainInputs(domain=domain, policy_text="", has_package=True, tables=tables,
                        tool_schemas=list(schemas))


def none_tags():
    return TagResult(source="none", tags={}, log=["stage0: tags_source: -: none (no tag table, no tagger): every tool is a write with unknown effect"])


def build(tables):
    o, _log = build_o(inp(tables), none_tags())
    return o


def names(o):
    return [t.name for t in o.types]


def paths(t):
    return [f.path for f in t.fields]


def vt(t):
    return {f.path: f.value_type for f in t.fields}


def test_ST0_41_singular_type_names():
    stems = ["reservations", "payment_methods", "address", "categories", "classes", "status"]
    o = build({s: {"k": {"kid": "k"}} for s in stems})
    assert names(o) == ["reservation", "payment_method", "address", "category", "t_class", "status"]
    assert [t.original for t in o.types] == ["reservations", "payment_methods", None, "categories", "classes", None]


def test_ST0_42_reserved_type_name_gets_t_prefix():
    o = build({"items": {"k": {"kid": "k"}}, "dates": {"k": {"kid": "k"}}})
    assert names(o) == ["t_item", "t_date"]
    assert [t.original for t in o.types] == ["items", "dates"]


def test_ST0_43_taken_type_name():
    o = build({"user": {"k": {"kid": "k"}}, "users": {"k": {"kid": "k"}}})
    assert names(o) == ["user", "t_user"]
    assert o.types[0].original is None
    assert o.types[1].original == "users"


def test_ST0_44_unicode_and_odd_stem():
    o = build({"café": {"k": {"kid": "k"}}, "2fa": {"k": {"kid": "k"}}})
    a, b = o.types
    assert a.name.startswith("caf")
    assert a.name.isascii()
    assert re.fullmatch(r"[a-z][a-z0-9_]*", a.name)
    assert b.name == "n_2fa"
    assert a.original == "café"
    assert b.original == "2fa"


def test_ST0_45_nested_reserved_gets_parent_prefix():
    o = build({"users": {"u1": {"uid": "u1", "items": {"i1": {"iid": "i1"}}}}})
    n = o.type("user_item")
    assert n is not None
    assert n.original == "items"
    assert n.nested_in == {"type": "user", "path": "items"}
    assert n.id_field == "iid"


def test_ST0_46_prefix_still_taken_gets_2():
    o = build({"users": {"u1": {"uid": "u1",
                                "items": {"i1": {"iid": "i1"}},
                                "item": {"j1": {"jid": "j1"}}}}})
    assert o.type("user_item") is not None
    assert o.type("user_item_2") is not None


def test_ST0_47_nested_of_nested():
    o = build({"users": {"u1": {"uid": "u1", "accounts": {"a1": {"id": "a1", "cards": {"c1": {"cid": "c1"}}}}}}})
    assert names(o) == ["user", "account", "card"]
    assert o.type("account").nested_in == {"type": "user", "path": "accounts"}
    assert o.type("card").nested_in == {"type": "account", "path": "cards"}
    acc = o.type("account")
    assert "cards" in paths(acc)
    assert vt(acc)["cards"] == "object"
    assert not [p for p in paths(acc) if p.startswith("cards.") or p.startswith("cards[")]
    assert o.type("card").id_field == "cid"


def test_ST0_48_nested_order_parent_then_field():
    rec = {"r": {"n1": {"x": {"id": "x"}}, "n2": {"y": {"id": "y"}}}}
    o = build({"a": rec, "b": rec})
    assert names(o) == ["a", "b", "n1", "n2", "b_n1", "b_n2"]
    assert [t.nested_in["type"] for t in o.types[2:]] == ["a", "a", "b", "b"]


def test_ST0_49_not_nested_when_entry_lacks_own_key():
    o = build({"t": {"r": {"rid": "r", "m": {"a": {"id": "a"}, "b": {"id": "zzz"}}}}})
    assert names(o) == ["t"]
    assert vt(o.type("t")) == {"rid": "string", "m": "object", "m.a": "object", "m.a.id": "string",
                               "m.b": "object", "m.b.id": "string"}


def test_ST0_50_nested_before_20_key_rule():
    m = {f"k{i}": {"id": f"k{i}", "v": 1} for i in range(25)}
    o = build({"t": {"r": {"rid": "r", "m": m}}})
    assert len(o.types) == 2
    assert o.types[1].nested_in == {"type": "t", "path": "m"}
    t = o.type("t")
    assert paths(t) == ["rid", "m"]
    assert vt(t)["m"] == "object"


def test_ST0_51_more_than_20_keys_over_all_records():
    r1 = {"rid": "r1", "m": {f"k{i}": 1 for i in range(0, 11)}}
    r2 = {"rid": "r2", "m": {f"k{i}": 2 for i in range(11, 21)}}
    t = build({"t": {"r1": r1, "r2": r2}}).type("t")
    v = vt(t)
    assert v["m"] == "object"
    assert v["m[]"] == "integer"
    assert "m.k0" not in v


def test_ST0_52_exactly_20_keys():
    r1 = {"rid": "r1", "m": {f"k{i}": 1 for i in range(0, 10)}}
    r2 = {"rid": "r2", "m": {f"k{i}": 2 for i in range(10, 20)}}
    v = vt(build({"t": {"r1": r1, "r2": r2}}).type("t"))
    for i in range(20):
        assert v[f"m.k{i}"] == "integer"
    assert "m[]" not in v


def test_ST0_53_non_identifier_key():
    rec = {"rid": "r", "m": {"my-key": 1}, "m2": {"1a": 1}, "m3": {"_ok": 1}, "m4": {"ключ": 1}}
    v = vt(build({"t": {"r": rec}}).type("t"))
    assert "m[]" in v and "m2[]" in v and "m4[]" in v
    assert "m3._ok" in v
    assert "m3[]" not in v


def test_ST0_54_list_of_scalars():
    t = build({"t": {"r1": {"tags": ["a", "b"]}}}).type("t")
    assert vt(t)["tags"] == "list"
    assert vt(t)["tags[]"] == "string"


def test_ST0_55_inner_lists():
    t = build({"t": {"r1": {"grid": [["x"]]}}}).type("t")
    v = vt(t)
    assert v["grid"] == "list"
    assert v["grid[]"] == "list"
    assert [p for p in v if p.startswith("grid")] == ["grid", "grid[]"]


def test_ST0_56_nested_objects():
    t = build({"t": {"r1": {"addr": {"geo": {"lat": 1.5}}}}}).type("t")
    v = vt(t)
    assert v["addr"] == "object"
    assert v["addr.geo"] == "object"
    assert v["addr.geo.lat"] == "number"


def test_ST0_57_first_seen_field_order():
    t = build({"t": {"r1": {"id": "r1", "a": 1}, "r2": {"id": "r2", "b": 2, "a": 1}}}).type("t")
    assert paths(t) == ["id", "a", "b"]


def test_ST0_58_value_types():
    r1 = {"id": "r1", "b": True, "i": 1, "f": 1, "bi": True, "si": "x", "d": {}, "l": [], "n": None,
          "ns": None, "fl": 1.5}
    r2 = {"id": "r2", "b": False, "i": 2, "f": 2.5, "bi": 1, "si": 1, "d": {"x": 1}, "l": [1], "n": None,
          "ns": "x", "fl": 2.5}
    t = build({"t": {"r1": r1, "r2": r2}}).type("t")
    v = vt(t)
    assert [v[k] for k in ["b", "i", "f", "bi", "si", "d", "l", "n", "ns", "fl"]] == [
        "boolean", "integer", "number", "any", "any", "object", "list", "any", "string", "number"]
    assert all(f.enum is None for f in t.fields)


def test_ST0_59_object_then_list_mix():
    t = build({"t": {"r1": {"id": "r1", "m": {"x": 1}}, "r2": {"id": "r2", "m": [1]}}}).type("t")
    assert vt(t)["m"] == "any"


def test_ST0_60_table_order_not_alphabetical():
    o = build({"b": {"k": {"kid": "k"}}, "a": {"k": {"kid": "k"}}})
    assert names(o) == ["b", "a"]


def test_ST0_61_id_field_first_qualifying():
    o = build({"t": {"r1": {"alias": "r1", "code": "r1", "n": 1}, "r2": {"alias": "r2", "code": "r2", "n": 2}}})
    assert o.type("t").id_field == "alias"


def test_ST0_62_id_field_equal_in_every_record():
    o = build({"t": {"r1": {"a": "r1", "b": "r1"}, "r2": {"a": "r2", "b": "x"}}})
    assert o.type("t").id_field == "a"


def test_ST0_63_list_element_not_an_id():
    t = build({"t": {"r1": {"ids": ["r1"], "n": 1}}}).type("t")
    assert t.id_field == "t_id"
    assert "t_id" in paths(t)


def test_ST0_64_added_id_field():
    o = build({"logs": {"x1": {"msg": "a"}, "x2": {"msg": "b"}}})
    t = o.type("log")
    assert t.id_field == "log_id"
    assert vt(t)["log_id"] == "string"
    it = o.item("log__log_id")
    assert it is not None and it.kind == "db_field"


def test_ST0_65_added_id_clash():
    t = build({"logs": {"x1": {"log_id": "zz"}}}).type("log")
    assert t.id_field == "log_id_2"
    assert "log_id" in paths(t) and "log_id_2" in paths(t)


def _links(refs):
    parts = {f"i{n}": {"pid": f"i{n}"} for n in range(1, 11)}
    links = {f"l{n}": {"lid": f"l{n}", "ref": refs[n - 1]} for n in range(1, 11)}
    return {"parts": parts, "links": links}


def test_ST0_66_fk_90_percent_met():
    refs = [f"i{n}" for n in range(1, 10)] + ["zzz"]
    o = build(_links(refs))
    assert names(o) == ["part", "link"]
    assert o.type("link").foreign_keys == {"ref": "part"}


def test_ST0_67_fk_below_threshold():
    refs = [f"i{n}" for n in range(1, 9)] + ["zzz", "yyy"]
    assert build(_links(refs)).type("link").foreign_keys == {}


def test_ST0_68_fk_distinct_values_count_once():
    refs = ["i1"] * 9 + ["zzz"]
    assert build(_links(refs)).type("link").foreign_keys == {}


def test_ST0_69_fk_two_types_tie():
    tables = {"alphas": {f"k{n}": {"aid": f"k{n}"} for n in range(1, 4)},
              "betas": {f"k{n}": {"bid": f"k{n}"} for n in range(1, 4)},
              "gammas": {f"c{n}": {"cid": f"c{n}", "ref": f"k{n}"} for n in range(1, 4)}}
    assert build(tables).type("gamma").foreign_keys == {}


def test_ST0_70_fk_self_reference():
    o = build({"node": {"n1": {"nid": "n1", "parent": "n1"}, "n2": {"nid": "n2", "parent": "n1"}}})
    assert o.type("node").foreign_keys == {"parent": "node"}
