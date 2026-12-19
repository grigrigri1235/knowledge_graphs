# Review formula #1 (Fable high, 2026-12-19)

Verdict: **FIX** (5 fixes; 2 are fail-open at run time).
Scope read: `predicate_correctness/v5/formula/{check,evaluate,condition,language_spec}.py` against `RB/contracts/formula.md`, AR-G2-2, AR-G2-F1, AR-G2-1 rulings.
Tests: `tests/v5/test_formula_*.py` → 752 passed in this worktree at review time (the brief said 751/752; FORMULA-424 passes now, reason not checked).
Probes: about 100 expressions through `check_expr` + `evaluate` ($0, no network). No code or test edited.

## Fix list

| # | sev | file:line | what is wrong | contract | failing input → got / want |
|---|---|---|---|---|---|
| 1 | HIGH, fail-open | `check.py:277-283`, `evaluate.py:372` | `events` with the tool given both ways is accepted when both are valid actions. The run uses the positional one and drops the keyword without a word. | AR-G2-F1 ruling ("`events('a', tool='b')` → `events_argument`"), B12 | `len(events('book', tool='cancel')) == 1`, actions {book, cancel} → check `[]`, value True. Want problem `events_argument` (also for `events('book', tool='book')`). |
| 2 | HIGH, fail-open | `evaluate.py:221-231` (`cmp`), `258-285` (`eq`, `contains`), `376-377` (`exists`) | The NaN/inf check looks only at a top-level float operand. A NaN or inf inside a list, tuple or dict operand of `==`, `!=`, `in`, `not in` gives a plain True/False. | T21, T39 ("any operator or function"), B42 ("A NaN or infinite number blocks") | With `args['l'] = [nan]`: `5 not in args['l']` → True. With item `lst = [nan, 1]`: `lst != [1]` → True; `1 not in lst` → False; `lst == lst` → True. `[1e999] == [1e999]` → True. `1 in [1e999]` → False. `(args['nan'], 1) != (1, 1)` → True. `db('user','u1') == db('user','u1')` with a NaN field → True. Want blocked `non_finite` for each. Fix: deep finite check (list, tuple, dict values) on both sides of `==`/`!=` and on the container of `in`. Same gap, smaller: `exists(args['nan'])` → True while `args['nan'] is not None` → `non_finite`. |
| 3 | MED, fail-open at build | `check.py:31` (`Scope.from_o`), `check.py:384-413` (`content_problems`) | Kind keys are read only from `item.extra`. AR-G2-1 rules "attribute first, then `extra`" (the ontology contract makes them attributes of `Item`). With attribute-style items the content check is skipped without a problem, and every helper gets 0 parameters. | AR-G2-1 ruling, B45, `Scope.from_o` [S23] | Item `kind='code', extra={}, expr="nosuch + open('x')"` → `content_problems` returns `[]` (want `unknown_name`, `unknown_function`). Helper `params=['a'], extra={}` → `Scope.helpers == {'h': 0}` (want 1). The run still refuses the bad expression, so the guard does not open; but build passes an O it should fail. Fix: `getattr(it, key, None)` then `extra[key]` for `expr`, `skip`, `python`, `params`, `broken`. This answers the builder choice "code items read `extra['expr']`": not enough alone. |
| 4 | MED | `check.py:29-34` (`Scope.from_o`), called at `check.py:375` | `content_problems` raises on a malformed record. | B46 ("skips a broken record and does not raise") | Helper item `extra={'params': 5}` → `TypeError: object of type 'int' has no len()`. Item `name=['x']` → `TypeError: unhashable`. Helper `params='ab'` → counted as 2 parameters. Fix: take a helper into scope only when `params` is a list of text; skip records whose name is not text. A helper left out then gives `unknown_function` (fail closed). |
| 5 | LOW-MED | `evaluate.py:431-433` | A helper that raises `SystemExit` escapes `evaluate`. | B18 ("never raises … a helper error → blocked"), T62 | `helpers={'h': lambda x: (_ for _ in ()).throw(SystemExit(3))}`, `evaluate('h(1)', env)` → raises `SystemExit`. Want blocked `type_error`. Keeping `KeyboardInterrupt` as a re-raise is fine (operator abort). |

## Builder choices judged

| choice | verdict | reason |
|---|---|---|
| `is` only with None/True/False on one side, else `bad_operand` | OK | Fail closed. `1 is 1`, `args is args` block. `True is 1` → False, `flag is True` works. |
| loop over a non-list → `bad_operand` | OK | Text and dict loops block. Contract only shows list loops. |
| generators in `min/max/sum/any/all` run fully | OK | `any(True, <fault>)` blocks, no hidden short-circuit. B21 is only about `and`/`or`. |
| recursion / memory error → `internal` | OK | B18. |
| helper missing from `env.helpers` → `type_error` | OK | Blocks. Kind name is a free choice. |
| code items read `extra['expr']` | FIX | See fix 3. |

## Checked, no finding
- Sandbox: the evaluator walks the AST itself. No `eval`, `compile`, `getattr` on expression text. Attribute nodes are refused except a called `.get`, and `.get` runs only on a real `dict`. `args.__class__`, `().__class__`, `args.get.__self__`, `__import__`, lambda calls: all refused.
- Refused is never run: `evaluate` calls `check_expr` first; `False and <refused>` is still refused.
- Build vs run: no accepted probe gave `unsupported` or an escape. Reader `KeyError` → `internal`. `ReadUnknown` through `is None` → `read_unknown`; under a not-run `and` part it does not block (B21).
- Bool as number, None compare, `none_in`, overflow (`sum([True, 10**400, 1.5])` → `overflow`), big-int compare, complex, zero division, non-bool under `not/and/or/if/any/all`, final `not_bool`, `date()` formats (non-ASCII digits give None), tz or type mismatches in order compare → `bad_operand`.
- `condition.py`: grammar, polarity, lazy callables (called at most once), `TypeError`/`KeyError` rules. `language_spec.py`: B41b rows use `not_bool` as ruled in AR-G2-2.

## Notes (no fix asked)
- `round(x, -10**10)` on an int can freeze like `**` (B25 class). Contract is silent on a digits bound. Lead may want one line in the contract.
- `'abc'[0]` (text index) is accepted. Contract B2 says `x[index]` without naming text. Harmless.
- `args[nan]` blocks as `missing_field`, not `non_finite`. Blocks either way.
