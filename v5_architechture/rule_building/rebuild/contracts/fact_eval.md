# fact_eval

Evaluates compiled facts for one check: runs each fact's parts, combines them, and returns one bool per fact. Every fault gives the fact's blocking value. `evaluate` never raises: a pending or stale answer marks that fact `pending` and the other facts go on. [S39]
File: `predicate_correctness/v5/fact_eval.py`. Stdlib only.

## Interface

```python
@dataclass(frozen=True)
class Fault:
    kind: str            # see fault table
    part: str | None     # part id, or None for fact level
    detail: str

@dataclass(frozen=True)
class FactResult:
    name: str
    value: bool | None                       # None only when how == "pending" [S40]
    how: Literal["combine", "skip", "blocking_value", "allow", "pending"]   # [S40]
    fault: Fault | None                      # set iff how == "blocking_value" because of a fault
    parts: Mapping[str, bool | None]         # None = part not evaluated
    question: QResult | None                 # set iff the question part ran or was set
    allowed_unclear: bool                    # True iff how == "allow" (guard logs every one)
    pending: tuple[str, ...]                 # backend keys still unanswered; non-empty iff how == "pending" [S39, S40]

@dataclass
class EvalContext:
    db: DbView                    # state module; implements formula.Reader: .db, .db_all, .shown, .shown_all, .events, plus .label, .today [S49]
    pending: Pending              # imported from `window`: .action, .args, .reply_text [S43]
    windows: Callable[[], Windows] | None   # lazy: called at most once per check, on the first question; None = no window available [S41]
    backend: Backend | None       # None = no answers hook
    set_answers: Mapping[str, Answer] = {}   # question id -> "yes"|"no"
    cache: MutableMapping[str, str] | None = None

class FactBook:
    def __init__(self, compiled: Compiled, o: O, helpers: HelperSet) -> None:
        """Parse every combine and compile every part once; raise FactBookError on a bad file."""
    def evaluate(self, names: Sequence[str], ctx: EvalContext) -> dict[str, FactResult]:
        """Evaluate the named facts in the given order, once each, for one check."""
    def blocking_value(self, name: str) -> bool:
        """The stored blocking value of a fact."""

class FactBookError(ValueError): ...
class UnknownFact(KeyError): ...
```

`Compiled` = stage2 object. Each file field holds the whole file dict: read `compiled.facts["facts"]` (name → fact entry) and `compiled.questions["questions"]` (`K` id → entry). [S35] The part and combine shapes are in Files.

## Behavior

### Blocking value and faults

| # | Fault (kind) | Where it shows | Result |
|---|---|---|---|
| 1 | `missing_object`: record does not exist | `db(...)` lookup or helper arg | fact = blocking value |
| 2 | `missing_field`: `x['k']` on a missing key | expression | blocking value |
| 3 | `none_compare`: `<` `<=` `>` `>=` with None; `in` with None on the right | expression | blocking value |
| 4 | `arithmetic`: arithmetic on None, text, list, dict or bool | expression | blocking value |
| 5 | `div_zero`: `/`, `%`, `//` by 0; `0 ** -1` | expression | blocking value |
| 6 | `overflow`, `not_finite`: float overflow, huge int final value, NaN or infinity | expression | blocking value |
| 7 | `non_bool`: part value, skip value or not/and/or operand is not exactly True/False | part end | blocking value |
| 8 | `type_error`: a helper raises anything | helper call | blocking value |
| 9 | `none_to_helper`: None record or None inside a list argument passed to a helper | helper call | blocking value |
| 10 | `broken_item`: part `v5_broken('<name>')` | stub fact | blocking value, no question asked |
| 11 | `unknown_name`: a name not bound (includes `<tool>__target` of an unknown-effect tool) | expression | blocking value |
| 12 | `empty_db`: any `db` / `db_all` read, absence tests included, when `ctx.db.label == "empty_db"` | expression [pending X.4] | blocking value |
| 13 | `no_backend`: question part, no `set_answers` entry, `ctx.backend is None` | question part | blocking value |
| 14 | `backend_error`: `QResult.outcome == "error"` | question part | blocking value |
| 15 | `unclear`: `QResult.outcome == "unclear_block"` | question part | blocking value |
| 16 | `skip_fault`: the skip part (any fault above) | skip part | blocking value, question not asked |
| 17 | `no_window`: question part ran and `ctx.windows is None` (or the callable returns None) | question part | blocking value |
| 18 | `event_context`: `log_event` item with `arg` set and `pending.args` lacks `arg` | event part | blocking value |
| 19 | `internal`: any other `Exception` inside a part | any part | blocking value |

B1. Every row of the table gives `FactResult(value=<blocking value>, how="blocking_value", fault=Fault(kind,…))`. A fault never raises out of `evaluate`. A formula result with `blocked=True` becomes `Fault(kind=result.kind, part, detail=result.detail)`; there is no `FormulaFault` class. [S17] (F6.17, F7.33, F6.22)
B2. The blocking value is the fact entry's `blocking_value` bool. A twin `<name>__bv_true` is an ordinary fact with its own `blocking_value`. The book treats all names the same. (F5.21, G5.7)
B3. A fault in any part ends the fact at once. No later part is evaluated, even when the combine could have decided without it. Missing record included: the fact takes its blocking value, so `if_nonexistent` is never read at run time except in the construction check (B21). (F5.26, F5.27, F6.17)
B4. A fault in a skip part gives the blocking value and the question is not asked. (F6.81, F6.21)
B5. `AnswerPending` and `StaleAnswer` (from the backend, through `questions.ask`) are caught per fact. That fact gets `value=None`, `how="pending"`, `pending=(key,)`. `evaluate` goes on with the other names and never raises them. [S39] [pending U7] (G6.9)
B6. A helper exception is a `type_error` fault. `helpers.call` already deep-copies arguments and raises `HelperError(TypeError)` on any failure; [S25] `fact_eval` maps that to the fault and never lets it reach the guard. (F6.18)
B7. [S25] There is no helper scope. `HelperSet` is immutable and stateless, so `evaluate` calls `helpers.call` directly. (F6.19)
B8. `v5_broken(name)` is bound in the environment. It always raises a fault `broken_item`. A stub fact has exactly one part `a` (source `structure`) calling it, so no question is asked for a stub. (F6.22, F5.32)
B9. A name that the expression uses but the environment does not bind is fault 11. This is how an unknown-effect tool's missing target row blocks. (F7.45)
B10. On the empty DB (`ctx.db.label == "empty_db"`) every `db` and `db_all` call raises fault 12, even `db(...) is None` and `exists(db(...))`. Reads of `shown` and `events` still work. [pending X.4] (F6.99, F7.44)

### Parts, combine and skip

B11. Part sources are `database`, `arguments`, `event`, `structure`, `question`. Code sources are evaluated by `formula.evaluate(expr, env)`. `env` is the formula environment built from `ctx.db` (`db`, `db_all`, `shown`, `shown_all`, `events`, `today`) [S49], `ctx.pending.args` (`args`), and the helper set. (F6.4, F6.5, G6.4, C6.5)
B12. A part value must be exactly `True` or `False`. `1`, `0`, None or a string is fault 7. (F6.17)
B13. A fact's `combine` is a string over part ids with `OR`, `AND`, `NOT` and parentheses, parsed once at construction by `formula.parse_condition`. Precedence is that function's. The atoms are the part ids. Evaluation uses `formula.eval_condition(tree, values)` with `values` mapping each part id to a callable, so a part is evaluated only when its atom is needed. [S19] (G6.3)
B14. [S19] Parts are evaluated lazily, left to right in combine order, once each, and the combine short-circuits (`a OR b` skips `b` when `a` is true; `a AND b` skips `b` when `a` is false; `NOT` evaluates its operand). A part that the combine never reaches stays `None` in `FactResult.parts`. A part not in the combine is never evaluated. (G6.3, F6.21)
B15. Plain fact (code item or log_event item): one part `a`, combine `a`. `value = part a`, `how = "combine"`. (F5.24, G5.12)
B16. Question fact without skip: one part `a` (source `question`), combine `a`. Part value: outcome `yes` → True, `no` → False. (G6.12, G5.12)
B17. Question fact with skip: parts `a` (source `question`) and `b` (the skip expression, code source). The compiler must write combine exactly `b OR a` when `skip_value` is true and `NOT b AND a` when `skip_value` is false. With the lazy short-circuit, `b` true → the fact is `skip_value` and `a` is never evaluated; `b` false → the fact is `a`. (G6.3, G5.12, F6.21, C6.9)
B18. Skip path in words: evaluate `b` first. `b` true → `FactResult(value=skip_value, how="skip", question=None)`, no `set_answers` lookup, no backend, no cache. `b` false → ask the question. `b` fault or non-bool → B4. This runs before call 1. (F6.21, F6.81, C6.9)
B19. When the combine reaches question part `a`: (0) the `K` entry is `compiled.questions["questions"][id]` [S35]; the windows callable is called here, once per check, memoized by the guard [S41]; (1) if `a`'s question id has an entry in `ctx.set_answers`, use it; (2) else call `questions.ask(entry, ctx.pending, ctx.windows, ctx.backend, set_answer=…, cache=ctx.cache)`. The result is kept for the rest of this `evaluate` call, so a fact and its twin that share a question id ask once. (G6.27, F6.91)
B20. Mapping of `QResult.outcome`: `yes` → part True; `no` → part False (empty window included); `unclear_allow` → the whole fact takes `entry["allow"][fact name]`, `how="allow"`, `allowed_unclear=True`, the combine is skipped (including `b`'s effect); `unclear_block`, `error` → fault 15 / 14, blocking value. A twin that shares the question reads its own `allow` entry. The allow value is used only when it is a bool; otherwise fault 15. [S37] (F6.76, F6.77, F6.78, F6.80, F7.40)
B21. Construction checks, each raising `FactBookError`: a combine that does not parse; a combine atom that is not a part id; a part id unused by the combine; a question part whose id is not in `compiled.questions`; a question entry with `skip` set whose fact lacks part `b` or whose combine is not exactly the B17 string; a fact whose `if_nonexistent` (when present on a part) differs from the fact's `blocking_value`; a helper name used by a part that `HelperSet` lacks. Most of this duplicates `stage2.check`, which runs first. (G2.10, F5.26)
B22. `evaluate(names, ctx)` evaluates each name once, in the order given, and returns a dict in that order. Names already evaluated in this call are reused. It does not decide the order or the laziness of questions across rules; the guard passes names in rule then atom order and passes every name its selected rules reach, even when the step is already blocked. [pending U3] (G6.5, G6.27)
B23. A name not in `compiled.facts` raises `UnknownFact`. The guard's load check makes this impossible; the guard must treat it as a block. (F1.5)
B24. `log_event` item: part `a` with source `event` and key `log_event: {tool, arg, ok}`. Value is True when some event in `ctx.db.events()` (dicts `{tool, real, args, ok, output}`, oldest first) has: O action name (`event["tool"]`, not `event["real"]`) equal to `log_event.tool`; [S42, S49] `ok` matching (`ok is True` → the event `ok` is True; `ok is False` → not done; `ok is None` → either); and, when `arg` is set, `event.args[arg] == ctx.pending.args[arg]`. Otherwise False. Only executed calls are events; a blocked call is never one. (F6.23, G6.34, G6.16)
B25. If `arg` is set and `ctx.pending.args` has no `arg`, fault 18. (G6.34)
B26. Unknown-effect write tool: its facts need a row that does not exist, so they take the blocking value through fault 11 or 1. No extra code path. (F7.45)
B27. With no answers hook (`ctx.backend is None`, no set answer for that question) a question fact takes its blocking value. Other facts in the same call are unaffected. (F6.16, F7.38)
B28. `blocking_value(name)` returns the bool; raises `UnknownFact` for an unknown name. (F5.21)
B29. `FactResult.value` is a `bool` on every path except `how == "pending"`, where it is None. [S40] (F6.17)
B30. A bare `db_field`, subtype or `log_event` argument name found at run time is bound with `stage2.bind_sources`. 0 or 2+ binds → fault (fail closed). [S36]

## Files

**Reads** (via `Compiled`; `stage2` owns the schema). Fact entry in `facts.json`, keys sorted, indent 2:

| key | type | meaning |
|---|---|---|
| `blocking_value` | bool | value that makes its rules false |
| `combine` | str | B13/B17 string |
| `parts` | `{id: part}` | ids `a`, `b` |
| `rules` | list[str] | rule ids (not used here) |
| `policy` | list[str] | sentence ids (not used here) |

Part: the stage2 `facts.json` Part, all keys required (see `contracts/stage2.md` Files), plus `log_event` (`{tool, arg, ok}` or null). An event part has `expr: null`; `log_event.tool` is the O action name. [S42]

```json
{"baggage_update_count_correct": {"blocking_value": false, "combine": "a", "parts": {"a": {"source": "database", "expr": "...", "if_nonexistent": false}}, "policy": ["S22","S23","S24"], "rules": ["17"]}}
{"user_confirmed_change": {"blocking_value": false, "combine": "NOT b AND a", "parts": {"a": {"source": "question", "question": "K2"}, "b": {"source": "database", "expr": "args['x'] == 0"}}, "policy": ["S5"], "rules": ["3"]}}
```
(Second example: skip when `b` true, `skip_value` false.) Question entries: see `contracts/questions.md`. `[ref v4_formats]` §2.

**Writes**: none. The guard writes `FactResult` into `checks.jsonl` (keys: `fact, value, how, fault{kind,part}, parts, allowed_unclear, pending`) [S40].

## Errors and exit codes

| Class | When |
|---|---|
| `FactBookError(ValueError)` | construction check fails (B21) |
| `UnknownFact(KeyError)` | `evaluate` or `blocking_value` with an unknown name |
| `AnswerPending`, `StaleAnswer` | caught per fact, never leave `evaluate` (B5) [S39] |

No exit codes. `GuardLoadError` wraps `FactBookError` in `guard`.

## Not in scope

| Item | Owner |
|---|---|
| Expression check, evaluator, blocking-value rows inside expressions, `parse_condition` | `formula` |
| Helper static check, deep copy, exception wrapping | `helpers` |
| The question call table, quote check, `on_unclear` | `questions` |
| Window choice | `window` |
| DB at the check, `empty_db` label | `state` |
| Blocking value computation, polarity, writing `facts.json` | `stage2` |
| Select rules, `IMPLIES`, decide allow or block, order of facts, logging | `guard` |

## Seam requests: settled by S17, S19, S24, S25, S36, S42, S44, S49
None open.

## covers
covers: F6.4, F6.16, F6.17, F6.21, F6.22, F6.23, F6.81, F7.33, F7.45.
