# guard review 1

Verdict: **FIX** (1 should-fix, 5 low). No fail-open found in the check path itself.

Reviewed: `predicate_correctness/v5/guard.py` at `06d2d07` (514 lines), contract `RB/contracts/guard.md`, guard facts, notes, case ids by grep.
Tests: `tests/v5/test_guard_{a,b,c,d}.py` → 143 passed, 0 refused paid calls.
Not checked: real `formula`, `stage2`, `ontology`, `helpers` (G1/G2 skeletons; every test fakes them). Seam names and fields were checked by reading against the real `fact_eval`, `questions`, `window`, `state`, `conversation` and the skeleton signatures. They match.

## What holds (checked by reading)

| Hunt item | Result | Where |
|---|---|---|
| fault / exception in a check | block `guard_error` | 276, 287, 457 |
| missing fact result | block | 362 |
| non-bool value (also `1`, `None`, `"no"`) | block, `type(val) is not bool` | 389 |
| bad `how`, `pending` with no keys | block | 381, 387 |
| any pending key | `pending`, wins over block, never allow | 383, 396 |
| condition result not `True`/`False` | block | 403-408 |
| unknown tool | block `unknown_tool`, no facts, no state call | 297 |
| load problem | `GuardLoadError`, every `continue` in `_read_rules` adds a problem | 201-256 |
| twins | no `__bv_true` text in the file; atoms looked up by exact name only | whole file |
| polarity | rule fails only on `ok is False`, holds only on `ok is True`; no inversion | 403-406 |
| episode seam | `blocked = decision != "allow"`; zero steps, any `Exception` → blocked | 482-494 |
| `Pending.args` key = `Arg.path` | same key `fact_eval` reads (`fact_eval.py:213, 507`) | 325-328 |

## Fix list

1. **Should fix. `guard.py:231-257`, used at `306-309`. Rules that can never be selected load without a problem.**
   Load checks circuit → rule only. Two gaps:
   - (a) A rule in `rules[]` that is not listed under `circuits[<its logic action>]` loads clean. It is never selected. If it was the only rule of that action, every such step is `no_rule` → allow.
   - (b) A circuit key that is not an O action name is never matched by `tool.name` (line 301, 306). All its rules are dead. Every such step is `no_rule` → allow. This is the F3.31 `[dns]` hole class ("a camelCase real name finds no rule and is allowed").
   - Today only `stage2.check` (c)/(d) stands between this and an allow. It is a G2 skeleton here and its wording is loose ("`circuits` match `rules`").
   - Contract: Files table says the guard reads `action_names`. The code never reads it. B19, F1.9, F1.11.
   - Fix: in `_read_rules`, add a problem for every loaded rule not in `circuits[rule.action]`, and for every circuit key not in `rule_set["action_names"]`.

2. **Low. `guard.py:203, 242, 256`. Wrong error type at load.**
   `str.isdigit()` is true for `"²"`. `int("²")` raises inside `sorted(sel, key=int)`. `Guard.load` then raises a bare `ValueError`. The problems already collected (also those from `stage2.check`) are lost. Fails closed, but B1 says `GuardLoadError` with every problem. Fix: `rid.isascii() and rid.isdigit()`. Also decide `"1"` vs `"01"` (two ids, same integer; suggest a problem).

3. **Low. `guard.py:173`. `stage2.check(compiled) or []`.**
   A `None` return (a checker that forgot `return`) reads as "no problems". Fix: a return that is not a list → one problem. B1, F1.9.

4. **Low. `guard.py:276, 287, 489`. `except Exception` only.**
   `SystemExit`, `GeneratorExit` and `fact_eval._Abort` (a `BaseException` used for control flow, `fact_eval.py:66`) pass through `Guard.check` and `EpisodeGuard.check`. B14 and B24a name only `PaidCallRefused` and `KeyboardInterrupt` as passing through. Not an allow by itself: no record is returned. But the caller then decides what a crash means. Fix: catch `BaseException`, re-raise `KeyboardInterrupt` and `PaidCallRefused`. Lead's call on `SystemExit`.

5. **Low. `guard.py:157-158`. Undocumented layout.**
   `dir` may be the `compiled/` folder itself. B1 names only `<dir>/compiled/`. No test needs it. Remove it or put it in the contract.

6. **Low. `guard.py:106-116` `_walk`, `guard.py:224`.**
   - `_walk` is a third copy of the arg path walker (`state.py:150`, `window.py:112`). It is the only one that indexes lists by a digit segment. The same path can give a value in the guard and "missing" in `state`. Not fail-open (missing → fault → blocking value). Drop the list branch or share one walker.
   - `r.get("sentences") or []`: a falsy non-list (`""`, `0`, `{}`) passes as "no sentences". Check the type before the `or`.

## For the lead (contract gaps, not code faults)

- **L1. Online message with two calls (B24).** Step 2 is checked against the state before step 1. Step 1 has no output yet, so `executed_before` and `state_source.at` leave it out. Two calls that are each fine alone but not together (two payments, two cancels) both pass. Offline replay does not have this: there step 1 has an output. Not checked: whether the vendor loop runs only `tool_calls[0]`. Simple closed rule: the episode seam blocks a message with more than one call step. This changes what is blocked, so it is a user question.
- **L2. B18 vs B16.** The second check of the same step logs `calls[].cached = true`. The decision is equal, the record is not. GD-089 uses fakes and cannot see it. Fix the B18 wording.
- **L3. Polarity belt at load (idea).** For each rule tree, `formula.polarity` + `blocking_direction` must agree with `facts[atom].blocking_value`; `both` = load problem. This would make the guard independent of `stage2.check` (e)/(f). Needs an amendment: the contract says the guard only looks atoms up by name.
- **L4. `build_ok.json`.** Only presence is checked, as B1 says. The content `{"exit_code": 0}` is not read. Idea: require `exit_code == 0`.
- **L5. `args` None on an action with no rule** gives allow `no_rule` (table order wins over B31). Reasonable. Pin it with a case.

## Missing cases (ids free from GD-151)

| id idea | input | expected |
|---|---|---|
| GD-151 | rule "7" `book IMPLIES (a)` in `rules`, not in any circuit | `GuardLoadError` naming "7" (after fix 1) |
| GD-152 | circuit key `Book` not in `action_names` | `GuardLoadError` (after fix 1) |
| GD-153 | rule id `"²"` in rules and circuit | `GuardLoadError`, not `ValueError` |
| GD-154 | `stage2.check` returns `None` | `GuardLoadError` (after fix 3) |
| GD-155 | `eval_condition` returns `1`, `None`, `"yes"` (3 params) | block `guard_error`; never allow |
| GD-156 | fact value `1` (int, `== True`) in `book IMPLIES (p)` | block `guard_error` |
| GD-157 | fact `how="maybe"`, value True | block `guard_error` |
| GD-158 | fact `a` pending with keys, fact `b` non-bool | block `guard_error` (pins the order: bug before pending) |
| GD-159 | evaluate raises `SystemExit` | per lead ruling on fix 4 |
| GD-160 | known tool, `Call.args` None, no rule for the action | allow `no_rule`; `state.at` not called |
| GD-161 | unknown tool with `Call.args` None | block `unknown_tool` (not `args_error`) |
| GD-162 | episode: `state_source.at` raises `StateError` | `blocked True`, `guard_error` (B24a wins over B12) |
| GD-163 | episode: msg with 2 calls, both allow alone | per lead ruling on L1 |
| e2e-1 | after G2 merge: real `formula` + `fact_eval`, rule `A IMPLIES (NOT q__bv_true)`, backend fault | block (LEAD-8, B33) |
