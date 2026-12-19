"""helpers slice 2: check_helper syntax, names, size, output, HELPERS-44..95."""
from __future__ import annotations

import ast
import re

import pytest

from v5 import helpers as H
from v5.helpers import check_helper


def ok(body: str) -> str:
    return "def f(x):\n    " + body.replace("\n", "\n    ") + "\n"


def imp(imports: str, body: str) -> str:
    return imports + "\n\n" + ok(body)


def run(src, name="f", params=("x",)):
    return check_helper(src, name, list(params))


def has(probs, code):
    return any(p.startswith(code + ":") for p in probs)


def count(probs, code):
    return sum(1 for p in probs if p.startswith(code + ":"))


CODES = {"syntax", "top_level", "function", "params", "import", "refused_syntax", "refused_name",
         "refused_attr", "module_attr_write", "unknown_name", "recursion", "size_lines",
         "size_chars", "size_nodes"}

B11 = "__import__ breakpoint builtins compile delattr dir eval exec exit getattr globals help id importlib input locals memoryview object open os print quit setattr subprocess super sys type vars".split()
B12 = "choice choices ctime format format_map func_closure func_code func_globals getrandbits gmtime localtime monotonic mro now os perf_counter process_time randint random randrange shuffle sleep strftime_now subprocess sys time time_ns today uniform urandom utcnow with_traceback".split()


# ---- refused syntax ----
def test_HELPERS_44_class():
    assert has(run(ok("class C: pass\nreturn 1")), "refused_syntax")


def test_HELPERS_45_global():
    assert has(run(ok("global g\nreturn 1")), "refused_syntax")


def test_HELPERS_46_nonlocal():
    assert has(run("def f(x):\n    nonlocal y\n    return 1\n"), "refused_syntax")


def test_HELPERS_47_lambda():
    assert has(run(ok("return lambda y: y")), "refused_syntax")


def test_HELPERS_48_nested_def():
    assert has(run(ok("def g(): pass\nreturn 1")), "refused_syntax")


def test_HELPERS_49_while():
    assert has(run(ok("while True: break\nreturn 1")), "refused_syntax")


def test_HELPERS_50_with():
    assert has(run(ok("with x: pass\nreturn 1")), "refused_syntax")


def test_HELPERS_51_async_def():
    assert has(run("async def f(x):\n    return 1\n"), "refused_syntax")


@pytest.mark.parametrize("body", [
    "async def f(x):\n    async for i in x:\n        pass\n    return 1\n",
    "async def f(x):\n    async with x:\n        pass\n    return 1\n",
    "async def f(x):\n    return await x\n",
], ids=["async_for", "async_with", "await"])
def test_HELPERS_52_async_inside(body):
    assert has(run(body), "refused_syntax")


@pytest.mark.parametrize("body", ["yield x", "yield from x"], ids=["yield", "yield_from"])
def test_HELPERS_53_yield(body):
    assert has(run(ok(body)), "refused_syntax")


def test_HELPERS_54_decorator():
    assert has(run("@d\ndef f(x):\n    return 1\n"), "refused_syntax")


def test_HELPERS_55_annotation():
    assert has(run(ok("y: int = 1\nreturn y")), "refused_syntax")


def test_HELPERS_56_del():
    assert has(run(ok("del x\nreturn 1")), "refused_syntax")


# ---- names and attributes ----
@pytest.mark.parametrize("n", B11)
def test_HELPERS_57_refused_name(n):
    assert has(run(ok(f"return {n}(x)")), "refused_name")


def test_HELPERS_58_refused_store():
    assert has(run(ok("type = 1\nreturn 1")), "refused_name")


@pytest.mark.parametrize("n", ["__name__", "__class__", "__foo__"])
def test_HELPERS_59_dunder(n):
    assert has(run(ok(f"return {n}")), "refused_name")


def test_HELPERS_60_half_dunder():
    p = run(ok("return __x"))
    assert not has(p, "refused_name")
    assert has(p, "unknown_name")


@pytest.mark.parametrize("a", ["_a", "__class__", "co_code", "f_back", "gi_frame", "cr_await", "ag_gen", "tb_next"])
def test_HELPERS_61_prefixes(a):
    assert has(run(ok(f"return x.{a}")), "refused_attr")


@pytest.mark.parametrize("a", B12)
def test_HELPERS_62_refused_attr(a):
    assert has(run(ok(f"return x.{a}")), "refused_attr")


@pytest.mark.parametrize("src", [
    imp("import datetime", "return datetime.now()"),
    imp("import datetime", "return datetime.datetime.utcnow()"),
    imp("import datetime", "return datetime.date.today()"),
    imp("import datetime as t", "return t.datetime.now()"),
], ids=["now", "utcnow", "today", "alias_now"])
def test_HELPERS_63_clock(src):
    assert has(run(src), "refused_attr")


def test_HELPERS_64_allowed_attrs():
    src = ("import math\nimport datetime\n\ndef f(x):\n    a = x.lower()\n    b = x.items()\n"
           "    c = math.floor(1.5)\n    d = datetime.timedelta(days=1)\n    return 1\n")
    assert run(src) == []


@pytest.mark.parametrize("a", ["fx", "cox", "tb"])
def test_HELPERS_65_lookalikes(a):
    assert run(ok(f"return x.{a}")) == []


@pytest.mark.parametrize("body", [
    "match x:\n    case a.format:\n        return 1\n    case _:\n        return 0",
    "match x:\n    case C(now=1):\n        return 1\n    case _:\n        return 0",
], ids=["value_pattern", "class_pattern"])
def test_HELPERS_66_match_attrs(body):
    assert has(run(ok(body)), "refused_attr")


def test_HELPERS_67_match_math_pi():
    src = imp("import math", "match x:\n    case math.pi:\n        return 1\n    case _:\n        return 0")
    assert run(src) == []


def test_HELPERS_68_math_write():
    assert has(run(imp("import math", "math.pi = 0\nreturn 1")), "module_attr_write")


def test_HELPERS_69_datetime_write():
    assert has(run(imp("import datetime", "datetime.datetime = x\nreturn 1")), "module_attr_write")


@pytest.mark.parametrize("src", [
    imp("import math as m", "m.pi = 0\nreturn 1"),
    imp("from datetime import datetime as d", "d.x = 1\nreturn 1"),
], ids=["module_alias", "from_alias"])
def test_HELPERS_70_alias_write(src):
    assert has(run(src), "module_attr_write")


def test_HELPERS_71_augassign_write():
    assert has(run(imp("import math", "math.pi += 1\nreturn 1")), "module_attr_write")


def test_HELPERS_72_del_module_attr():
    assert has(run(imp("import math", "del math.pi\nreturn 1")), "refused_syntax")


@pytest.mark.parametrize("body", ["x.a = 1\nreturn 1", "y = []\ny.a = 1\nreturn 1"], ids=["param", "local"])
def test_HELPERS_73_local_attr_write(body):
    assert not has(run(ok(body)), "module_attr_write")


# ---- unknown names, recursion ----
def test_HELPERS_74_unknown_name():
    p = run(ok("return zzz"))
    assert has(p, "unknown_name")
    assert any(q.startswith("unknown_name:") and "zzz" in q for q in p)


@pytest.mark.parametrize("call", ["bytes(1)", "chr(1)", "hash(1)", "next(x)", "iter(x)", "pow(1,2)",
                                  'ord("a")', "repr(x)", "slice(1)", "BaseException", "RuntimeError"])
def test_HELPERS_75_builtin_not_listed(call):
    assert has(run(ok(f"return {call}")), "unknown_name")


@pytest.mark.parametrize("body", [
    "y = 1\nreturn y",
    "for i in x:\n    pass\nreturn i",
    "return [j for j in x]",
    "try:\n    pass\nexcept Exception as e:\n    return e\nreturn 1",
    "if (w := 1):\n    return w\nreturn 0",
    "match x:\n    case [a, b]:\n        return a\n    case _:\n        return 0",
], ids=["assign", "for", "comprehension", "except_as", "walrus", "match_capture"])
def test_HELPERS_76_bound_names(body):
    assert run(ok(body)) == []


def test_HELPERS_77_read_before_bind():
    assert not has(run(ok("y = z\nz = 1\nreturn y")), "unknown_name")


def test_HELPERS_78_import_alias_read():
    assert run(imp("import math as m", "return m.floor(1)")) == []


def test_HELPERS_79_recursion_call():
    assert has(run(ok("return f(x-1)")), "recursion")


def test_HELPERS_80_recursion_value():
    assert has(run(ok("y = f\nreturn y")), "recursion")


def test_HELPERS_81_call_other_helper():
    assert has(run(ok("return g(x)")), "unknown_name")


# ---- size ----
def test_HELPERS_82_80_lines_ok():
    src = "def f(x):\n" + "    x = 1\n" * 78 + "    return x\n"
    assert len(src.splitlines()) == 80
    assert not has(run(src), "size_lines")


def test_HELPERS_83_81_lines():
    src = "def f(x):\n" + "    x = 1\n" * 79 + "    return x\n"
    assert len(src.splitlines()) == 81
    assert has(run(src), "size_lines")


def test_HELPERS_84_lone_cr_lines():
    src = "def f(x):\r" + "    x = 1\r" * 80 + "    return x"
    assert len(src.splitlines()) == 82
    assert has(run(src), "size_lines")


def _pad(n):
    base = "def f(x):\n    return x\n#"
    return base + "a" * (n - len(base))


def test_HELPERS_85_4000_chars_ok():
    src = _pad(4000)
    assert len(src) == 4000
    assert not has(run(src), "size_chars")


def test_HELPERS_86_4001_chars():
    src = _pad(4001)
    assert len(src) == 4001
    assert has(run(src), "size_chars")


def _list_src(n):
    return "def f(x):\n    return [" + ",".join(["1"] * n) + "]\n"


def test_HELPERS_87_700_nodes():
    p = run(_list_src(700))
    assert has(p, "size_nodes")
    assert not has(p, "size_chars") and not has(p, "size_lines")


def test_HELPERS_88_node_boundary():
    n600 = n601 = None
    for n in range(1, 700):
        c = len(list(ast.walk(ast.parse(_list_src(n)))))
        if c == 600:
            n600 = n
        if c == 601:
            n601 = n
    assert n600 is not None and n601 is not None
    assert run(_list_src(n600)) == []
    assert has(run(_list_src(n601)), "size_nodes")


def test_HELPERS_89_chars_with_syntax_error():
    src = "def f(x:\n#" + "a" * 4100
    p = run(src)
    assert has(p, "size_chars") and has(p, "syntax")
    assert not has(p, "size_nodes")


@pytest.mark.parametrize("body", [
    "for i in range(10**9):\n    pass\nreturn 1",
    "x = 2 ** 10000\nreturn x",
    "return 99999999999999999999",
], ids=["loop", "pow", "bigint"])
def test_HELPERS_90_no_cap(body):
    assert run(ok(body)) == []


# ---- output shape ----
def _bad_sources():
    srcs = [ok("class C: pass\nreturn 1"), ok("return lambda y: y"), ok("return zzz"),
            ok("return f(x)"), ok("return eval(x)"), ok("return x._a"), ok("return x.format"),
            imp("import math", "math.pi = 0\nreturn 1"), "import os\n\n" + ok("return eval(x)"),
            "def f(x:\n", "x = 1\n", "def f(x):\n" + "    x = 1\n" * 90 + "    return x\n",
            _list_src(700), _pad(4100)]
    srcs += [ok(f"return {n}(x)") for n in B11]
    return srcs


def test_HELPERS_91_entry_shape():
    pat = re.compile(r"^[a-z_]+: ")
    for src in _bad_sources():
        for p in run(src):
            assert isinstance(p, str) and pat.match(p), p
            assert p.split(":", 1)[0] in CODES, p


def test_HELPERS_92_source_order():
    p = run("import os\n\n" + ok("return eval(x)"))
    i = next(k for k, q in enumerate(p) if q.startswith("import:"))
    j = next(k for k, q in enumerate(p) if q.startswith("refused_name:"))
    assert i < j


@pytest.mark.parametrize("body", ["a = eval(x)\nb = eval(x)\nreturn a", "a = x.format\nb = x.format\nreturn a"],
                         ids=["eval", "format"])
def test_HELPERS_93_no_duplicates(body):
    p = run(ok(body))
    assert p and len(p) == len(set(p))


@pytest.mark.parametrize("name,params", [(None, ["x"]), ("", ["x"]), (123, ["x"]), ("f", None),
                                        ("f", ["x", 3]), ("f", "x")])
def test_HELPERS_94_never_raises(name, params):
    r = check_helper(ok("return x"), name, params)
    assert isinstance(r, list)


def test_HELPERS_95_nothing_runs():
    assert run("import math\n\ndef f(x):\n    return 1/0\n") == []
