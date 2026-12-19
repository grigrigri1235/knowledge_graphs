VERDICT: ACCEPT

Commit 2fbb13d. Diff touches only `predicate_correctness/v5/envload.py`. No test edits. No new imports (stdlib only, `os` was already imported). Tests 123/123 pass.

## r1 items
1. must, B15: closed. `_DOMAIN_RE.fullmatch(domain)` now rejects `"airline\n"`.
2. should, B5/B6: closed. `os.path.lexists(pkg)` treats a broken symlink as present. So it falls to `pkg.is_dir()` False and raises the "not a directory" `EnvLoadError`. A symlink to a real dir still loads.
3. should, B7: closed. `get_info()` now needs a non-empty `str` name and a `dict` `parameters`. `fn["name"]` is safe because the `isinstance(..., str)` check runs first under `and`.
4. should (note to lead): unchanged, as r1 asked. The private `_tools` field is still a seam question for `state`/`tagger` fakes.

## New problems
None found.

## Test doubts
None.
