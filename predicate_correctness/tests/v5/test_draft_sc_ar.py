"""draft, Session C AR tests: T6 (B19), T7 (merge Errors)."""
from __future__ import annotations

import pytest

from v5 import ontology
from v5.draft import DraftError, apply_draft, from_dict, merge
from test_draft_b import O, R_BASE, V, cond, ok, pk, kinds


def test_DRF_sc_T6_upper_case_atom_is_condition_parse():
    probs = V(cond("Is_member"))
    assert [p for p in probs if p.part == "rule:r1" and p.kind == "condition_parse"]
    assert "atom_case" not in kinds(probs)


def _bad_parent():
    d = ok()
    d["subtypes"][0]["parent"] = ["member"]
    return d


def test_DRF_sc_T7_merge_raises_ontology_format_error():
    with pytest.raises(ontology.OntologyFormatError):
        merge(from_dict(_bad_parent()), O(), R_BASE(), "C2")


def test_DRF_sc_T7_apply_draft_raises_draft_error():
    with pytest.raises(DraftError):
        apply_draft(from_dict(_bad_parent()), O(), R_BASE(), "C2")
