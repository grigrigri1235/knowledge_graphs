# helpers

Static safety check and run-time wrapper for helper items (small pure Python functions that expressions may call).
Files under `predicate_correctness/v5/`: `helpers.py`. Stdlib only. Depends on nothing (O is read by duck typing).

## Interface

```python
MAX_LINES: int = 80; MAX_CHARS: int = 4000; MAX_NODES: int = 600
ALLOWED_MODULES: tuple[str, ...]            # ("datetime", "math")
ALLOWED_BUILTINS: frozenset[str]            # 25 names, see B13 [A2-X40]
ALLOWED_EXCEPTIONS: frozenset[str]          # 8 names, see B13
REFUSED_NAMES: frozenset[str]               # exact list, see B11
REFUSED_ATTRS: frozenset[str]               # exact list, see B12
REFUSED_ATTR_PREFIXES: tuple[str, ...]      # ("_", "co_", "f_", "gi_", "cr_", "ag_", "tb_")

def check_helper(src: str, name: str, params: list[str]) -> list[str]:
    """Static problems of one helper source, [] when fine. AST only, nothing runs, never raises."""

class HelperError(TypeError):
    """Raised by HelperSet.call for every failure. A TypeError so the evaluator takes its type_error path.
    `.kind` is one of: none_arg, raised, non_plain, non_finite, unknown, arg_count, not_runnable. [A2-X39]
    formula maps it (formula B49): none_arg -> helper_none_arg, raised -> type_error, non_plain -> non_plain_result, non_finite -> non_finite."""

class HelperSet:
    @classmethod
    def from_o(cls, o) -> "HelperSet": """Build from the `helper` items of an O object."""
    @classmethod
    def from_items(cls, items: Iterable[Mapping]) -> "HelperSet": """Build from dicts with keys name, params, python."""
    def names(self) -> list[str]:               """Helper names in item order (including ones that failed the check)."""
    def has(self, name: str) -> bool:           """True when the name is a helper of this set."""
    def params(self, name: str) -> tuple[str, ...]:  """Argument names; KeyError when unknown."""
    def problems(self) -> dict[str, list[str]]: """name -> static problems, only for helpers that failed the check."""
    def call(self, name: str, args: Sequence[Any]) -> Any:
        """Run one helper on deep copies of args; any failure raises HelperError."""
```

`HelperSet` is immutable after construction. It holds no thread or context state.

## Behavior

Static check (`check_helper`). Each problem is a text `"<code>: <detail>"`. Codes are fixed: `syntax`, `size_lines`, `size_chars`, `size_nodes`, `top_level`, `import`, `function`, `params`, `refused_syntax`, `refused_name`, `refused_attr`, `module_attr_write`, `unknown_name`, `recursion`.

| id | rule | source |
|---|---|---|
| B1 | `src` that does not parse (Python `ast.parse`, exec mode) → exactly one problem `syntax`; no other check runs | F4.109 |
| B2 | Top level holds only: optional leading string literal, `import`/`from … import` statements, then exactly one function definition. Anything else → `top_level`. Zero or two functions → `function` | F4.109, G4.9 |
| B3 | The function is named `name`, else `function`. Its arguments are exactly `params`, in order: plain names, no default, no `*args`, no `**kwargs`, no keyword-only, no positional-only marker, no annotation. Else `params`. Duplicate or non-identifier names in `params` → `params` | F4.109 |
| B4 | All imports come before the function. Only `import math`, `import datetime`, `from math import x`, `from datetime import x`, and `as` aliases of those are allowed. Any other module, a dotted module, a relative import or `*` → `import` [1e:6] (only `datetime` and `math` may be imported) | F4.110, F6.20, X.3 |
| B5 | A `from` import may not name a refused name (B11), a refused attribute (B12) or a module. So `from datetime import sys as s` → `import` | F4.110, F4.117 |
| B6 | An `import` inside the function (nested import) → `refused_syntax` | G4.9 |
| B7 | Refused syntax anywhere → `refused_syntax`: `class`, `global`, `nonlocal`, `lambda`, nested `def`, `while`, `with`, `async def`, `async for`, `async with`, `await`, `yield`, `yield from`, decorators, annotations (argument, return, `x: int = 1`), `del` | F4.112, G4.9 |
| B8 | Allowed syntax, so never a problem: `for` (also `for … else`), `if`, `try`/`except`/`finally`, `raise`, `assert`, `match`, comprehensions, generator expressions, `break`/`continue`, `return`, assignment, augmented assignment, walrus | F4.122, G4.9 |
| B9 | In a `match` pattern, attribute names (value patterns `a.b` and `kwd_attrs` of class patterns) are checked by B12 like other attributes | F4.113 |
| B10 | Any attribute store or delete in a helper (`x.a = v`, `x.a += v`, `del x.a`, any target, aliases included) → `module_attr_write`. A store into a subscript of an import-bound name gives the same code. Reason: static code cannot track aliases (`m = math; m.isfinite = bool`). [AR-G2-H1] | F4.116 |
| B11 | Refused names (any `Name` node, load or store): `__import__ breakpoint builtins compile delattr dir eval exec exit getattr globals help id importlib input locals memoryview object open os print quit setattr subprocess super sys type vars`, plus any name that starts and ends with `__` → `refused_name` | F4.111, F4.114 |
| B12 | Refused attributes → `refused_attr`: any attribute starting with a prefix of `REFUSED_ATTR_PREFIXES`; and exactly `choice choices ctime format format_map func_closure func_code func_globals getrandbits gmtime localtime monotonic mro now os perf_counter process_time randint random randrange shuffle sleep strftime_now subprocess sys time time_ns today uniform urandom utcnow with_traceback` | F4.111, F4.115 |
| B13 | Every name the function reads must be a parameter, a name bound anywhere in the function (assignment, `for` target, comprehension variable, `except … as`, walrus, match capture), an import alias, a name in `ALLOWED_BUILTINS` or in `ALLOWED_EXCEPTIONS`. Else `unknown_name`. The check is flat: order of binding is not checked. `ALLOWED_BUILTINS` = `abs all any bool dict divmod enumerate filter float int isinstance len list map max min range reversed round set sorted str sum tuple zip`. `ALLOWED_EXCEPTIONS` = `Exception ValueError TypeError KeyError IndexError AttributeError OverflowError ZeroDivisionError` (eight, not nine) | F4.118, C4.4 |
| B14 | The function reading its own name (a call or a bare value) → `recursion` | F4.127 |
| B15 | Size: more than 80 lines by `str.splitlines()` (a lone `\r` counts as a line break) → `size_lines`; more than 4000 characters (`len(src)`) → `size_chars`; more than 600 nodes (`len(list(ast.walk(tree)))`) → `size_nodes`. Lines and chars are checked even when B1 fires; nodes only when the source parses | F4.119 |
| B16 | There is no cap on number literals, `range()` bounds or `**`, and no time limit. A huge loop can freeze the caller. This is a specified limit; nothing checks it | F4.120 |
| B17 | No problem is raised for: the helper name being a tool name, upper case, or already in O (draft checks that, module `draft`). `check_helper` never compares `name` to any registry | F4.128 (void), G4.9 |
| B18 | `check_helper` returns every problem it finds, in source order, no duplicates. It never raises, whatever `src`, `name`, `params` are (non-text `src` → `syntax`) | F4.109 |

Run time (`HelperSet`).

| id | rule | source |
|---|---|---|
| B19 | `from_items`/`from_o` run `check_helper` on every helper. A helper with problems is kept in `names()` and `problems()`, and is not runnable: `call` on it raises `HelperError`. Building never raises | F4.121, F6.18 |
| B20 | A helper that passes is compiled once per `HelperSet`. Its source runs once in a namespace whose builtins are exactly `ALLOWED_BUILTINS` + `ALLOWED_EXCEPTIONS` + an import hook. While the source runs (load), the namespace `__name__` is the marker `"<v5 helper>"`. At load the hook serves `datetime` and `math` only, absolute imports only. Any other module or a relative import → ImportError. The helper then fails to load and is not runnable: `call` raises `HelperError` | O:168, F6.20, 52cabdf |
| B20a | After load the marker changes to `"<v5 helper loaded>"`. From then on the hook serves only the runtime allowlist `_RUNTIME_STDLIB` = `datetime math time _strptime locale _locale calendar`. These are imports that stdlib code makes while a helper runs: `datetime.strptime` imports `_strptime`. Any other import at run time → ImportError → `HelperError` (B24). The helper's own code cannot import at run time, because B6 refuses an import inside the function | 8319260, c64230c |
| B21 | `call(name, args)`: unknown name → `HelperError`. `len(args) != len(params)` → `HelperError`. Keywords do not exist | F4.50, F4.109 |
| B22 | `call` runs the function on `copy.deepcopy(args)`. A helper that mutates its argument does not change the caller's object | F4.129, F6.18 |
| B23 | If any top-level argument is `None` (a missing record), the function is not run → `HelperError`. A `None` nested inside a list or dict does not count here: formula T61 owns the list rule [A2-X38] | F4.121 |
| B24 | Any `Exception` raised while running (including one the helper `raise`s itself) → `HelperError` carrying the original type and text in its message. `KeyboardInterrupt`/`SystemExit` are not caught | F4.121, F4.129, F4.122 |
| B25 | The result must be a plain value: `int`, `float`, `str`, `bool`, `None`, or a `list`/`dict` of plain values (dict keys must be text). Anything else (tuple, set, datetime, bytes, function) → `HelperError` (fail closed) | F4.123 |
| B26 | A NaN or ±infinite float anywhere in the result, at any depth → `HelperError` | F4.123 |
| B27 | A helper that calls `raise` or uses `try` is allowed. `try` may catch an error and return a value. Only an escaping error becomes `HelperError` | F4.122 |
| B28 | `call` has no global state: two `HelperSet`s built from the same O give the same results, and one set may be called from any thread. Callers do not "enter a scope". The guard builds or reuses a set per check as it likes | F6.19 |
| B29 | `HelperSet.from_o(o)` takes the items of kind `helper` in item order and reads keys `name`, `params`, `python`. An O with no helper gives an empty set | F4.50 |

## Files

None. The helper item shape inside `O.json` belongs to `ontology`. Keys read here:

```json
{"name": "hours_between", "kind": "helper", "params": ["start", "end"],
 "python": "from datetime import datetime\n\n\ndef hours_between(start, end):\n    a = datetime.fromisoformat(start)\n    b = datetime.fromisoformat(end)\n    return (b - a).total_seconds() / 3600\n"}
```

`docstring` is not read here (its non-empty check is in `draft` and `ontology`).

## Errors and exit codes

| class | raised by | when |
|---|---|---|
| `HelperError(TypeError)` | `HelperSet.call` | B19, B20, B20a, B21, B23, B24, B25, B26 |
| `KeyError` | `HelperSet.params` | unknown name |

No exit codes. `check_helper` and the builders never raise.

## Not in scope

| behavior | module |
|---|---|
| helper name rules (lower case, new, not a tool, reserved), docstring non-empty, sentences | `draft`, `ontology` |
| calling a helper with the right number of arguments at build, helper name as bare value refused | `formula` |
| turning `HelperError` / `TypeError` into problem `type_error` and the fact's blocking value | `formula`, `fact_eval` |
| deciding which helpers get dropped or which items get stubbed when a helper fails the check | `draft_checks` |
| the field check of "a record passed into a helper" (logged as unchecked) | `draft_checks` |
| finding the helper source in O, validating the whole O | `ontology` |

## Seam requests

| to | request |
|---|---|
| `ontology` | `o.items` must be iterable and expose each record's `kind`, `name`, `params`, `python` (or give `o.helper_items()`), so `from_o` can read them |
| `formula` | (seam request about `names()`/`params()` deleted, replaced by S23 [A2-X38]) map `HelperError.kind` as in formula B49 [A2-X39] |

covers: F4.109, F4.110, F4.111, F4.112, F4.113, F4.114, F4.115, F4.116, F4.117, F4.118, F4.119, F4.120, F4.121, F4.122, F4.123, F4.127, F4.129, F6.18, F6.19, F6.20; F4.128 is context only: void, v4 is deleted, no registry exists (B17 states the check is absent).
