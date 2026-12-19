"""Session C blind tests, helpers (AR-G2-H1) and cross-group Item attribute read (AR-G2-1)."""
import pytest

from v5.helpers import HelperSet, check_helper
from v5.ontology import Item


def src(body):
    return "import math\n\n\ndef f(x):\n" + "".join("    " + l + "\n" for l in body.split("\n"))


@pytest.mark.parametrize("body", [
    "m = math\nm.isfinite = bool\nreturn 1",
    "del x.a\nreturn 1",
    "(m := math).pi = 0\nreturn 1",
], ids=["alias_store", "del_attr", "walrus_alias"])
def test_ar_g2_h1_attr_store_refused(body):
    codes = [p.split(":")[0] for p in check_helper(src(body), "f", ["x"])]
    assert "module_attr_write" in codes


class _O:
    def __init__(self, items):
        self.items = items


def test_ar_g2_1_xg_helpers_from_o_reads_item_extra():
    it = Item(name="h1", kind="helper", provenance="added", sentences=["S1"], derived_from=[],
              extra={"params": ["x"], "docstring": "d", "python": "def h1(x):\n    return x\n"})
    assert it.params == ["x"]
    hs = HelperSet.from_o(_O([it]))
    assert hs.call("h1", [3]) == 3
