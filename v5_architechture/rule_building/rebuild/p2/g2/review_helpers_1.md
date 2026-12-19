# Review helpers, round 1 (Opus medium, 2026-12-19)

Code: `predicate_correctness/v5/helpers.py` (diff fcfaef6..HEAD). Tests: 338 pass. Python 3.12.15.

Verdict: **FIX** (1 blocking, 3 minor).

## Fixes

1. **BLOCKING. helpers.py:166-169. A helper can rewrite the real `math` / `datetime` modules for the whole process.**
   The `module_attr_write` check only looks at the root name of the target. Copy the module into a local first and the check misses it.
   Shown to run (check `[]`, call OK):
   ```python
   import math
   def h(x):
       m = math
       m.isfinite = bool
       return 1
   ```
   After this call the host's `math.isfinite` is `bool`. So `_check_plain` (helpers.py:218) lets NaN through: a second, harmless helper `return x * 1.0` on `nan` returned `nan` with no `HelperError`. That breaks B26 and B28 (state shared across sets and calls), and the intent of B10 / F4.116. Same hole through `[math][0].pi = 0`, `(m := math).pi = 0`, `for d in [datetime]: d.datetime = d.date` (the last swaps the class seen by every module that uses `datetime.datetime`).
   Fix: treat every attribute store (`Attribute` with `Store` ctx, also `+=`) as `module_attr_write`, whatever the root. Helpers get deep-copied plain values, so no legal helper needs an attribute write. Also, as a second wall, bind `isfinite` once at import (`from math import isfinite as _isfinite`) for `_check_plain`.
   Contract: B10 says "root name is an import-bound name". The stricter rule needs a line in `amendment_requests.md` (B10: any attribute assignment → `module_attr_write`). Tests: add the 4 cases above.

2. **Minor. helpers.py:253-259. Building can raise.** B19 says building never raises.
   - `params: 5` → `TypeError: 'int' object is not iterable` (line 255).
   - `name: ["h"]` (unhashable) → `TypeError` (line 257).
   Fix: wrap each item; a bad item gets a problem (for example `params: params is not a list`) and is not runnable. Only list/tuple params should be read. Today `params: "ab"` turns into `["a", "b"]` and can pass the check (line 255 `list(...)` on a string).
   Contract: B19, B3.

3. **Minor. helpers.py:100, 110. Import alias names are not checked against B11.**
   `import math as __builtins__` and `from math import pi as eval` both pass with `[]`. The first rebinds the helper's builtins to `math.__dict__`. Not an escape I could find (the function can't name dunders, and it loses builtins rather than gains). But a refused or dunder alias name has no use. Fix: run `_bad_name` on `a.asname` → `refused_name` (or `import`). Contract: B11 ("any name ... load or store").

4. **Minor. helpers.py:297. `call` with an unhashable name raises a plain `TypeError`, not `HelperError`.** Fix: guard with `isinstance(name, str)` → `HelperError(kind="unknown")`. Contract: B21, "any failure raises HelperError".

## B5 question (dropped `name in ALLOWED_MODULES`)
B5 still holds. Dropping the clause is right: it would refuse `from datetime import datetime`, the contract's own example.
On 3.12.15, `math` and `datetime` have no module-typed attributes at all (checked with `vars()`). Private ones on older Pythons (`_time`, `_math`) hit the `_` prefix. `datetime.sys` (3.11 and older) hits the explicit `sys`/`os` check and B12. The rest of B5 (B11 names, B12 attrs, star, relative, dotted) is coded at lines 102-108.
Optional hardening: at import, refuse any name whose value in the real module is a `ModuleType`. Not required.

## Checked, no fix
- Runtime builtins are exactly the 25 + 8 plus the import hook (B20). The hook refuses relative and non-listed modules.
- Dunder access, `getattr`/`type`/`object`/`vars`, `format`/`format_map`, frames (`gi_`, `tb_`, `f_`, `__traceback__`, `with_traceback`), `mro`: all refused statically. No other path to an attribute by string found.
- Deep copy (B22) wraps the call; a `deepcopy` failure becomes `HelperError(raised)`. `except Exception` leaves `KeyboardInterrupt`/`SystemExit` alone (B24).
- Result check (B25/B26): tuple, set, int dict key → `non_plain`; `inf` → `non_finite`; self-referencing list → `RecursionError` → `non_plain`. Nested `None` passes (B23, as specified).
- Kinds `none_arg raised non_plain non_finite unknown arg_count not_runnable` all used.
- Allowed but not listed in B7/B8 (harmless, no fix): `except*`, `type X = int`, `def h[T](x)`.

## Notes (no fix, outside the contract)
- `def h(h): return h` gives `recursion` (a parameter named like the function). Odd, but harmless and fails closed.
- Size and function-count problems sort at position (0, 0), so they come before line-1 problems. B18 "source order" is loose for file-wide problems. Fine.
- `datetime.fromtimestamp`, `.timestamp()` on naive values, `.astimezone()` with no argument depend on the host time zone. Not in B12. Possible future amendment if helpers must be host-independent.
