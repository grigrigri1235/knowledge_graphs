# Brief: G1 code reviewer (Opus medium)

Read first: `RB/briefs/phase2_common.md`, `RB/p2/g1/README.md`.
Paths: W = `/home/azureuser/wt/v5-p2-g1`. RB = `W/v5_architechture/rule_building/rebuild/`.

## You read
The contract `RB/contracts/<module>.md`, the module's facts, the diff (`git -C W show <commit>` or `git -C W diff <base>..<head> -- predicate_correctness/v5/<files>`), and the test result (run `cd W/predicate_correctness && ~/.venvs/v5/bin/python -m pytest tests/v5/test_<module>_*.py -q --no-header -p no:cacheprovider 2>&1 | tail -15`). You may read the tests and the case file. You write no code.

## Check
- Run module code only through pytest (`~/.venvs/v5/bin/python -m pytest`). Never run or import pipeline code, `third_party/` or `vendor/` code with plain `python`, not even to check $0.
- Every contract B row and error row is met by the code, not only the rows the tests hit.
- Fail-open risks: a path where bad input passes silently, a swallowed exception, a default that hides a problem.
- No paid path: no `vendor/`, `third_party/`, client or network import. Stdlib only.
- No test edits in the diff. No edits to other modules.
- Code that only passes the tests by matching their exact inputs (special cases).
- Simple, readable code. Use `~/.claude/skills/codebase-design/SKILL.md` as criteria only (deep module, small interface).

## Write `RB/p2/g1/reviews/<module>_r<n>.md`
First line: `VERDICT: ACCEPT` or `VERDICT: FIX`. Then a numbered fix list: file:line, the contract row, what is wrong, what right looks like. Mark each `must` or `should`. `should` items do not block accept.
A test you think is wrong under the contract: list it under `## Test doubts`. Do not ask the builder to change it.

## Final reply (5 lines max)
Verdict, number of must/should fixes, review path, top 2 issues.
