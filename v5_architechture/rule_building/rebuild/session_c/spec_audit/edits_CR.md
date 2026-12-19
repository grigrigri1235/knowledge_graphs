# Edits CR: contracts, run side (2026-12-19)

Package CR from `fixes_general.md` section 3. Issues: SA-18, 19, 25 (formula.md), 26, 27, 28, 29, 31, 39, 49, 50 (fact_eval), 52 (questions, formula).
Three groups. Each group is one Sonnet implementer. No file is in two groups.

| group | files (`RB/contracts/`) | issues | edits |
|---|---|---|---|
| G1 | `formula.md`, `helpers.md` | SA-18, 25, 26, 28, 52 | 17 |
| G2 | `fact_eval.md`, `window.md`, `questions.md` | SA-18, 19, 39, 50, 52 | 28 |
| G3 | `guard.md`, `replay.md`, `paid_gate.md` | SA-27, 29, 31, 49 | 10 |

Rules for implementers.
- Line numbers in anchors are at HEAD d9b21f6. Apply edits in one file from the bottom up, or match on the quoted first and last lines. Line numbers shift after each edit.
- Copy new text as written. Do not reword.
- Commit only your group's files by name: `Spec fix CR: <group> <one line>`. Never `git add -A`.
- Code is not edited. Tests are not edited.

## Notes for the lead
- `PG-106` is not in `paid_gate.md` at HEAD. The SA-27 "test talk" part has nothing to remove. The grep check passes already.
- `guard.md` already has `B24a`. So the B24 split adds `B24b`, `B24c`, `B24d`, not `B24a-c`.
- The loop reply texts live in `PC/vendor/tgr/repro_online/episode.py`, not `PC/v5/guard.py`. G3 copied them from there.
- F2 gap for R3 and SHEET: code caps W1 at 12,000 chars too (`WIDE_CHARS`). Code also applies W1 to mention windows. F2 wording names neither. `window.md` follows code. R3 `sec_6` should match.
- Amendment SC-F2-3 cites T44 for "sum = Python sum". The right row is T47. LOG fixes it (row SC-CR-G1-5).
- Code facts left as is (not in CR issues): `EvalResult.value` type hint is narrower than what `evaluate(allow_value=True)` returns. Guard B24a says "every Exception"; code catches `BaseException` minus `PaidCallRefused`, `KeyboardInterrupt`, `SystemExit`. `Guard.load` on an O with no `tools` likely raises `AttributeError`, because `_read_rules` runs outside a try (not run).

## Group G1: `RB/contracts/formula.md`, `RB/contracts/helpers.md`
Implementer budget: about 25k tokens.

All paths below are relative to `RB/contracts/`. Apply edits in order E1..E17. Each anchor is unique in its file (checked with grep at write time).

### G1-E1. formula.md — public call rule names allow_value
- Issues: SA-18
- Source: 77c128e (`PC/v5/formula/evaluate.py`:505-518 at HEAD; caller `PC/v5/fact_eval.py`:280); ruling r2
- Anchor:
```
Public call rule (added 2026-12-19, part 4 retro): `evaluate` returns a bool or blocks. Any final non-bool value (number, string, date) blocks as `not_bool`. To test a number-valued function, compare it: `f(x) > 22.9`.
```
- Action: replace
- New text:
```
Public call rule: `evaluate` returns a bool or blocks. Any final non-bool value (number, string, date) blocks as `not_bool`. To test a number-valued function, compare it: `f(x) > 22.9`.
One exception: `evaluate(..., allow_value=True)` also returns a final int, float or text value (B17a). Only `fact_eval` passes it, for a code item read as a bare name.
```

### G1-E2. formula.md — Interface: check.py heading
- Issues: SA-52
- Source: ruling r8 (add headings, no prose↔table conversion)
- Anchor (lines 12-13):
```
```python
# check.py
```
- Action: replace
- New text:
````
### check.py

```python
````

### G1-E3. formula.md — Interface: add ACCEPTED_FORMS
- Issues: SA-26
- Source: 647e154 (`PC/v5/formula/check.py`:127-147 at HEAD); amendment SC-F1-4
- Anchor:
```
REFUSED_FORMS: Mapping[str, tuple[str, ...]]     # label -> >=2 sample expressions (NODE_SAMPLES)
```
- Action: replace
- New text:
```
ACCEPTED_FORMS: Mapping[str, tuple[str, ...]]    # label -> sample expressions that pass check_expr (B37, B37a)
REFUSED_FORMS: Mapping[str, tuple[str, ...]]     # label -> >=2 sample expressions (NODE_SAMPLES)
```

### G1-E4. formula.md — delete dead rewrite_events_tools line
- Issues: SA-25
- Source: A2-X36 (B47 already deleted the function); summary SA-25
- Anchor (line 37, the whole line plus its newline):
```
# rewrite_events_tools: deleted [A2-X36]
```
- Action: delete (remove the line and its trailing newline; the `def names_used` docstring line above and `def content_problems` below become adjacent)

### G1-E5. formula.md — Interface: evaluate.py heading
- Issues: SA-52
- Source: ruling r8
- Anchor (lines 42-44):
```
    """Parse only (mode 'eval'); raises FormulaSyntaxError [S16]. For field checks in draft_checks."""

# evaluate.py
```
- Action: replace
- New text:
````
    """Parse only (mode 'eval'); raises FormulaSyntaxError [S16]. For field checks in draft_checks."""
```

### evaluate.py

```python
````

### G1-E6. formula.md — EvalResult.value type
- Issues: SA-18
- Source: 77c128e
- Anchor:
```
    value: bool | None                           # the bool when not blocked, else None
```
- Action: replace
- New text:
```
    value: bool | int | float | str | None       # the bool when not blocked, else None; int, float or text only with allow_value=True (B17a)
```
(Code note: the annotation in `evaluate.py`:39 still says `bool | None`. The contract states what the call returns.)

### G1-E7. formula.md — evaluate signature + condition.py heading
- Issues: SA-18, SA-52
- Source: 77c128e (`evaluate.py`:505); ruling r8
- Anchor (lines 69-72):
```
def evaluate(expr: str, env: Env) -> EvalResult: ...
    """Check, then run. Never raises. Any fault gives blocked=True. No FormulaFault exists; fact_eval turns blocked=True into its own Fault(kind, ...). [S17]"""

# condition.py
```
- Action: replace
- New text:
````
def evaluate(expr: str, env: Env, *, allow_value: bool = False) -> EvalResult: ...
    """Check, then run. Never raises. Any fault gives blocked=True. No FormulaFault exists; fact_eval turns blocked=True into its own Fault(kind, ...). [S17]
    allow_value=True: a final int, float or text value is returned, not blocked (B17a). Default False: bool only (B17)."""
```

### condition.py

```python
````

### G1-E8. formula.md — Interface: language_spec.py heading
- Issues: SA-52
- Source: ruling r8
- Anchor (lines 79-81):
```
def rename_negated(text: str, atom: str, new: str) -> str: ...  # [L13] rename only occurrences of atom under an odd number of NOT

# language_spec.py
```
- Action: replace
- New text:
````
def rename_negated(text: str, atom: str, new: str) -> str: ...  # [L13] rename only occurrences of atom under an odd number of NOT
```

### language_spec.py

```python
````
(The closing fence after `def language_section()` stays as it is.)

### G1-E9. formula.md — B17a allow_value rule
- Issues: SA-18
- Source: 77c128e; test `PC/tests/v5/test_formula_eval_value_s7.py`; ruling r2
- Anchor:
```
- B17. `evaluate` returns `EvalResult(value=<bool>, blocked=False)` only when the final value is exactly True or False. Every other final value (None, 0, 1, text, list, a huge int) → blocked, kind `not_bool`. (F4.85, F4.90, F4.92)
```
- Action: insert after anchor (new line directly below)
- New text:
```
- B17a. `evaluate(expr, env, allow_value=True)` also returns `EvalResult(value=<v>, blocked=False)` when the final value's type is exactly int, float or str. A bool final value works as in B17. None, a list, a dict or any other type still blocks as `not_bool`. The value is not checked further: a NaN or inf that reaches a compare in the caller's expression blocks there (T21, T39). Only `fact_eval` passes `allow_value=True`: when an expression reads a code item as a bare name, it runs that item's `expr` this way (fact_eval B30, "code item name"). So an int-valued code item can be compared (`free_baggage_allowance > 2`). Every other caller uses the default, and B17 holds for them. [77c128e]
```

### G1-E10. formula.md — T38a row
- Issues: SA-18
- Source: 77c128e; `test_formula_eval_value_s7.py`
- Anchor:
```
| T38 | final value `1`; `0`; `'x'`; `None`; `[True]`; `10 ** 400` | blocked | `not_bool` | F4.85, F4.92 |
```
- Action: insert after anchor
- New text:
```
| T38a | `sum(t for t in [1, 2]) * 2` with `allow_value=True`; `1 + 1` with the default | 6 (int, not blocked); blocked | `not_bool` for the second | B17a [77c128e] |
```

### G1-E11. formula.md — T39a row: NaN into built-in functions
- Issues: SA-26
- Source: 647e154 (`evaluate.py`: `_deep_finite` on the `.get` key, the `db`/`shown` id, the `date` and `exists` argument)
- Anchor:
```
| T39 | a number operand or result that is NaN or ±inf, for any operator or function | blocked | `non_finite` | F4.91 |
```
- Action: insert after anchor
- New text:
```
| T39a | a NaN or ±inf alone or at any depth of a list, tuple or dict, given as the key of `x.get(k)`, the id of `db`/`shown`, or the argument of `date` or `exists` | blocked, the read is not made | `non_finite` | T39 [647e154] |
```

### G1-E12. formula.md — T47 names Python sum
- Issues: SA-26
- Source: amendment SC-F2-3; 647e154 (`evaluate.py`: `total = sum(xs)  # [T44][T47]`). SC-F2-3 cites T44, which is `round`. T47 is the `sum` value row.
- Anchor:
```
| T47 | `sum([]) == 0`; `sum([1.5, 2]) == 3.5`; `sum(r['n'] for r in rows)` | per value | | F4.75, G4.3 |
```
- Action: replace
- New text:
```
| T47 | `sum([]) == 0`; `sum([1.5, 2]) == 3.5`; `sum(r['n'] for r in rows)` | per value. The total is Python's built-in `sum` over the checked elements (bools count 1 and 0, T46). | | F4.75, G4.3, SC-F2-3 [647e154] |
```

### G1-E13. formula.md — T60a row: NaN into helpers
- Issues: SA-26
- Source: 647e154 (`evaluate.py` `_Run.helper`: `_has_none` check, then `_deep_finite` on each argument, then the call)
- Anchor:
```
| T60 | helper called with an argument that is None (e.g. a missing record) | not run; blocked | `helper_none_arg` | F4.121, F9.5 |
```
- Action: insert after anchor
- New text:
```
| T60a | helper called with an argument that is NaN or ±inf, alone or at any depth of a list, tuple or dict. The None check (T60, T61) runs first, so `h(None, nan)` gives `helper_none_arg` | not run; blocked | `non_finite` | T39 [647e154] |
```

### G1-E14. formula.md — B29a depth caps
- Issues: SA-26
- Source: 647e154 (`PC/v5/formula/condition.py`:43 `_MAX_DEPTH = 50`, :83-86; `check.py`:161, :370-371, :415-416)
- Anchor:
```
- B29. Other faults → `FormulaSyntaxError` [S16]: empty text (`empty`); unbalanced parentheses (`parens`); a missing or doubled operand (`syntax`); a lower-case `and`/`or`/`not`/`true`/`false` or any other upper-case word, or an atom not matching B26 (`bad_token`); text left after a complete condition (`syntax`). `[lead]` for the kind names. (F4.27)
```
- Action: insert after anchor
- New text:
```
- B29a. Depth cap. A condition nested more than 50 levels deep → `FormulaSyntaxError(kind="syntax")`. Each `(` and each `NOT` adds one level. Expressions have no number cap. When the parser or the checker hits Python's recursion limit, `check_expr` gives one problem `syntax` ("expression nests too deep"), and `parse_expr` and `names_used` raise `FormulaSyntaxError(kind="syntax")`. So `evaluate` refuses such an expression before it runs (B19). [647e154]
```

### G1-E15. formula.md — B37 names ACCEPTED_FORMS, B37a samples
- Issues: SA-26
- Source: 647e154 (`check.py`:127-147, `language_spec.py`:134-135); amendment SC-F1-4
- Anchor:
```
- B37. The section is generated from the same tables the checker uses: FUNCTIONS (each with its note), the accepted forms, REFUSED_FORMS labels, REFUSED_OPERATORS, VALUES. No hand-written copy. A changed table changes the section. (F4.98)
```
- Action: replace
- New text:
```
- B37. The section is generated from the same tables the checker uses: FUNCTIONS (each with its note), the `ACCEPTED_FORMS` labels (printed under "Allowed forms:"), REFUSED_FORMS labels, REFUSED_OPERATORS, VALUES. No hand-written copy. A changed table changes the section. (F4.98) [SC-F1-4]
- B37a. `ACCEPTED_FORMS` maps a label to sample expressions. The labels cover B2 and B7: constants; names; list and tuple displays; `x['k']`, `x[0]`, `x[-1]`; `x.get`; calls of FUNCTIONS and O helpers; the compare operators; `and` `or` `not`; the arithmetic operators and unary minus; list comprehension; a generator as the only argument of `min` `max` `sum` `any` `all`. The compare and arithmetic labels are built from the same operator lists the checker accepts. Every sample passes `check_expr` on a scope with type `t`, name `limit` and helper `h1` (one parameter). A test checks this. [SC-F1-4, 647e154]
```

### G1-E16. helpers.md — B20 load-time import rule and marker
- Issues: SA-28
- Source: 52cabdf, 8319260, c64230c (`PC/v5/helpers.py`:210-221, :295-297 at HEAD); ruling r2
- Anchor:
```
| B20 | A helper that passes is compiled once per `HelperSet`. Its source runs once in a namespace whose builtins are exactly `ALLOWED_BUILTINS` + `ALLOWED_EXCEPTIONS` + an import hook that serves `datetime` and `math` only (any other module → ImportError → `HelperError`) | O:168, F6.20 |
```
- Action: replace
- New text:
```
| B20 | A helper that passes is compiled once per `HelperSet`. Its source runs once in a namespace whose builtins are exactly `ALLOWED_BUILTINS` + `ALLOWED_EXCEPTIONS` + an import hook. While the source runs (load), the namespace `__name__` is the marker `"<v5 helper>"`. At load the hook serves `datetime` and `math` only, absolute imports only. Any other module or a relative import → ImportError. The helper then fails to load and is not runnable: `call` raises `HelperError` | O:168, F6.20, 52cabdf |
| B20a | After load the marker changes to `"<v5 helper loaded>"`. From then on the hook serves only the runtime allowlist `_RUNTIME_STDLIB` = `datetime math time _strptime locale _locale calendar`. These are imports that stdlib code makes while a helper runs: `datetime.strptime` imports `_strptime`. Any other import at run time → ImportError → `HelperError` (B24). The helper's own code cannot import at run time, because B6 refuses an import inside the function | 8319260, c64230c |
```

### G1-E17. helpers.md — error table lists B20a
- Issues: SA-28
- Source: 8319260, c64230c
- Anchor:
```
| `HelperError(TypeError)` | `HelperSet.call` | B19, B20, B21, B23, B24, B25, B26 |
```
- Action: replace
- New text:
```
| `HelperError(TypeError)` | `HelperSet.call` | B19, B20, B20a, B21, B23, B24, B25, B26 |
```

### G1 done check
- `grep -n "allow_value" formula.md` must hit (lines from E1, E6, E7, E9, E10).
- `grep -n "rewrite_events_tools" formula.md` must be empty.
- `grep -n "^# " formula.md` must give only line 1 (`# formula`). Inside the Interface, `grep -n "^### .*\.py$" formula.md` gives 4 lines: check.py, evaluate.py, condition.py, language_spec.py.
- `grep -c '^```' formula.md` must be even (fences balanced). Expect 8 (was 2): 4 open, 4 close, all in the Interface.
- `grep -n "ACCEPTED_FORMS" formula.md` hits (Interface, B37, B37a).
- `grep -n "Python's built-in \`sum\`" formula.md` hits (T47).
- `grep -n "_MAX_DEPTH\|more than 50 levels" formula.md` hits (B29a).
- `grep -n "_RUNTIME_STDLIB" helpers.md` and `grep -n "<v5 helper loaded>" helpers.md` hit.
- Row ids that must still be present: formula `B16 B17 B17a B29 B29a B37 B37a B47 T38 T38a T39 T39a T44 T47 T60 T60a T61`; helpers `B19 B20 B20a B21`. Check: `grep -cE "^(- |\| )(B17a|B29a|B37a|T38a|T39a|T60a)[ .]" formula.md` = 6; `grep -cE "^\| B20a " helpers.md` = 1.
- No row id renumbered: `grep -oE "^(- |\| )(B|T)[0-9]+[a-z]?" formula.md | wc -l` = 128 (122 before the edits, plus 6 new rows).

### G1 no source
- none

### G1 open
- Amendment SC-F2-3 cites T44 for "sum = Python sum". The right row is T47 (E12). LOG should fix the id in `amendments.md` (row SC-CR-G1-5 notes it).
- The code annotation `EvalResult.value: bool | None` (`evaluate.py`:39) is narrower than what `evaluate` returns with `allow_value=True`. Code is not edited in this pass. The contract states the returned types (E6).
- The S21 superseded note in `seam_decisions.md` is LOG's job (SA-25 seam part), not done here.


## Group G2: RB/contracts/fact_eval.md, RB/contracts/window.md, RB/contracts/questions.md
Implementer budget: about 35k tokens.

Note: blocks use `~~~` fences, because some texts hold triple backticks. Apply edits in the order given. Every anchor is unique in its file (checked). An anchor or new-text block whose first line is empty starts with a newline character; keep it, so headings get a blank line before them.

### G2-E1. fact_eval.md — fault table row 11: call_arg/target_id cases
- Issues: SA-18
- Source: f5dea36 (code at HEAD `fact_eval.py` `_arg_value`)
- Anchor:
~~~
| 11 | `unbound_name` [B-X6]: a name not bound (includes `<tool>__target` of an unknown-effect tool) | expression | blocking value |
~~~
- Action: replace
- New text:
~~~
| 11 | `unbound_name` [B-X6]: a name not bound. This includes `<tool>__target` of an unknown-effect tool. It also includes a `call_arg` or `target_id` name of another tool, an absent arg, or a None arg value (B30). | expression | blocking value |
~~~

### G2-E2. fact_eval.md — one Question parts section: heading and merged intro
- Issues: SA-50
- Source: F7 (fixes_general.md sec 2); stage2.md B16/B19 [AR-C2-R2]; ruling r8 (headings)
- Anchor:
~~~

B16. Question fact without skip:
~~~
- Action: replace
- New text:
~~~


### Question parts

One merged rule set covers every question part. It joins the base rules with stage2 R2 [AR-C2-R2], R6 [AR-C3-R6] and R12 [AR-C4-R12]. The rows below are final text. No later row amends an earlier one.

| case | what runs | rows |
|---|---|---|
| question part with `expr: null` (the non_code item's own fact) | the question alone: set answer, else `questions.ask` | B16-B20 |
| question part with an `expr`: a code item, a subtype `test`, or a parent part `p` that reaches one non_code item `q` | the part's own `expr`, with `q` read as its answer | B19a |
| a part that reaches two or more non_code items, or two parts that each reach one | nothing: stage2 makes the fact a stub (`reaches several questions`, stage2 B19). The stub gives fault 10. | B8 |
| `key_args` sent to `questions.ask` | O item names mapped to arg paths | B19b |
| a fact read as a bare name inside a part | that fact's own result, listed in `inner` | B22a, B30 |

A fact has at most one question part. It is the last atom of its combine (B21). A code part with a question has source `question`. It runs its own expression with `q`. It is not read from the database.

B16. Question fact without skip:
~~~

### G2-E3. fact_eval.md — B19 rewritten as final text, split
- Issues: SA-50
- Source: code at HEAD `fact_eval.py` `_question_part`, `_ask_once` (3b82584, f5dea36)
- Anchor:
~~~
B19. When the combine reaches question part `a`: (0) the `K` entry is `compiled.questions["questions"][id]` [S35]; the windows callable is called here, once per check, memoized by the guard [S41]; (1) if `a`'s question id has an entry in `ctx.set_answers`, use it and do not call `ask`: `block` → part `a` = the fact's blocking value; `allow` → part `a` = `not` blocking value; `how` stays `combine`, no fault, `allowed_unclear` False, no backend, no window. fact_eval owns set answers; `ask(set_answer=…)` is for direct callers only [G3-A1]; (2) else call `questions.ask(entry, ctx.pending, ctx.windows, ctx.backend, set_answer=None, cache=ctx.cache)`, where `entry` is the K entry with its `key_args` mapped to arg paths (B19b). The result is kept for the rest of this `evaluate` call, so a fact and its twin that share a question id ask once. (G6.27, F6.91)
~~~
- Action: replace
- New text:
~~~
B19. Plain question part (`expr: null`). When the combine reaches question part `a`:
  - (0) The K entry is `compiled.questions["questions"][id]`. [S35] The windows callable is called only when an ask is needed, at most once per check. [S41]
  - (1) Set answer. If the part's question id has an entry in `ctx.set_answers`, use it and do not call `ask`. `block` → part `a` = the fact's blocking value. `allow` → part `a` = `not` blocking value. `how` stays `combine`. No fault, `allowed_unclear` False, no backend, no window, `FactResult.question` None. fact_eval owns set answers. `ask(set_answer=…)` is for direct callers only. [G3-A1]
  - (2) Else, with no backend → fault 13. With no window (`ctx.windows` None, or it returns None) → fault 17. Else call `questions.ask(entry, ctx.pending, windows, ctx.backend, set_answer=None, cache=ctx.cache)`. `windows` is the `Windows` value from (0). `entry` is the K entry with its `key_args` mapped to arg paths (B19b).
  - The result is kept for the rest of this `evaluate` call. So a fact and its twin that share a question id ask once. (G6.27, F6.91)
~~~

### G2-E4. fact_eval.md — B19a rewritten as final text, 2340-char line split
- Issues: SA-50
- Source: code at HEAD `fact_eval.py` `_question_code_part`, `_q_value`, `_b19a_question` (3b82584); [AR-C3-R6]
- Anchor:
~~~
B19a. Code or subtype part with source `question`. [AR-C3-R6] A part with source `question` and a non-null `expr` (stage2 B16, B19: a code item, a subtype `test`, or a parent part `p` that reaches one non_code item `q`) is never run as the question alone. fact_eval runs its `expr` with `formula.evaluate` in the B11 env, like a code part, and B12 applies to the result. The env binds the bare name of `q` (the `item` of the part's own K entry) lazily. Reading it gives `q`'s value: (1) If the K entry has a `skip`, it runs first in the same env: true → `skip_value`, no ask, no set-answer lookup; a fault or non-bool → fault 16 `skip_fault`, blocking value (B4). (2) Else B19 steps (0) and (2) with that K id, sharing the per-call memo: `yes` → True, `no` → False (empty window included). (3) `unclear_allow` → B20: the whole fact takes `entry["allow"][fact name]`. A code or subtype fact is never in that map (stage2 B31: only facts whose `item` is `q`), so the result is fault 15 `unclear`, blocking value. `unclear_block`, `error`, no backend, no window → faults 15, 14, 13, 17 as for a plain question part, blocking value. `AnswerPending` / `StaleAnswer` → B5. (4) Set answers for `q`'s K id (B19 (1)): `block` → the part takes the fact's blocking value and the expr is not run (how `combine`, no fault). `allow` → the expr runs with `q` read as True; if the part is not the blocking value, that is the part; else it runs again with `q` read as False and that run gives the part. In both runs (1) still runs first. A fault in either run ends the fact (B3). So a set `allow` never drops the code test in the expr. If the expr never reads `q` (short-circuit), no question is asked, no window is built, and `FactResult.question` is None. Otherwise `FactResult.question` is `q`'s QResult, or what B19 (1) gives for a set answer. A non_code item name that is not the `item` of the part's own K entry is unbound: fault 11 (B9). A part with source `question` and `expr: null` (the non_code item's own fact, stage2 B17) runs B16-B20 unchanged. Spec: sec 4 accepts O item names as bare values, and sec 7 "what stays open" row 1 (`not q` in a code item lets a "no" through) only holds if the expr runs with `q` as its answer. Sec 7 "what code checks": when the allowing answer is not known, an unclear answer blocks even with `on_unclear` allow.
~~~
- Action: replace
- New text:
~~~
B19a. Question part with an `expr`. [AR-C3-R6] This is a part with source `question` and a non-null `expr`: a code item, a subtype `test`, or a parent part `p` that reaches one non_code item `q` (stage2 B16, B19). It is never run as the question alone.
  - Run. fact_eval runs its `expr` with `formula.evaluate` in the B11 env, like a code part. B12 applies to the result.
  - Binding. The env binds the bare name of `q` (the `item` of the part's own K entry) lazily. Any other non_code item name is unbound: fault 11 (B9).
  - Reading `q`, step 1. If the K entry has a `skip`, it runs first in the same env. True → `q` reads as `skip_value`: no ask, no set-answer lookup. A fault or a non-bool → fault 16 `skip_fault`, blocking value (B4).
  - Reading `q`, step 2. Else B19 steps (0) and (2) run with that K id and share the per-call memo. `yes` → True. `no` → False (empty window included). `AnswerPending` / `StaleAnswer` → B5.
  - Unclear and errors. `unclear_allow` gives fault 15 `unclear`, blocking value. The reason: a code or subtype fact is never in the entry's `allow` map (stage2 B31 lists only facts whose `item` is `q`). `unclear_block`, `error`, no backend, no window → faults 15, 14, 13, 17, blocking value.
  - Set answer `block` for `q`'s K id. The part takes the fact's blocking value. The expr is not run. `how` is `combine`, no fault.
  - Set answer `allow` for `q`'s K id. The expr runs with `q` read as True. If that value is not the blocking value, it is the part. Else the expr runs again with `q` read as False, and that run gives the part. In both runs step 1 (skip) still runs first. A fault in either run ends the fact (B3). So a set `allow` never drops the code test in the expr.
  - `FactResult.question`. It is `q`'s QResult when the expr read an asked `q`, directly or through a nested fact. It is None when the expr never reads `q` (short-circuit: no question, no window), and when `q` came from a skip or a set answer.
  - Why. Spec sec 4 accepts O item names as bare values. Spec sec 7 "what stays open" row 1 (`not q` in a code item lets a "no" through) holds only if the expr runs with `q` as its answer. Spec sec 7 "what code checks": when the allowing answer is not known, an unclear answer blocks even with `on_unclear` allow.
~~~

### G2-E5. fact_eval.md — B19b split into short lines (same meaning)
- Issues: SA-50
- Source: format only; ruling r8; code at HEAD `fact_eval.py` `_keyed_by_path`
- Anchor:
~~~
B19b. Key args by arg path. [AR-C4-R12] `questions.json` `key_args` holds O item names (stage2 B45). `Pending.args` is keyed by arg path (guard B31). So the entry fact_eval gives to `questions.ask` (B19 (2), also when called from B19a) is a copy of the K entry with each `key_args` name mapped: a `call_arg` item → its `path`; a `target_id` item → the `target_arg` of its `tool`. Order is kept. A path that comes up twice is kept once, at its first place. Every other key is unchanged. `compiled.questions` is not changed. A name that maps to nothing (not a `call_arg` or `target_id` item of O, or a `target_id` whose tool has no `target_arg`) is passed unchanged; questions B28 then renders `<name>=<missing>`. No fault. fact_eval does not re-check that the item's tool is the pending action; the build does (ontology B54, draft_checks B29, B37). `key_args: []` stays `[]`. The mapping is not applied on the set-answer path (B19 (1)): no `ask` call is made there. Example: `key_args: ["cancel_pending_order__order_id"]`, `pending.args == {"order_id": "#W5918442", "reason": …}` → the action line is `Action: cancel_pending_order order_id=#W5918442`. `["renew_loan__target"]` with `target_arg` `loan_id` → `Action: renew_loan loan_id=L1`. (F6.61, F6.63, E2E-030)
~~~
- Action: replace
- New text:
~~~
B19b. Key args by arg path. [AR-C4-R12] `questions.json` `key_args` holds O item names (stage2 B45). `Pending.args` is keyed by arg path (guard B31). So the entry fact_eval gives to `questions.ask` (B19 (2), also from B19a) is a copy of the K entry with each `key_args` name mapped:
  - a `call_arg` item → its `path`;
  - a `target_id` item → the `target_arg` of its `tool`.
  - Order is kept. A path that comes up twice is kept once, at its first place. Every other key is unchanged. `compiled.questions` is not changed. `key_args: []` stays `[]`.
  - A name that maps to nothing is passed unchanged: not a `call_arg` or `target_id` item of O, or a `target_id` whose tool has no `target_arg`. questions B28 then renders `<name>=<missing>`. No fault.
  - fact_eval does not re-check that the item's tool is the pending action. The build does (ontology B54, draft_checks B29, B37).
  - The mapping is not applied on the set-answer path (B19 (1)), because no `ask` call is made there.
  - Example: `key_args: ["cancel_pending_order__order_id"]`, `pending.args == {"order_id": "#W5918442", "reason": …}` → the action line is `Action: cancel_pending_order order_id=#W5918442`. `["renew_loan__target"]` with `target_arg` `loan_id` → `Action: renew_loan loan_id=L1`. (F6.61, F6.63, E2E-030)
~~~

### G2-E6. fact_eval.md — heading after the Question parts rows
- Issues: SA-50
- Source: ruling r8 (headings)
- Anchor:
~~~

B21. Construction checks,
~~~
- Action: replace
- New text:
~~~


### Construction checks

B21. Construction checks,
~~~

### G2-E7. fact_eval.md — heading before evaluation order and nested facts
- Issues: SA-50
- Source: ruling r8 (headings)
- Anchor:
~~~

B22. `evaluate(names, ctx)`
~~~
- Action: replace
- New text:
~~~


### Order, nested facts and events

B22. `evaluate(names, ctx)`
~~~

### G2-E8. fact_eval.md — B24 split under 800 chars (same text)
- Issues: SA-50
- Source: format only (800-char line rule, brief_sub)
- Anchor:
~~~
B24. `log_event` item: part `a` with source `event` and key `log_event: {tool, arg, ok}`. Value is True when some event in `ctx.db.events()` (dicts `{tool, real, args, ok, output}`, oldest first) has: O action name (`event["tool"]`, not `event["real"]`) equal to `log_event.tool`; [S42, S49] `ok` matching (`ok is True` → the event `ok` is True; `ok is False` → not done; `ok is None` → either); and, when `arg` is set, the context value matches (see below). Otherwise False. [B-X9] When `arg` is set, the context value is `ctx.pending.args[n]`, where `n` is the pending arg path named by the one Bind for the event arg's `refers_to` (S36). An event whose `args` is None, or lacks `arg`, does not match. Event and pending args both use O arg paths. [B-X9] Only executed calls are events; a blocked call is never one. (F6.23, G6.34, G6.16)
~~~
- Action: replace
- New text:
~~~
B24. `log_event` item: part `a` with source `event` and key `log_event: {tool, arg, ok}`. Value is True when some event in `ctx.db.events()` (dicts `{tool, real, args, ok, output}`, oldest first) has: O action name (`event["tool"]`, not `event["real"]`) equal to `log_event.tool`; [S42, S49] `ok` matching (`ok is True` → the event `ok` is True; `ok is False` → not done; `ok is None` → either); and, when `arg` is set, the context value matches (see below). Otherwise False. [B-X9]
  - When `arg` is set, the context value is `ctx.pending.args[n]`, where `n` is the pending arg path named by the one Bind for the event arg's `refers_to` (S36). An event whose `args` is None, or lacks `arg`, does not match. Event and pending args both use O arg paths. [B-X9] Only executed calls are events; a blocked call is never one. (F6.23, G6.34, G6.16)
~~~

### G2-E9. fact_eval.md — B30 prose and table: call_arg/target_id binding, allow_value
- Issues: SA-18
- Source: f5dea36, 77c128e (code at HEAD `fact_eval.py` `_resolve`, `_arg_value`; `formula/evaluate.py` `evaluate`)
- Anchor: lines 111-124 of the file at HEAD, before any edit here (line numbers shift after earlier edits, so match by text). The block runs from the line that starts `B29. `FactResult.value`` to the table row below, both included. It holds the B29 line (kept unchanged in the new text), the B30 line, a blank line and the bare-name table. First line, start copied exactly:
~~~
B29. `FactResult.value` is a `bool` on every path except `how == "pending"`, where it is None. [S40] (F6.17)
~~~
Last line, copied exactly:
~~~
| 0 or 2+ binds | fault 20 `unbound_source` | two args refer to `t` |
~~~
- Action: replace
- New text:
~~~
B29. `FactResult.value` is a `bool` on every path except `how == "pending"`, where it is None. [S40] (F6.17)

### Bare names

B30. Bare names at run time. [S36] [B-X14] Names resolve lazily and never as None. Each kind binds as below.
  - `db_field` `t__f` binds through the one `stage2.bind_sources(o, action, t)` Bind: arg via → `db(t, args[arg])`; fk via → the target row's fk field. None record → fault 1 `missing_record`. Absent field → fault 2 `missing_field`. 0 or 2+ binds, or the bound arg absent from `pending.args` → fault 20 `unbound_source`, blocking value.
  - `call_arg` `{tool}__{path}` → `pending.args[path]`. `target_id` `{tool}__target` → `pending.args[<target_arg of the pending tool>]`. The item's `tool` must be the pending action. Another tool's arg, an absent arg, a tool with no `target_arg`, or a None value → fault 11 `unbound_name`. [f5dea36]
  - A subtype name, or a code item that has its own compiled fact → that fact's value (B22a).
  - Any other code item name → its `expr`, run in the same env with `formula.evaluate(expr, env, allow_value=True)`. The value may be a bool, int, float or str. So an int-valued code item can be a bare name inside a comparison. The part itself must still end as a bool (B12). [77c128e]
  - A code item that gives None, or reaches itself, → fault 19 `internal`. A blocked run → that run's fault kind.
  - A non_code item name → its answer value, only inside a part whose K entry is that item (B19a). [AR-C3-R6] Elsewhere it is unbound: fault 11.
  - A `log_event` name → the B24 value.

| bare name | resolves to | example |
|---|---|---|
| `db_field` `t__f`, arg via | `db(t, args[arg])['f']` | `reservation__status` with arg `reservation_id` → `db('reservation', args['reservation_id'])['status']` |
| `db_field` `t__f`, fk via | `db(t, <fk field of the target row>)['f']` | `user__tier` via `reservation.user_id` |
| `db_field`, record None | fault 1 `missing_record` | `db('reservation', 'zz')` is None |
| `db_field`, field absent | fault 2 `missing_field` | row has no `status` |
| `db_field`, 0 or 2+ binds, or bound arg absent | fault 20 `unbound_source` | two args refer to `t` |
| `call_arg` `{tool}__{path}` | `pending.args[path]` [f5dea36] | `cancel_pending_order__order_id` → `args['order_id']` |
| `target_id` `{tool}__target` | `pending.args[<target_arg>]` [f5dea36] | `renew_loan__target` with `target_arg` `loan_id` → `args['loan_id']` |
| `call_arg` / `target_id`: other tool, arg absent or None, no `target_arg` | fault 11 `unbound_name` | `renew_loan__loan_id` while the pending action is `cancel_pending_order` |
| subtype name, or code item with its own fact | its compiled fact value (B22a) | `is_basic_economy` |
| code item name, no own fact | its expr, run with `allow_value=True`: bool, int, float or str [77c128e] | `refund_total` in `refund_total > 100` |
| code item gives None, or reaches itself | fault 19 `internal` | |
| non_code item name, in a part whose K entry is that item | its answer value (B19a) [AR-C3-R6] | `user_confirmed` in `member__tenure > 5 and user_confirmed` |
| `log_event` name | the B24 value | `cancel_done` |
~~~

### G2-E10. fact_eval.md — heading before the test rows
- Issues: SA-50
- Source: ruling r8 (headings)
- Anchor:
~~~

B31. Test: a part whose backend raises
~~~
- Action: replace
- New text:
~~~

### Tests and twins

B31. Test: a part whose backend raises
~~~

### G2-E11. window.md — B17a new row: has_id overlap
- Issues: SA-39
- Source: 3526fde (code at HEAD `window.py` `has_id`)
- Anchor:
~~~
| B17 | `has_id(text, id)`: true when `id` occurs in `text` with no letter, digit or `_` directly before or after, comparing case-insensitively. `#`, `-`, spaces, other punctuation next to it are fine. (F6.51) |
~~~
- Action: replace
- New text:
~~~
| B17 | `has_id(text, id)`: true when `id` occurs in `text` with no letter, digit or `_` directly before or after, comparing case-insensitively. `#`, `-`, spaces, other punctuation next to it are fine. (F6.51) |
| B17a | `has_id` tries every start position, overlapping ones included. The id counts when any one occurrence has a clean edge on both sides. Example: `has_id("xa-a-a", "a-a")` is true; the occurrence that starts at the second `a` has `-` before it and the text end after it. `has_id("xa-a", "a-a")` is false. (3526fde) |
~~~

### G2-E12. window.md — B50w covers every record-free write; B50x final text
- Issues: SA-19
- Source: 83b25f9 (P4-R2), 267c9c6; ruling r2; code at HEAD `window.py` `windows`, `_extend`, `widen`
- Anchor:
~~~
| B50w | Variant of B50 (W2): a write tool with no `refers_to` arg (today: transfer) can never anchor a window. Its fallback window gets every user/agent message after the floor, newest first, while added text stays within `WIDE_CHARS`; stops at the first that does not fit. Base B50 messages are kept and not counted. `kind="fallback"`, `wide="chat"`. |
| B50x | `widen` (W1): same cap rule, agent messages only, base messages not counted, floor applies, no tool output. |
~~~
- Action: replace
- New text:
~~~
| B50w | W2, wide chat. A record-free write gets a wider fallback window. Record-free write: pending kind update, create or unknown (B5), O `writes` true, and no arg with `refers_to`. Transfer is one case, not the only one. Its fallback window adds every user and agent message after the floor, newest first, while the added text stays within `WIDE_CHARS`=12,000 chars. It stops at the first message that does not fit. Base B50 messages are kept and not counted. The result is in conversation order. `kind="fallback"`, `retry=None`, `wide="chat"`. W2 runs only on the fallback path. A record-free update whose target value is mentioned gets a mention window and no W2. [P4-R2] (83b25f9) |
| B50x | W1, widen. `widen(ws, quote_from)` runs in `questions.ask` for every question (questions B41). It acts only when `quote_from` is `agent`, `pool` is not empty, and `wide` is None. It adds agent messages after the floor, newest first, to `first` and to `retry` (when present). Each window has its own `WIDE_CHARS` cap. Base messages are kept and not counted. It applies to mention and fallback windows. It sets `wide="agent"`. A W2 window is never widened again. A `respond` pending has an empty pool, so it is never widened. No tool output. (267c9c6) |
~~~

### G2-E13. window.md — new window-case table (same as report sec_6, F2)
- Issues: SA-19
- Source: F2 (fixes_general.md sec 2); code at HEAD `window.py`, `questions.py`:211 (83b25f9, 267c9c6)
- Anchor:
~~~
### Edge cases
~~~
- Action: replace
- New text:
~~~
### Window cases (base, W2, W1)
The fallback window has three cases: base, W2 and W1. W1 also widens mention windows. No window holds tool output (M1, B3).

| case | when | messages | `kind` | `wide` | `window_type` logged |
|---|---|---|---|---|---|
| Base (B50) | no counted mention; pending is not a record-free write | last agent message + last 2 user turns after the floor | `fallback` | None | `generic_v5` |
| W2, wide chat (B50w) | no counted mention; pending is a record-free write (update, create or unknown; no arg with `refers_to`) | base messages + every user and agent message after the floor, newest first, added text within 12,000 chars | `fallback` | `chat` | `wide_chat` |
| W1, widen (B50x) | question with `quote_from: agent`; `pool` not empty; not already wide | the window (first, and retry when present) + every agent message after the floor, newest first, added text within 12,000 chars per window | `mention` or `fallback` | `agent` | `wide_agent` |

`questions` sets `window_type` from `wide` (questions B41). The base value is `generic_v5`.

### Edge cases
~~~

### G2-E14. window.md — Files: window_type values
- Issues: SA-19
- Source: 267c9c6 (code at HEAD `questions.py`:211)
- Anchor:
~~~
the window type (S44: `generic_v5` is now a window kind).
~~~
- Action: replace
- New text:
~~~
the window type (`generic_v5`, `wide_chat` or `wide_agent`; see Window cases).
~~~

### G2-E15. questions.md — heading: Two-call flow
- Issues: SA-52
- Source: ruling r8 (headings)
- Anchor:
~~~
## Behavior

| # | Call 1
~~~
- Action: replace
- New text:
~~~
## Behavior

### Two-call flow

| # | Call 1
~~~

### G2-E16. questions.md — heading: Unclear answers
- Issues: SA-52
- Source: ruling r8 (headings)
- Anchor:
~~~

B10. Answer `unclear` is turned
~~~
- Action: replace
- New text:
~~~


### Unclear answers (`on_unclear`)

B10. Answer `unclear` is turned
~~~

### G2-E17. questions.md — heading: Empty window
- Issues: SA-52
- Source: ruling r8 (headings)
- Anchor:
~~~

B14. [B-X28] [1e:20] Empty window:
~~~
- Action: replace
- New text:
~~~


### Empty window

B14. [B-X28] [1e:20] Empty window:
~~~

### G2-E18. questions.md — heading: Set answers
- Issues: SA-52
- Source: ruling r8 (headings)
- Anchor:
~~~

B17. Set answers:
~~~
- Action: replace
- New text:
~~~


### Set answers

B17. Set answers:
~~~

### G2-E19. questions.md — heading: Quote check
- Issues: SA-52
- Source: ruling r8 (headings)
- Anchor:
~~~

B19. Quote check applies
~~~
- Action: replace
- New text:
~~~


### Quote check

B19. Quote check applies
~~~

### G2-E20. questions.md — heading: Reply parsing
- Issues: SA-52
- Source: ruling r8 (headings)
- Anchor:
~~~

B27. `parse_answer`
~~~
- Action: replace
- New text:
~~~


### Reply parsing

B27. `parse_answer`
~~~

### G2-E21. questions.md — heading: Request text
- Issues: SA-52
- Source: ruling r8 (headings)
- Anchor:
~~~

B28. Key arguments:
~~~
- Action: replace
- New text:
~~~


### Request text

B28. Key arguments:
~~~

### G2-E22. questions.md — heading: Cache
- Issues: SA-52
- Source: ruling r8 (headings)
- Anchor:
~~~

B33. Cache:
~~~
- Action: replace
- New text:
~~~


### Cache

B33. Cache:
~~~

### G2-E23. questions.md — heading: No backend and backend errors
- Issues: SA-52
- Source: ruling r8 (headings)
- Anchor:
~~~

B35. No backend:
~~~
- Action: replace
- New text:
~~~


### No backend and backend errors

B35. No backend:
~~~

### G2-E24. questions.md — heading: Other rules
- Issues: SA-52
- Source: ruling r8 (headings)
- Anchor:
~~~

B39. Questions in one check
~~~
- Action: replace
- New text:
~~~


### Other rules

B39. Questions in one check
~~~

### G2-E25. questions.md — B17 merged with B18a (final text)
- Issues: SA-52
- Source: [G3-A1] [1e:19]; code at HEAD `questions.py` `ask` lines 203-219
- Anchor:
~~~
B17. Set answers: `set_answer` is `block` or `allow` (B18a) → no backend call, no quote check, no cache use. `block` → outcome `unclear_block`; `allow` → outcome `unclear_allow`. Both: `answer` None, detail `set answer`, branch `set_answer`, `calls` (), `quote` None. [G3-A1] `[1e:19]` It beats the empty-window rule (checked first). Any other `set_answer` value → `QuestionEntryError`. (F6.91)
~~~
- Action: replace
- New text:
~~~
B17. Set answers: `set_answer` is `block`, `allow` or None. A set answer gives no backend call, no quote check and no cache use. `block` → outcome `unclear_block`. `allow` → outcome `unclear_allow`, with no check of the entry's `allow` map. Both: `answer` None, detail `set answer`, branch `set_answer`, `calls` (), `quote` None. The set answer is checked first, so it beats no backend and the empty-window rule (B42). Any other `set_answer` value → `QuestionEntryError`. [G3-A1] `[1e:19]` (F6.91)
~~~

### G2-E26. questions.md — B18a history note removed
- Issues: SA-52
- Source: [1e:19]; code at HEAD `replay.py` `--policy`
- Anchor:
~~~
B18a. [1e:19] Set answers are stored per question as `block` or `allow`, never `yes`/`no`; `NOT` never flips them. `replay --policy` takes `allow|block|unclear`. This replaces the `yes`/`no` set values in B17.
~~~
- Action: replace
- New text:
~~~
B18a. Set answers are stored per question as `block` or `allow`, never `yes` or `no`. `replay --policy` takes `allow`, `block` or `unclear` (replay owns how each maps). [1e:19]
~~~

### G2-E27. questions.md — B27 final text; repeated key named
- Issues: SA-52
- Source: [G3-A2]; bf5c5cf (code at HEAD `questions.py` `parse_answer`, `_no_dupes`)
- Anchor:
~~~
B27. `parse_answer`: raw must be one JSON object. Keys allowed: `answer`, `quote`, `missing`. `answer` required and one of `yes|no|unclear`; `quote` and `missing` optional strings (default `""`). Bad JSON, a non-object, an extra key, a wrong type, or an answer outside the set → `None` → status `invalid`. Leading/trailing whitespace and one surrounding ```` ``` ```` fence, whose opening may carry the info string `json` followed by whitespace, is tolerated; nothing else. [G3-A2] (G6.8, G6.12)
~~~
- Action: replace
- New text:
~~~
B27. `parse_answer`: raw must be one JSON object. Keys allowed: `answer`, `quote`, `missing`. `answer` is required and one of `yes|no|unclear`. `quote` and `missing` are optional strings (default `""`). Bad JSON, a non-object, an extra key, a repeated key, a wrong type, or an answer outside the set → `None` → status `invalid`. Leading and trailing whitespace is tolerated. One surrounding ```` ``` ```` fence is tolerated too. Its opening may carry the info string `json` followed by whitespace. Nothing else is tolerated. [G3-A2] (bf5c5cf) (G6.8, G6.12)
~~~

### G2-E28. questions.md — B28 final text
- Issues: SA-52
- Source: [B-X29] [AR-C4-R12]; code at HEAD `questions.py` `render_request`
- Anchor:
~~~
B28. Key arguments: the user text names the action and the entry's `key_args`, each as `name=value` from `pending.args`. In `name=value`, a `str` value is written as is. Others: `json.dumps(v, ensure_ascii=False, separators=(",", ":"))`. [B-X29] `key_args` has 0 to 2 names. A name absent from `pending.args` renders `name=<missing>`. More than 2 names → `QuestionEntryError`. Each name in the entry `ask` receives is an arg path, a key of `pending.args`, and is shown as it is. `ask` does no mapping from O item names. `questions.json` holds O item names; fact_eval maps them to arg paths before it calls `ask` (fact_eval B19b). A direct caller passes arg paths. [AR-C4-R12] (F6.61, F6.64)
~~~
- Action: replace
- New text:
~~~
B28. Key arguments: the user text names the action and the entry's `key_args`, each as `name=value` from `pending.args`. `key_args` has 0 to 2 names. More than 2 names → `QuestionEntryError`. Each name is an arg path, a key of `pending.args`, and is shown as it is. `ask` does no mapping from O item names. `questions.json` holds O item names, and fact_eval maps them to arg paths before it calls `ask` (fact_eval B19b). A direct caller passes arg paths. A `str` value is written as is. Other values: `json.dumps(v, ensure_ascii=False, separators=(",", ":"))`. A name absent from `pending.args` renders `name=<missing>`. [B-X29] [AR-C4-R12] (F6.61, F6.64)
~~~
### G2 done check
Run in `RB/contracts/`.
- `grep -n "allow_value" fact_eval.md` must hit (2 lines: B30 bullet and B30 table row).
- `awk 'length>800' fact_eval.md` must be empty.
- `grep -n "^### Question parts" fact_eval.md` must hit.
- `grep -n "f5dea36" fact_eval.md` must hit.
- `grep -n "today: transfer" window.md` must be empty.
- `grep -n "kind update, create or unknown" window.md` must hit (B50w).
- `grep -n "^### Window cases" window.md` must hit; `grep -n "wide_chat" window.md` must hit.
- `grep -n "^| B17a |" window.md` must hit.
- `grep -n "This replaces the" questions.md` must be empty.
- `grep -c "^### " questions.md` must be 10 (new headings under Behavior).
- Row ids still present: fact_eval `B1`-`B32` with `B19a`, `B19b`, `B22a` (check `grep -c "^B[0-9]*[a-z]*\. " fact_eval.md` = 35); fault table rows 1-20; window `B1`-`B65` plus `B50w`, `B50x`, new `B17a`; questions `T1`-`T5`, `B1`-`B46`, `B18a`.
- These checks were run on a temp copy with all edits applied in order: all passed.

### G2 no source
- none

### G2 open
- F2 says W1 adds "all agent messages". Code caps the added text at `WIDE_CHARS`=12,000 per window (`window.py` `_extend`). The window table follows code. The report table (R3, sec_6) should name the cap too.
- F2 opens with "the fallback window has three cases". Code also applies W1 to mention windows (`widen` ignores `kind`). The table states both. R3 should match.
- `questions.md` line 51 is 878 chars (Interface). No 800-char rule covers questions.md, so it is left.

## Group G3: RB/contracts/guard.md, RB/contracts/replay.md, RB/contracts/paid_gate.md
Implementer budget: about 25k tokens.

Paths: RB = `v5_architechture/rule_building/rebuild/`. All anchors copied with `sed -n` from the files at HEAD (d9b21f6).

Note on row ids. `guard.md` already has a row `B24a` (exception catch, line 137). It is kept as is. The new rows from the B24 split are `B24b`, `B24c`, `B24d`. They are not `B24a-c`, because ids are never renumbered.

Note on reply texts. The loop reply texts are not in `PC/v5/guard.py`. They are in `PC/vendor/tgr/repro_online/episode.py` (`run_episode`, lines 140-195 at HEAD, last change 0a16c46). They are copied from there. The `unknown_tool` text and the pending text are copied from `PC/v5/guard.py` lines 28-31.

### G3-E1. guard.md — Interface: `EpisodeGuard.check` signature
- Issues: SA-29 (B24 consistency)
- Source: 837a927 (R5-loop); `PC/v5/guard.py` `EpisodeGuard.check` at HEAD
- Anchor (line 45):
```
    def check(self, state: dict, executed: list[dict], msg: dict, index: int) -> dict: ...  # rec dict
```
- Action: replace
- New text:
```
    def check(self, state: dict, executed: list[dict], msg: dict, index: int, pos: int = 0, replies: "Sequence[dict]" = ()) -> dict: ...  # rec dict (B24)
```

### G3-E2. guard.md — Load: circuit keys must be O tools, no fallback
- Issues: SA-29 ("tools fallback removed")
- Source: f3fd904; `PC/v5/guard.py`:284-293 at HEAD
- Anchor (line 56):
```
| B2 | `load` parses the `logic` of every rule with `formula.parse_condition` after `IMPLIES`. A parse error, or an action in `logic` that differs from the rule's circuit key → `GuardLoadError`. (G6.2, F5.3) |
```
- Action: insert after anchor
- New text:
```
| B2a | `load` checks every `circuits` key against the names in `compiled.o.tools`. A key that is not a tool name → problem `circuit '<key>': not a tool of O.json`. A `tools` value that is not a list → problem `compiled O: tools is not a list`. Both end in `GuardLoadError`. The check always runs. The old fallback that skipped it for an O object without `tools` is removed. Reason: a circuit key that is no tool is never selected, so its calls would get `no_rule` allows. (F4-3, f3fd904) |
```

### G3-E3. guard.md — Episode protocol: split B24, Source column, cap per message, loop table
- Issues: SA-29, SA-49
- Source: plan_multicall D1-D6; user Q4 = C; review A3 F1, F2 (0a16c46); 837a927 (R5-loop); AR-C2-R5; AR-C4-R10; `PC/vendor/tgr/repro_online/episode.py` and `PC/v5/guard.py` at HEAD
- Anchor: lines 131-142, the heading `### Episode protocol (`EpisodeGuard`)` through the `B28a` row. Line 143 (blank) and `### What the guard does not do` stay.
  - First line (131): `### Episode protocol (`EpisodeGuard`)`
  - Line 135: `| B23 | `new_episode()` returns a fresh state dict `{"records": []}`. [B-X18] Two episodes never share state. (inv a 5.4) |`
  - Last line (142): `| B28a | Adapter `online_guard(guard, *, make_conversation=...) -> OnlineGuard` (`v5/guard.py`) wraps a real `Guard` in an `EpisodeGuard`. Methods: `new_episode() -> dict`, `check(state, executed, msg, index, pos=0, replies=()) -> dict`, `commit(state, rec) -> None`. `check` returns the B24 keys plus the keys `run_episode` reads: `action_allowed` (`not blocked`), `usage` (`{"cost_usd": 0.0, "n_llm_calls": 0}`, a $0 guard) and `seconds` (float, check wall time). [R5-loop, D1-D6] |`
- Action: replace lines 131-142
- New text:
```
### Episode protocol (`EpisodeGuard`)

The Source column holds every tag of a row. The tag kinds are explained at the top of the file.

| # | Rule | Source |
|---|---|---|
| B23 | `new_episode()` returns a fresh state dict `{"records": []}`. Two episodes never share state. | B-X18; inv a 5.4 |
| B24 | `EpisodeGuard.check(state, executed, msg, index, pos=0, replies=())` checks one call per run. `msg` is the assistant message cut to calls `0..pos`. Call `pos` is the one checked. `executed` is the history before `msg`. `replies` are the tool messages of calls `0..pos-1`, in order. Those calls already ran. `check` builds `executed + [msg] + replies`, calls `conversation.parse` (no new constructor) and calls `Guard.check`. The checked step has `index == len(executed)` and the given `pos`. This is the same (index, pos) as offline replay. The loop calls `check` right before each call runs, so the live DB is read again for each call (state B5, B5a). | Q4 = C; AR-C2-R5; R5-loop (837a927); S47; G6.32 |
| B24a | `EpisodeGuard.check` catches every `Exception` except `PaidCallRefused`. It returns `blocked = True`, decision `block`, reason `guard_error`, error text in `errors`. | B-X17 |
| B24b | Return keys: `blocked` (bool, True when the decision is not `allow`), `feedback_text` (the B10 message, else `""`), `decision`, `record` (`CheckRecord.to_json()`). `record["step"]` is the `index` argument. A message with several calls is not blocked for that reason. No step at (index, pos) → `blocked = True`, decision `block`, reason `guard_error`. That happens only when `msg` is not an assistant message. | plan_multicall D6; AR-C4-R10; guard.py `EpisodeGuard.check` |
| B24c | An assistant message with no tool calls is one reply step (`kind == "reply"`, action `respond`). This holds also when its content is None or `""` (conversation B6). It is checked like any reply. With no `respond` rule it is allowed, reason `no_rule`. | AR-C4-R10 |
| B24d | The episode loop `run_episode` (`vendor/tgr/repro_online/episode.py`) takes the calls of one assistant message in order. It handles each case as in "Episode loop" below. `executed` gets the assistant message cut to the calls that ran, plus their replies. It gets nothing when no call ran. `executed` holds no blocked step and no feedback message. In `messages`, every `tool_call_id` gets exactly one reply, in call order. `max_num_steps` (default 30) counts calls that ran (`env.step`). | plan_multicall D1, D2, D4, D5; review A3 F1 (0a16c46); B-X16; B-X18; inv a 5.4 |
| B25 | A `pending` decision is returned as `blocked = True` with `feedback_text` = `Guard answer pending: this step cannot be decided until the answer arrives.` Online runs use a live backend, so this is a fail-closed fallback only. | 1e:17; F1.9; guard.py `_PENDING_TEXT` |
| B26 | `commit(state, rec)` appends only `rec["record"]` to `state["records"]`. A blocked call never enters the executed history. | B-X18; G6.16 |
| B27 | `cap` (default 3) and `consecutive` count per assistant message. A message with a guard-blocked call adds 1. A message with no guard-blocked call resets the count to 0. A message cut short by invalid arguments, with no guard block, leaves the count as it was. When the count has reached `cap`, the next blocked call runs anyway (`cap_override`), and the count restarts at 0. So a later blocked call of the same message is blocked again. The guard blocks as usual and does not read the cap. | plan_multicall D3; review A3 F2 (0a16c46); inv a 5.4 |
| B28 | The vendor key names `blocked` and `feedback_text` are taken from the v4 inventory, not read from code. The builder checks them against `vendor/repro_online/episode.py` after the $0 guard lands. | lead |
| B28a | Adapter `online_guard(guard, *, make_conversation=...) -> OnlineGuard` (`v5/guard.py`) wraps a real `Guard` in an `EpisodeGuard`. Methods: `new_episode() -> dict`, `check(state, executed, msg, index, pos=0, replies=()) -> dict`, `commit(state, rec) -> None`. `check` returns the B24b keys plus the keys `run_episode` reads: `action_allowed` (`not blocked`), `usage` (`{"cost_usd": 0.0, "n_llm_calls": 0}`, a $0 guard) and `seconds` (float, check wall time). | R5-loop; plan_multicall D1-D6 |

### Episode loop (B24d, B27)

One row per case, for one assistant message. `k` is the 1-based position of the blocked or bad call in the message. "Log value" names fields of the `run_episode` result: one `attempts` entry per checked call, and the totals `n_blocks`, `n_cap_overrides`, `n_invalid_args`. Source: `vendor/tgr/repro_online/episode.py` at HEAD (0a16c46); plan_multicall D1, D4; review A3 F1, F2.

| Case | What the loop does | Reply text | Log value |
|---|---|---|---|
| reply step (no tool calls), allowed | sends it to the user (`env.step`) | the user's answer | attempt, `blocked` false |
| reply step, blocked | does not send it. The agent gets the feedback as a system note after its message and writes a new turn | `feedback_text`, or `BLOCKED by policy guardrail.` when it is empty | attempt, `blocked` true, `feedback`; counts in `n_blocks` |
| call, allowed | runs it (`env.step`) | the tool output | attempt, `blocked` false |
| call, blocked by the guard | does not run it. Does not run any later call of the message | this call: `feedback_text`, or `BLOCKED by policy guardrail.` when it is empty. Later calls: `not run: call k was blocked` | attempt, `blocked` true, `feedback`; counts in `n_blocks` |
| call, real name is no O tool | the guard blocks it (decision table, reason `unknown_tool`). The loop then acts as for a blocked call | `BLOCKED by policy guardrail: unknown tool <name>.` | as a blocked call; record `reason` is `unknown_tool` |
| reply step or call, blocked, count at `cap` | runs it anyway (`env.step`) and calls `guard.commit`. The count restarts at 0 | the user's answer or the tool output | attempt, `cap_override` true, `blocked` false; counts in `n_cap_overrides` |
| call arguments are not valid JSON | does not run it and does not send it to the guard. Later calls are not run. Earlier calls stay run | this call: `invalid arguments: call k was not run, its arguments are not valid JSON (<error type>: <error text>). Send the call again with valid JSON arguments.` Later calls: `not run: call k was blocked` | no attempt; `n_invalid_args` + 1; not in `n_blocks` |
| call ends the episode (`done`) | runs no later call. The loop stops after this message | later calls: `not run: episode ended` | `done` true |
| step limit reached inside a message | runs no later call | later calls: `not run: step limit reached` | no attempt |
```

### G3-E4. guard.md — Not in scope: the runner is built
- Issues: SA-29
- Source: 837a927 (R5-loop), 0a16c46
- Anchor (line 217):
```
| text the agent finally sees, cap override | the online runner (not built) |
```
- Action: replace
- New text:
```
| text the agent finally sees, cap override, replies for calls not run | the episode loop `run_episode` (`vendor/tgr/repro_online/episode.py`); its rules are stated in B24d, B27 and "Episode loop" |
```

### G3-E5. paid_gate.md — B11 split, test talk out, side routes row
- Issues: SA-27
- Source: AR-C4-R11; efcf007; A1-X30, A1-X33
- Anchor (line 40, whole row, 1174 chars). First chars: `| B11 | After `install()`, importing or calling the vendor modules`. Last chars: `The same holds for a `grpc`, `pycurl` or `uvloop` loaded before `install()`. [AR-C4-R11, F5-6] (a §5.5, §6.1, b P3) |`. The row is the only line that starts with `| B11 |`.
- Action: replace the whole line 40
- New text:
```
| B11 | After `install()`, importing or calling the vendor modules `utility.utils`, `policy_pipeline.llm`, `method_tgr.llm`, `repro_runtime.calls`, `repro_core.llm`, `repro_core.taubench_run`, `exp_core.models` raises `PaidCallRefused` (`path="tgr_judge"` for the judge modules, `path="client"` for `utility.utils`). The gate blocks at the import finder, so no module body runs. A module name matches when it equals a listed name or ends with `.<listed name>`. [A1-X30] The finder also refuses import of `grpc`, `pycurl`, `uvloop`. [A1-X33] `install()` with a listed module already in `sys.modules` replaces every public callable of that module with a refuser. [A1-X30] (a §5.5, §6.1, b P3) |
| B11a | A public class defined in a listed module, or in `grpc`, `pycurl` or `uvloop`, loaded before `install()`, stays bound to the class. The class refuses when it is built and when a public method is called. So `isinstance`, `issubclass` and `except <module>.<Class>` on that name still work. Only a class that cannot be patched is replaced by a refuser. [AR-C4-R11] |
| B11b | The gate also closes the side routes in "Side routes" below. (efcf007) |
```

### G3-E6. paid_gate.md — Side routes list
- Issues: SA-27
- Source: efcf007 (F5-1 to F5-9, F6-1 to F6-4); `PC/v5/paid_gate.py` at HEAD (module docstring "Stated limit" lines, `_trap_function`, `_vendor_source`, `_linecache_on_stack`, `_stop_forkserver`, `_script_words`, `_MAX_HOOK_DEPTH`, `_add_fragments`)
- Anchor (line 51, last row of the Behavior table):
```
| B24 | A test of the gate itself (`tests/v5/test_paid_gate.py`) proves each of B3, B4, B6, B8, B9, B11, B12, B13, B18 with a deliberate bad call and a `PaidCallRefused` assertion. It also tests each refused event of B22. [A1-X33] No call leaves the machine because the hook fires first. (F8.5) |
```
- Action: insert after anchor (a blank line first, then the text; `## Files` follows after one more blank line)
- New text:
```

### Side routes (B11b)

What the gate also blocks after `install()`, by class. This is what is blocked, not how. Source: efcf007, `paid_gate.py` at HEAD.

| Class | What is blocked |
|---|---|
| trap bodies | Every reference to a plain function of a listed module refuses, also one taken before `install()`: a dict value, a `functools.partial`, a default argument, a bound method. Stated limit: a function with a closure keeps its body when another reference holds it. |
| owned classes kept | See B11a. |
| module keys | A listed module loaded before `install()` is found by its `sys.modules` key. One imported under a bare name (`import llm` from `repro_core/`) is found by its file path. |
| source and pyc reads | Opening a listed module's source or bytecode file for reading is refused. Bytecode forms: `__pycache__/<mod>.<tag>.pyc`, a sourceless `<mod>.pyc`, and the `PYTHONPYCACHEPREFIX` form. |
| linecache | Allowed, not blocked: `linecache` may read a vendor source file (tracebacks). That runs no module body. |
| relative reads | Every relative read is checked against the cwd, missing or not. Only a bare-name `os.open` of a name missing in the cwd is skipped. Stated limit: the `open` audit event carries no `dir_fd`. |
| forkserver stop | A `multiprocessing` forkserver running at `install()` is stopped. So a later start passes the spawn check (B22). A failed stop fails `install()`. |
| shell tokenizer | With `install(allow_subprocess=True)`, a command that starts a network tool (`curl`, `wget`, `ssh`, `az` and others) is still refused. Quoted text stays one word. A shell `-c` script, `eval`, wrappers such as `env` or `timeout`, and command substitution are scanned too, nested up to depth 8. |
| hook depth | An audit event raised inside the gate's own hook (a signal handler, a GC finalizer) is checked like any other. Nesting deeper than 8 is refused. |
| fragment normpath | `forbid_reads` fragments are stored after `os.path.normpath`. So `./data/facts`, `data//facts` and `data/facts/` match like `data/facts`. |
```

### G3-E7. replay.md — arm folder as root
- Issues: SA-31
- Source: 743ba54; `PC/v5/replay.py`:103-105 at HEAD
- Anchor (line 64):
```
| B7 | Each line is one JSON object. `domain` and `arm` come from the folder names `<set>/<domain>/<arm>/episodes.jsonl`. `load_saved(domain=...)` given → a row folder whose domain differs raises `ReplayError` (never relabel); matching rows keep their domain. Else `domain` = the folder two levels above `episodes.jsonl`; fewer than three parent folders under the given root → `ReplayError`. [G3-A4] (G6.15) |
```
- Action: insert after anchor
- New text:
```
| B7a | With no `domain` given, a `path` folder that holds `episodes.jsonl` directly is an arm folder. That → `ReplayError`. The message asks for the set root (`<set>/<domain>/<arm>/episodes.jsonl`) or a domain. Reason: set and domain would then come from folders above the given root. (743ba54) |
```

### G3-E8. replay.md — answers folder check
- Issues: SA-31
- Source: 743ba54; `PC/v5/replay.py`:348-351 at HEAD
- Anchor (line 86):
```
| B19 | With `--backend file`, a question with no answer file yet makes the check `pending` (see guard B-table). The backend records the request; replay only counts. (U7, G6.9) |
```
- Action: insert after anchor
- New text:
```
| B19a | With `--backend file`, answers are read from `--answers`, or from `<out>/answers` when `--answers` is not given. A path that exists and is not a folder → `ReplayError`, exit 2. (743ba54) |
```

### G3-E9. replay.md — `Guard.load` gets the build dir
- Issues: SA-31
- Source: 743ba54; `PC/v5/replay.py`:336-352 at HEAD; guard B1
- Anchor (line 115):
```
| B33 | In `main`: `inputs = envload.load_domain(domain)`. `main` reads O with `v5.ontology.load(<compiled>/O.json)`, through the module attribute at call time, before `state.source_for(inputs, o)` and `Guard.load` [G3-A3]. A missing env package gives the empty DB; any other `EnvLoadError` ends the run with exit 2. `GuardLoadError` → exit 2, every problem printed. Conversation domain differs from compiled O domain → `ReplayError`, exit 2. [B-X34] (F6.95–F6.98, X.4) |
```
- Action: insert after anchor
- New text:
```
| B33a | `main` passes the build run folder to `Guard.load`: the parent folder of `--compiled`. `Guard.load` then reads `<parent>/compiled/` (guard B1). `main` reads `O.json` from `--compiled` itself. So `--compiled` is expected to be `<run>/compiled`. With any other folder name, `Guard.load` reads `<parent>/compiled/`, not the given folder. (743ba54) |
```

### G3-E10. replay.md — Files row for `--compiled`
- Issues: SA-31
- Source: 743ba54
- Anchor (line 133):
```
| `--compiled DIR` | `compiled/` of a build run. Read through `Guard.load`. |
```
- Action: replace
- New text:
```
| `--compiled DIR` | `<run>/compiled/` of a build run. `O.json` is read from it. `Guard.load` gets `<run>` (B33a). |
```

### G3 done check
- `grep -n "PG-106" RB/contracts/paid_gate.md` must be empty. (It is already empty at HEAD: `git log -S PG-106` on the file finds nothing. The test talk was the `F5-6` tag and the `TypeError` clause, removed by G3-E5.)
- `grep -n "F5-6" RB/contracts/paid_gate.md` must be empty.
- `awk 'length>800' RB/contracts/guard.md` must be empty.
- `grep -n "superseded" RB/contracts/guard.md` must be empty.
- `grep -n "not run: call k was blocked" RB/contracts/guard.md` must hit.
- `grep -n "not run: episode ended\|not run: step limit reached\|unknown tool <name>\|invalid arguments: call k" RB/contracts/guard.md` must hit 4 lines.
- `grep -n "count per assistant message" RB/contracts/guard.md` must hit (B27).
- `grep -n "f3fd904" RB/contracts/guard.md` must hit (B2a).
- `grep -n "not built" RB/contracts/guard.md` must be empty.
- `grep -n "linecache\|forkserver\|normpath\|PYTHONPYCACHEPREFIX" RB/contracts/paid_gate.md` must hit.
- `grep -n "743ba54" RB/contracts/replay.md` must hit 3 lines (B7a, B19a, B33a).
- Row ids, guard.md: `grep -cE '^\| B(2|2a|23|24|24a|24b|24c|24d|25|26|27|28|28a) \|' guard.md` = 13.
- Row ids, paid_gate.md: `grep -cE '^\| B(11|11a|11b|12|24) \|' paid_gate.md` = 5.
- Row ids, replay.md: `grep -cE '^\| B(7|7a|19|19a|33|33a) \|' replay.md` = 6.

### G3 no source
- none

### G3 open
- The caller named the new rows `B24a-c`. `B24a` already exists (exception catch, cited in `guard.py`:36 and :553). So the new rows are `B24b-d`.
- The reply texts live in `vendor/tgr/repro_online/episode.py`, not in `PC/v5/guard.py`. Copied from episode.py.
- B24a says "every `Exception` except `PaidCallRefused`". Code catches `BaseException` and lets `PaidCallRefused`, `KeyboardInterrupt`, `SystemExit` through (`guard.py`:38, :553). Not in SA-29/49, left as is.
- After f3fd904, an O object with no `tools` attribute likely raises `AttributeError` from `Guard.load`, not `GuardLoadError`, because `_read_rules` runs outside a try (`guard.py`:188, :288). B2a does not claim either. Not checked by a run.
- B28 names `vendor/repro_online/episode.py`. The file is at `vendor/tgr/repro_online/episode.py`. Text kept, tag only moved.


## Amendment rows

For LOG. Copy into `RB/amendments.md`. One row per contract edit that changes meaning.

| id | file | row | change (one line) | source |
|---|---|---|---|---|
| SC-CR-G1-1 | `formula` | Interface `evaluate`, `EvalResult.value`, public call rule, B17a, T38a | `evaluate(expr, env, *, allow_value=False)`; with True a final int, float or text value is returned; only `fact_eval` passes it, for a code item read as a bare name | 77c128e; ruling r2 |
| SC-CR-G1-2 | `formula` | Interface, B37, B37a | `check.ACCEPTED_FORMS` (label → samples) is named; the section prints its labels; every sample passes `check_expr` | SC-F1-4; 647e154 |
| SC-CR-G1-3 | `formula` | T39a, T60a | a NaN or ±inf into a helper (helper not run) or into `.get` key, `db`/`shown` id, `date`, `exists` blocks as `non_finite`; the None check runs first | 647e154 |
| SC-CR-G1-4 | `formula` | B29a | condition depth cap 50 (each `(` and `NOT` is a level) → `syntax`; expressions at Python's recursion limit → `syntax` ("expression nests too deep") | 647e154 |
| SC-CR-G1-5 | `formula` | T47 | `sum` is Python's built-in `sum`; SC-F2-3 cites T44 (`round`), the right row is T47 | SC-F2-3; 647e154 |
| SC-CR-G1-6 | `formula` | Interface | dead `# rewrite_events_tools: deleted [A2-X36]` line removed | A2-X36; SA-25 |
| SC-CR-G1-7 | `helpers` | B20, B20a, error table | load uses marker `__name__ = "<v5 helper>"` and serves `datetime`, `math`; after load marker `"<v5 helper loaded>"`, only `_RUNTIME_STDLIB` (`datetime math time _strptime locale _locale calendar`) passes | 52cabdf, 8319260, c64230c; ruling r2 |
| SC-CR-G2-1 | fact_eval.md | B30, fault row 11 | `call_arg` / `target_id` bare names bind to `pending.args` (pending tool only); other tool, absent or None arg → `unbound_name` | f5dea36 |
| SC-CR-G2-2 | fact_eval.md | B30 | a code item with no own fact runs with `evaluate(allow_value=True)`: bool, int, float or str; None or self-reach → `internal` | 77c128e |
| SC-CR-G2-3 | fact_eval.md | B30 | `db_field` with the bound arg absent from `pending.args` → `unbound_source` (was: only 0 or 2+ binds) | 8c2e5c3 (code at HEAD) |
| SC-CR-G2-4 | fact_eval.md | Question parts, B19, B19a | one merged question-part section; `ask` gets the `Windows` value; `FactResult.question` None on skip or set-answer paths | F7; 3b82584 (code at HEAD) |
| SC-CR-G2-5 | window.md | B50w, Window cases | W2 covers every record-free write (update, create, unknown; `writes` true; no `refers_to` arg), fallback path only | 83b25f9 (P4-R2) |
| SC-CR-G2-6 | window.md | B50x, Files | W1 final text: agent quote only, mention and fallback windows, own cap per window, never after W2; `window_type` values named | 267c9c6 |
| SC-CR-G2-7 | window.md | B17a (new) | `has_id` tries overlapping occurrences | 3526fde |
| SC-CR-G2-8 | questions.md | B17, B18a | set answers merged into final text; `allow` → `unclear_allow` with no `allow`-map check | G3-A1, 1e:19 |
| SC-CR-G2-9 | questions.md | B27 | a repeated JSON key makes the reply invalid | bf5c5cf |
| SC-CR-G3-1 | guard | Interface | `EpisodeGuard.check` signature gets `pos=0, replies=()`, as built. | 837a927 (R5-loop) |
| SC-CR-G3-2 | guard | B2a (new) | Load checks every circuit key against `compiled.o.tools`; the old skip for an O without `tools` is removed. | f3fd904 |
| SC-CR-G3-3 | guard | B24, B24b, B24c, B24d (new b-d) | B24 split into check args (B24), return keys (B24b), reply step (B24c), loop rules (B24d). No rule changed. Episode table gets one Source column. | SA-49; R4 |
| SC-CR-G3-4 | guard | B24 (history) | History moved out: plan D3 said `cap`/`consecutive` count per call; superseded 2026-12-19 by review A3 F2, they count per message. The "D3 superseded" note is removed from B24. | plan_multicall D3; review A3 F2 (0a16c46) |
| SC-CR-G3-5 | guard | B24 (history) | History moved out: the `several_calls` block (AR-C2-R5, 080250e) was removed by R5-loop D6. B24b now states only the live rule. | plan_multicall D6; 837a927 |
| SC-CR-G3-6 | guard | B27 | Cap counts per assistant message; a bad-args message with no guard block leaves the count; after an override the count restarts at 0; default cap 3. | plan_multicall D3; review A3 F2 (0a16c46) |
| SC-CR-G3-7 | guard | Episode loop table (new, under B24d) | Loop cases with exact reply texts: `not run: call k was blocked`, `not run: episode ended`, `not run: step limit reached`, `invalid arguments: ...`, `unknown tool <name>`, blocked reply step as system note; log values. | plan_multicall D1, D4; review A3 F1, F2; vendor episode.py at HEAD (0a16c46) |
| SC-CR-G3-8 | guard | B25 | Pending `feedback_text` given as the exact code text. | `PC/v5/guard.py` `_PENDING_TEXT` |
| SC-CR-G3-9 | guard | B24b | `record["step"]` is the `index` argument (episode message index). | `PC/v5/guard.py` `EpisodeGuard.check` (LEAD-7) |
| SC-CR-G3-10 | guard | Not in scope | The online runner is built: `run_episode` in `vendor/tgr/repro_online/episode.py`, rules in B24d, B27. | 837a927; 0a16c46 |
| SC-CR-G3-11 | paid_gate | B11, B11a, B11b (new a-b) | B11 split: class binding moves to B11a; the `TypeError` clause and `F5-6` test tag are removed. | AR-C4-R11; SA-27 |
| SC-CR-G3-12 | paid_gate | Side routes (new, under B11b) | What the F5/F6 hardening blocks, by class: trap bodies, module keys, source and pyc reads, linecache allowed, relative reads, forkserver stop, shell tokenizer, hook depth, fragment normpath. | efcf007 |
| SC-CR-G3-13 | replay | B7a (new) | No domain and an arm folder as root → `ReplayError`. | 743ba54 |
| SC-CR-G3-14 | replay | B19a (new) | Answers folder is `--answers` or `<out>/answers`; an existing non-folder path → `ReplayError`, exit 2. | 743ba54 |
| SC-CR-G3-15 | replay | B33a (new), Files `--compiled` | `main` passes the parent of `--compiled` (the build run folder) to `Guard.load`. | 743ba54 |
