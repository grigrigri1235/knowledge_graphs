VERDICT: ACCEPT

Reviewed: commit 8383c90, `predicate_correctness/v5/backends.py` only. No test edits. No other module touched.
Tests: 133/139 pass. The 6 failures (BAK-108..111, 113, 115) all raise NotImplementedError from `paid_gate.refuse` (G3 skeleton). They are not a backends defect.

Rows checked against code: B1, B5–B14, B16–B19, B21, B23–B25, B27 are met. B2, B3, B15, B22, B26 hold by construction (no client, no file I/O in Fake/Canned, module only raises).
Paid path: imports are stdlib plus `v5.paid_gate`. No vendor, client or network import. RealBackend builds nothing.
No special-casing of test inputs found.

## Fixes

1. `should` — backends.py:155, 164. B12/B13 say a callable's "str result" is returned. The code returns whatever the callable gives. Checked: `FakeBackend({'a': lambda r: 5}).complete('a', {})` returns `5`. Replay uses a callable `default` at run time (S3), so this is a real path. Right: if the result is not `str`, raise `BackendError`.

2. `should` — backends.py:156–160, 181–185. A value that is neither `str` nor callable is treated as a sequence with no check. `bytes` passes and returns ints (`b'xy'` gives `120`). Right: check at `__init__` that each value is `str`, callable (Fake only), or a sequence of `str`; else `BackendError`.

3. `should` — backends.py:48–50. B1 says the request is a JSON-serialisable mapping. `_canon` does not check `Mapping`: `request_hash([1, 2])` returns a hash. `json.dumps` also allows NaN by default: `{'x': nan}` hashes and would be written as invalid JSON `NaN` to the request file. Right: `isinstance(request, Mapping)` check, and `allow_nan=False` (the ValueError is already caught). Note B21 fixes the dumps arguments for the hash; `allow_nan=False` does not change the output for valid input.

4. `should` — backends.py:80–83. The "same as on disk" read catches `OSError` only. A request file with bad UTF-8 raises a raw `UnicodeDecodeError` out of `complete`. Right: catch `(OSError, UnicodeDecodeError)` and fall through to the rewrite.

5. `should` — backends.py:84–95. A failed temp-file write (disk full, read-only dir) escapes as raw `OSError`, not `BackendError`. Callers map only `BackendError` to their error path (B22). Right: wrap `OSError` from mkstemp/write/replace in `BackendError`. Temp cleanup is already correct.

## Test doubts
None.
