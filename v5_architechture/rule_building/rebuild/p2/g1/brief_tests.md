# Brief: G1 test writer (Sonnet medium or low)

Read first: `RB/briefs/phase2_common.md`, `RB/p2/g1/README.md`, `~/.claude/skills/tdd/SKILL.md`.
Paths: T = `/home/azureuser/wt/v5-p2-g1-tests` (you write here). W = `/home/azureuser/wt/v5-p2-g1` (read the case file there).
RB (for reading) = `W/v5_architechture/rule_building/rebuild/`.

## You read only
- `RB/cases/<module>.md` (your slice of ids, plus `## Fixtures`).
- `RB/contracts/<module>.md` and contracts of modules it calls.
- Skeleton signatures: `git -C T show fcfaef6:predicate_correctness/v5/<file>`, or the files under `T/predicate_correctness/v5/` (T holds only the skeleton).
- Never: anything under `W/predicate_correctness/v5/`, `v5-old`, `review/`, `vendor/`, `third_party/`.

## You write only `T/predicate_correctness/tests/v5/test_<module>_<slice>.py`
- One test per case, named `test_<caseid>_<short>` (for example `test_ONT_12_unknown_kind`). Put the case id in the name.
- Use only the public names the case and contract use. Import from `v5...` at module top.
- Copy fixtures from the case file's `## Fixtures` into your file (helper functions or pytest fixtures). Do not share files with other writers. Use `tmp_path` for files.
- Assert exact values and exact error classes, as the case says. Use `pytest.raises(X, match=...)` only for message parts the contract fixes.
- No network, no paid calls, no `vendor/` or `third_party/` import. The conftest guard is active.
- If a case is vague or seems wrong, write the test as the contract says and list the case id in your reply. Do not edit the case file.
- If the skeleton lacks a public name the contract names, still import it the contract's way and list it in your reply.

## Check
Run `cd T/predicate_correctness && ~/.venvs/v5/bin/python -m pytest tests/v5/test_<module>_<slice>.py -q -x --no-header -p no:cacheprovider 2>&1 | tail -5` then without `-x` with `-rf` piped through `grep -c NotImplementedError`.
Every test must be collected (no import error, no syntax error) and fail with `NotImplementedError` against the skeleton. A test that passes against the skeleton tests nothing: fix it. A test that fails for another reason (bad fixture, typo): fix it.
Exception: a test that fails because a skeleton placeholder differs from the contract (missing name, wrong field): keep it, list it in your reply.
Do not commit. Do not touch other files.

## Final reply (5 lines max)
File path, tests written, how many fail with NotImplementedError, case ids skipped or doubtful, skeleton mismatches.
