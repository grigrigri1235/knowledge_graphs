# Cases: helpers (G2)

Public interface only: `check_helper`, `HelperSet` (`from_items`, `from_o`, `names`, `has`, `params`, `problems`, `call`), `HelperError.kind`, the constants.
Notation: `ok(body)` = a source `def f(x):\n    <body>` with name `f`, params `["x"]`. "problems" = list returned by `check_helper`. A code check means: some entry starts with `"<code>:"`. "only" means the list has exactly one entry with that code. No case is `XG`. `from_o` cases use a fake `o` per the lead seam rule (brief "Seam rule for helpers.from_o"), never a real `O`. No test builds a `HelperSet` from a helper that would loop for long, and no test calls one. Cases tagged `skeleton-green` test values the skeleton already defines; they pass on the skeleton by design (exempt from the fail-on-skeleton rule).

## Slice 1: static check, shape and imports (`check_helper`), HELPERS-1..43 (suggested file `test_helpers_check_shape.py`)

### Constants
| id | input | expected | source |
|---|---|---|---|
| HELPERS-1 | read `MAX_LINES, MAX_CHARS, MAX_NODES` | 80, 4000, 600 (`skeleton-green`) | B15, F4.119 |
| HELPERS-2 | read `ALLOWED_MODULES` | `("datetime","math")` (`skeleton-green`) | B4, F6.20 |
| HELPERS-3 | read `ALLOWED_BUILTINS` | frozenset of exactly the 25 names in B13 (`skeleton-green`) | B13, F4.118 |
| HELPERS-4 | read `ALLOWED_EXCEPTIONS` | frozenset of exactly the 8 names; `"BaseException"` and `"RuntimeError"` not in it (`skeleton-green`) | B13, F4.118 |
| HELPERS-5 | read `REFUSED_NAMES` | frozenset equal to the 28 names in B11 (`skeleton-green`) (`__import__ breakpoint builtins compile delattr dir eval exec exit getattr globals help id importlib input locals memoryview object open os print quit setattr subprocess super sys type vars`) | B11, F4.114 |
| HELPERS-6 | read `REFUSED_ATTRS` | frozenset equal to the exact 32-name list in B12 (`skeleton-green`) (`choice choices ctime format format_map func_closure func_code func_globals getrandbits gmtime localtime monotonic mro now os perf_counter process_time randint random randrange shuffle sleep strftime_now subprocess sys time time_ns today uniform urandom utcnow with_traceback`) | B12, F4.115 |
| HELPERS-7 | read `REFUSED_ATTR_PREFIXES` | `("_","co_","f_","gi_","cr_","ag_","tb_")` (`skeleton-green`) | B12, F4.115 |

### Good helpers
| id | input | expected | source |
|---|---|---|---|
| HELPERS-8 | `def f(x):\n    return x + 1` | `[]` | B2, F4.109 |
| HELPERS-9 | the contract example `hours_between(start, end)` with `from datetime import datetime`, a blank-line gap, name `hours_between`, params `["start","end"]` | `[]` | Files, B4 |
| HELPERS-10 | (a) leading docstring then def; (b) leading docstring, then `import math`, then def; (c) a docstring as the first statement inside the def body | `[]` each | B2 |
| HELPERS-11 | zero params: `def f():\n    return 1`, params `[]` | `[]` | B3 |
| HELPERS-12 | each import form alone before def: `import math`, `import datetime`, `from math import floor`, `from datetime import timedelta`, `import math as m`, `from datetime import date as d`; body uses nothing else, returns 1 | `[]` each | B4 |
| HELPERS-13 | both `import math` and `import datetime` above one def | `[]` | B4 |
| HELPERS-14 | every allowed syntax in a body: `for … else`, `if`, `try/except/finally`, `raise ValueError("x")`, `assert x`, `match x:` with `case 1:`/`case int():`/`case _:`, list/dict/set comprehension, generator expression, `break`, `continue`, walrus, augmented assign, `return` (one case per construct) | `[]` each | B8, F4.122 |
| HELPERS-15 | body calls every allowed builtin once (`abs(1)`, `len(x)`, `sorted(x)`, `isinstance(x, int)`, ...) | `[]` | B13, F4.118 |
| HELPERS-16 | body uses each of the 8 allowed exception names in `except` clauses | `[]` | B13, F4.118 |
| HELPERS-17 | helper name is a tool-like or upper-case name (`Send_Email`, `read_file`) with matching def | `[]` | B17, F4.128 |
| HELPERS-18 | the same `ok` source checked against a name that is "already in O" (nothing to pass: only name matters); `check_helper` never consults a registry: name `abs` with `def abs(x): return 1` | `[]` | B17, F4.128 |

### Syntax and shape
| id | input | expected | source |
|---|---|---|---|
| HELPERS-19 | `def f(x:\n    return` (unparsable) | exactly one problem, starts `syntax:` | B1, F4.109 |
| HELPERS-20 | unparsable AND over 80 lines | `syntax` and `size_lines` both present; no `size_nodes`, no other code (B1: no other check, except lines/chars per B15) | B1, B15 |
| HELPERS-21 | `src=None`, `src=123`, `src=b"def f(): pass"` | returns a list with a `syntax` problem; does not raise | B18 |
| HELPERS-22 | top level has a statement `x = 1` before the def | has `top_level:` | B2 |
| HELPERS-23 | top level has an expression `print` call or a second string literal after the docstring | has `top_level:` | B2 |
| HELPERS-24 | source with no function (only `import math`) | has `function:` | B2 |
| HELPERS-25 | two functions `f` and `g` at top level | has `function:` | B2 |
| HELPERS-26 | def named `g` while `name="f"` | has `function:` | B3 |
| HELPERS-27 | def args differ from params: `def f(x, y)` with params `["x"]`; `def f(y)` with `["x"]`; order swapped `def f(b, a)` with `["a","b"]` | has `params:` each | B3 |
| HELPERS-28 | default arg `def f(x=1)` | has `params:` | B3 |
| HELPERS-29 | `def f(*a)`, `def f(**k)`, `def f(*, x)`, `def f(x, /)` | has `params:` each | B3 |
| HELPERS-30 | annotated arg `def f(x: int)`; return annotation `def f(x) -> int` | has `params:` (arg) / has `refused_syntax:` (return annotation) | B3, B7 |
| HELPERS-31 | duplicate names in `params`: (a) source `def f(x):\n    return x`, params `["x","x"]`; (b) source `def f(x, x):\n    return x` (ast.parse accepts it; only compile rejects it), params `["x","x"]` | has `params:` each; (b) has no `syntax:` entry | B3 |
| HELPERS-32 | params `["1bad"]` or `["a b"]` with source `def f(x)` | has `params:` | B3 |

### Imports
| id | input | expected | source |
|---|---|---|---|
| HELPERS-33 | `import os`; `import sys`; `import random`; `import json`; `import re` | has `import:` each | B4, F6.20, F4.110 |
| HELPERS-34 | `import os.path`; `import datetime.x`; `from math.x import y` (dotted) | has `import:` each | B4 |
| HELPERS-35 | `from . import x`; `from .math import floor` (relative) | has `import:` | B4 |
| HELPERS-36 | `from math import *`; `from datetime import *` | has `import:` | B4 |
| HELPERS-37 | `import math, os` (one allowed, one not) | has `import:` | B4 |
| HELPERS-38 | `from datetime import sys as s` | has `import:` | B5, F4.117 |
| HELPERS-39 | `from math import getattr`; `from datetime import now`; `from datetime import _x`; `from datetime import time` (a module-like name? `time` is a refused attr) | has `import:` each | B5, F4.110 |
| HELPERS-40 | `from datetime import datetime` (a class, not refused) | `[]` | B5 |
| HELPERS-41 | `from datetime import os`; `from math import subprocess` | has `import:` | B5 |
| HELPERS-42 | import placed after the function: `def f(x):\n    return 1\nimport math` | list not empty; every entry's code is `import` or `top_level`; no `function:` entry (exactly one def exists). Contract leaves the code open between B2 and B4; both block | B2, B4 |
| HELPERS-43 | import inside the function body, even `import math` | has `refused_syntax:` | B6 |

## Slice 2: static check, syntax, names, size, output (`check_helper`), HELPERS-44..95 (suggested file `test_helpers_check_body.py`)

### Refused syntax
| id | input | expected | source |
|---|---|---|---|
| HELPERS-44 | body contains `class C: pass` | has `refused_syntax:` | B7, F4.112 |
| HELPERS-45 | `global g` | has `refused_syntax:` | B7 |
| HELPERS-46 | `nonlocal y` as a statement in the helper body (`def f(x):\n    nonlocal y\n    return 1`; ast.parse accepts it) | has `refused_syntax:` | B7 |
| HELPERS-47 | `lambda y: y` | has `refused_syntax:` | B7 |
| HELPERS-48 | nested `def g(): pass` in body | has `refused_syntax:` | B7 |
| HELPERS-49 | `while True: break` | has `refused_syntax:` | B7 |
| HELPERS-50 | `with x: pass` | has `refused_syntax:` | B7 |
| HELPERS-51 | `async def f(x)` as the helper | has `refused_syntax:` | B7 |
| HELPERS-52 | `async for`, `async with`, `await` inside an `async def` helper | has `refused_syntax:` each | B7 |
| HELPERS-53 | `yield x`; `yield from x` | has `refused_syntax:` each | B7 |
| HELPERS-54 | decorated function `@d\ndef f(x)` | has `refused_syntax:` | B7 |
| HELPERS-55 | `y: int = 1` in body | has `refused_syntax:` | B7 |
| HELPERS-56 | `del x` | has `refused_syntax:` | B7 |

### Names and attributes
| id | input | expected | source |
|---|---|---|---|
| HELPERS-57 | every name in B11 used as a call or value in the body (one case per name, e.g. `open(x)`, `eval(x)`, `type(x)`, `id(x)`, `print(x)`, `getattr(x,"a")`) | has `refused_name:` each | B11, F4.114 |
| HELPERS-58 | a refused name used as a store target: `type = 1` | has `refused_name:` | B11 |
| HELPERS-59 | dunder names: `__name__`, `__class__`, `__foo__` | has `refused_name:` each | B11 |
| HELPERS-60 | name that starts with `__` but does not end with it (`__x`) | not `refused_name` (an unknown_name instead) | B11 |
| HELPERS-61 | attribute with each prefix: `x._a`, `x.__class__`, `x.co_code`, `x.f_back`, `x.gi_frame`, `x.cr_await`, `x.ag_gen`, `x.tb_next` | has `refused_attr:` each | B12, F4.115 |
| HELPERS-62 | each exact refused attribute (all 32 in B12), e.g. `x.format("a")`, `x.now()`, `x.time`, `x.today()`, `x.random()`, `x.mro()`; one case per name | has `refused_attr:` each | B12, F4.111, F4.115 |
| HELPERS-63 | each with `import datetime`: `datetime.now()`; `datetime.datetime.utcnow()`; `datetime.date.today()`; and with `import datetime as t`: `t.datetime.now()` | has `refused_attr:` each (no clock) | F4.111, B12 |
| HELPERS-64 | `import math\nimport datetime\n\ndef f(x):\n    a = x.lower()\n    b = x.items()\n    c = math.floor(1.5)\n    d = datetime.timedelta(days=1)\n    return 1` | `[]` | B12, B13 |
| HELPERS-65 | prefix lookalikes that are not prefixes: `return x.fx`, `return x.cox`, `return x.tb` (no underscore) | `[]` each | B12 |
| HELPERS-66 | match value pattern `case a.format:`; class pattern `case C(now=1):` (the class name `C` unknown too) | has `refused_attr:` | B9, F4.113 |
| HELPERS-67 | `import math` then body `match x:\n        case math.pi:\n            return 1\n        case _:\n            return 0` | `[]` | B9 |
| HELPERS-68 | `import math` then `math.pi = 0` | has `module_attr_write:` | B10, F4.116 |
| HELPERS-69 | `import datetime` then `datetime.datetime = x` | has `module_attr_write:` | B10 |
| HELPERS-70 | alias `import math as m` then `m.pi = 0`; and `from datetime import datetime as d` then `d.x = 1` | has `module_attr_write:` | B10 |
| HELPERS-71 | `math.pi += 1` | has `module_attr_write:` | B10 |
| HELPERS-72 | `import math` then `del math.pi` | has `refused_syntax:` (no assertion on `module_attr_write`) | B7, B10 |
| HELPERS-73 | attribute write on a parameter or local, `x.a = 1`, `y = []; y.a = 1` | `module_attr_write` (changed per D-HELPERS-73 ruling, 2026-12-19) | B10 |

### Unknown names, recursion
| id | input | expected | source |
|---|---|---|---|
| HELPERS-74 | body reads undefined `zzz` | has `unknown_name:` and detail mentions `zzz` | B13, F4.118 |
| HELPERS-75 | body uses a builtin not in the list: `bytes(1)`, `chr(1)`, `hash(1)`, `next(x)`, `iter(x)`, `pow(1,2)`, `ord("a")`, `repr(x)`, `slice(1)`, `BaseException`, `RuntimeError` | has `unknown_name:` each | B13 |
| HELPERS-76 | names bound by assignment, for target, comprehension variable, `except ... as e`, walrus, match capture, then read | `[]` for each | B13 |
| HELPERS-77 | read before bind (flat check): `y = z\nz = 1` | no `unknown_name` | B13 |
| HELPERS-78 | import alias read: `import math as m` then `m.floor(1)` | `[]` | B13 |
| HELPERS-79 | helper calls itself `return f(x-1)` | has `recursion:` | B14, F4.127 |
| HELPERS-80 | helper reads its own name as a bare value `y = f` | has `recursion:` | B14 |
| HELPERS-81 | a param or local that shares a name with nothing special, but a call to another helper name `g(x)` | has `unknown_name:` (helpers cannot call helpers) | B13 |

### Size
| id | input | expected | source |
|---|---|---|---|
| HELPERS-82 | valid source of exactly 80 lines by `splitlines()` that ends with a final `\n` (so `split("\n")` would give 81) | no `size_lines` | B15, F4.119 |
| HELPERS-83 | 81 lines valid source | has `size_lines:` | B15 |
| HELPERS-84 | 81 "lines" counted by a lone `\r` separators only (no `\n`) in a string that is otherwise a one-line source of statements separated with `\r`; e.g. `"def f(x):\r" + "    x = 1\r"*80 + "    return x"` | has `size_lines:` | B15, F4.119 |
| HELPERS-85 | exactly 4000 chars valid source (pad with a long comment) | no `size_chars` | B15 |
| HELPERS-86 | 4001 chars | has `size_chars:` | B15 |
| HELPERS-87 | `def f(x):\n    return [1,1,...]` with 700 elements (707 nodes, 1423 chars, 2 lines; flat list, no deep nesting) | has `size_nodes:`, no `size_chars`/`size_lines` | B15 |
| HELPERS-88 | the same list form, element count tuned in the test so `len(list(ast.walk(ast.parse(src))))` is exactly 600, then exactly 601 | 600: `[]`; 601: has `size_nodes:` | B15 |
| HELPERS-89 | size_chars on unparsable source over 4000 chars | has `size_chars:` and `syntax:`; no `size_nodes` | B15, B1 |
| HELPERS-90 | huge literals and loops are fine: `for i in range(10**9): pass`, `x = 2 ** 10000`, `99999999999999999999` | `[]` (no cap, never executed) | B16, F4.120 |

### Output shape
| id | input | expected | source |
|---|---|---|---|
| HELPERS-91 | every returned entry is `str` matching `^[a-z_]+: ` and its code is one of the 14 fixed codes | holds across all the bad sources above | Behavior head |
| HELPERS-92 | two problems in source order: `import os` at top and `eval(x)` in body | list has `import:` entry before `refused_name:` entry | B18 |
| HELPERS-93 | the same bad construct hit twice (`eval(x)` twice, or `x.format` twice) | no two identical strings in the list | B18 |
| HELPERS-94 | never raises: weird `name` (`None`, `""`, `123`), `params` (`None`, `["x", 3]`, a str) with a valid source | returns a list (may hold `function`/`params`); no exception | B18 |
| HELPERS-95 | nothing runs: source `import math\n\ndef f(x):\n    return 1/0` | `[]` | B1, B16 |

## Slice 3: `HelperSet`, HELPERS-96..148, 149-153 (suggested file `test_helpers_set.py`)

Build helpers with `HelperSet.from_items([{"name":..,"params":[..],"python":..}])`. For `from_o` use the fake from the brief: `SimpleNamespace(items=[SimpleNamespace(kind="helper", name=..., params=[...], python="...", docstring="..."), ...])`. Non-helper fake items carry only `kind` and `name` (no `params`/`python`), so reading them would fail. Exact-text assertions are not made on `HelperError` messages except where noted.

### Building and inspection
| id | input | expected | source |
|---|---|---|---|
| HELPERS-96 | `from_items([])` | `names()==[]`; `problems()=={}`; `has("x")` False | B19, B29 |
| HELPERS-97 | two good items `a`, `b` | `names()==["a","b"]` (item order); `has("a")` True; `has("c")` False; `problems()=={}` | B19 |
| HELPERS-98 | `params("a")` for item with params `["x","y"]` | `("x","y")` (a tuple) | Interface |
| HELPERS-99 | `params("nope")` | `KeyError` | Errors table |
| HELPERS-100 | items `good` and `bad` (source has `import os`) | `names()==["good","bad"]`; `has("bad")` True; `problems()` has key `bad` only, with a list holding `import:`; build does not raise | B19, F6.18 |
| HELPERS-101 | `call("bad", [..])` for the failed helper | raises `HelperError` with `.kind=="not_runnable"` | B19 |
| HELPERS-102 | a failed item with wrong def name, a syntax error source, a `params` mismatch | build never raises; all three in `names()` and `problems()` | B19 |
| HELPERS-103 | fake `o.items` = `[helper a, SimpleNamespace(kind="tool", name="t"), helper b, SimpleNamespace(kind="fact", name="q")]`; `a` is `x+1` with params `["x"]`, `b` is `x*y` with params `["x","y"]` | build does not raise; `names()==["a","b"]`; `has("t")` False; `params("b")==("x","y")`; `call("a",[1])==2`; `call("b",[2,3])==6` | B29, F4.50, seam rule |
| HELPERS-104 | fake `o` with `items=[]`; and fake `o` with only a `tool` item | `names()==[]`, `problems()=={}` each | B29 |
| HELPERS-105 | `HelperSet` immutability: after build, `names()` result mutated by caller (`.append`) and `problems()` result mutated; call `names()`/`problems()` again | second call unchanged | Interface (immutable) |
| HELPERS-106 | two items both named `a`, both good | build does not raise; `has("a")` True; `call("a",[1])` returns the result of one of the two sources (which wins is not specified) | B19 |

### Calling: results
| id | input | expected | source |
|---|---|---|---|
| HELPERS-107 | `def f(x): return x + 1`, `call("f",[2])` | `3` | B21 |
| HELPERS-108 | two params `(a,b)` returns `a*b`, `call("m",[3,4])` | `12` | B21 |
| HELPERS-109 | zero params, `call("z",[])` | the constant | B21 |
| HELPERS-110 | contract `hours_between` with `["2026-01-01T00:00:00","2026-01-01T03:00:00"]` | `3.0` | Files, B20 |
| HELPERS-111 | `import math`, `return math.floor(x)` with `2.7` | `2` | B20, F6.20 |
| HELPERS-112 | `from datetime import timedelta, datetime` computing an ISO date shifted by `timedelta(days=1)`, returned `.isoformat()` | the next-day text | B20 |
| HELPERS-113 | alias import: `import math as m`, `return m.sqrt(x)` with `9` | `3.0` | B20 |
| HELPERS-114 | return types allowed: `None`, `True`, `1`, `1.5`, `"s"`, `[1,"a",None]`, `{"k":[1,{"j":2.5}]}` | the same value back (equal) | B25, F4.123 |
| HELPERS-115 | a `bool` result stays `bool` (`True is`, not 1) | `result is True` | B25 |
| HELPERS-116 | helper that uses `try`: `try: return int(x)\nexcept ValueError: return -1`, call `"abc"` | `-1`, no error | B27, F4.122 |
| HELPERS-117 | helper that `raise`s inside a `try` it catches and returns | the returned value | B27 |
| HELPERS-118 | allowed constructs at run: `for`/`else`, `match`, comprehensions, walrus, `assert` that passes, `sorted`, `sum`, `divmod`, `round` | right values (one case per construct) | B8, B20 |
| HELPERS-119 | same O twice: two `HelperSet`s from the same items give the same results for the same calls | equal | B28, F6.19 |
| HELPERS-120 | one set called from 8 threads with different args (e.g. `x+1`) | each thread gets its own right answer, no error | B28, F6.19 |
| HELPERS-121 | `def f(x):\n    acc = []\n    for i in range(x):\n        acc.append(i)\n    return len(acc)`; `call("f",[3])` twice | `3` both times | B20, B28 |

### Calling: failures (all `HelperError`, also `isinstance(e, TypeError)`)
| id | input | expected | source |
|---|---|---|---|
| HELPERS-123 | `call("nope",[1])` | `HelperError`, `.kind=="unknown"` | B21 |
| HELPERS-124 | too few args; too many args (`f` takes 1, given `[]` and `[1,2]`) | `HelperError`, `.kind=="arg_count"` | B21 |
| HELPERS-125 | args as a tuple: `call("f",(2,))` for `x+1` | `3` | B21 |
| HELPERS-126 | `HelperError` is a subclass of `TypeError`; `except TypeError` catches it | True | Interface |
| HELPERS-127 | top-level arg `None`: `call("f",[None])`; with two params and `[1, None]` | `HelperError`, `.kind=="none_arg"`; the body is not run (test: a helper that would return 1 for any input still raises) | B23, F4.121 |
| HELPERS-128 | `None` nested in a list `[1, None]` and in a dict `{"a": None}` | the helper runs and gets it (e.g. `len(x)` gives 2) | B23 |
| HELPERS-129 | helper raises `ValueError("boom")` | `HelperError`, `.kind=="raised"`, message contains `ValueError` and `boom` | B24, F4.121 |
| HELPERS-130 | runtime errors: `1/0`, `x[5]` on short list, `{}["k"]`, `int("a")`, `"a"+1` | `HelperError`, `.kind=="raised"` each; message names the original type | B24, F4.129 |
| HELPERS-131 | explicit `raise Exception("e")`; `raise KeyError("k")`; `assert False` | `HelperError` `raised` each | B24, F4.122 |
| HELPERS-132 | import hook serves both allowed modules in every form at run: `import datetime as dt\nimport math\nfrom math import floor as fl\nfrom datetime import timedelta\n\ndef f(x):\n    return fl(x) + math.ceil(x) + dt.date(2026, 1, 1).toordinal() * 0 + timedelta(days=2).days`; `call("f",[1.5])` | `5` | B20, F6.20 |
| HELPERS-133 | `KeyboardInterrupt` / `SystemExit` escape: test module defines `class Boom:` with `__len__` that raises `SystemExit(3)` (and a second class raising `KeyboardInterrupt`); helper `def f(x):\n    return len(x)`; `call("f",[Boom()])` (deepcopy of a plain instance works, the copy keeps the class) | `SystemExit` (resp. `KeyboardInterrupt`) propagates; not `HelperError` | B24 |
| HELPERS-134 | result tuple `(1,2)`; set `{1}`; bytes (`return "a".encode()`); a `datetime` (return `datetime.datetime(2026,1,1)`); a function (return a builtin `abs`); a `range(3)`; a `dict` with an int key `{1:"a"}` | `HelperError`, `.kind=="non_plain"` each | B25, F4.123 |
| HELPERS-135 | list holding a non-plain thing: `[1, (2,)]`; dict whose value is a set; nested int key `{"a": {1: "b"}}` | `non_plain` each | B25 |
| HELPERS-136 | NaN: `float("nan")`; `math.nan`; `[1, float("nan")]`; `{"a":{"b":[math.inf]}}`; `-math.inf`; `1e999` | `HelperError`, `.kind=="non_finite"` each (any depth) | B26, F4.123 |
| HELPERS-137 | finite floats near the limit `1.7e308`, `0.0`, `-0.0` | returned | B26 |
| HELPERS-138 | order of checks: a result list `[float("nan"), (1,)]` | `HelperError`, `.kind in {"non_plain","non_finite"}` (order not specified) | B25, B26 |
| HELPERS-139 | `kind` always in `{none_arg, raised, non_plain, non_finite, unknown, arg_count, not_runnable}` across all failures above | holds | Interface |
| HELPERS-140 | `HelperError()` default constructor: `kind=="raised"`, message `""`; `HelperError("m","unknown").kind=="unknown"` | as stated (`skeleton-green`) | skeleton signature |

### Isolation
| id | input | expected | source |
|---|---|---|---|
| HELPERS-141 | helper mutates a list arg (`x.append(9); return len(x)`); caller's list `[1]` | result `2`; caller's list still `[1]` | B22, F4.129, F6.18 |
| HELPERS-142 | helper mutates a nested dict arg (`x["a"]["b"] = 2`) | caller's dict unchanged | B22 |
| HELPERS-143 | helper returns its argument (`return x`) | result equals arg, and `is not` the caller's object | B22 |
| HELPERS-144 | same list passed twice in one call (`call("f",[l,l])`) where helper appends to the first | caller's `l` unchanged | B22 |
| HELPERS-145 | an arg that cannot be deep-copied: `threading.Lock()`; a generator `(i for i in [1])`; helper `return 1` | `HelperError`, `.kind` in the 7 kinds (likely `raised`), never another exception | B22, B24, docstring "any failure" |
| HELPERS-146 | escape tries through `from_items`: (a) `return open("/etc/passwd").read()`; (b) `return x.__class__` | build does not raise; `problems()` holds (a) `refused_name:`, (b) `refused_attr:`; `call` raises `HelperError` kind `not_runnable` | B11, B12, B19, F4.111 |
| HELPERS-147 | run-time builtins are limited: a helper using `bytes(1)` is flagged by check (unknown_name), so `call` raises `not_runnable`; a helper that passes can use `str`, `len`, `int` | as stated | B13, B20 |
| HELPERS-148 | `import os` helper from `from_items` | in `problems()`, `call` raises `not_runnable` (no ImportError leaks) | B19, B20, F6.20 |

### Building: extra inputs (added in review)
| id | input | expected | source |
|---|---|---|---|
| HELPERS-149 | fake `o.items` = `[helper good (x+1), helper bad (source has `import os`)]` | build does not raise; `names()==["good","bad"]`; `problems()` has key `bad` only, holding `import:`; `call("bad",[1])` raises `HelperError` kind `not_runnable`; `call("good",[1])==2` | B19, B29, seam rule |
| HELPERS-150 | `extra` fallback: `SimpleNamespace(items=[v5.ontology.Item(name="a", kind="helper", provenance="p", sentences=[], derived_from=[], extra={"params": ["x"], "python": "def a(x):\n    return x + 1\n"})])` (real dataclass, no `params`/`python` attributes) | `names()==["a"]`; `params("a")==("x",)`; `call("a",[1])==2` | B29, seam rule |
| HELPERS-151 | `from_items` dicts carry extra keys `kind="helper"`, `docstring="d"`, `sentences=[]` | extra keys ignored; helper works (`call` gives the right value) | Interface, Files |
| HELPERS-152 | `from_items([{"name":"m","params":["x"]}])` (no `python` key) | build does not raise; `call("m",[1])` raises `HelperError` (kind `not_runnable` or `unknown`) | B19 "building never raises" |
| HELPERS-153 | `from_items` given a generator `(d for d in [item])`, not a list | works like the list form | Interface `Iterable[Mapping]` |

## Trace
| fact | cases |
|---|---|
| F4.109 | 8, 9, 11, 19, 21, 22, 24-32, 94, 107-110 |
| F4.110 | 12, 13, 33-37, 39-43 |
| F4.111 | 62, 63, 146 |
| F4.112 | 44-56 |
| F4.113 | 66, 67 |
| F4.114 | 5, 57-60 |
| F4.115 | 6, 7, 61-65 |
| F4.116 | 68-73 |
| F4.117 | 38 |
| F4.118 | 3, 4, 15, 16, 74-78, 147 |
| F4.119 | 1, 82-89 |
| F4.120 | 90 |
| F4.121 | 127-131, 133 |
| F4.122 | 14, 116, 117, 131 |
| F4.123 | 114, 115, 134-138 |
| F4.127 | 79, 80 |
| F4.128 | 17, 18 (context only: absence of any registry check) |
| F4.129 | 130, 141-145 |
| F6.18 | 100, 141, 142, 149 |
| F6.19 | 119, 120 |
| F6.20 | 2, 33, 111, 113, 132, 148 |

Contract rows: B1 19-21, 89; B2 8, 10, 22-25; B3 11, 26-32; B4 12, 13, 33-37, 42; B5 38-41; B6 43; B7 44-56; B8 14, 118; B9 66-67; B10 68-73; B11 57-60; B12 61-65; B13 74-78, 81; B14 79-80; B15 82-89; B16 90, 95 (static only); B17 17-18; B18 91-94; B19 100-102, 106, 146, 149, 152; B20 110-113, 132, 147-148; B21 107-109, 123-125, 153; B22 141-145; B23 127-128; B24 129-131, 133, 145; B25 114, 134-135; B26 136-138; B27 116-117; B28 119-121; B29 103-104, 149-150. Seam rule (brief): 103, 104, 149, 150.

## Review (Opus case reviewer, 2026-12-19)

Final call. Changes:
- Slices: the static check is split in two. Slice 1 = 1-43 (constants, good helpers, shape, imports). Slice 2 = 44-95 (refused syntax, names, attrs, unknown names, size, output shape). Slice 3 = 96-153 (`HelperSet`).
- Counts fixed: B11 has 28 names (not 31). B12 has 32 attributes (not 31). Tests compare to the literal lists, not to a count.
- `skeleton-green` tag: 1-7 and 140 test values the skeleton already holds. They pass on the skeleton by design.
- 10: added docstring-then-import and a docstring inside the def body. 14: added a class pattern `case int():`.
- 31 tightened: two real inputs. One uses `def f(x, x)`, which `ast.parse` accepts (checked on 3.12), so `params` must catch it before compile does.
- 42 tightened: list not empty, codes only `import`/`top_level`, no `function` entry. The contract leaves the code open between B2 and B4. Both block, so the lead does not need a user question.
- 46: now a bare `nonlocal` statement (the old input was caught by "nested def" already).
- 63, 64, 65, 67: concrete sources. 64, 65, 67 now expect `[]`, not "no refused_attr".
- 72: dropped the "not module_attr_write" assertion (B10 does not forbid both codes).
- 75: removed the stray "`int`-ok".
- 82: the 80-line source ends with `\n`, so a `split("\n")` count fails.
- 87, 88: flat list literal instead of a long `1+1+...` chain (no deep nesting). 88 checks 600 → `[]` and 601 → `size_nodes`.
- 95: dropped "a body that would loop forever". No test may run such a helper. 90 stays static only.
- 103, 104: rewritten to the fake `o` from the seam rule. Non-helper fake items have no `params`/`python`.
- 106 tightened: no raise, `has` True, `call` returns one of the two results.
- 121 concrete. 122 dropped: a helper has no way to keep state (no defaults, no top-level code, module writes refused), so it tested nothing new.
- 125: now just the tuple form.
- 132 real: the import hook serves `import x`, `import x as y`, `from x import y as z` at run time, both modules.
- 133 real: an argument whose `__len__` raises `SystemExit` / `KeyboardInterrupt` must escape `call` uncaught.
- 134: bytes made concrete (`"a".encode()`). 135: nested int dict key. 138: kind must be `non_plain` or `non_finite`.
- 145: concrete inputs (lock, generator). 146: concrete escape tries, `refused_name` and `refused_attr`.
- Added 149 (from_o fake with a failed helper), 150 (`extra` fallback with the real `ontology.Item`), 151 (extra dict keys ignored), 152 (item without `python` does not break the build), 153 (generator input).

Not tested, on purpose: compile-once (B20) and the run-time builtins limit (B20) are not visible through the public interface, since the static check already refuses those names. Order between `not_runnable`, `arg_count` and `none_arg` is not in the contract, so no case mixes them. `datetime.strptime` is not used anywhere: it imports `_strptime` at call time, and through the helper's import hook that may fail. Likely a real limit for helper authors; not a contract question for G2.

## Review-1 additions (lead, 2026-12-19)

Source: AR-G2-H1 (any attribute store or delete is `module_attr_write`), B19, B11, B21. Tests in `test_helpers_review1.py`.

| id | input | expected | source |
|---|---|---|---|
| HELPERS-154 | `check_helper` on `m = math; m.isfinite = bool` (with `import math`) | `module_attr_write` | AR-G2-H1, B10 |
| HELPERS-155 | `[math][0].pi = 0` | `module_attr_write` | AR-G2-H1 |
| HELPERS-156 | `(m := math).pi = 0` | `module_attr_write` | AR-G2-H1 |
| HELPERS-157 | `for m in [math]: m.pi = 0` | `module_attr_write` | AR-G2-H1 |
| HELPERS-158 | `x.a += 1` | `module_attr_write` | AR-G2-H1 |
| HELPERS-159 | `del x.a` | `module_attr_write` (contract B7 says `refused_syntax` for `del`; assert only that `module_attr_write` is present per AR) | AR-G2-H1 |
| HELPERS-160 | plain local object attribute store `x = [1]; x.a = 1` | `module_attr_write` | AR-G2-H1 |
| HELPERS-161 | HelperSet from the alias-write helpers, `call` tried | `HelperError`; `math.isfinite is` original, `math.pi` unchanged | AR-G2-H1, B19 |
| HELPERS-162 | `from_items` with `params` = int | build returns; in `problems()`; `call` raises HelperError | B19 |
| HELPERS-163 | `params` = `"ab"` | not split into names; problem; `call` raises HelperError | B19 |
| HELPERS-164 | `name` = list | build returns; problem; `call` raises HelperError | B19 |
| HELPERS-165 | same three through `from_o` fake | same as 162-164 | B19, B29 |
| HELPERS-166 | `import math as eval` | `refused_name` | B11 |
| HELPERS-167 | `import math as __builtins__` | `refused_name` | B11 |
| HELPERS-168 | `call([...], [])` unhashable name | `HelperError` (not TypeError-only: must have `.kind`) | B21 |

Contract gaps: 162-165 name no problem code, so tests assert only non-empty. 159 asserts `module_attr_write` is present (AR reading); `refused_syntax` may also appear.

## Session C amendment tests (`test_helpers_sc_ar.py`)

| id | case | expected | source |
|---|---|---|---|
| HELPERS-SC-1 | `m = math; m.isfinite = bool` / `del x.a` / walrus alias store | `module_attr_write` present | AR-G2-H1 |
| HELPERS-SC-2 | XG: real `ontology.Item(kind="helper", extra={params, python})`; `HelperSet.from_o` | `item.params` readable; `call` works | AR-G2-1 |
