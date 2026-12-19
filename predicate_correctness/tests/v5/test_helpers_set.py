"""helpers slice 3: HelperSet (HELPERS-96..153). Public interface only."""
import math
import threading
from types import SimpleNamespace

import pytest

from v5.helpers import HelperError, HelperSet

KINDS = {"none_arg", "raised", "non_plain", "non_finite", "unknown", "arg_count", "not_runnable"}


def it(name, params, body, header=""):
    src = header + f"def {name}({', '.join(params)}):\n" + "".join(
        "    " + ln + "\n" for ln in body.split("\n"))
    return {"name": name, "params": list(params), "python": src}


def hs(*items):
    return HelperSet.from_items(list(items))


def one(params, body, header="", name="f"):
    return hs(it(name, params, body, header))


def fh(name, params, python):
    return SimpleNamespace(kind="helper", name=name, params=params, python=python, docstring="")


def fake_o(*items):
    return SimpleNamespace(items=list(items))


def err(h, name, args, kind=None):
    with pytest.raises(HelperError) as ei:
        h.call(name, args)
    if kind:
        assert ei.value.kind == kind
    assert ei.value.kind in KINDS
    return ei.value


# ---- Building and inspection
def test_HELPERS_96_empty():
    h = HelperSet.from_items([])
    assert h.names() == [] and h.problems() == {} and h.has("x") is False


def test_HELPERS_97_two_good():
    h = hs(it("a", ["x"], "return x"), it("b", ["x"], "return x"))
    assert h.names() == ["a", "b"] and h.has("a") and not h.has("c") and h.problems() == {}


def test_HELPERS_98_params_tuple():
    h = hs(it("a", ["x", "y"], "return x"))
    assert h.params("a") == ("x", "y") and isinstance(h.params("a"), tuple)


def test_HELPERS_99_params_unknown():
    with pytest.raises(KeyError):
        hs().params("nope")


BAD_OS = it("bad", ["x"], "return 1", "import os\n\n")


def test_HELPERS_100_good_and_bad():
    h = hs(it("good", ["x"], "return x"), BAD_OS)
    assert h.names() == ["good", "bad"] and h.has("bad")
    p = h.problems()
    assert list(p) == ["bad"] and any(s.startswith("import:") for s in p["bad"])


def test_HELPERS_101_call_failed():
    err(hs(BAD_OS), "bad", [1], "not_runnable")


def test_HELPERS_102_never_raises():
    items = [
        {"name": "w", "params": ["x"], "python": "def other(x):\n    return 1\n"},
        {"name": "s", "params": ["x"], "python": "def s(x:\n    return"},
        {"name": "p", "params": ["x"], "python": "def p(y):\n    return 1\n"},
    ]
    h = HelperSet.from_items(items)
    assert h.names() == ["w", "s", "p"] and set(h.problems()) == {"w", "s", "p"}


def test_HELPERS_103_from_o_skips_non_helpers():
    o = fake_o(fh("a", ["x"], "def a(x):\n    return x + 1\n"),
               SimpleNamespace(kind="tool", name="t"),
               fh("b", ["x", "y"], "def b(x, y):\n    return x * y\n"),
               SimpleNamespace(kind="fact", name="q"))
    h = HelperSet.from_o(o)
    assert h.names() == ["a", "b"] and not h.has("t")
    assert h.params("b") == ("x", "y")
    assert h.call("a", [1]) == 2 and h.call("b", [2, 3]) == 6


@pytest.mark.parametrize("o", [fake_o(), fake_o(SimpleNamespace(kind="tool", name="t"))],
                         ids=["empty", "tool_only"])
def test_HELPERS_104_from_o_none(o):
    h = HelperSet.from_o(o)
    assert h.names() == [] and h.problems() == {}


def test_HELPERS_105_immutable():
    h = hs(it("good", ["x"], "return x"), BAD_OS)
    h.names().append("zzz")
    h.problems()["zzz"] = []
    h.problems()["bad"].append("x: y")
    assert h.names() == ["good", "bad"]
    assert list(h.problems()) == ["bad"]
    assert "x: y" not in h.problems()["bad"]


def test_HELPERS_106_duplicate_names():
    h = hs(it("a", ["x"], "return 1"), it("a", ["x"], "return 2"))
    assert h.has("a") and h.call("a", [1]) in (1, 2)


# ---- Calling: results
def test_HELPERS_107_add():
    assert one(["x"], "return x + 1").call("f", [2]) == 3


def test_HELPERS_108_two_params():
    assert one(["a", "b"], "return a * b", name="m").call("m", [3, 4]) == 12


def test_HELPERS_109_zero_params():
    assert one([], "return 7", name="z").call("z", []) == 7


def test_HELPERS_110_hours_between():
    h = one(["start", "end"],
            "a = datetime.fromisoformat(start)\nb = datetime.fromisoformat(end)\n"
            "return (b - a).total_seconds() / 3600",
            "from datetime import datetime\n\n", name="hours_between")
    assert h.call("hours_between", ["2026-01-01T00:00:00", "2026-01-01T03:00:00"]) == 3.0


def test_HELPERS_111_math():
    assert one(["x"], "return math.floor(x)", "import math\n\n").call("f", [2.7]) == 2


def test_HELPERS_112_timedelta():
    h = one(["x"], "return (datetime.fromisoformat(x) + timedelta(days=1)).date().isoformat()",
            "from datetime import timedelta, datetime\n\n")
    assert h.call("f", ["2026-01-01T00:00:00"]) == "2026-01-02"


def test_HELPERS_113_alias():
    assert one(["x"], "return m.sqrt(x)", "import math as m\n\n").call("f", [9]) == 3.0


@pytest.mark.parametrize("lit", ["None", "True", "1", "1.5", '"s"', '[1, "a", None]',
                                 '{"k": [1, {"j": 2.5}]}'])
def test_HELPERS_114_return_types(lit):
    assert one(["x"], f"return {lit}").call("f", [1]) == eval(lit)


def test_HELPERS_115_bool_stays_bool():
    assert one(["x"], "return True").call("f", [1]) is True


def test_HELPERS_116_try():
    h = one(["x"], "try:\n    return int(x)\nexcept ValueError:\n    return -1")
    assert h.call("f", ["abc"]) == -1


def test_HELPERS_117_raise_caught():
    h = one(["x"], "try:\n    raise ValueError('a')\nexcept ValueError:\n    return 5")
    assert h.call("f", [1]) == 5


@pytest.mark.parametrize("body,arg,want", [
    ("for i in x:\n    if i > 1:\n        break\nelse:\n    return 0\nreturn i", [1, 2, 3], 2),
    ("match x:\n    case 1:\n        return 'one'\n    case _:\n        return 'other'", 1, "one"),
    ("return [i * 2 for i in x]", [1, 2], [2, 4]),
    ("if (n := len(x)) > 1:\n    return n\nreturn 0", [1, 2], 2),
    ("assert x\nreturn 1", 1, 1),
    ("return sorted(x)", [3, 1, 2], [1, 2, 3]),
    ("return sum(x)", [1, 2, 3], 6),
    ("return list(divmod(x, 3))", 7, [2, 1]),
    ("return round(x)", 2.6, 3),
], ids=["for_else", "match", "comp", "walrus", "assert", "sorted", "sum", "divmod", "round"])
def test_HELPERS_118_constructs(body, arg, want):
    assert one(["x"], body).call("f", [arg]) == want


def test_HELPERS_119_same_results():
    a = one(["x"], "return x + 1")
    b = one(["x"], "return x + 1")
    assert a.call("f", [4]) == b.call("f", [4]) == 5


def test_HELPERS_120_threads():
    h = one(["x"], "return x + 1")
    out, errs = {}, []

    def run(i):
        try:
            out[i] = h.call("f", [i])
        except Exception as e:  # noqa
            errs.append(e)

    ts = [threading.Thread(target=run, args=(i,)) for i in range(8)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert not errs and out == {i: i + 1 for i in range(8)}


def test_HELPERS_121_repeat():
    h = one(["x"], "acc = []\nfor i in range(x):\n    acc.append(i)\nreturn len(acc)")
    assert h.call("f", [3]) == 3 and h.call("f", [3]) == 3


# ---- Calling: failures
def test_HELPERS_123_unknown():
    err(one(["x"], "return x"), "nope", [1], "unknown")


@pytest.mark.parametrize("args", [[], [1, 2]], ids=["few", "many"])
def test_HELPERS_124_arg_count(args):
    err(one(["x"], "return x"), "f", args, "arg_count")


def test_HELPERS_125_tuple_args():
    assert one(["x"], "return x + 1").call("f", (2,)) == 3


def test_HELPERS_126_is_typeerror():
    with pytest.raises(TypeError):
        one(["x"], "return x").call("nope", [1])
    assert issubclass(HelperError, TypeError)


def test_HELPERS_127_none_arg():
    err(one(["x"], "return 1"), "f", [None], "none_arg")
    err(one(["x", "y"], "return 1"), "f", [1, None], "none_arg")


def test_HELPERS_128_nested_none():
    h = one(["x"], "return len(x)")
    assert h.call("f", [[1, None]]) == 2
    assert h.call("f", [{"a": None}]) == 1


def test_HELPERS_129_raised():
    e = err(one(["x"], "raise ValueError('boom')"), "f", [1], "raised")
    assert "ValueError" in str(e) and "boom" in str(e)


@pytest.mark.parametrize("body,arg,tname", [
    ("return 1 / 0", 1, "ZeroDivisionError"),
    ("return x[5]", [1], "IndexError"),
    ("return {}['k']", 1, "KeyError"),
    ("return int('a')", 1, "ValueError"),
    ("return 'a' + 1", 1, "TypeError"),
])
def test_HELPERS_130_runtime_errors(body, arg, tname):
    e = err(one(["x"], body), "f", [arg], "raised")
    assert tname in str(e)


@pytest.mark.parametrize("body", ["raise Exception('e')", "raise KeyError('k')", "assert False"])
def test_HELPERS_131_explicit(body):
    err(one(["x"], body), "f", [1], "raised")


def test_HELPERS_132_imports_run():
    h = hs({"name": "f", "params": ["x"], "python": (
        "import datetime as dt\nimport math\nfrom math import floor as fl\n"
        "from datetime import timedelta\n\ndef f(x):\n"
        "    return fl(x) + math.ceil(x) + dt.date(2026, 1, 1).toordinal() * 0 + timedelta(days=2).days\n")})
    assert h.call("f", [1.5]) == 5


class BoomExit:
    def __len__(self):
        raise SystemExit(3)


class BoomKbd:
    def __len__(self):
        raise KeyboardInterrupt()


@pytest.mark.parametrize("cls,exc", [(BoomExit, SystemExit), (BoomKbd, KeyboardInterrupt)])
def test_HELPERS_133_escape(cls, exc):
    h = one(["x"], "return len(x)")
    with pytest.raises(exc):
        h.call("f", [cls()])


@pytest.mark.parametrize("body,header", [
    ("return (1, 2)", ""), ("return {1}", ""), ("return 'a'.encode()", ""),
    ("return datetime.datetime(2026, 1, 1)", "import datetime\n\n"),
    ("return abs", ""), ("return range(3)", ""), ("return {1: 'a'}", ""),
], ids=["tuple", "set", "bytes", "datetime", "function", "range", "int_key"])
def test_HELPERS_134_non_plain(body, header):
    err(one(["x"], body, header), "f", [1], "non_plain")


@pytest.mark.parametrize("body", ["return [1, (2,)]", "return {'a': {1}}", "return {'a': {1: 'b'}}"])
def test_HELPERS_135_nested_non_plain(body):
    err(one(["x"], body), "f", [1], "non_plain")


@pytest.mark.parametrize("body", [
    "return float('nan')", "return math.nan", "return [1, float('nan')]",
    "return {'a': {'b': [math.inf]}}", "return -math.inf", "return 1e999",
])
def test_HELPERS_136_non_finite(body):
    err(one(["x"], body, "import math\n\n"), "f", [1], "non_finite")


@pytest.mark.parametrize("lit", ["1.7e308", "0.0", "-0.0"])
def test_HELPERS_137_finite(lit):
    assert one(["x"], f"return {lit}").call("f", [1]) == eval(lit)


def test_HELPERS_138_order():
    e = err(one(["x"], "return [float('nan'), (1,)]"), "f", [1])
    assert e.kind in {"non_plain", "non_finite"}


def test_HELPERS_139_kinds():
    h = hs(it("f", ["x"], "return 1"), it("g", ["x"], "return 1 / 0"), BAD_OS)
    for name, args in [("f", [None]), ("g", [1]), ("nope", [1]), ("f", []), ("bad", [1])]:
        err(h, name, args)


def test_HELPERS_140_default_error():  # skeleton-green
    e = HelperError()
    assert e.kind == "raised" and str(e) == ""
    assert HelperError("m", "unknown").kind == "unknown"


# ---- Isolation
def test_HELPERS_141_list_arg():
    l = [1]
    assert one(["x"], "x.append(9)\nreturn len(x)").call("f", [l]) == 2
    assert l == [1]


def test_HELPERS_142_nested_dict():
    d = {"a": {"b": 1}}
    one(["x"], "x['a']['b'] = 2\nreturn 1").call("f", [d])
    assert d == {"a": {"b": 1}}


def test_HELPERS_143_returns_copy():
    l = [1, 2]
    r = one(["x"], "return x").call("f", [l])
    assert r == l and r is not l


def test_HELPERS_144_same_list_twice():
    l = [1]
    one(["a", "b"], "a.append(2)\nreturn len(b)").call("f", [l, l])
    assert l == [1]


@pytest.mark.parametrize("make", [threading.Lock, lambda: (i for i in [1])], ids=["lock", "gen"])
def test_HELPERS_145_uncopyable(make):
    h = one(["x"], "return 1")
    try:
        h.call("f", [make()])
    except HelperError as e:
        assert e.kind in KINDS
    except NotImplementedError:
        raise


@pytest.mark.parametrize("body,code", [
    ("return open('/etc/passwd').read()", "refused_name:"),
    ("return x.__class__", "refused_attr:"),
])
def test_HELPERS_146_escape_tries(body, code):
    h = one(["x"], body)
    assert any(s.startswith(code) for s in h.problems()["f"])
    err(h, "f", [1], "not_runnable")


def test_HELPERS_147_limited_builtins():
    h = one(["x"], "return bytes(1)")
    assert any(s.startswith("unknown_name:") for s in h.problems()["f"])
    err(h, "f", [1], "not_runnable")
    ok = one(["x"], "return len(str(int(x)))")
    assert ok.call("f", [12]) == 2


def test_HELPERS_148_import_os():
    h = one(["x"], "return 1", "import os\n\n")
    assert "f" in h.problems()
    err(h, "f", [1], "not_runnable")


# ---- Extra inputs
def test_HELPERS_149_from_o_failed():
    o = fake_o(fh("good", ["x"], "def good(x):\n    return x + 1\n"),
               fh("bad", ["x"], "import os\n\ndef bad(x):\n    return 1\n"))
    h = HelperSet.from_o(o)
    assert h.names() == ["good", "bad"]
    p = h.problems()
    assert list(p) == ["bad"] and any(s.startswith("import:") for s in p["bad"])
    err(h, "bad", [1], "not_runnable")
    assert h.call("good", [1]) == 2


def test_HELPERS_150_extra_fallback():
    from v5.ontology import Item
    item = Item(name="a", kind="helper", provenance="p", sentences=[], derived_from=[],
                extra={"params": ["x"], "python": "def a(x):\n    return x + 1\n"})
    h = HelperSet.from_o(SimpleNamespace(items=[item]))
    assert h.names() == ["a"] and h.params("a") == ("x",) and h.call("a", [1]) == 2


def test_HELPERS_151_extra_keys_ignored():
    d = it("f", ["x"], "return x + 1")
    d.update(kind="helper", docstring="d", sentences=[])
    assert HelperSet.from_items([d]).call("f", [1]) == 2


def test_HELPERS_152_no_python():
    h = HelperSet.from_items([{"name": "m", "params": ["x"]}])
    with pytest.raises(HelperError) as ei:
        h.call("m", [1])
    assert ei.value.kind in {"not_runnable", "unknown"}


def test_HELPERS_153_generator_input():
    h = HelperSet.from_items(d for d in [it("f", ["x"], "return x + 1")])
    assert h.names() == ["f"] and h.call("f", [1]) == 2
