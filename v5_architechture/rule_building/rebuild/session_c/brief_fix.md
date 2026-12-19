Read this whole file before starting.

# Session C fix brief (test writers and builders, 2026-12-19)

**pytest exists only in `~/.venvs/v5`. Always run `cd /home/azureuser/code_projects/predicate_correctness && ~/.venvs/v5/bin/python -m pytest tests/v5/<file> -q`. Never stub pytest or skip running tests.**

Root `/home/azureuser/code_projects`, branch `v5-extract`, main checkout. RB = `v5_architechture/rule_building/rebuild/`.
Read first: `RB/briefs/phase2_common.md` sections 1, 2, 4. Then your row in `RB/session_c/fix_batch.md`.
Other agents work in the same checkout at the same time. Commit only named paths (never `git add -A`, never `git commit -a`). If `.git/index.lock` exists, wait 10 s and retry.
Run Python only as `~/.venvs/v5/bin/python`. Pytest: `cd predicate_correctness && ~/.venvs/v5/bin/python -m pytest tests/v5/<file> -q`.
Report at most 100 words. Stay under 100k tokens.

## Test writer
- Run: `cd /home/azureuser/code_projects/predicate_correctness && ~/.venvs/v5/bin/python -m pytest tests/v5/<file> -q`. Only `~/.venvs/v5` has pytest. Never stub it.
- Read `~/.claude/skills/tdd/SKILL.md` first.
- Read: the review files of your row, the module contract `RB/contracts/<module>.md`, rulings in `RB/session_c/ar_rulings_*.md` that name your module. Never read code bodies under `predicate_correctness/v5/`. Signatures you need are in the contract.
- Open each contract you are pointed at. For every public function a test calls, quote its contract row (id + return rule) in the test docstring. A ruling table gives expected values, not call shapes; the contract decides the call shape.
- One test per BLOCKER and SHOULD, named `test_<findingid>_<short>` (e.g. `test_O7_1_...`). Use the review's blind test case. Test through the public interface.
- Each test must fail on the current code for a behavior reason, not an import error. If one passes now, keep it and say so in the report.
- If the review case looks wrong against the contract, follow the contract and say so in the report.
- Write `predicate_correctness/tests/v5/test_<name>_sc_review.py`. Commit only that file: `Session C tests FX-xx`.

## Builder
- Run: `cd /home/azureuser/code_projects/predicate_correctness && ~/.venvs/v5/bin/python -m pytest tests/v5/<file> -q`. Only `~/.venvs/v5` has pytest. Never stub it.
- If your row is an e2e or seam failure, read `~/.claude/skills/diagnosing-bugs/SKILL.md` first.
- Read: the review files of your row, the test file, the module contract. Code is wrong by default.
- Edit only the code files of your row, plus its contract file and its `RB/amendments.md` row (next rule). Never edit anything under `predicate_correctness/tests/`.
- A behavior change carries its contract edit (`RB/contracts/<module>.md`) and its `RB/amendments.md` row in the same commit. The text comes from the ruling or plan row. No ruling: stop and ask the lead. A commit that only brings code to the contract says `No-contract: <reason>` in its message.
- A test you think is wrong: append a row to `RB/session_c/disputes.md` and move on.
- Done: your test file passes. Run `predicate_correctness/scripts/new_failures.sh`. Done when it shows no new failure outside your row's files. Never debug a failure on `tests/v5/known_failures.txt` or in another row's file.
- Commit only your code files, contract file and amendments row: `Session C fix FX-xx: <one line>`.
- Before the report, run `predicate_correctness/scripts/contract_drift.sh`. It lists code commits with no contract edit. A `MISSING` line for your own commit goes in your report. Ignore lines for other commits.
