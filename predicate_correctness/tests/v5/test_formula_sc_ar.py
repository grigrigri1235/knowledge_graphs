"""Session C blind tests, formula: AR-G2-1 XG, bad_record, subtype non-text name."""
import pytest
from g2_fakes import FakeO, code_item, patch_check_helper, type_

from v5.formula import Scope, content_problems
from v5.ontology import Item, Subtype


def _o(items=(), subtypes=()):
    return FakeO(types=[type_("t")], items=list(items), subtypes=list(subtypes))


def test_ar_g2_1_xg_scope_from_o_sees_helper(monkeypatch):
    patch_check_helper(monkeypatch, [])
    h = Item("h1", "helper", "added", ["S1"], [],
             extra={"params": ["a", "b"], "docstring": "d", "python": "def h1(a, b):\n    return a\n"})
    o = _o([h, code_item("c1", "h1(1, 2) == 1")])
    assert Scope.from_o(o).helpers["h1"] == 2
    assert content_problems(o) == []


@pytest.mark.parametrize("bad", [["s"], None], ids=["list", "none"])
def test_ar_g2_formula_subtype_non_text_name(monkeypatch, bad):
    patch_check_helper(monkeypatch, [])
    st = Subtype(name=bad, parent="t", test={"expr": "True"}, provenance="added", sentences=["S1"])
    o = _o([code_item("c1", "args['k'] == 7")], [st])
    sc = Scope.from_o(o)  # must not raise
    assert None not in sc.names
    ps = content_problems(o)  # must not raise
    assert any(p.code == "bad_record" and p.field == "name" for p in ps)
