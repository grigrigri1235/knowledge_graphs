VERDICT: ACCEPT

Commit d2f37f9. Diff touches only `predicate_correctness/v5/backends.py`. No test edits. No new imports. Tests 133/139 pass. The 6 failures (BAK-108..111, 113, 115) raise NotImplementedError from the G3 `paid_gate.refuse` skeleton, same as r1. Not a backends defect.

## r1 items
1. should, B12/B13: closed. Callable answers and a callable `default` go through `_str`, which raises `BackendError` on a non-`str` result.
2. should: not closed. No `__init__` check of answer values. So `FakeBackend({'a': b'xy'})` still returns `120`, and `CannedDraftBackend` takes the same path. A non-callable, non-`str` `default` (e.g. `5`) is also returned unchecked at backends.py:171. Right: at `__init__`, check each value is `str`, callable (Fake only), or a non-`str` sequence of `str`, and check `default` is `None`, `str` or callable; else `BackendError`. Still `should`. It only hits test fakes built wrong, not real runs.
3. should, B1: closed. `_canon` rejects a non-`Mapping` and uses `allow_nan=False`. `ValueError` from NaN is caught and becomes `BackendError`. Hash output for valid input is unchanged (B21).
4. should: closed. The on-disk compare catches `(OSError, UnicodeDecodeError)` and falls through to the rewrite.
5. should, B22: closed. `OSError` from `mkstemp`, write or `os.replace` becomes `BackendError`. Temp cleanup still runs first. Non-`OSError` exceptions still re-raise unchanged.

## New problems
None found.

## Test doubts
None.
