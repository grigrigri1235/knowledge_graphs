"""helpers slice 1: check_helper shape and imports, HELPERS-1..43."""
from __future__ import annotations

import pytest

from v5 import helpers as H
from v5.helpers import check_helper


def ok(body: str) -> str:
    return "def f(x):\n    " + body.replace("\n", "\n    ") + "\n"


def run(src, name="f", params=("x",)):
    return check_helper(src, name, list(params))


def has(probs, code):
    return any(p.startswith(code + ":") for p in probs)


def codes(probs):
    return {p.split(":", 1)[0] for p in probs}


# ---- constants (skeleton-green) ----
def test_HELPERS_1_limits():
    assert (H.MAX_LINES, H.MAX_CHARS, H.MAX_NODES) == (80, 4000, 600)


def test_HELPERS_2_modules():
    assert H.ALLOWED_MODULES == ("datetime", "math")


def test_HELPERS_3_builtins():
    exp = set("abs all any bool dict divmod enumerate filter float int isinstance len list map max min range reversed round set sorted str sum tuple zip".split())
    assert H.ALLOWED_BUILTINS == frozenset(exp) and len(exp) == 25


def test_HELPERS_4_exceptions():
    exp = {"Exception", "ValueError", "TypeError", "KeyError", "IndexError", "AttributeError", "OverflowError", "ZeroDivisionError"}
    assert H.ALLOWED_EXCEPTIONS == frozenset(exp)
    assert "BaseException" not in H.ALLOWED_EXCEPTIONS and "RuntimeError" not in H.ALLOWED_EXCEPTIONS


def test_HELPERS_5_refused_names():
    exp = set("__import__ breakpoint builtins compile delattr dir eval exec exit getattr globals help id importlib input locals memoryview object open os print quit setattr subprocess super sys type vars".split())
    assert len(exp) == 28 and H.REFUSED_NAMES == frozenset(exp)


def test_HELPERS_6_refused_attrs():
    exp = set("choice choices ctime format format_map func_closure func_code func_globals getrandbits gmtime localtime monotonic mro now os perf_counter process_time randint random randrange shuffle sleep strftime_now subprocess sys time time_ns today uniform urandom utcnow with_traceback".split())
    assert len(exp) == 32 and H.REFUSED_ATTRS == frozenset(exp)


def test_HELPERS_7_prefixes():
    assert H.REFUSED_ATTR_PREFIXES == ("_", "co_", "f_", "gi_", "cr_", "ag_", "tb_")


# ---- good helpers ----
def test_HELPERS_8_simple():
    assert run("def f(x):\n    return x + 1") == []


def test_HELPERS_9_contract_example():
    src = ("from datetime import datetime\n\n\ndef hours_between(start, end):\n"
           "    a = datetime.fromisoformat(start)\n    b = datetime.fromisoformat(end)\n"
           "    return (b - a).total_seconds() / 3600\n")
    assert run(src, "hours_between", ["start", "end"]) == []


@pytest.mark.parametrize("id_,src", [
    ("a", '"""doc"""\ndef f(x):\n    return 1\n'),
    ("b", '"""doc"""\nimport math\n\ndef f(x):\n    return 1\n'),
    ("c", 'def f(x):\n    """doc"""\n    return 1\n'),
])
def test_HELPERS_10_docstrings(id_, src):
    assert run(src) == []


def test_HELPERS_11_zero_params():
    assert run("def f():\n    return 1", "f", []) == []


@pytest.mark.parametrize("imp", [
    "import math", "import datetime", "from math import floor", "from datetime import timedelta",
    "import math as m", "from datetime import date as d",
])
def test_HELPERS_12_import_forms(imp):
    assert run(imp + "\n\ndef f(x):\n    return 1\n") == []


def test_HELPERS_13_both_imports():
    assert run("import math\nimport datetime\n\ndef f(x):\n    return 1\n") == []


SYNTAX_BODIES = {
    "for_else": "for i in x:\n    pass\nelse:\n    pass\nreturn 1",
    "if": "if x:\n    return 1\nreturn 2",
    "try": "try:\n    y = 1\nexcept ValueError:\n    y = 2\nfinally:\n    z = 3\nreturn 1",
    "raise": "raise ValueError('x')",
    "assert": "assert x\nreturn 1",
    "match": "match x:\n    case 1:\n        return 1\n    case int():\n        return 2\n    case _:\n        return 3",
    "listcomp": "return [i for i in x]",
    "dictcomp": "return {i: 1 for i in x}",
    "setcomp": "return {i for i in x}",
    "genexp": "return sum(i for i in x)",
    "break": "for i in x:\n    break\nreturn 1",
    "continue": "for i in x:\n    continue\nreturn 1",
    "walrus": "if (y := 1):\n    return y\nreturn 0",
    "augassign": "y = 1\ny += 1\nreturn y",
    "return": "return 1",
}


@pytest.mark.parametrize("k", list(SYNTAX_BODIES))
def test_HELPERS_14_allowed_syntax(k):
    assert run(ok(SYNTAX_BODIES[k])) == []


def test_HELPERS_15_all_builtins():
    calls = ("abs(1)", "all(x)", "any(x)", "bool(x)", "dict(x)", "divmod(1, 2)", "enumerate(x)", "filter(None, x)",
             "float(1)", "int(1)", "isinstance(x, int)", "len(x)", "list(x)", "map(str, x)", "max(x)", "min(x)",
             "range(3)", "reversed(x)", "round(1.5)", "set(x)", "sorted(x)", "str(1)", "sum(x)", "tuple(x)", "zip(x, x)")
    body = "\n".join("v%d = %s" % (i, c) for i, c in enumerate(calls)) + "\nreturn 1"
    assert run(ok(body)) == []


def test_HELPERS_16_all_exceptions():
    names = sorted(["Exception", "ValueError", "TypeError", "KeyError", "IndexError", "AttributeError", "OverflowError", "ZeroDivisionError"])
    body = "".join("try:\n    pass\nexcept %s:\n    pass\n" % n for n in names) + "return 1"
    assert run(ok(body)) == []


@pytest.mark.parametrize("nm", ["Send_Email", "read_file"])
def test_HELPERS_17_tool_like_names(nm):
    assert run("def %s(x):\n    return 1\n" % nm, nm) == []


def test_HELPERS_18_no_registry():
    assert run("def abs(x):\n    return 1\n", "abs") == []


# ---- syntax and shape ----
def test_HELPERS_19_unparsable():
    p = run("def f(x:\n    return")
    assert len(p) == 1 and p[0].startswith("syntax:")


def test_HELPERS_20_unparsable_and_long():
    src = "def f(x:\n" + "    return\n" * 85
    p = run(src)
    assert has(p, "syntax") and has(p, "size_lines")
    assert not has(p, "size_nodes")
    assert codes(p) <= {"syntax", "size_lines", "size_chars"}


@pytest.mark.parametrize("src", [None, 123, b"def f(): pass"])
def test_HELPERS_21_non_text_src(src):
    p = check_helper(src, "f", ["x"])
    assert isinstance(p, list) and has(p, "syntax")


def test_HELPERS_22_top_level_assign():
    assert has(run("x = 1\ndef f(x):\n    return 1\n"), "top_level")


@pytest.mark.parametrize("src", [
    "print(1)\ndef f(x):\n    return 1\n",
    '"""doc"""\n"second"\ndef f(x):\n    return 1\n',
])
def test_HELPERS_23_top_level_expr(src):
    assert has(run(src), "top_level")


def test_HELPERS_24_no_function():
    assert has(run("import math\n"), "function")


def test_HELPERS_25_two_functions():
    assert has(run("def f(x):\n    return 1\n\ndef g(x):\n    return 1\n"), "function")


def test_HELPERS_26_wrong_name():
    assert has(run("def g(x):\n    return 1\n", "f"), "function")


@pytest.mark.parametrize("src,params", [
    ("def f(x, y):\n    return 1\n", ["x"]),
    ("def f(y):\n    return 1\n", ["x"]),
    ("def f(b, a):\n    return 1\n", ["a", "b"]),
])
def test_HELPERS_27_param_mismatch(src, params):
    assert has(run(src, "f", params), "params")


def test_HELPERS_28_default_arg():
    assert has(run("def f(x=1):\n    return 1\n"), "params")


@pytest.mark.parametrize("sig,params", [("*a", []), ("**k", []), ("*, x", ["x"]), ("x, /", ["x"])])
def test_HELPERS_29_special_args(sig, params):
    assert has(run("def f(%s):\n    return 1\n" % sig, "f", params), "params")


def test_HELPERS_30a_annotated_arg():
    assert has(run("def f(x: int):\n    return 1\n"), "params")


def test_HELPERS_30b_return_annotation():
    assert has(run("def f(x) -> int:\n    return 1\n"), "refused_syntax")


def test_HELPERS_31a_dup_params():
    assert has(run("def f(x):\n    return x\n", "f", ["x", "x"]), "params")


def test_HELPERS_31b_dup_def_args():
    p = run("def f(x, x):\n    return x\n", "f", ["x", "x"])
    assert has(p, "params") and not has(p, "syntax")


@pytest.mark.parametrize("params", [["1bad"], ["a b"]])
def test_HELPERS_32_bad_param_names(params):
    assert has(run("def f(x):\n    return 1\n", "f", params), "params")


# ---- imports ----
@pytest.mark.parametrize("mod", ["os", "sys", "random", "json", "re"])
def test_HELPERS_33_disallowed_modules(mod):
    assert has(run("import %s\n\ndef f(x):\n    return 1\n" % mod), "import")


@pytest.mark.parametrize("imp", ["import os.path", "import datetime.x", "from math.x import y"])
def test_HELPERS_34_dotted(imp):
    assert has(run(imp + "\n\ndef f(x):\n    return 1\n"), "import")


@pytest.mark.parametrize("imp", ["from . import x", "from .math import floor"])
def test_HELPERS_35_relative(imp):
    assert has(run(imp + "\n\ndef f(x):\n    return 1\n"), "import")


@pytest.mark.parametrize("imp", ["from math import *", "from datetime import *"])
def test_HELPERS_36_star(imp):
    assert has(run(imp + "\n\ndef f(x):\n    return 1\n"), "import")


def test_HELPERS_37_mixed_import():
    assert has(run("import math, os\n\ndef f(x):\n    return 1\n"), "import")


def test_HELPERS_38_from_sys_alias():
    assert has(run("from datetime import sys as s\n\ndef f(x):\n    return 1\n"), "import")


@pytest.mark.parametrize("imp", [
    "from math import getattr", "from datetime import now", "from datetime import _x", "from datetime import time",
])
def test_HELPERS_39_refused_from_names(imp):
    assert has(run(imp + "\n\ndef f(x):\n    return 1\n"), "import")


def test_HELPERS_40_datetime_class_ok():
    assert run("from datetime import datetime\n\ndef f(x):\n    return 1\n") == []


@pytest.mark.parametrize("imp", ["from datetime import os", "from math import subprocess"])
def test_HELPERS_41_from_module_names(imp):
    assert has(run(imp + "\n\ndef f(x):\n    return 1\n"), "import")


def test_HELPERS_42_import_after_function():
    p = run("def f(x):\n    return 1\nimport math\n")
    assert p and codes(p) <= {"import", "top_level"} and not has(p, "function")


def test_HELPERS_43_import_in_body():
    assert has(run("def f(x):\n    import math\n    return 1\n"), "refused_syntax")
