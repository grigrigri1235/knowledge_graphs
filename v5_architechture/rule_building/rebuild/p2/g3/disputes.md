# G3 disputes

## FE-049
Test: `test_fe_049_fault_none_on_non_fault_paths` (test_fact_eval_b.py). Its `ctx()` helper sets `backend=None`, yet the test expects `allowf` to reach `ask` (how "allow") and `pendf` to be pending. Contract B27/row 13 and FE-132 (`test_fe_132_no_backend_blocks_without_asking`) say a question part with `backend is None` and no set answer takes the blocking value and `ask` is not called. The two tests cannot both pass. Also `allowf` and `pendf` share K1, and B19 says a shared question is asked once, so `pendf` could not be pending after `allowf` was answered. Code follows the contract; test fixture needs a backend and distinct question ids.

## RP-050, RP-070, RP-071 (replay)
Tests: `test_rp_050_state_error_row`, `test_rp_070_expectations_met`, `test_rp_071_three_outcomes`.
They treat `step` as the position in `conv.steps` (0, 1, 2). Their fake guard records carry `step.index` (message index), and the test expects `step: 0` and `step: 1` for matches and the error row.
Contract: `CheckRecord.step` is "`Step.index` of the checked step (message index)" (guard contract), and the replay expectation example uses `"step": 3, 5, 7` (message indices). `check_expectations` (RP-026..RP-039) matches on the row's `step` field. So the code uses `Step.index` for the error row and for matching. Left failing until arbiter rules.
