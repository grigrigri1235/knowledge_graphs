"""FX-S0 Session C review tests: O1 (backends), O2 (stage0)."""
from __future__ import annotations

import json

import pytest

from v5.backends import BackendError, CannedDraftBackend, FakeBackend, FileBackend
from v5.envload import DomainInputs
from v5.stage0 import Stage0Error, build_o
from v5.tagger import TagResult


def _build(tables):
    inp = DomainInputs(domain="dom", policy_text="", has_package=True, tables=tables, tool_schemas=[])
    tags = TagResult(source="none", tags={}, log=["stage0: tags_source: -: none (no tag table, no tagger): every tool is a write with unknown effect"])
    return build_o(inp, tags)[0]


def _paths(o):
    return [f.path for t in o.types for f in t.fields]


# ---- O1 backends (B8, B12, B13, B16)
def test_O1_1_non_string_request_hash_is_malformed(tmp_path):
    (tmp_path / "k.answer.json").write_text(json.dumps({"request_hash": 5, "text": "x"}), encoding="utf-8")
    with pytest.raises(BackendError) as ei:
        FileBackend(tmp_path).complete("k", {})
    assert type(ei.value).__name__ == "BackendError"


def test_O1_2_fake_sequence_item_not_text():
    with pytest.raises(BackendError):
        FakeBackend({"a": [1, 2]}).complete("a", {})


def test_O1_2_fake_mapping_answer_rejected():
    with pytest.raises(BackendError):
        FakeBackend({"a": {"x": 1}}).complete("a", {})


def test_O1_2_fake_non_text_default():
    with pytest.raises(BackendError):
        FakeBackend({}, default=5).complete("a", {})


def test_O1_2_canned_sequence_item_not_text():
    with pytest.raises(BackendError):
        CannedDraftBackend({"a": [None]}).complete("a", {})


# ---- O2 stage0 (B16, B17)
def test_O2_1_date_keys_inside_list_elements_use_map_path():
    o = _build({"t": {"a": {"id": "a", "l": [{"2024-01-01": "x"}]}}})
    assert not any("2024-01-01" in p for p in _paths(o))


def test_O2_1_many_keys_inside_list_elements_not_listed_individually():
    el = {f"k{i}": "v" for i in range(25)}
    o = _build({"t": {"a": {"id": "a", "l": [el]}}})
    assert not any(p.startswith("l[].k") for p in _paths(o))


def test_O2_2_dotted_record_key_not_silent():
    try:
        o = _build({"t": {"a": {"id": "a", "x.y": 1}}})
    except Stage0Error:
        return
    assert "x.y" not in _paths(o)
