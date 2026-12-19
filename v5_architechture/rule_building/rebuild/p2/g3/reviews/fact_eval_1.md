# fact_eval review 1 (code at 8c2e5c3)

Verdict: **FIX** (1 contract gap, 4 small hardening fixes). No fail-open path found.

Pytest: `tests/v5 -k fact_eval` → 209 passed (FE-049 included, test already fixed), $0 guard: 0 refused calls.

## Checked and fine
- Combine: parsed once at construction; parts passed to `eval_condition` as callables, so short-circuit is lazy. Unreached parts stay None. Non-bool combine or part → `not_bool` (strict `type(v) is bool`).
- Skip: `b` first via the B17 combine; `b` true → `how="skip"`, question None, no set-answer/backend/window touch; `b` fault → blocking value, `a` not run.
- Set answers: checked before backend and windows. `block` → part `a` = bv; `allow` → not bv; bad value → `internal` fault (blocks).
- Pending/stale: caught per question, stored in the per-call memo, so a twin sharing the question id is pending too. Subtype bare names that are pending make the outer fact pending (run.pending wins over the recorded fault).
- Bare names: lazy `_Names`; the resolver fault wins over the formula's `unbound_name`. 0/2+ binds → `unbound_source`; None row → `missing_record`; absent field → `missing_field`; empty DB → `read_unknown`.
- Helper checks: unknown helper name in a part's expr → `FactBookError`; `HelperError.kind` mapped per formula B49.
- `UnknownFact` checked for every name before any work. Fact cycles → blocking value.
- Every `except Exception` ends in the blocking value. `_Abort` never leaves `evaluate`.

## Fix list
1. `predicate_correctness/v5/fact_eval.py:181-182` and `:475-477`. `PaidCallRefused` raised while resolving a bare name (a subtype fact whose question part calls `ask` → backend) is re-raised inside `formula.evaluate`. The real `formula.evaluate` "never raises; any fault gives blocked=True" (formula contract, `evaluate` docstring). So it will be swallowed and turned into a blocked result. The fact then blocks, but `PaidCallRefused` does not propagate. Contract B1, row 19, B31 [B-X7]. Fix: in `_Names.__getitem__` store the exception on `run` (e.g. `run.refused = e`) before re-raising; after `formula.evaluate` returns in `_code_part` (and in the code-item branch at `:237`), re-raise `run.refused` if set. Tests pass now only because the fake `formula.evaluate` lets exceptions through.
2. `:283-285`. `Scope.from_o(o)` failure is swallowed and `scope=None` is used. Every code part then faults at run time, silently. Not fail-open, but a bad O should fail the load. Raise `FactBookError` (B21 spirit: "raise FactBookError on a bad file").
3. `:333`, `:364`, `:384`. `bool(fact["blocking_value"])` accepts any type. A string `"false"` becomes True. B2 says the entry's `blocking_value` bool. Raise `FactBookError` when `type(...) is not bool` (same for a non-None, non-bool `if_nonexistent` at `:348-350`). `stage2.check` runs first, so low risk.
4. `:555-557`. `e.key` is read without a fallback. `backends.AnswerPending`/`StaleAnswer` only annotate `key` (tests set it by hand). If G1's real exception has no `.key`, the handler raises `AttributeError`, which `_part_fn` turns into an `internal` fault. The fact then blocks instead of going pending (B5). Use `getattr(e, "key", str(e))`.
5. `:545-547`. If `ctx.windows()` raises, `windows_done` stays False, so a second question calls it again. S41 says the callable is called at most once per check. Set `windows_done = True` before the call.

## Points for the lead (no code change asked here)
- G3-A1 not in step yet. fact_eval maps set `allow` to `not bv` with `how="combine"`. `questions.ask(set_answer="allow")` gives `unclear_allow` → `allow[fact]`. The two agree only while `allow[fact] == not bv`. Also `FactResult.question` is None on the set-answer path, but the contract says "set iff the question part ran or was set". Pick one owner.
- `:296-298` binds only `db_field`, `code`, `log_event` items and subtypes. A bare `call_arg` name or a known tool's `<tool>__target` (`target_id`) gives `unbound_name`, so the fact always blocks. B30 lists only those four kinds, so this follows the contract. But confirm that compiled exprs never use those names; otherwise correct facts over-block.
- Tests model `formula.evaluate` as a fake that lets exceptions through. No test models "never raises".

## Missing cases (ideas)
- FE-new-1: `PaidCallRefused` from a subtype bare name's question, with a `formula.evaluate` fake that catches every `Exception` and returns blocked → still propagates (fix 1).
- FE-new-2: `blocking_value: "false"` (string) → `FactBookError` (fix 3).
- FE-new-3: `Scope.from_o` raises → `FactBookError` (fix 2).
- FE-new-4: `AnswerPending` without a `.key` attribute → fact pending, not blocking (fix 4).
- FE-new-5: `ctx.windows` raises on the first question → that fact blocks; a second question in the same call does not call it again (fix 5).
- FE-new-6: a subtype bare name whose fact ends `how="allow"` → the outer part uses the allow value.
