"""stage0, Session C AR test T5 (B6 field order, AR-stage0-2)."""
from __future__ import annotations

from v5.envload import DomainInputs
from v5.stage0 import build_o
from v5.tagger import TagResult


def test_ST0_sc_T5_multi_record_field_order():
    tables = {"t": {"a": {"id": 1, "addr": {"city": "x"}},
                    "b": {"id": 2, "zip": "y", "addr": {"city": "x", "street": "z"}}}}
    inp = DomainInputs(domain="dom", policy_text="", has_package=True, tables=tables, tool_schemas=[])
    tags = TagResult(source="none", tags={}, log=["stage0: tags_source: -: none (no tag table, no tagger): every tool is a write with unknown effect"])
    o, _ = build_o(inp, tags)
    paths = [f.path for f in o.types[0].fields]
    want = ["id", "addr", "addr.city", "addr.street", "zip"]
    assert [p for p in paths if p in want] == want
