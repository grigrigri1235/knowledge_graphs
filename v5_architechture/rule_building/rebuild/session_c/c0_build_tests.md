# c0: build tests BLD_22, BLD_58, BLD_59, BLD_121
Start state: BLD_22, 58, 59 already passed (G3 `paid_gate.install` merged; env_root and answer-file shape fixes from D-G2-X1..X3 already in the test files). Only BLD_121 failed.

## BLD_121 (fixed test)
- Cause 1: exit 2, `aborted at tagger`. Fixture dir `tests/fixtures/v5_smoke/airline/` did not exist (build B21/B38 read `tags.json` from it as key `tag_airline`).
- Fix 1: added `tags.json` = tagger answer `{"tools":[...]}` with all 14 airline tools (tagger contract row shape).
- Cause 2: exit 1, reason `no rules`. With no draft files every chunk gets the smoke no-draft draft, so rules = 0. Build B13 gives exit 6, B21 maps it to 1. The contract is followed. A clean smoke run needs at least one rule.
- Fix 2: added `C1.json` draft: one question item `user_confirms_cancel` and one rule `r1` (action `cancel_reservation`, condition `user_confirms_cancel`, sentence S1).
- Result: exit 0, 1 rule, no stubs, no problems, summary keys full.

## Files
- `predicate_correctness/tests/fixtures/v5_smoke/airline/tags.json` (new)
- `predicate_correctness/tests/fixtures/v5_smoke/airline/C1.json` (new)
- No test .py file changed. No code touched.

## Full suite
`pytest tests/v5 -q -p no:randomly`: 4445 passed, 4 skipped, 0 failed.

## Disputes
None. `disputes.md` created, empty.
