# Review formula #2 (Fable high, 2026-12-19): re-review of the review-1 fixes

Verdict: **FIX** (1 item, LOW, fail closed). Items 1-4 are fixed for every input listed in review 1. The fixes opened no fail-open path.
Scope read: `git diff 21c154f HEAD -- predicate_correctness/v5/formula/` (`check.py`, `evaluate.py`), plus the code around each hunk. Item 5 skipped (ruled no change).
Tests: `tests/v5/test_formula_*.py` → **766 passed** (the brief said 767; 766 are collected, reason not checked).
Probes: about 75 inputs through `check_expr`, `evaluate`, `Scope.from_o`, `content_problems` ($0, no network). No code or test edited.

## Review-1 items

| # | status | what I checked |
|---|---|---|
| 1 events tool given twice | FIXED | `events('book', tool='cancel')` and `events('book', tool='book')` → `events_argument`. `events('book')`, `events(tool='book')`, both with `ok=True` → still accepted. `events('a','b')` → `arg_count`. `**{'tool': ..}` → `refused_form`. |
| 2 NaN/inf inside containers | FIXED | All 8 review-1 inputs → blocked `non_finite`. Also blocked: nested dict → list → tuple, NaN as a dict key, `db(..) == db(..)`, `db_all(..) == []`, `events(..) != []`, a helper result `[nan]`, `exists([nan])`, `[nan] is not None`. Clean lists, text `in`, big ints, a self-holding list: not blocked, no raise, no loop. |
| 3 attribute first, then `extra` | FIXED | Attribute-style `expr`, `skip`, `python`, `params`, `broken` are all read. `extra`-style still works. Attribute `None` falls through to `extra`. Attribute `[]` wins over `extra` (as ruled). |
| 4 raise on a malformed item | FIXED for items | `params=5`, `params='ab'`, item `name=['x']`, item `None`, a dict item, list `extra`, unhashable `derived_from` entries: no raise. A helper with bad `params` is left out of scope, so a call to it gives `unknown_function`. |

## Fix list

| # | sev | file:line | what is wrong | contract | failing input → got / want |
|---|---|---|---|---|---|
| 1 | LOW, fail closed | `check.py:49-50` (`Scope.from_o`, subtype loop), `check.py:443-449` (`content_problems`, subtype loop) | The name guard was added for items only. A subtype with a non-text name still raises. Same class as FORMULA-435. | B46 ("skips a broken record and does not raise") | Subtype `name=['s'], test={'expr': '1 == 1'}` → `TypeError: unhashable type: 'list'` from both functions. Want no raise. Fix: in both subtype loops, skip a subtype whose `name` is not text (and read `test` with `getattr`). Also: subtype `name=None` puts `None` into `Scope.names` and gives `OProblem(record=None, ...)`; the same guard fixes it. |

The lead may waive this. It crashes the build, it does not pass a bad O. Whether G1's real loader can hand over a subtype with a non-text name: not checked.

## Notes (no fix asked)

- `bad_record` is a new `OProblem.code`, with `field` `name` or `params` (`check.py:403`, `437`). B45 lists neither, and B46 says "skips". But cases FORMULA-434/435 demand a non-empty result ("kind not named"). So the code follows the cases. The lead should add `bad_record` / `name` / `params` to B45-B46 at merge, or change the cases. No consumer outside `formula` reads `OProblem.code` by value (grep of `v5/`), so nothing breaks today.
- A helper with `params` missing gives no problem (FORMULA-82), but with `params=5` gives `bad_record`. Both leave the helper out of scope. Before the fix a helper with no `params` counted as 0 parameters; now a call to it is `unknown_function`. Stricter, fail closed.
- `len(args['l'])` with a NaN inside the list still returns a number. T39 names a "number operand or result", and here neither is NaN, so this is not a T39 breach. Old behaviour, not from the fix.
- `types` with a non-text name also raises in `Scope.from_o`. Types are not B46 records (B45: record = item or subtype). Old behaviour.
