"""Tagger cases TAG-60..111 (answer parse). Contract: tagger.md."""
import json

import pytest

from v5.backends import FakeBackend
from v5.tagger import Tag, TagResult, TaggerError, TAGGER_SYSTEM, get_tags, parse_answer, tagger_request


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


G_GET = row("get_res", "read", None, None, "only looks up")
G_UPD = row("upd_res", "update", "reservation_id", "reservation", "changes baggage")
G_BOOK = row("book_res", "create", None, "reservation", "adds a booking")
GOOD = ans(G_GET, G_UPD, G_BOOK)
GOOD_TAGS = {"get_res": Tag("read", None, None, "only looks up"),
             "upd_res": Tag("update", "reservation_id", "reservation", "changes baggage"),
             "book_res": Tag("create", None, "reservation", "adds a booking")}


def UNCL(reason):
    return Tag("unclear", None, None, reason)


def unusable_check(tags, log, detail):
    assert tags == {t: UNCL("answer unusable") for t in NAMES3}
    assert f"stage0: answer_unusable: -: {detail}" in log
    for t in NAMES3:
        assert f"stage0: tool_unclear: {t}: answer unusable" in log


def has_prefix(log, prefix):
    return any(l.startswith(prefix) for l in log)


def test_TAG_60_not_json():
    tags, log = parse_answer("not json", NAMES3)
    unusable_check(tags, log, "not JSON")


def test_TAG_61_empty_string():
    tags, log = parse_answer("", NAMES3)
    unusable_check(tags, log, "not JSON")


def test_TAG_62_json_not_object():
    tags, log = parse_answer("[1,2]", NAMES3)
    unusable_check(tags, log, "no list 'tools'")


def test_TAG_63_no_tools_key():
    tags, log = parse_answer('{"x":[]}', NAMES3)
    unusable_check(tags, log, "no list 'tools'")


def test_TAG_64_tools_not_list():
    tags, log = parse_answer('{"tools":{"a":1}}', NAMES3)
    unusable_check(tags, log, "no list 'tools'")


def test_TAG_65_repeated_key_top():
    tags, log = parse_answer('{"tools":[], "tools":[]}', NAMES3)
    unusable_check(tags, log, "repeated key 'tools'")


def test_TAG_66_repeated_key_in_row():
    text = ('{"tools":[{"tool":"get_res","tag":"read","tag":"update","target_arg":null,'
            '"target_type":null,"reason":"r"}]}')
    tags, log = parse_answer(text, NAMES3)
    unusable_check(tags, log, "repeated key 'tag'")


def test_TAG_67_never_raises():
    tags, log = parse_answer("\x00\xff{{", NAMES3)
    assert set(tags) == set(NAMES3)
    assert all(t.tag == "unclear" for t in tags.values())


def test_TAG_68_empty_tools_list():
    tags, log = parse_answer('{"tools":[]}', NAMES3)
    assert not has_prefix(log, "stage0: answer_unusable")
    for t in NAMES3:
        assert tags[t].tag == "unclear"
        assert f"stage0: tool_unclear: {t}: no row in answer" in log


def test_TAG_69_happy_path():
    tags, log = parse_answer(GOOD, NAMES3)
    assert tags == GOOD_TAGS
    for ev in ("tool_unclear", "row_ignored", "answer_unusable"):
        assert not has_prefix(log, f"stage0: {ev}")


def test_TAG_70_row_not_object():
    tags, log = parse_answer(ans(5, G_GET, G_UPD, G_BOOK), NAMES3)
    assert tags == GOOD_TAGS
    assert "stage0: row_ignored: -: row is not an object" in log


def test_TAG_71_row_is_list():
    tags, log = parse_answer(ans(["get_res"], G_GET, G_UPD, G_BOOK), NAMES3)
    assert "stage0: row_ignored: -: row is not an object" in log


def test_TAG_72_row_is_null():
    tags, log = parse_answer(ans(None, G_GET, G_UPD, G_BOOK), NAMES3)
    assert "stage0: row_ignored: -: row is not an object" in log


def test_TAG_73_tool_not_text():
    tags, log = parse_answer(ans(row(7, "read"), G_GET, G_UPD, G_BOOK), NAMES3)
    assert "stage0: row_ignored: -: tool is not text" in log


def test_TAG_74_ignored_row_leaves_unclear():
    tags, log = parse_answer('{"tools":[5]}', NAMES3)
    for t in NAMES3:
        assert tags[t].tag == "unclear"
        assert f"stage0: tool_unclear: {t}: no row in answer" in log
    assert sum(1 for l in log if l.startswith("stage0: row_ignored")) == 1


def test_TAG_75_unknown_tool():
    tags, log = parse_answer(ans(G_GET, G_UPD, G_BOOK, row("ghost", "read")), NAMES3)
    assert "ghost" not in tags
    assert "stage0: row_ignored: -: unknown tool 'ghost'" in log


def test_TAG_76_tool_name_case_differs():
    tags, log = parse_answer(ans(row("GET_RES", "read")), NAMES3)
    assert "stage0: row_ignored: -: unknown tool 'GET_RES'" in log
    assert "GET_RES" not in tags
    assert tags["get_res"].tag == "unclear"
    assert "stage0: tool_unclear: get_res: no row in answer" in log


def test_TAG_77_name_with_spaces_not_stripped():
    tags, log = parse_answer(ans(row(" get_res", "read")), NAMES3)
    assert "stage0: row_ignored: -: unknown tool ' get_res'" in log
    assert tags["get_res"].tag == "unclear"


BAD_PREFIX = "stage0: tool_unclear: get_res: row keys are not exactly"


def test_TAG_78_missing_key():
    bad = {k: v for k, v in G_GET.items() if k != "reason"}
    tags, log = parse_answer(ans(bad, G_UPD, G_BOOK), NAMES3)
    assert tags["get_res"].tag == "unclear"
    assert has_prefix(log, BAD_PREFIX)


def test_TAG_79_extra_key():
    bad = dict(G_GET, owner="x")
    tags, log = parse_answer(ans(bad, G_UPD, G_BOOK), NAMES3)
    assert tags["get_res"].tag == "unclear"
    assert has_prefix(log, BAD_PREFIX)


def test_TAG_80_bad_row_not_rescued_by_good_row():
    bad = {k: v for k, v in G_GET.items() if k != "reason"}
    tags, log = parse_answer(ans(bad, G_GET, G_UPD, G_BOOK), NAMES3)
    assert tags["get_res"].tag == "unclear"


def test_TAG_81_good_first_bad_second():
    bad = dict(G_GET, owner="x")
    tags, log = parse_answer(ans(G_GET, bad, G_UPD, G_BOOK), NAMES3)
    assert tags["get_res"].tag == "unclear"


def test_TAG_82_other_tools_unaffected():
    bad = {k: v for k, v in G_GET.items() if k != "reason"}
    tags, log = parse_answer(ans(bad, G_UPD, G_BOOK), NAMES3)
    assert tags["upd_res"] == GOOD_TAGS["upd_res"]
    assert tags["book_res"] == GOOD_TAGS["book_res"]


def test_TAG_83_duplicates_agree():
    a = ans(row("get_res", "read", None, None, "first"), row("get_res", "read", None, None, "second"), G_UPD, G_BOOK)
    tags, log = parse_answer(a, NAMES3)
    assert tags["get_res"] == Tag("read", None, None, "first")
    assert not has_prefix(log, "stage0: tool_unclear: get_res")


def test_TAG_84_agree_differ_in_reason_first_used():
    a = ans(row("get_res", "read", None, None, "first"), row("get_res", "read", None, None, "second"), G_UPD, G_BOOK)
    tags, _ = parse_answer(a, NAMES3)
    assert tags["get_res"].reason == "first"


def test_TAG_85_differ_in_tag():
    tags, log = parse_answer(ans(row("get_res", "read"), row("get_res", "update")), NAMES3)
    assert tags["get_res"].tag == "unclear"
    assert "stage0: tool_unclear: get_res: conflicting rows" in log


def test_TAG_86_differ_in_target_arg():
    tags, log = parse_answer(ans(row("upd_res", "update", "a", "t"), row("upd_res", "update", "b", "t")), NAMES3)
    assert tags["upd_res"].tag == "unclear"
    assert "stage0: tool_unclear: upd_res: conflicting rows" in log


def test_TAG_87_differ_in_target_type():
    tags, log = parse_answer(ans(row("upd_res", "update", "a", "t"), row("upd_res", "update", "a", "u")), NAMES3)
    assert tags["upd_res"].tag == "unclear"
    assert "stage0: tool_unclear: upd_res: conflicting rows" in log


def test_TAG_88_three_rows_two_agree_one_differs():
    tags, log = parse_answer(ans(row("get_res", "read"), row("get_res", "read"), row("get_res", "update")), NAMES3)
    assert tags["get_res"].tag == "unclear"
    assert "stage0: tool_unclear: get_res: conflicting rows" in log


def test_TAG_89_json_equality_nested():
    a = ans(row("upd_res", "update", {"a": [1, 2]}, "t"), row("upd_res", "update", {"a": [1, 2]}, "t"))
    tags, log = parse_answer(a, NAMES3)
    assert tags["upd_res"].target_arg == {"a": [1, 2]}
    assert tags["upd_res"].tag == "update"
    assert not has_prefix(log, "stage0: tool_unclear: upd_res")


def test_TAG_90_tool_with_no_row():
    tags, log = parse_answer(ans(G_GET), NAMES3)
    assert tags["upd_res"].tag == "unclear"
    assert tags["book_res"].tag == "unclear"
    assert "stage0: tool_unclear: upd_res: no row in answer" in log
    assert "stage0: tool_unclear: book_res: no row in answer" in log


@pytest.mark.parametrize("case,tool,tag,shown", [
    ("91_write", "upd_res", "write", "write"),
    ("92_Read", "get_res", "Read", "Read"),
    ("93_padded", "get_res", " read", " read"),
    ("94_number", "get_res", 5, "5"),
])
def test_TAG_91_94_bad_tag(case, tool, tag, shown):
    r = row(tool, tag, "a", "t") if tool == "upd_res" else row(tool, tag)
    tags, log = parse_answer(ans(r), NAMES3)
    assert tags[tool].tag == "unclear"
    assert f"stage0: tool_unclear: {tool}: tag '{shown}' is not read, update, create or unclear" in log


def test_TAG_95_null_tag():
    tags, log = parse_answer(ans(row("get_res", None)), NAMES3)
    assert tags["get_res"].tag == "unclear"
    assert any(l.startswith("stage0: tool_unclear: get_res: tag ")
               and l.endswith("is not read, update, create or unclear") for l in log)


def test_TAG_96_all_valid_tags_accepted():
    tags, _ = parse_answer(GOOD, NAMES3)
    assert tags["get_res"].tag == "read"
    assert tags["upd_res"].tag == "update"
    assert tags["book_res"].tag == "create"


def test_TAG_97_model_said_unclear():
    tags, log = parse_answer(ans(row("get_res", "unclear", None, None, "cannot tell")), NAMES3)
    assert tags["get_res"].tag == "unclear"
    assert "stage0: tool_unclear: get_res: model said unclear: cannot tell" in log


def test_TAG_98_unclear_row():
    tags, log = parse_answer(ans(row("upd_res", "unclear", "a", "t", "why")), NAMES3)
    assert tags["upd_res"].tag == "unclear"
    assert "stage0: tool_unclear: upd_res: model said unclear: why" in log


def test_TAG_99_fields_copied_unchanged():
    tags, _ = parse_answer(ans(row("upd_res", "update", 5, ["x"], {"k": 1})), NAMES3)
    assert tags["upd_res"] == Tag("update", 5, ["x"], {"k": 1})


def test_TAG_100_not_checked_against_schema():
    tags, _ = parse_answer(ans(row("get_res", "update", "no_such_arg", "no_such_type", "r")), NAMES3)
    assert tags["get_res"] == Tag("update", "no_such_arg", "no_such_type", "r")


def test_TAG_101_known_hole_self_consistent_accepted():
    tags, log = parse_answer(ans(row("get_res", "create", None, None, "r"), G_UPD, G_BOOK), NAMES3)
    assert tags["get_res"] == Tag("create", None, None, "r")
    assert not has_prefix(log, "stage0: tool_unclear: get_res")


def test_TAG_102_reason_null():
    tags, _ = parse_answer(ans(row("get_res", "read", None, None, None), G_UPD, G_BOOK), NAMES3)
    assert tags["get_res"].reason is None
    assert tags["get_res"].tag == "read"


def test_TAG_103_read_keeps_fields():
    tags, _ = parse_answer(ans(row("get_res", "read", "reservation_id", "reservation", "r")), NAMES3)
    assert tags["get_res"] == Tag("read", "reservation_id", "reservation", "r")


@pytest.mark.parametrize("answer", [
    "not json",
    ans(5, G_GET, G_UPD, G_BOOK),
    ans(G_GET, G_UPD, G_BOOK, row("ghost", "read")),
    ans(row("get_res", "read"), row("get_res", "update")),
    ans(G_GET),
])
def test_TAG_104_every_tool_covered(answer):
    tags, _ = parse_answer(answer, NAMES3)
    assert set(tags) == set(NAMES3)


def test_TAG_105_empty_tool_names():
    tags, log = parse_answer(GOOD, [])
    assert tags == {}
    for t in NAMES3:
        assert f"stage0: row_ignored: -: unknown tool '{t}'" in log
    assert sum(1 for l in log if l.startswith("stage0: row_ignored")) == 3


def test_TAG_106_one_tool_only():
    tags, log = parse_answer(ans(row("only", "read")), ["only"])
    assert tags == {"only": Tag("read", None, None, "r")}
    for ev in ("tool_unclear", "row_ignored", "answer_unusable"):
        assert not has_prefix(log, f"stage0: {ev}")


def test_TAG_107_unicode_names():
    tags, _ = parse_answer(ans(row("vérifier_vol", "read")), ["vérifier_vol"])
    assert tags["vérifier_vol"].tag == "read"


def test_TAG_108_log_lines_plain_strings():
    _, log = parse_answer(ans(row("get_res", "read"), row("get_res", "update")), NAMES3)
    assert all(isinstance(l, str) for l in log)
    assert all(l.startswith("stage0: ") for l in log)


def test_TAG_109_each_unclear_tool_has_one_line():
    tags, log = parse_answer(ans(G_GET), NAMES3)
    assert sum(1 for l in log if l.startswith("stage0: tool_unclear")) == 2


def test_TAG_110_get_tags_log_merges():
    fb = FakeBackend({"tag_air": ans(row("get_res", "read"), row("ghost", "read"))})
    res = get_tags("air", S3, backend=fb)
    assert res.source == "tagger"
    assert res.log[0] == "stage0: tags_source: -: tagger"
    assert "stage0: row_ignored: -: unknown tool 'ghost'" in res.log
    assert "stage0: tool_unclear: upd_res: no row in answer" in res.log
    assert "stage0: tool_unclear: book_res: no row in answer" in res.log


def test_TAG_111_get_tags_whole_answer_unusable():
    fb = FakeBackend({"tag_air": "oops"})
    res = get_tags("air", S3, backend=fb)
    assert res.source == "tagger"
    assert res.log[0] == "stage0: tags_source: -: tagger"
    for t in NAMES3:
        assert res.tags[t] == UNCL("answer unusable")
    assert "stage0: answer_unusable: -: not JSON" in res.log
    assert res.answer == "oops"
    assert res.request == tagger_request(S3)
