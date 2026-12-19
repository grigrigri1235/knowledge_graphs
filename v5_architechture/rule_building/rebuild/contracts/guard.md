# guard

Decides allow, block or pending for one pending agent step. It maps the real tool name to an O action, selects the rules, asks `fact_eval` for the facts, combines them, and writes one check record.
It also hosts the episode protocol object for the online runner seam. Files under `predicate_correctness/v5/`: `guard.py`.

Tags: `[pending U<n>]` = user item not decided yet; the line is the recommended answer. `[ref v4_formats]` = format taken from the v4 spec sheet.

## Interface

```python
from dataclasses import dataclass, field
from typing import Any, Callable

class GuardLoadError(Exception): ...        # compiled/ unusable; .problems: list[str]

@dataclass(frozen=True)
class CheckRecord:
    step: int                    # index into conv.steps
    tool: str                    # real name as the agent wrote it ("respond" for a reply)
    action: str | None           # O action name; None only for an unknown tool
    decision: str                # "allow" | "block" | "pending"
    reason: str | None           # "no_rule" | "unknown_tool" | "rule_failed" | "guard_error" | "pending" | None
    rules: list[str]             # selected rule ids, integer order
    failing_rules: list[str]
    facts: dict[str, dict]       # atom -> {"value": bool, "how": str}   [S40]
    questions: list[dict]        # copied from fact_eval, one per question asked
    db: str | None               # "live" | "rebuilt" | "empty_db" (state label)
    allows: list[dict]           # every on_unclear=allow taken
    errors: list[str]            # faults that gave a blocking value
    pending: list[str]           # answer keys still missing (decision "pending")
    message: str | None          # block text for the agent, else None
    def to_json(self) -> dict: ...  # key order as in Files

class Guard:
    @classmethod
    def load(cls, dir: str, *, backend: "Backend", state_source: "StateSource",
             words: "set[str] | None" = None) -> "Guard": ...  # read compiled/, validate, build
    def check(self, conv: "Conversation", i: int) -> CheckRecord: ...  # decide step i; read-only on conv
    @property
    def compiled(self) -> "Compiled": ...

class EpisodeGuard:                   # online protocol seam (vendor episode loop)
    def __init__(self, guard: Guard, *, make_conversation: Callable[[list[dict]], "Conversation"] = ...): ...
    def new_episode(self) -> dict: ...                                   # fresh state
    def check(self, state: dict, executed: list[dict], msg: dict, index: int) -> dict: ...  # rec dict
    def commit(self, state: dict, rec: dict) -> None: ...                # call ran: advance state
```

## Behavior

### Load

| # | Rule |
|---|---|
| B1 | `Guard.load(dir, ...)` reads `compiled/` through `stage2.load(dir)` and runs `stage2.check`. A missing file or any check problem → `GuardLoadError` with every problem listed. (G6.14, G2.7, G2.10) |
| B2 | `load` parses the `logic` of every rule with `formula.parse_condition` after `IMPLIES`. A parse error, or an action in `logic` that differs from the rule's circuit key → `GuardLoadError`. (G6.2, F5.3) |
| B3 | `load` needs no key, builds no paid client and makes no call. It builds `FactBook(compiled, o, HelperSet.from_o(o))` and keeps the given `backend` and `state_source`. (F2.21, F8.5 via paid_gate) |
| B4 | Rule ids are digit strings; the guard sorts them as integers and joins them as text. (F5.5) |

### Decision table (one `check(conv, i)`)

`[pending U1-U4]` marks the rows the user has not decided. Rows are applied top to bottom; the first row that matches ends the check.

| Stage | Situation | Result | Source |
|---|---|---|---|
| 1 rule selection | `i` outside `conv.steps` | `ValueError` | lead |
| | step is a reply | action `respond` | F1.2, F6.2 |
| | step is a call, real name maps to an O tool (`o.tool_by_real`) | action = the O name. Done once per check, before the rule lookup | F3.31 |
| | step is a call, real name is not an O tool | **block**, reason `unknown_tool`, no rules, no facts `[pending U4]` | F1.9, G6.29 |
| | action has no rule in `circuits` | **allow**, reason `no_rule`. Reads and `respond` are actions like any other | F1.5, F6.2, F1.3, G6.31 |
| | action has rules | selected = `circuits[action]`, integer order | F6.1, F6.3 |
| 2 evaluation | atoms = every atom of every selected rule, rule order then atom order, no repeats. One `FactBook.evaluate(atoms, ctx)` call | one value per atom | G6.3, G6.27 |
| | the step already blocks by a code fact | still evaluate and ask every atom `[pending U3]` | G6.5, F6.15 |
| 3 pending | any fact has `pending` answer keys | **pending**, reason `pending`, no allow or block. Wins over a block already found `[pending U7]` | G6.9 |
| 4 combine | rule condition = `formula.eval_condition(condition, {atom: bool})` | true → rule holds; false → rule fails | G6.2, F6.3 |
| 5 decide | no rule fails | **allow** | F1.5 |
| | one or more rules fail | **block**, reason `rule_failed`, `failing_rules` = all failing ids `[pending U1]` | F1.5, F6.10 |
| | any other fault inside the check (see B14) | **block**, reason `guard_error` | F1.9 |

### Blocking-value twins

A fact used true in one rule and negated in another cannot have one blocking value. Stage 2 gives it a twin atom `<name>__bv_true` `[ref v4_formats]` D:222. The guard only looks atoms up by exact name. It never builds or inverts a twin.

| | base `p` | twin `p__bv_true` |
|---|---|---|
| blocking value (stored in `facts.json`) | False | True |
| normal run | value v | the same item gives the same v |
| fault, skip, stub, error, unknown row | False | True |
| rule `A IMPLIES (p)` on fault | condition false → block | not used |
| rule `A IMPLIES (NOT p__bv_true)` on fault | not used | `NOT True` = false → block |

### Question answer polarity

Owned by `questions` and `fact_eval`. The guard sees only the final bool. The table is here so guard tests know what to expect from a fake backend.

| Answer | Fact value | Source |
|---|---|---|
| the answer that `allow[fact]` names (`yes` or `no`) | `allow[fact]` (the value that is not the blocking value) | F6.80, G6.12 |
| the other of yes/no | the blocking value | F6.80 |
| `unclear`, `on_unclear = block` | the blocking value | F6.76 |
| `unclear`, `on_unclear = allow`, entry has `allow[fact]` | `allow[fact]`; one row in `allows` | F6.77 |
| `unclear`, `on_unclear = allow`, no `allow[fact]` | the blocking value | F6.78 |
| empty window (no call made) | treated as `no`: blocks only when yes allows | F6.90 |
| bad answer, backend error other than pending | the blocking value; one row in `errors` `[pending U7]` | F6.80, G6.9 |
| `AnswerPending` / `StaleAnswer` | no value (`how="pending"`); keys go to `pending` from `FactResult.pending` [S39] `[pending U7]` | G6.9 |
| no backend | the blocking value | F6.16 |

### Behavior lines

| # | Rule |
|---|---|
| B5 | `i` is the position in `conv.steps`. The pending step is `conv.steps[i]`. State, window, `talk_before` and `executed_before` get `conv.steps[i].index` (the message index), not `i`. A reply step has `kind == "reply"`, `name == "respond"`, text in `args["text"]`. [S47, S45] The check sees only the conversation before step `i` and the pending step itself. (F1.4) |
| B6 | Every agent step is checked: reads, writes and replies. (F6.2, F1.3) |
| B7 | A rule is `A IMPLIES (C)`. The guard evaluates `C` of each selected rule. (F6.3) |
| B8 | A step is blocked when any selected rule's condition is false. A false rule blocks even when other rules hold. (F1.5, F6.10) `[pending U1]` |
| B9 | One call can raise several checks. Every selected rule is evaluated, so the baggage rule (code only) and the confirmation rule (one question) both run on the same call. (F6.11) |
| B10 | The block message is fixed: `BLOCKED by policy guardrail: rule <ids> (<sentence ids>).` `<ids>` = failing rule ids joined by `, ` in integer order. `<sentence ids>` = the union of their `sentences`, sorted by number, joined by `, `. The message is `None` on allow and pending. (G6.1) `[pending U2]` |
| B11 | Facts are evaluated once per check by name, in the order of B-table stage 2. Questions run one after another in that order. A question asked by two rules or by a twin is asked once (run cache, see B16). (G6.27, G6.11) |
| B12 | The guard asks `state_source.at(conv, i)` for the DB view once per check, and only when at least one rule is selected. A state error (replay of an executed call raises, env load error) is not caught by the guard; it ends the conversation in `replay`. (G6.17, F6.98) |
| B13 | A DB view with label `empty_db` is passed through. Facts that need a record then take the blocking value inside `fact_eval`. The label goes to `db`. (F6.95, F6.99, F7.44, X.4) |
| B14 | Any other exception inside a check (a fact name missing from `facts.json`, a `FactBook` bug, a `logic` that fails to evaluate) gives decision `block`, reason `guard_error`, the error text in `errors`. Exception: `PaidCallRefused` and `KeyboardInterrupt` always propagate. (F1.9, F1.11) |
| B15 | The guard never rewrites a fact value and never turns a block into an allow. Only `fact_eval` may take a blocking value or an allow value. (F1.9, F1.11) |
| B16 | One answer cache (`dict`) lives as long as the `Guard`. It is passed to every `ask`. Key: sha256 of (question id, wording, rendered request), built by `questions`. (G6.11) |
| B17 | The `words` list is passed to `window.windows` unchanged. The guard keeps no other state between checks. (G6.22) |
| B18 | `check` returns the same `CheckRecord` for the same conversation, step and answers. It does not mutate `conv`. (F6.5) |
| B19 | Failing closed is the goal; a fault must never let a step through that a rule meant to block. Over-blocking is the accepted price. (F1.9, F1.11, F1.12) |
| B20 | The documented limits stay: the guard does not fix a model-caused hole. Where section 7 lists a path that can still fail open, the guard has no belt for it. (F1.13) |
| B21 | Example, check 11 of `ours.p10_luna_train\|airline/5/0`: pending call `update_reservation_baggages {reservation_id: FQ8APE, total_baggages: 3, nonfree_baggages: 0, payment_id: gift_card_8190333}`. Selected rules include the baggage rule (code, cites S22-S24) and the confirmation rule (one question). Fact `free = 1 x 2 = 2`, expected non-free = max(0, 3 − 2) = 1, call says 0 → the baggage fact is false → decision `block` with the baggage rule in `failing_rules`. The confirmation question is still asked and logged. (F6.12, F6.13, F6.14, F6.15, F2.42) `[pending U3]` |
| B22 | In B21 the DB value is the cabin stored (`basic_economy`) after the earlier `update_reservation_flights`, not the cabin requested. The guard passes the DB view through. (F6.12, F6.14, F2.44) |

### Episode protocol (`EpisodeGuard`)

| # | Rule |
|---|---|
| B23 | `new_episode()` returns a fresh state dict `{"messages": [], "records": []}`. Two episodes never share state. (inv a 5.4) |
| B24 | `check(state, executed, msg, index)` builds the message list (`executed` + `msg`), calls `conversation.parse` (no new constructor), finds the pending step, and calls `Guard.check`. It returns `rec` with the keys `blocked` (bool), `feedback_text` (the B10 message, else `""`), `decision`, and `record` (the `CheckRecord.to_json()`). One step per call; an assistant message with content and no tool calls is a reply step (`kind == "reply"`). [S47] (G6.32, inv a 5.4) |
| B25 | A `pending` decision in the episode seam is returned as `blocked = True` with `feedback_text` saying the answer is pending. Online runs use a live backend, so this is a fail-closed fallback only. (F1.9) `[pending U7]` |
| B26 | `commit(state, rec)` appends the executed message to `state["messages"]` when `rec["blocked"]` is false, and appends `rec["record"]` to `state["records"]`. A blocked call never enters the executed history. (G6.16) |
| B27 | `cap_override` (`cap` consecutive blocks, then run) is the episode loop's rule. The guard blocks as usual and does not read the cap. (inv a 5.4) |
| B28 | The vendor key names `blocked` and `feedback_text` are taken from the v4 inventory, not read from code. The builder checks them against `vendor/repro_online/episode.py` after the $0 guard lands. |

### What the guard does not do

| # | Rule |
|---|---|
| B29 | No TGR subclass, no `mln` epsilon, no block memory, no transfer escape, no LLM judge, no feedback LLM. A step is decided by rules and facts only. (F9.8, U1) `[pending U1]` |
| B30 | The engine that "checks a rule against a step" is `Guard.check`. It evaluates a step against the circuit of rules for its action and blocks when a rule's condition does not hold. (F9.8) |
| B31 | The guard builds `window.Pending(action, args, reply_text)` for the step (`action` = O action name, `respond` for a reply) and puts it in `EvalContext`. `EvalContext.windows` is lazy: the guard passes a callable that memoizes `window.windows(conv, step.index, pending, o)`, so it runs at most once per check, on the first question. [S41, S43] |
| B32 | Pending is decided from `FactResult.pending` (tuple of answer keys). The guard catches no `AnswerPending`/`StaleAnswer`; `fact_eval.evaluate` never raises them. Map: `facts[atom]={"value","how"}`, `questions` from `.question`, `allows` from `.allowed_unclear`, `errors` from `.fault`, `pending` from `.pending`. `value` is None only when `how == "pending"`. [S39, S40] |

## Files

Read (formats owned by `stage2`; the guard uses only the keys below), all in `<run>/compiled/`:

| File | Keys the guard reads | Type |
|---|---|---|
| `rule_set.json` | `rules[].id` | str, digits |
| | `rules[].logic` | str, `<action> IMPLIES (<condition>)` |
| | `rules[].sentences` | list[str], `"S<n>"` |
| | `rules[].model_id` | str, for the log only |
| | `circuits` | `{action: [rule id]}` |
| | `action_names` | list[str], O action names |
| `facts.json` | one entry per atom; `blocking_value`, `rules` (used through `fact_eval`) | `fact_eval` reads it |
| `questions.json` | one entry per question, with `allow` map (used through `fact_eval`/`questions`) | |
| `rule_table_<domain>.json` | polarity and cited sentences (through `stage2`) | |
| `O.json` | whole O (through `ontology`) | |
| `policy.txt` | numbered policy, gives "today" (through `state`) | |

Written: none. The guard returns records. `replay` writes `checks.jsonl`. (G6.28)

`CheckRecord.to_json()` key order: `step, tool, action, decision, reason, rules, failing_rules, facts, questions, db, allows, errors, pending, message`. Lists keep order. Sets never appear.

```json
{"step": 11, "tool": "update_reservation_baggages", "action": "update_reservation_baggages",
 "decision": "block", "reason": "rule_failed", "rules": ["5", "9"], "failing_rules": ["5"],
 "facts": {"free_bags_match": {"value": false, "how": "code"},
           "user_confirmed": {"value": true, "how": "question"}},
 "questions": [{"id": "K2", "fact": "user_confirmed", "branch": "ask", "calls": 1,
                "answer": "yes", "quote": "yes, go ahead", "window": "mention"}],
 "db": "rebuilt", "allows": [], "errors": [], "pending": [],
 "message": "BLOCKED by policy guardrail: rule 5 (S22, S23, S24)."}
```

## Errors and exit codes

| Exception | When |
|---|---|
| `GuardLoadError` | B1, B2. `.problems` lists every problem. |
| `ValueError` | `check` with `i` outside `conv.steps`. |
| `PaidCallRefused` | passes through unchanged (from `paid_gate`). |
| state errors | pass through unchanged (B12). |

The guard has no exit codes. `replay` and `build` own them.

## Not in scope

| Behavior | Module |
|---|---|
| fact evaluation, blocking-value rules, skip, stubs, log_event | `fact_eval` |
| formula language, `parse_condition`, `eval_condition`, polarity | `formula` |
| window choice, floor, fallback | `window` |
| question call, quote check, on_unclear, empty window, cache key | `questions` |
| DB at the check, `shown`, `events`, today, label | `state` |
| compiled file formats, `stage2.check` | `stage2` |
| parsing chat messages, "done" test | `conversation` |
| file answers, pending, stale | `backends` |
| refusing paid calls | `paid_gate` |
| writing `checks.jsonl`, exit 3, error rows | `replay` |
| text the agent finally sees, cap override | the online runner (not built) |

## Seam requests: settled by S12, S35, S40, S41, S43, S45, S47, S49, S50, S51

| To | Settled |
|---|---|
| `fact_eval` | `FactResult` fields and the pending flow: S39, S40. Context type `EvalContext(db, pending, windows, backend, set_answers, cache)` with lazy `windows`: S41. |
| `conversation` | Step names `Call.name/args/done/output/index`, `Talk.index`; the guard's `i` is a step position: S45, S47. |
| `state` | `StateError`: S50. `DbView` and `label`: S49. |
| `ontology` | `tool_by_real(name) -> Tool \| None`: S12. |
| `stage2` | `Compiled` fields: S35. |
| `window` | `Pending(action, args, reply_text)`: S43. |
| `paid_gate` | `install()` and `Gate`: S51. |
| `formula` | `parse_condition`, `atoms`, `eval_condition` with bool or callable values: S19, S20 (settled in the formula contract). |

## Context only

- F1.11, F1.12, F1.13: definitions; used by B14, B19, B20.
- F2.41, F2.43: example policy text. F2.41 (tier by cabin table) and F2.43 ("Each extra baggage is 50 dollars" is not cited) belong to the `stage1`/`fact_eval` tests; the guard never reads policy text.
- F2.44, F2.46: what the facts need (tier, cabin, passengers; a yes). The guard only passes facts through (B22); `stage1` and `questions` own the content.

covers: F3.31, F6.1, F6.2, F6.3, F6.10, F6.11, F6.12, F6.13, F6.14, F6.15, F1.3, F1.4, F1.5, F1.9, F1.11, F1.12, F1.13, F2.21, F2.41, F2.42, F2.43, F2.44, F2.46, F9.8
