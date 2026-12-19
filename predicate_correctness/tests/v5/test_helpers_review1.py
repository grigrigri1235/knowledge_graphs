"""helpers review-1 additions (HELPERS-154..168)."""
import math
from types import SimpleNamespace

import pytest

from v5.helpers import HelperError, HelperSet, check_helper

ORIG_ISFINITE = math.isfinite
ORIG_PI = math.pi


def src(body, header="import math\n\n\n"):
    return header + "def f(x):\n" + "".join("    " + l + "\n" for l in body.split("\n"))


def codes(problems):
    return [p.split(":")[0] for p in problems]


@pytest.mark.parametrize("cid,body", [
    (154, "m = math\nm.isfinite = bool\nreturn 1"),
    (155, "[math][0].pi = 0\nreturn 1"),
    (156, "(m := math).pi = 0\nreturn 1"),
    (157, "for m in [math]:\n    m.pi = 0\nreturn 1"),
    (158, "x.a += 1\nreturn 1"),
    (159, "del x.a\nreturn 1"),
    (160, "y = [1]\ny.a = 1\nreturn 1"),
])
def test_HELPERS_154_160_attr_write(cid, body):
    assert "module_attr_write" in codes(check_helper(src(body), "f", ["x"]))


def test_HELPERS_161_no_module_mutation():
    bodies = ["m = math\nm.isfinite = bool\nreturn 1", "[math][0].pi = 0\nreturn 1",
              "(m := math).pi = 0\nreturn 1", "for m in [math]:\n    m.pi = 0\nreturn 1"]
    items = [{"name": f"f{i}", "params": ["x"],
              "python": src(b, ).replace("def f(", f"def f{i}(")} for i, b in enumerate(bodies)]
    h = HelperSet.from_items(items)
    for i in range(len(bodies)):
        assert f"f{i}" in h.problems()
        with pytest.raises(HelperError):
            h.call(f"f{i}", [1.0])
    assert math.isfinite is ORIG_ISFINITE
    assert math.pi == ORIG_PI


GOOD = "def f(a):\n    return a\n"
BAD_ITEMS = {
    "int_params": {"name": "f", "params": 5, "python": GOOD},
    "str_params": {"name": "f", "params": "ab", "python": "def f(a, b):\n    return a\n"},
    "list_name": {"name": ["f"], "params": ["a"], "python": GOOD},
}


def _name(item):
    return item["name"]


def _check(h, item):
    # no contract code for these: only non-empty problems
    assert h.problems(), item
    assert any(v for v in h.problems().values())
    key = next(iter(h.problems()))
    with pytest.raises(HelperError):
        h.call(key, [1])


@pytest.mark.parametrize("k", list(BAD_ITEMS))
def test_HELPERS_162_164_from_items(k):
    item = BAD_ITEMS[k]
    h = HelperSet.from_items([item])
    _check(h, item)


@pytest.mark.parametrize("k", list(BAD_ITEMS))
def test_HELPERS_165_from_o(k):
    i = BAD_ITEMS[k]
    o = SimpleNamespace(items=[SimpleNamespace(kind="helper", name=i["name"],
                                               params=i["params"], python=i["python"], docstring="")])
    h = HelperSet.from_o(o)
    _check(h, i)


@pytest.mark.parametrize("cid,alias", [(166, "eval"), (167, "__builtins__")])
def test_HELPERS_166_167_refused_alias(cid, alias):
    s = f"import math as {alias}\n\n\ndef f(x):\n    return x\n"
    assert "refused_name" in codes(check_helper(s, "f", ["x"]))


def test_HELPERS_168_unhashable_name():
    h = HelperSet.from_items([{"name": "f", "params": ["a"], "python": GOOD}])
    with pytest.raises(HelperError):
        h.call(["f"], [1])
