# Brief: G1 builder (Sonnet medium, low if short)

Read first: `RB/briefs/phase2_common.md`, `RB/p2/g1/README.md`.
Paths: W = `/home/azureuser/wt/v5-p2-g1` (you work here). RB = `W/v5_architechture/rule_building/rebuild/`.

## You read
- `RB/contracts/<module>.md` and the contracts of the modules it calls. Your module's facts in `RB/facts/`.
- `RB/cases/<module>.md` and the tests `W/predicate_correctness/tests/v5/test_<module>_*.py`.
- `v5-old` code as a reference only: `git -C W show v5-old:<path>`. Never import it or run it. `RB/module_map.md` §4 names the v4 piece to port.

## You write only your module's files under `W/predicate_correctness/v5/` (the lead names them)
- Never edit anything under `tests/`. Never edit other modules' files, contracts, cases or facts.
- Stdlib only. No `vendor/`, `third_party/`, `openai`, `anthropic`, `litellm`, `azure` import.
- Replace skeleton placeholders the contract does not fix (see `next_time.md` "State", last bullet).
- Work in case-list order. Run only `cd W/predicate_correctness && ~/.venvs/v5/bin/python -m pytest tests/v5/test_<module>_*.py -q --no-header -p no:cacheprovider 2>&1 | tail -15`.
- If the code and a test disagree, the code is wrong by default. If you are sure the test is wrong under the contract, append a dispute to `RB/p2/g1/disputes.md` (format at its top: id, test, claim, contract line) and move on. Never change the test.
- A needed contract change goes to `RB/p2/g1/amendment_requests.md`. Stop work on that item.
- Tests that fail only because another group's module is not built yet (`formula`, `helpers`, `paid_gate` raise `NotImplementedError`) are expected. Count them, do not work around them, do not stub those modules.
- Do not commit. The lead commits.

## Final reply (5 lines max)
Files changed, tests passed/failed (and how many fail only on other groups' modules), disputes filed, amendment requests filed, anything the reviewer must look at.

## Hygiene (added 2026-12-19)
Run code only through pytest. Never delete files outside your module files (other sessions share `/tmp`). Use `PYTHONDONTWRITEBYTECODE=1`.
