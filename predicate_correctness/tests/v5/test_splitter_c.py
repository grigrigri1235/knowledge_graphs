"""Splitter cases SPL-83..125 (slice c)."""
import re

import pytest

from v5.splitter import Chunk, Sentence, numbered, split

AIRLINE = "# Airline Agent Policy\nThe current time is 2024-05-15 15:00:00 EST.\nAs an airline agent, you can help users book, modify, or cancel flight reservations.\n"
TWO_HEADINGS = "# Fees\nThe fee is 5.\nRefunds are rare.\n\n# Cancel flights\nThe answer is no. Cancel only with consent.\n"
MIXED = "Intro text here.\n\n# Fees\nThe fee is 3.5 dollars. Refunds:\n- Cancel e.g. today.\n- Ask Mr. Lee\nnow.\n\n## Empty\n"
HAND = Chunk(index=0, title="Cancel", sentences=(Sentence("S7", "Do it."), Sentence("S8", "Now.")))


def shape(chunks):
    return [(c.title, [s.text for s in c.sentences]) for c in chunks]


def ids(chunks):
    return [s.id for c in chunks for s in c.sentences]


def test_SPL_83_ids_global():
    ch = split(TWO_HEADINGS)
    assert ids(ch) == ["S1", "S2", "S3", "S4"]
    assert ch[1].sentences[0].id == "S3"


def test_SPL_84_ids_mixed():
    assert ids(split(MIXED)) == ["S1", "S2", "S3", "S4", "S5"]


def test_SPL_85_twelve_sections():
    text = "\n".join(f"# H{i}\nS text {i}." for i in range(1, 13))
    got = ids(split(text))
    assert got[-1] == "S12"
    assert got == [f"S{i}" for i in range(1, 13)]


def test_SPL_86_title_only_chunk():
    ch = split("# A\n# B\nText.")
    assert shape(ch) == [("A", []), ("B", ["Text."])]
    assert ids(ch) == ["S1"]
    assert ch[0].sentences == ()


def test_SPL_87_index_id_sentence_ids():
    ch = split(TWO_HEADINGS)
    assert [c.index for c in ch] == [0, 1]
    assert [c.id for c in ch] == ["C1", "C2"]
    assert [c.sentence_ids for c in ch] == [("S1", "S2"), ("S3", "S4")]


def test_SPL_88_chunk_id_c7():
    assert Chunk(index=6, title="", sentences=()).id == "C7"


def test_SPL_89_chunk_id_c1():
    assert Chunk(index=0, title="", sentences=()).id == "C1"


def test_SPL_100_markdown_kept():
    ch = split("# T\nUse **bold** and `code` here.")
    assert ch[0].sentences[0].text == "Use **bold** and `code` here."
    assert len(ch[0].sentences) == 1


def test_SPL_101_unicode():
    assert shape(split("# Café\nNaïve résumé. Über alles!")) == [("Café", ["Naïve résumé.", "Über alles!"])]


def test_SPL_102_crlf():
    assert shape(split("# T\r\nOne.\r\nTwo.")) == [("T", ["One.", "Two."])]


def test_SPL_103_bare_cr():
    assert shape(split("# T\rOne.\rTwo.")) == [("T", ["One.", "Two."])]


def test_SPL_104_tabbed_item():
    ch = split("# T\n\t- Tabbed item.")
    assert [s.text for s in ch[0].sentences] == ["Tabbed item."]


def test_SPL_105_crlf_blank_paragraphs():
    assert shape(split("One.\r\n\r\nTwo.")) == [("", ["One."]), ("", ["Two."])]


def test_SPL_106_only_title():
    ch = split("# Only title")
    assert shape(ch) == [("Only title", [])]
    assert ch[0].sentences == ()


def test_SPL_107_empty():
    assert split("") == []


def test_SPL_108_blank():
    assert split("   \n\n \t\n") == []


def test_SPL_109_crlf_only():
    assert split("\r\n\r\n") == []


def test_SPL_110_deterministic():
    first = split(MIXED)
    assert first == split(MIXED)
    split(AIRLINE)
    assert split(MIXED) == first


def test_SPL_111_index_positions():
    ch = split(TWO_HEADINGS)
    assert [c.index for c in ch] == list(range(len(ch)))


def test_SPL_112_none_typeerror():
    with pytest.raises(TypeError):
        split(None)


def test_SPL_113_bytes_typeerror():
    with pytest.raises(TypeError):
        split(b"# T\nOne.")


def test_SPL_114_list_and_int_typeerror():
    with pytest.raises(TypeError):
        split(["# T"])
    with pytest.raises(TypeError):
        split(5)


def test_SPL_115_numbered_airline():
    assert numbered(split(AIRLINE)) == (
        "# Airline Agent Policy\n[S1] The current time is 2024-05-15 15:00:00 EST.\n"
        "[S2] As an airline agent, you can help users book, modify, or cancel flight reservations.\n"
    )


def test_SPL_116_numbered_two_chunks():
    text = (
        "# Airline Agent Policy\nThe current time is 2024-05-15 15:00:00 EST.\n"
        "As an airline agent, you can help users book, modify, or cancel flight reservations.\n\n"
        "# Cancel flights\nThe answer is no. Cancel only with consent."
    )
    assert numbered(split(text)) == (
        "# Airline Agent Policy\n[S1] The current time is 2024-05-15 15:00:00 EST.\n"
        "[S2] As an airline agent, you can help users book, modify, or cancel flight reservations.\n\n"
        "# Cancel flights\n[S3] The answer is no.\n[S4] Cancel only with consent.\n"
    )


def test_SPL_117_numbered_hand_ids():
    assert numbered([HAND]) == "# Cancel\n[S7] Do it.\n[S8] Now.\n"


def test_SPL_118_numbered_untitled():
    assert numbered(split("Just one sentence.")) == "[S1] Just one sentence.\n"


def test_SPL_119_numbered_empty():
    assert numbered([]) == ""


def test_SPL_120_numbered_title_only():
    assert numbered(split("# A\n# B\nText.")) == "# A\n\n# B\n[S1] Text.\n"


def test_SPL_121_numbered_untitled_chunks():
    assert numbered(split("One.\n\nTwo.")) == "[S1] One.\n\n[S2] Two.\n"


def test_SPL_122_numbered_mixed():
    assert numbered(split(MIXED)) == (
        "[S1] Intro text here.\n\n# Fees\n[S2] The fee is 3.5 dollars.\n[S3] Refunds:\n"
        "[S4] Cancel e.g. today.\n[S5] Ask Mr. Lee now.\n\n# Empty\n"
    )


def test_SPL_123_numbered_single_trailing_newline():
    out = numbered(split(TWO_HEADINGS))
    assert out.endswith("\n")
    assert not out.endswith("\n\n")


def test_SPL_124_numbered_pure():
    chunks = split(MIXED)
    assert numbered(chunks) == numbered(chunks)
    assert chunks == split(MIXED)


def test_SPL_125_numbered_line_format():
    lines = [l for l in numbered(split(MIXED)).split("\n") if l.startswith("[")]
    assert lines
    for l in lines:
        assert re.match(r"^\[S\d+\] .+$", l)


def _flat(chunks):
    return "".join("".join((c.title + "".join(s.text for s in c.sentences)).split()) for c in chunks)


def test_SPL_90_hand_sentence_ids():
    assert HAND.sentence_ids == ("S7", "S8")


def test_SPL_91_empty_sentence_ids():
    assert Chunk(index=0, title="T", sentences=()).sentence_ids == ()


def test_SPL_92_frozen():
    import dataclasses

    with pytest.raises(dataclasses.FrozenInstanceError):
        HAND.title = "x"
    with pytest.raises(dataclasses.FrozenInstanceError):
        Sentence("S1", "a").text = "b"


def test_SPL_93_sentences_tuple():
    sents = split(TWO_HEADINGS)[0].sentences
    assert isinstance(sents, tuple)
    for s in sents:
        assert isinstance(s, Sentence)
        assert isinstance(s.id, str) and isinstance(s.text, str)


def test_SPL_94_mixed_shape():
    assert shape(split(MIXED)) == [
        ("", ["Intro text here."]),
        ("Fees", ["The fee is 3.5 dollars.", "Refunds:", "Cancel e.g. today.", "Ask Mr. Lee now."]),
        ("Empty", []),
    ]


def test_SPL_95_mixed_nothing_lost():
    assert _flat(split(MIXED)) == "Introtexthere.FeesThefeeis3.5dollars.Refunds:Cancele.g.today.AskMr.Leenow.Empty"


def test_SPL_96_airline_nothing_lost():
    expected = "".join(AIRLINE.split()).replace("#", "", 1)
    assert _flat(split(AIRLINE)) == expected


def test_SPL_97_no_word_lost():
    ch = split("# T\n- You may refund at most\n50.\n- Ask Dr. Lee.")
    assert _flat(ch) == "TYoumayrefundatmost50.AskDr.Lee."


def test_SPL_98_inner_whitespace():
    ch = split("# T\nHello    world\t again.  ")
    assert [s.text for s in ch[0].sentences] == ["Hello world again."]


def test_SPL_99_strip_and_join():
    ch = split("# T\n   line one  \n   line two.   ")
    assert [s.text for s in ch[0].sentences] == ["line one line two."]
