"""tagger, slice a: TAG-1..36 (source choice, log head, table path)."""
from __future__ import annotations

import json

from v5.backends import FakeBackend
from v5.tagger import Tag, get_tags, tagger_request


def sch(name, desc="d", params=None):
    return {"type": "function", "function": {"name": name, "description": desc,
            "parameters": params if params is not None else {"type": "object", "properties": {}}}}


S3 = [sch("get_res", "Look up a reservation.", {"type": "object", "properties": {"reservation_id": {"type": "string"}}}),
      sch("upd_res", "Change baggage.", {"type": "object", "properties": {"reservation_id": {"type": "string"}}}),
      sch("book_res", "Book a flight.", {"type": "object", "properties": {}})]
NAMES3 = ["get_res", "upd_res", "book_res"]


def row(tool, tag, ta=None, tt=None, reason="r"):
    return {"tool": tool, "tag": tag, "target_arg": ta, "target_type": tt, "reason": reason}


def ans(*rows):
    return json.dumps({"tools": list(rows)})


GOOD = ans(row("get_res", "read", None, None, "only looks up"),
           row("upd_res", "update", "reservation_id", "reservation", "changes baggage"),
           row("book_res", "create", None, "reservation", "adds a booking"))

CLEAN = {"get_res": "read", "upd_res": "update", "book_res": "create"}


def tbl(**over):
    """Table with the three S3 tools mapped to 'read', then overrides applied."""
    t = {"get_res": "read", "upd_res": "read", "book_res": "read"}
    t.update(over)
    return t


def unclear_lines(log):
    return [l for l in log if l.startswith("stage0: tool_unclear:")]


# ---- Source choice and log head (B1-B6)

def test_TAG_1_table_wins():
    fb = FakeBackend({"tag_air": GOOD})
    r = get_tags("air", S3, table=dict(CLEAN), backend=fb)
    assert r.source == "table"
    assert fb.calls == []
    assert r.request is None
    assert r.answer is None


def test_TAG_2_table_no_backend():
    r = get_tags("air", S3, table=dict(CLEAN), backend=None)
    assert r.source == "table"
    assert r.tags["get_res"] == Tag("read", None, None, None)


def test_TAG_3_tagger_one_call():
    fb = FakeBackend({"tag_air": GOOD})
    r = get_tags("air", S3, backend=fb)
    assert r.source == "tagger"
    assert len(fb.calls) == 1
    assert fb.calls[0][0] == "tag_air"
    assert fb.calls[0][1] == tagger_request(S3)
    assert isinstance(fb.calls[0][1], dict)
    assert set(fb.calls[0][1]) == {"system", "user"}


def test_TAG_4_key_uses_domain():
    fb = FakeBackend({"tag_retail": GOOD})
    r = get_tags("retail", S3, backend=fb)
    assert r.source == "tagger"
    assert [k for k, _ in fb.calls] == ["tag_retail"]


def test_TAG_5_request_and_answer_kept():
    r = get_tags("air", S3, backend=FakeBackend({"tag_air": GOOD}))
    assert r.request == tagger_request(S3)
    assert r.answer == GOOD


def test_TAG_6_tagger_tags_complete_and_parsed():
    r = get_tags("air", S3, backend=FakeBackend({"tag_air": GOOD}))
    assert r.tags == {
        "get_res": Tag("read", None, None, "only looks up"),
        "upd_res": Tag("update", "reservation_id", "reservation", "changes baggage"),
        "book_res": Tag("create", None, "reservation", "adds a booking"),
    }


def test_TAG_7_none():
    r = get_tags("air", S3)
    assert r.source == "none"
    assert r.tags == {}
    assert r.request is None
    assert r.answer is None


def test_TAG_8_none_log():
    r = get_tags("air", S3)
    assert r.log[0] == ("stage0: tags_source: -: none (no tag table, no tagger): "
                        "every tool is a write with unknown effect")


def test_TAG_9_table_log_head():
    r = get_tags("air", S3, table=dict(CLEAN), backend=FakeBackend({"tag_air": GOOD}))
    assert r.log[0] == "stage0: tags_source: -: table"


def test_TAG_10_tagger_log_head():
    r = get_tags("air", S3, backend=FakeBackend({"tag_air": GOOD}))
    assert r.log[0] == "stage0: tags_source: -: tagger"


def test_TAG_11_no_inference_from_words():
    r = get_tags("air", [sch("delete_everything", "Deletes all rows")])
    assert r.tags == {}


def test_TAG_12_one_call_per_domain():
    fb = FakeBackend({"tag_air": GOOD})
    get_tags("air", S3, backend=fb)
    assert len(fb.calls) == 1


def test_TAG_13_no_other_model_call():
    fb = FakeBackend({"tag_air": GOOD})
    get_tags("air", S3, backend=fb)
    assert [k for k, _ in fb.calls] == ["tag_air"]


def test_TAG_14_empty_table_beats_backend():
    fb = FakeBackend({"tag_air": GOOD})
    r = get_tags("air", S3, table={}, backend=fb)
    assert r.source == "table"
    assert fb.calls == []


# ---- Table path (B7-B11)

def test_TAG_15_text_entry():
    r = get_tags("air", S3, table=dict(CLEAN))
    assert r.tags["upd_res"] == Tag("update", None, None, None)


def test_TAG_16_no_strip_no_lower():
    r = get_tags("air", S3, table=tbl(get_res=" READ "))
    assert r.tags["get_res"].tag == " READ "


def test_TAG_17_Read_passes_through():
    r = get_tags("air", S3, table=tbl(get_res="Read"))
    assert r.tags["get_res"].tag == "Read"


def test_TAG_18_write_passes_through():
    r = get_tags("air", S3, table=tbl(upd_res="write"))
    assert r.tags["upd_res"].tag == "write"
    assert not [l for l in unclear_lines(r.log) if l.startswith("stage0: tool_unclear: upd_res:")]


def test_TAG_19_empty_string_is_text():
    r = get_tags("air", S3, table=tbl(get_res=""))
    assert r.tags["get_res"] == Tag("", None, None, None)


def test_TAG_20_object_entry():
    r = get_tags("air", S3, table=tbl(upd_res={"tag": "update", "target_arg": "reservation_id",
                                               "target_type": "reservation"}))
    assert r.tags["upd_res"] == Tag("update", "reservation_id", "reservation", None)


def test_TAG_21_object_missing_keys():
    r = get_tags("air", S3, table=tbl(upd_res={"tag": "update"}))
    assert r.tags["upd_res"] == Tag("update", None, None, None)


def test_TAG_22_extra_keys_ignored():
    r = get_tags("air", S3, table=tbl(upd_res={"tag": "update", "owner": "x", "reason": "y"}))
    assert r.tags["upd_res"] == Tag("update", None, None, None)


def test_TAG_23_non_text_tag_in_object():
    r = get_tags("air", S3, table=tbl(upd_res={"tag": 5, "target_arg": "a", "target_type": "t"}))
    assert r.tags["upd_res"] == Tag(None, "a", "t", None)
    assert "stage0: tool_unclear: upd_res: table entry has no tag" in r.log


def test_TAG_24_object_no_tag_key():
    r = get_tags("air", S3, table=tbl(upd_res={"target_arg": "a"}))
    assert r.tags["upd_res"] == Tag(None, "a", None, None)
    assert "stage0: tool_unclear: upd_res: table entry has no tag" in r.log


def test_TAG_25_target_fields_as_given():
    r = get_tags("air", S3, table=tbl(upd_res={"tag": "update", "target_arg": 7, "target_type": ["x"]}))
    assert r.tags["upd_res"] == Tag("update", 7, ["x"], None)


def test_TAG_26_true():
    r = get_tags("air", S3, table=tbl(get_res=True))
    assert r.tags["get_res"] == Tag(None, None, None, None)
    assert "stage0: tool_unclear: get_res: table entry has no tag" in r.log


def test_TAG_27_false():
    r = get_tags("air", S3, table=tbl(get_res=False))
    assert r.tags["get_res"] == Tag(None, None, None, None)


def test_TAG_28_none():
    r = get_tags("air", S3, table=tbl(get_res=None))
    assert r.tags["get_res"] == Tag(None, None, None, None)


def test_TAG_29_number():
    r = get_tags("air", S3, table=tbl(get_res=3))
    assert r.tags["get_res"] == Tag(None, None, None, None)


def test_TAG_30_list():
    r = get_tags("air", S3, table=tbl(get_res=["read"]))
    assert r.tags["get_res"] == Tag(None, None, None, None)


def test_TAG_31_tool_missing_from_table():
    r = get_tags("air", S3, table={"get_res": "read"})
    assert r.tags["upd_res"] == Tag("unclear", None, None, "not in the table")
    assert r.tags["book_res"] == Tag("unclear", None, None, "not in the table")
    assert "stage0: tool_unclear: upd_res: not in the table" in r.log
    assert "stage0: tool_unclear: book_res: not in the table" in r.log


def test_TAG_32_empty_table():
    r = get_tags("air", S3, table={})
    for t in NAMES3:
        assert r.tags[t] == Tag("unclear", None, None, "not in the table")
    assert len(unclear_lines(r.log)) == 3


def test_TAG_33_stray_key():
    t = dict(CLEAN)
    t["ghost"] = "read"
    r = get_tags("air", S3, table=t)
    assert "ghost" not in r.tags
    assert "stage0: table_key_ignored: ghost: not a tool of this domain" in r.log


def test_TAG_34_table_is_complete():
    r1 = get_tags("air", S3, table=dict(CLEAN))
    assert set(r1.tags) == set(NAMES3)
    r2 = get_tags("air", S3, table={"get_res": "read"})
    assert set(r2.tags) == set(NAMES3)
    t = dict(CLEAN)
    t["ghost"] = "read"
    r3 = get_tags("air", S3, table=t)
    assert set(r3.tags) == set(NAMES3)


def test_TAG_35_clean_table_no_extra_lines():
    r = get_tags("air", S3, table=dict(CLEAN))
    assert r.log == ["stage0: tags_source: -: table"]


def test_TAG_36_tool_unclear_only_for_no_tag_entries():
    r = get_tags("air", S3, table={"get_res": "read", "upd_res": "write", "book_res": "create"})
    assert unclear_lines(r.log) == []
