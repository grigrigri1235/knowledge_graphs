# Review helpers, round 2 (Opus medium, 2026-12-19)

Code: `predicate_correctness/v5/helpers.py`, diff f99d60f..933fc62. Tests: the 5 named files pass (494). Ruling: AR-G2-H1.

Verdict: **ACCEPT**.

## Fixes from round 1
1. **Attribute stores (blocking, AR-G2-H1). Done right.** helpers.py:171 marks every `Attribute` with `Store` or `Del` ctx as `module_attr_write`, whatever the root. Probed with `check_helper`: alias `m = math; m.isfinite = bool`, `[math][0].pi = 0`, `(m := math).pi = 0`, `for d in [datetime]: d.datetime = d.date`, `m.pi += 1`, `for math.pi in [0]`, comprehension target `for m.pi in [0]`, `e.x = 1` on a caught exception. All give `module_attr_write`. After the probes the host `math.isfinite`, `math.pi`, `datetime.datetime` are unchanged. Second wall `_isfinite` bound at import (line 8, used at line 223).
2. **B19 building never raises. Done right.** `params: 5`, `params: "x"` → `params: params is not a list`. `name: ["h"]`, `name: None`, item `5`, item `None` → `function: name is not text`. Nested list params → `params` problems. No raise in any case.
3. **B11 on import aliases. Done right.** `import math as __builtins__`, `from math import pi as eval`, `from math import pi as __x__` → `refused_name`.
4. **`call` with unhashable name. Done right.** list and set names → `HelperError(kind="unknown")`.

## New holes looked for, none found
- Subscript store on a local list holding a module (`m = [math]; m[0] = 1`) passes. Harmless: it rebinds a local slot, not the module.
- Top-level `math.pi = 0` stays `top_level`. Defaults and decorators stay refused, so no load-time code runs outside the body.
- `math` and `datetime` have no public mutable attributes on 3.12 (checked with `vars()`), so no write path through method calls.
- Legal dict/list item stores (`d["a"] = 1`) and `case math.pi:` still pass.

## Notes (no fix)
- `call("h", None)` raises a plain `TypeError` from `len`. B21 only covers unknown names and wrong counts. Callers pass lists. Not a contract defect.
- A non-text name is kept as `str(name)`, so `None` and `"None"` share a key. Both are not runnable, so this fails closed.
