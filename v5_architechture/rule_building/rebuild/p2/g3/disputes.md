# G3 disputes

## FE-049
Test: `test_fe_049_fault_none_on_non_fault_paths` (test_fact_eval_b.py). Its `ctx()` helper sets `backend=None`, yet the test expects `allowf` to reach `ask` (how "allow") and `pendf` to be pending. Contract B27/row 13 and FE-132 (`test_fe_132_no_backend_blocks_without_asking`) say a question part with `backend is None` and no set answer takes the blocking value and `ask` is not called. The two tests cannot both pass. Also `allowf` and `pendf` share K1, and B19 says a shared question is asked once, so `pendf` could not be pending after `allowf` was answered. Code follows the contract; test fixture needs a backend and distinct question ids.

Ruling (arbiter): the test is wrong. The code stands. The case row FE-049 is fine; only the fixture breaks the contract. Spec is clear, so no user question.

Three fixture faults, each against the contract:
1. `ctx()` in test_fact_eval_b.py hard-codes `backend=None` and no set answer. Row 13 / B27 / FE-132: that gives `Fault(kind="no_backend")`, blocking value, `ask` not called. So `allowf` and `pendf` can never be "allow" or "pending".
2. `allowf` and `pendf` both point at `K1`. B19: the result is kept for the rest of the `evaluate` call, so a shared id asks once. `pendf` would reuse the `unclear_allow` result. The count-based `ask` script (2nd call raises) can never fire.
3. `skipf` also points at `K1`, whose entry has `skip=None`, `skip_value=None` (the skip entry from `_question_fixture(rt, skip=True)` is thrown away). B18 takes the value from `skip_value`, and B29 says it must be a bool. So the skip fact needs an entry with `skip` set.

Required change (test writer, in `test_fe_049_fault_none_on_non_fault_paths` only; expectations stay as they are):
- Context: build with a non-None backend. Either add a `backend=None` keyword to the `ctx()` helper and pass `backend=object()` here, or build `EvalContext(db=FakeDb(), pending=Pending("act", {}, None), windows=lambda: SimpleNamespace(), backend=object())` in the test. Keep `windows` a callable returning a non-None object. Keep `set_answers` empty and `cache` None. Do not change the `ctx()` default; other tests in the file rely on `backend=None`.
- Three question ids, one per question fact:
  - `allowf`: part `a` question `K1`. Entry `K1`: `skip=None`, `facts=["allowf"]`, `allow={"allowf": True}`.
  - `pendf`: a deep copy of the fact with part `a` question `K2`. Entry `K2`: a deep copy of `K1` with `id="K2"`, `facts=["pendf"]`, `allow={"pendf": True}`.
  - `skipf`: part `a` question `K3`, part `b` expr `"SKIP"`, combine `"NOT b AND a"`. Entry `K3`: keep the dict returned by `_question_fixture(rt, skip=True)` and set `id="K3"`, `facts=["skipf"]`, `skip="SKIP"` (same text as part `b`), `skip_value=False`, `allow={"skipf": True}`.
  - `questions = {"K1": ..., "K2": ..., "K3": ...}`.
- `ask` script keyed by `entry["id"]`, not by call count: `"K1"` returns `_qres("unclear_allow")`; `"K2"` raises `AnswerPending("k")` with `.key = "k"`; any other id fails the test (the skip fact must not ask, B18).
- Expectations, unchanged: `how` for `plain, skipf, allowf, pendf` is `["combine", "skip", "allow", "pending"]`, and `fault is None` on all four.

Reference for a correct fixture of the same shape: `_mixed` in test_fact_eval_e.py (distinct ids, backend set, skip entry with `skip` set). Builder changes nothing.

## RP-050, RP-070, RP-071 (replay)
Tests: `test_rp_050_state_error_row`, `test_rp_070_expectations_met`, `test_rp_071_three_outcomes`.
They treat `step` as the position in `conv.steps` (0, 1, 2). Their fake guard records carry `step.index` (message index), and the test expects `step: 0` and `step: 1` for matches and the error row.
Contract: `CheckRecord.step` is "`Step.index` of the checked step (message index)" (guard contract), and the replay expectation example uses `"step": 3, 5, 7` (message indices). `check_expectations` (RP-026..RP-039) matches on the row's `step` field. So the code uses `Step.index` for the error row and for matching. Left failing until arbiter rules.
