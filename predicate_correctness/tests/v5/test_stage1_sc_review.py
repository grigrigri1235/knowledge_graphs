"""Session C FX-S1: O5 review findings (prompt text via build_request, splitter via split)."""
from __future__ import annotations

import json
import re

from test_stage1_a import CH1, O_BASE
from v5 import ontology
from v5.draft import render_question
from v5.splitter import split
from v5.stage1.prompt import build_request


def _sys() -> str:
    o = ontology.from_dict(O_BASE) if hasattr(ontology, "from_dict") else ontology.O.from_dict(O_BASE)
    return build_request(o, CH1, [])["system"]


def test_O5_1_bare_exception_of_means_this_chunk():
    s = _sys()
    assert "bare id always means this chunk" in s.lower().replace("`", "") or \
        "a bare id always means this chunk" in s.lower().replace("`", "")
    assert "global id" in s.lower()


def test_O5_2_exception_only_allows_more():
    s = _sys().lower()
    assert "an exception only allows more" in s
    assert "or (exception_subtype and" in s.replace("`", "") or "or (exception_subtype and" in s


def test_O5_3_skip_meaning_stated():
    s = _sys()
    assert "is not asked" in s and "skip_value" in s
    assert re.search(r"when `?skip`? is true, the question is not asked", s, re.I)


def test_O5_4_example_question_within_600_chars():
    s = _sys()
    blocks = re.findall(r"```\n(\{.*?\})\n```", s, re.S)
    item = next(json.loads(b) for b in blocks if '"ask"' in b)
    assert len(render_question(item)) <= 600


def test_O5_5_subtype_one_test_rule_stated():
    s = _sys().replace("`", "")
    assert "exactly one of test_expr and test_item" in s


def test_O5_6_numbered_list_after_colon_lead_in():
    got = [x.text if hasattr(x, "text") else x for c in split("# T\nYou must:\n1. Ask.\n2. Confirm.")
           for x in (c.sentences if hasattr(c, "sentences") else [c])]
    assert got == ["You must:", "Ask.", "Confirm."]
