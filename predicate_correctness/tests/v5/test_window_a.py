"""window slice A: key filter, has_id, constants, errors. Cases WN-001..044, WN-187."""
from __future__ import annotations

import pytest

from v5 import window as W
from v5.conversation import Call, Step, Talk
from v5.ontology import Arg, Tool
from v5.window import Pending, WindowError, Windows, has_id, key_ok, windows


def _tools():
    return [
        Tool(name="update_booking", original="UpdateBooking", writes=True, kind="write",
             effect="update", target_arg="booking_id", target_type="booking",
             args=[Arg("booking_id", "string", refers_to="booking"), Arg("note", "string")]),
        Tool(name="respond", original="respond", writes=False, kind="respond", args=[]),
    ]


class FakeO:
    def __init__(self):
        self.tools = _tools()

    def tool(self, name):
        return next((t for t in self.tools if t.name == name), None)

    def tool_by_real(self, real):
        for t in self.tools:
            if t.original == real:
                return t
        return self.tool(real)


class FakeConv:
    def __init__(self, talks, calls=()):
        self._talks = list(talks)
        self._calls = list(calls)

    def talk_before(self, i):
        return [t for t in self._talks if t.index < i]

    def executed_before(self, step):
        return list(self._calls)


def _run(pending, talks=None, words=()):
    talks = talks if talks is not None else [Talk(0, "user", "hi")]
    step = Step(index=len(talks), pos=0, kind="reply" if pending.action == "respond" else "call",
                name=pending.action, args=dict(pending.args), call=None)
    return windows(FakeConv(talks), step, pending, FakeO(), words=list(words))


def test_wn_001_constants():
    assert (W.SPAN, W.MIN_KEY_LEN, W.FALLBACK_USER_TURNS) == (8, 4, 2)


def test_wn_003_too_short():
    assert key_ok("AB1", []) is False


def test_wn_004_exactly_min_len():
    assert key_ok("AB12", []) is True


def test_wn_006_empty():
    assert key_ok("", []) is False


def test_wn_007_letters_only_lower():
    assert key_ok("refund", []) is False


def test_wn_008_letters_only_capitalised():
    assert key_ok("Premium", []) is False


def test_wn_009_letters_only_upper():
    assert key_ok("ABCDEF", []) is True


def test_wn_010_digit_makes_id():
    assert key_ok("abcdef1", []) is True


def test_wn_011_underscores_and_digits():
    assert key_ok("mia_li_3468", []) is True


def test_wn_012_underscore_lower():
    assert key_ok("abcd_efgh", []) is True


def test_wn_013_hyphen_lower():
    assert key_ok("abcd-efgh", []) is True


def test_wn_014_upper_in_word_list():
    assert key_ok("ABCDEF", ["abcdef"]) is False


def test_wn_015_digit_id_in_word_list():
    assert key_ok("BK7731", ["bk7731"]) is False


def test_wn_016_not_in_word_list():
    assert key_ok("BK7731", ["other"]) is True


def test_wn_017_empty_list_ignores_nothing():
    assert key_ok("BK7731", []) is True


def test_wn_018_system_list_default():
    assert key_ok("BK7731", None) is True


@pytest.mark.parametrize("text,expected", [
    ("Booking BK7731 is set", True),
    ("booking bk7731 ok", True),
])
def test_wn_020_021_case_ignored_text(text, expected):
    assert has_id(text, "BK7731") is expected


def test_wn_022_id_lower_whole_text():
    assert has_id("BK7731", "bk7731") is True


def test_wn_023_hash_before():
    assert has_id("see #BK7731.", "BK7731") is True


def test_wn_024_parens():
    assert has_id("see (BK7731)", "BK7731") is True


def test_wn_025_hyphen_after():
    assert has_id("BK7731-x", "BK7731") is True


def test_wn_026_letter_after():
    assert has_id("BK7731x", "BK7731") is False


def test_wn_027_letter_before():
    assert has_id("aBK7731", "BK7731") is False


def test_wn_028_underscore_after():
    assert has_id("bk7731_", "BK7731") is False


def test_wn_029_underscore_before():
    assert has_id("a_BK7731", "BK7731") is False


def test_wn_030_digit_after():
    assert has_id("BK77310", "BK7731") is False


def test_wn_031_digit_before():
    assert has_id("1BK7731", "BK7731") is False


def test_wn_032_prefix_letters_with_underscore_id():
    assert has_id("xmia_li_3468", "mia_li_3468") is False


def test_wn_033_underscore_id_whole():
    assert has_id("hi mia_li_3468!", "mia_li_3468") is True


def test_wn_034_later_whole_occurrence_counts():
    assert has_id("CU-44210 and CU-4421", "CU-4421") is True


def test_wn_037_empty_text():
    assert has_id("", "BK7731") is False


def test_wn_038_space_inside_not_fuzzy():
    assert has_id("bk 7731", "BK7731") is False


def test_wn_039_punctuation_not_fuzzy():
    assert has_id("BK7731", "BK-7731") is False


def test_wn_040_unicode_letter_before():
    assert has_id("é BK7731", "BK7731") is True
    assert has_id("éBK7731", "BK7731") is False


def test_wn_041_arabic_indic_digit_before():
    assert has_id("٣BK7731", "BK7731") is False


def test_wn_187_case_ignored_non_ascii():
    assert has_id("réservation ré-4421 confirmée", "RÉ-4421") is True


def test_wn_043_unknown_pending_tool():
    with pytest.raises(WindowError):
        _run(Pending("nope", {}, None))


def test_wn_044_respond_returns_windows():
    result = _run(Pending("respond", {}, "ok"))
    assert isinstance(result, Windows)
