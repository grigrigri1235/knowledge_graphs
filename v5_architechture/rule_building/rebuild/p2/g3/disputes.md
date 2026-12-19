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

Ruling (arbiter): the tests are wrong. The code stands. `step` is `Step.index` (the message index) everywhere replay writes or matches it. It is never the position in `conv.steps`. No user question: this does not change what the guard blocks, the cost, or the run shape.

Why:
1. guard contract, `CheckRecord.step`: "`Step.index` of the checked step (message index) [L12]".
2. replay B17: a check line is `CheckRecord.to_json()` with `conv` prefixed. Replay adds nothing else and rewrites nothing. So `checks.jsonl` `step` is the message index.
3. replay B27: an expectation is met by "the check line for that conversation and step". The match is on the row's `step` field, so it is the message index too. The expectation file example uses `3, 5, 7`, which are the assistant messages of a user/call/tool trace.
4. `errors.jsonl` `step` is typed `int | null` and not spelled out. It gets the same meaning as its sibling file: `Step.index` of the step whose check raised. One run must not write two meanings under one key. A reader joins error rows to check rows on `(conv, step)`.
5. The test file agrees with this against itself. `FakeGuard.check` returns `make_rec(step.index)`. The `msgs()` fixture puts the user message at 0, call `k` at `1 + 2k`, the reply at `1 + 2*n_calls`. So no row can ever carry `step: 0`. `test_rp_050` asserting `[0]` cannot pass under B17 with any code.

Case rows: RP-070 and RP-071 give no step numbers, so they are fine. RP-050 says "step 1" and "step 0". Read them as ordinals (second step, first step). The expected `step` value is the raising step's `Step.index`.

Required change (test writer, `test_replay_b.py`, these three tests only; fakes and fixtures stay):
- `test_rp_050_state_error_row` (`sconv("A#0", 3)`, steps at message index 1, 3, 5, 7; the guard raises at position 1 = index 3). Replace the two step asserts with:
  ```python
  assert errs == [{"conv": "A#0", "step": 3, "error": "StateError", "text": "x"}]
  assert [r["step"] for r in jl(out / "checks.jsonl")] == [1]
  ```
  `assert len(g.calls) == 2` stays.
- `test_rp_070_expectations_met` (`sconv("A#0")`, steps at index 1, 3):
  ```python
  ok = {"expectations": [{"conv": "A#0", "step": 1, "decision": "allow"}]}
  ```
- `test_rp_071_three_outcomes` (`sconv("A#0", 2)`, steps at index 1, 3, 5; `d` stays keyed by position 0, 1, 2):
  ```python
  exp = {"expectations": [
      {"conv": "A#0", "step": 1, "decision": "allow"},
      {"conv": "A#0", "step": 3, "decision": "block", "rule": "2"},
      {"conv": "A#0", "step": 5, "decision": "allow", "question": "K1", "window": "mention"}]}
  ```

Not disputed, for the lead:
- `EXPECT_MISS` (used by RP-062a, RP-062b, RP-069) has `"step": 0`. Those tests still pass, but through the "missing line" path, not the "wrong decision" path. Changing it to `"step": 1` makes them test what their case rows say. Optional.
- Wording gap: replay contract Files row for `errors.jsonl`, and case row RP-050, should say "`step` = `Step.index` of the raising step". Worth an amendment request and a line in `log.md`.

Builder changes nothing.

## RP-097, RP-101
Tests: test_rp_097_gate_refused_in_summary, test_rp_101_gate_refused_beats_pending (test_replay_c.py). They go through `main` with a `FakeGate` whose count is fixed (1, 2) and expect exit 2. Review 1 fix 2 says gate_refused = count at end minus count at start, so a static count gives 0. The tests need a gate whose count rises during the run (or a pre-run count of 0 that grows). Fixed code follows review; tests encode the old cumulative reading.

Ruling (arbiter): the tests are wrong. The code stands. `gate_refused` = `count()` at end minus `count()` at start (review replay_1 fix 2). B5 "`Gate.refused()`" reads as refusals of this run; earlier refusals in the process must not force exit 2. Tests changed (test_replay_c.py, these two only): `env.gate = FakeGate(0)` with `count` returning 0 on the first call, then 1 (RP-097) or 2 (RP-101). Intent kept: a refusal during the run gives exit 2 and `summary.json["gate_refused"]` is that int. Wording gap: B5 should say "refusals during this run"; worth an amendment.

## GD-015 (guard review 1, fix 1a)
Test: test_gd_015_reply_without_circuit_is_no_rule (test_guard_a.py). Fixture overrides `circuits={"book": ["2", "10"]}` but keeps the default rule 3 (`respond IMPLIES ...`) in `rules`. It expects a clean load and `no_rule` allow. Review 1 fix 1a says a rule not in `circuits[<its action>]` is a load problem (B19, F1.9), else it is never selected and its action allows. So the fixture should drop rule 3 from `rules`. Builder flags only a rule left out of a circuit that exists; a rule whose action has no circuit key still loads. Close the gap after the test fixture changes.

Ruling (arbiter): the test fixture is wrong. Every compiled rule must sit in `circuits[<its action>]`; a rule whose action has no circuit key is a load problem (B2 action/circuit-key match, B19, F1.9), since it could never be selected. Fixture changed (test_guard_a.py, GD-015 only): drop rule 3 from `rules`, keep `circuits={"book": ["2", "10"]}`. Asserts stay. Builder: also flag a rule whose action has no circuit key.
