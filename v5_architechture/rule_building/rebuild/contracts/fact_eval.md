# fact_eval

Evaluates compiled facts for one check: runs each fact's parts, combines them, and returns one bool per fact. Every fault gives the fact's blocking value. `evaluate` never raises for a fault. It raises only `UnknownFact` (B23) and `PaidCallRefused`. [B-X5] A pending or stale answer marks that fact `pending` and the other facts go on. [S39]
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
    inner: tuple["FactResult", ...] = ()      # facts this fact evaluated as bare names inside its parts, first-use order, each once [AR-C2-R4]

@dataclass
class EvalContext:
    db: DbView                    # state module; implements formula.Reader: .db, .db_all, .shown, .shown_all, .events, plus .label, .today [S49]
    pending: Pending              # imported from `window`: .action, .args, .reply_text [S43]
    windows: Callable[[], Windows] | None   # lazy: called at most once per check, on the first question; None = no window available [S41]
    backend: Backend | None       # None = no answers hook
    set_answers: Mapping[str, Literal["block", "allow"]] = field(default_factory=dict)   # question id -> "block"|"allow" [B-X10] [1e:19]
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
| 1 | `missing_record`: record does not exist [B-X6] | `db(...)` lookup or helper arg | fact = blocking value |
| 2 | `missing_field`: `x['k']` on a missing key (kind string copied from formula's kind list) [B-X6] | expression | blocking value |
| 3 | `none_compare`, `none_in`: `<` `<=` `>` `>=` with None; `in` with None on the right (kind strings copied from formula's kind list) [B-X6] | expression | blocking value |
| 4 | `bad_operand`: arithmetic [B-X6] on None, text, list, dict or bool | expression | blocking value |
| 5 | `zero_division`: `/` [B-X6], `%`, `//` by 0; `0 ** -1` | expression | blocking value |
| 6 | `overflow`, `non_finite` [B-X6]: see formula B17, B-table 2 (F4.90, F4.91). F7.34 is the superseded built state. [B-X8] | expression | blocking value |
| 7 | `not_bool` [B-X6]: see formula B17, B-table 2 (F4.90, F4.91). F7.34 is the superseded built state. [B-X8] | part end | blocking value |
| 8 | `type_error`: a helper raises anything | helper call | blocking value |
| 9 | `helper_none_arg` [B-X6]: None record or None inside a list argument passed to a helper | helper call | blocking value |
| 10 | `broken_item`: part `v5_broken('<name>')` | stub fact | blocking value, no question asked |
| 11 | `unbound_name` [B-X6]: a name not bound. This includes `<tool>__target` of an unknown-effect tool. It also includes a `call_arg` or `target_id` name of another tool, an absent arg, or a None arg value (B30). | expression | blocking value |
| 12 | `read_unknown` [B-X6]: any `db` / `db_all` read, absence tests included, when `ctx.db.label == "empty_db"` | expression [1e:18] | blocking value |
| 13 | `no_backend`: question part, no `set_answers` entry, `ctx.backend is None` | question part | blocking value |
| 14 | `backend_error`: `QResult.outcome == "error"` | question part | blocking value |
| 15 | `unclear`: `QResult.outcome == "unclear_block"` | question part | blocking value |
| 16 | `skip_fault`: the skip part (any fault above) | skip part | blocking value, question not asked |
| 17 | `no_window`: question part ran and `ctx.windows is None` (or the callable returns None) | question part | blocking value |
| 18 | `event_context`: `log_event` item with `arg` set and the bound arg absent from `pending.args` (B25) [B-X9] | event part | blocking value |
| 19 | `internal`: any other `Exception` inside a part, except `PaidCallRefused`, which is re-raised unchanged [B-X7] | any part | blocking value |
| 20 | `unbound_source`: a bare name with 0 or 2+ binds (B30) [B-X14] | expression | blocking value |

B1. Every row of the table gives `FactResult(value=<blocking value>, how="blocking_value", fault=Fault(kind,…))`. A fault never raises out of `evaluate`; `PaidCallRefused` is the one exception and propagates unchanged. [B-X7] A formula result with `blocked=True` becomes `Fault(kind=result.kind, part, detail=result.detail)`; there is no `FormulaFault` class. [S17] (F6.17, F7.33, F6.22)
B2. The blocking value is the fact entry's `blocking_value` bool. A twin `<name>__bv_true` is an ordinary fact with its own `blocking_value`. The book treats all names the same. (F5.21, G5.7)
B3. A fault in any part ends the fact at once. No later part is evaluated, even when the combine could have decided without it. Missing record included: the fact takes its blocking value, so `if_nonexistent` is never read at run time except in the construction check (B21). (F5.26, F5.27, F6.17)
B4. A fault in a skip part gives the blocking value and the question is not asked. (F6.81, F6.21)
B5. `AnswerPending` and `StaleAnswer` (from the backend, through `questions.ask`) are caught per fact. That fact gets `value=None`, `how="pending"`. `StaleAnswer` → `pending=(key + ":stale",)`. `AnswerPending` → `pending=(key,)`. [B-X11] `evaluate` goes on with the other names and never raises them. [S39] [1e:17] (G6.9)
B6. A helper exception is a `type_error` fault. `helpers.call` already deep-copies arguments and raises `HelperError(TypeError)` on any failure; [S25] `fact_eval` maps that to the fault and never lets it reach the guard. (F6.18)
B7. [S25] There is no helper scope. `HelperSet` is immutable and stateless, so `evaluate` calls `helpers.call` directly. (F6.19)
B8. `v5_broken(name)` is bound in the environment. It always raises a fault `broken_item`. A stub fact has exactly one part `a` (source `structure`) calling it, so no question is asked for a stub. (F6.22, F5.32)
B9. A name that the expression uses but the environment does not bind is fault 11. This is how an unknown-effect tool's missing target row blocks. (F7.45)
B10. On the empty DB (`ctx.db.label == "empty_db"`) every `db` and `db_all` call raises fault 12, even `db(...) is None` and `exists(db(...))`. Reads of `shown` and `events` still work. Only a missing env package gives the empty DB; other load errors stop. [1e:18] (F6.99, F7.44)

### Parts, combine and skip

B11. Part sources are `database`, `arguments`, `event`, `structure`, `question`. Code sources are evaluated by `formula.evaluate(expr, env)`. `env` is the formula environment built from `ctx.db` (`db`, `db_all`, `shown`, `shown_all`, `events`, `today`) [S49], `ctx.pending.args` (`args`), and the helper set. (F6.4, F6.5, G6.4, C6.5)
B12. A part value must be exactly `True` or `False`. `1`, `0`, None or a string is fault 7. (F6.17)
B13. A fact's `combine` is a string over part ids with `OR`, `AND`, `NOT` and parentheses, parsed once at construction by `formula.parse_condition`. Precedence is that function's. The atoms are the part ids. Evaluation uses `formula.eval_condition(tree, values)` with `values` mapping each part id to a callable, so a part is evaluated only when its atom is needed. [S19] (G6.3)
B14. [S19] Parts are evaluated lazily, left to right in combine order, once each, and the combine short-circuits (`a OR b` skips `b` when `a` is true; `a AND b` skips `b` when `a` is false; `NOT` evaluates its operand). A part that the combine never reaches stays `None` in `FactResult.parts`. A part not in the combine is never evaluated. (G6.3, F6.21)
B15. Plain fact (code item or log_event item): one part `a`, combine `a`. `value = part a`, `how = "combine"`. (F5.24, G5.12)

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

B16. Question fact without skip: one part `a` (source `question`), combine `a`. Part value: outcome `yes` → True, `no` → False. (G6.12, G5.12)
B17. Question fact with skip: parts `a` (source `question`) and `b` (the skip expression, code source). The compiler must write combine exactly `b OR a` when `skip_value` is true and `NOT b AND a` when `skip_value` is false. With the lazy short-circuit, `b` true → the fact is `skip_value` and `a` is never evaluated; `b` false → the fact is `a`. (G6.3, G5.12, F6.21, C6.9)
B18. Skip path in words: evaluate `b` first. `b` true → `FactResult(value=skip_value, how="skip", question=None)`, no `set_answers` lookup, no backend, no cache. `b` false → ask the question. `b` fault or non-bool → B4. This runs before call 1. (F6.21, F6.81, C6.9)
B19. Plain question part (`expr: null`). When the combine reaches question part `a`:
  - (0) The K entry is `compiled.questions["questions"][id]`. [S35] The windows callable is called only when an ask is needed, at most once per check. [S41]
  - (1) Set answer. If the part's question id has an entry in `ctx.set_answers`, use it and do not call `ask`. `block` → part `a` = the fact's blocking value. `allow` → part `a` = `not` blocking value. `how` stays `combine`. No fault, `allowed_unclear` False, no backend, no window, `FactResult.question` None. fact_eval owns set answers. `ask(set_answer=…)` is for direct callers only. [G3-A1]
  - (2) Else, with no backend → fault 13. With no window (`ctx.windows` None, or it returns None) → fault 17. Else call `questions.ask(entry, ctx.pending, windows, ctx.backend, set_answer=None, cache=ctx.cache)`. `windows` is the `Windows` value from (0). `entry` is the K entry with its `key_args` mapped to arg paths (B19b).
  - The result is kept for the rest of this `evaluate` call. So a fact and its twin that share a question id ask once. (G6.27, F6.91)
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
B19b. Key args by arg path. [AR-C4-R12] `questions.json` `key_args` holds O item names (stage2 B45). `Pending.args` is keyed by arg path (guard B31). So the entry fact_eval gives to `questions.ask` (B19 (2), also from B19a) is a copy of the K entry with each `key_args` name mapped:
  - a `call_arg` item → its `path`;
  - a `target_id` item → the `target_arg` of its `tool`.
  - Order is kept. A path that comes up twice is kept once, at its first place. Every other key is unchanged. `compiled.questions` is not changed. `key_args: []` stays `[]`.
  - A name that maps to nothing is passed unchanged: not a `call_arg` or `target_id` item of O, or a `target_id` whose tool has no `target_arg`. questions B28 then renders `<name>=<missing>`. No fault.
  - fact_eval does not re-check that the item's tool is the pending action. The build does (ontology B54, draft_checks B29, B37).
  - The mapping is not applied on the set-answer path (B19 (1)), because no `ask` call is made there.
  - Example: `key_args: ["cancel_pending_order__order_id"]`, `pending.args == {"order_id": "#W5918442", "reason": …}` → the action line is `Action: cancel_pending_order order_id=#W5918442`. `["renew_loan__target"]` with `target_arg` `loan_id` → `Action: renew_loan loan_id=L1`. (F6.61, F6.63, E2E-030)
B20. Mapping of `QResult.outcome`: `yes` → part True; `no` → part False (empty window included); `unclear_allow` → the whole fact takes `entry["allow"][fact name]`, `how="allow"`, `allowed_unclear=True`, the combine is skipped (including `b`'s effect); `unclear_block`, `error` → fault 15 / 14, blocking value. A twin that shares the question reads its own `allow` entry. The allow value is used only when it is a bool; otherwise fault 15. [S37] (F6.76, F6.77, F6.78, F6.80, F7.40)

### Construction checks

B21. Construction checks, each raising `FactBookError`: a combine that does not parse; a combine atom that is not a part id; a part id unused by the combine; a question part whose id is not in `compiled.questions`; a question entry with `skip` set whose fact lacks part `b` or whose combine is not exactly the B17 string; a fact whose `if_nonexistent` (when present on a part) differs from the fact's `blocking_value`; a helper name used by a part that `HelperSet` lacks. [B-X12] A question part must be the last atom of its combine, else `FactBookError`. [B-X13] The `if_nonexistent` = `blocking_value` check applies to every part except the skip part `b`. Most of this duplicates `stage2.check`, which runs first. (G2.10, F5.26)

### Order, nested facts and events

B22. `evaluate(names, ctx)` evaluates each name once, in the order given, and returns a dict in that order. Names already evaluated in this call are reused. It does not decide the order or the laziness of questions across rules; the guard passes names in rule then atom order and passes every name its selected rules reach, even when the step is already blocked, and the step stays pending until the answers arrive; it never allows early. [1e:13] (G6.5, G6.27)
B22a. Nested facts. [AR-C2-R4] When a part reads a bare name that is a fact (B30: subtype name, or any name in `compiled.facts`), that fact's `FactResult` goes into the outer fact's `inner`, once per name, in first-use order. A nested result keeps its own `question`, `allowed_unclear` and `inner`. A nested fact reused from this call's memo (B22) is listed again in the new outer fact's `inner`. The outer fact's `question` and `allowed_unclear` keep their B19/B20 meaning (its own question part only). `evaluate` still returns only the given names. fact_eval owns the nested results; the guard logs them (guard B32).
B23. A name not in `compiled.facts` raises `UnknownFact`. The guard's load check makes this impossible; the guard must treat it as a block. (F1.5)
B24. `log_event` item: part `a` with source `event` and key `log_event: {tool, arg, ok}`. Value is True when some event in `ctx.db.events()` (dicts `{tool, real, args, ok, output}`, oldest first) has: O action name (`event["tool"]`, not `event["real"]`) equal to `log_event.tool`; [S42, S49] `ok` matching (`ok is True` → the event `ok` is True; `ok is False` → not done; `ok is None` → either); and, when `arg` is set, the context value matches (see below). Otherwise False. [B-X9]
  - When `arg` is set, the context value is `ctx.pending.args[n]`, where `n` is the pending arg path named by the one Bind for the event arg's `refers_to` (S36). An event whose `args` is None, or lacks `arg`, does not match. Event and pending args both use O arg paths. [B-X9] Only executed calls are events; a blocked call is never one. (F6.23, G6.34, G6.16)
B25. 0 or 2+ binds, or the bound arg absent from `ctx.pending.args` → fault 18. [B-X9] (G6.34)
B26. Unknown-effect write tool: its facts need a row that does not exist, so they take the blocking value through fault 11 or 1. No extra code path. (F7.45)
B27. With no answers hook (`ctx.backend is None`, no set answer for that question) a question fact takes its blocking value. Other facts in the same call are unaffected. (F6.16, F7.38)
B28. `blocking_value(name)` returns the bool; raises `UnknownFact` for an unknown name. (F5.21)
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

### Tests and twins

B31. Test: a part whose backend raises `PaidCallRefused` → it propagates out of `evaluate`. [B-X7]
B32. A fact name `<atom>__bv_true` evaluates the same expression as `<atom>`, with blocking value true. It is a normal fact in every fault-table row. [L7]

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
{"baggage_update_count_correct": {"blocking_value": false, "combine": "a", "parts": {"a": {"source": "database", "expr": "...", "question": null, "if_nonexistent": false, "about": null, "log_event": null}}, "policy": ["S22","S23","S24"], "rules": ["17"]}}
{"user_confirmed_change": {"blocking_value": false, "combine": "NOT b AND a", "parts": {"a": {"source": "question", "expr": null, "question": "K2", "if_nonexistent": false, "about": null, "log_event": null}, "b": {"source": "database", "expr": "args['x'] == 0", "question": null, "if_nonexistent": false, "about": null, "log_event": null}}, "policy": ["S5"], "rules": ["3"]}}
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
