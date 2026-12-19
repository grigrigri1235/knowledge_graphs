"""Tests splitter slice a: SPL-1..34 (blind, from cases/splitter.md)."""
from __future__ import annotations

from v5.splitter import Chunk, Sentence, split, numbered  # noqa: F401

AIRLINE = "# Airline Agent Policy\nThe current time is 2024-05-15 15:00:00 EST.\nAs an airline agent, you can help users book, modify, or cancel flight reservations.\n"
TWO_HEADINGS = "# Fees\nThe fee is 5.\nRefunds are rare.\n\n# Cancel flights\nThe answer is no. Cancel only with consent.\n"


def shape(chunks):
    return [(c.title, [s.text for s in c.sentences]) for c in chunks]


def ids(chunks):
    return [s.id for c in chunks for s in c.sentences]


def check_ids(chunks):
    got = ids(chunks)
    assert got == [f"S{i}" for i in range(1, len(got) + 1)]


def test_SPL_1():
    chunks = split(TWO_HEADINGS)
    assert shape(chunks) == [('Fees', ['The fee is 5.', 'Refunds are rare.']), ('Cancel flights', ['The answer is no.', 'Cancel only with consent.'])]
    check_ids(chunks)


def test_SPL_3_six():
    chunks = split("###### Six\nBody.")
    assert shape(chunks) == [('Six', ['Body.'])]
    check_ids(chunks)


def test_SPL_4_spaced():
    chunks = split("#   Spaced   title  \nBody.")
    assert shape(chunks) == [('Spaced   title', ['Body.'])]
    check_ids(chunks)


def test_SPL_5_tab():
    chunks = split("#\tTabbed\nBody.")
    assert shape(chunks) == [('Tabbed', ['Body.'])]
    check_ids(chunks)


def test_SPL_8_hashtag():
    chunks = split("#hashtag is fun.\n\nSecond para.")
    assert shape(chunks) == [('', ['#hashtag is fun.']), ('', ['Second para.'])]
    check_ids(chunks)


def test_SPL_9_heading_like_ignored():
    chunks = split("Fees\nText.\n\n# Real\nBody.")
    assert shape(chunks) == [('', ['Fees Text.']), ('Real', ['Body.'])]
    check_ids(chunks)


def test_SPL_10_airline():
    chunks = split(AIRLINE)
    assert shape(chunks) == [('Airline Agent Policy', ['The current time is 2024-05-15 15:00:00 EST.', 'As an airline agent, you can help users book, modify, or cancel flight reservations.'])]
    check_ids(chunks)


def test_SPL_13_two():
    chunks = split("Refunds\nYou may refund.\n\nCancellation\nCancel only with consent.")
    assert shape(chunks) == [('Refunds', ['You may refund.']), ('Cancellation', ['Cancel only with consent.'])]
    check_ids(chunks)


def test_SPL_14_ten_words():
    chunks = split("One two three four five six seven eight nine ten\nBody text.")
    assert shape(chunks) == [('One two three four five six seven eight nine ten', ['Body text.'])]
    check_ids(chunks)


def test_SPL_15_eleven_words():
    chunks = split("One two three four five six seven eight nine ten eleven\nBody text.")
    assert shape(chunks) == [('', ['One two three four five six seven eight nine ten eleven Body text.'])]
    check_ids(chunks)


def test_SPL_16_colon():
    chunks = split("Fees:\nBody text.")
    assert shape(chunks) == [('Fees:', ['Body text.'])]
    check_ids(chunks)


def test_SPL_17_period():
    chunks = split("Fees.\nBody text.")
    assert shape(chunks) == [('', ['Fees.', 'Body text.'])]
    check_ids(chunks)


def test_SPL_18_question():
    chunks = split("Fees?\nBody.")
    assert shape(chunks) == [('', ['Fees?', 'Body.'])]
    check_ids(chunks)


def test_SPL_19_bang():
    chunks = split("Fees!\nBody.")
    assert shape(chunks) == [('', ['Fees!', 'Body.'])]
    check_ids(chunks)


def test_SPL_20_comma():
    chunks = split("Fees,\nBody.")
    assert shape(chunks) == [('', ['Fees, Body.'])]
    check_ids(chunks)


def test_SPL_21_semicolon():
    chunks = split("Fees;\nBody.")
    assert shape(chunks) == [('', ['Fees; Body.'])]
    check_ids(chunks)


def test_SPL_22_follows_nonblank():
    chunks = split("A\nB\nBody.")
    assert shape(chunks) == [('A', ['B Body.'])]
    check_ids(chunks)


def test_SPL_23_list_after():
    chunks = split("Fees\n- Pay now.\n- Refund.")
    assert shape(chunks) == [('Fees', ['Pay now.', 'Refund.'])]
    check_ids(chunks)


def test_SPL_24_list_not_heading():
    chunks = split("- Fees\n\n- Pay.")
    assert shape(chunks) == [('', ['Fees']), ('', ['Pay.'])]
    check_ids(chunks)


def test_SPL_25_numbered_not_heading():
    chunks = split("\n1. Fees\n\nBody.")
    assert shape(chunks) == [('', ['Fees']), ('', ['Body.'])]
    check_ids(chunks)


def test_SPL_26_after_nonblank():
    chunks = split("Intro.\nFees\nText.")
    assert shape(chunks) == [('', ['Intro.', 'Fees Text.'])]
    check_ids(chunks)


def test_SPL_27_last_empty():
    chunks = split("Refunds\nYou may refund.\n\nCancellation")
    assert shape(chunks) == [('Refunds', ['You may refund.']), ('Cancellation', [])]
    check_ids(chunks)


def test_SPL_29_para():
    chunks = split("First para sentence.\nmore words.\n\nSecond para.")
    assert shape(chunks) == [('', ['First para sentence.', 'more words.']), ('', ['Second para.'])]
    check_ids(chunks)


def test_SPL_30_many_blanks():
    chunks = split("One.\n\n\n\nTwo.")
    assert shape(chunks) == [('', ['One.']), ('', ['Two.'])]
    check_ids(chunks)


def test_SPL_31_blank_spaces():
    chunks = split("One.\n \t \nTwo.")
    assert shape(chunks) == [('', ['One.']), ('', ['Two.'])]
    check_ids(chunks)


def test_SPL_32_lead_trail():
    chunks = split("\n\nOne.\n\n")
    assert shape(chunks) == [('', ['One.'])]
    check_ids(chunks)


def test_SPL_33_one():
    chunks = split("Just one sentence.")
    assert shape(chunks) == [('', ['Just one sentence.'])]
    check_ids(chunks)


def test_SPL_34_list_in_para():
    chunks = split("Intro.\n- A.\n- B.\n\nNext.")
    assert shape(chunks) == [('', ['Intro.', 'A.', 'B.']), ('', ['Next.'])]
    check_ids(chunks)


def test_SPL_2_nested_levels():
    chunks = split("# A\nOne.\n## B\nTwo.\n### C\nThree.")
    assert [c.title for c in chunks] == ["A", "B", "C"]
    assert [[s.text for s in c.sentences] for c in chunks] == [["One."], ["Two."], ["Three."]]
    check_ids(chunks)


def test_SPL_6_preface_ids():
    chunks = split("Preface line.\n\n# Fees\nBody.")
    assert shape(chunks) == [("", ["Preface line."]), ("Fees", ["Body."])]
    assert chunks[0].id == "C1"
    assert chunks[1].id == "C2"
    check_ids(chunks)


def test_SPL_7_blank_prefix_no_empty_chunk():
    chunks = split("\n  \n# Fees\nBody.")
    assert shape(chunks) == [("Fees", ["Body."])]
    assert chunks[0].index == 0
    check_ids(chunks)


def test_SPL_11_title_not_sentence():
    chunks = split(TWO_HEADINGS)
    texts = [s.text for c in chunks for s in c.sentences]
    assert "Fees" not in texts
    assert "Cancel flights" not in texts


def test_SPL_12_heading_consumes_no_id():
    chunks = split("# A\nOne.\n# B\nTwo.")
    assert ids(chunks) == ["S1", "S2"]


def test_SPL_28_title_not_in_sentence():
    chunks = split("Refunds\nYou may refund.")
    assert "Refunds" not in [s.text for c in chunks for s in c.sentences]
    assert ids(chunks) == ["S1"]


def test_SPL_29_ids():
    chunks = split("First para sentence.\nmore words.\n\nSecond para.")
    assert ids(chunks) == ["S1", "S2", "S3"]


def test_SPL_33_chunk_id():
    chunks = split("Just one sentence.")
    assert chunks[0].id == "C1"
