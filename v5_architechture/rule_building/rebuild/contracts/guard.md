# guard

Decides allow, block or pending for one pending agent step. It maps the real tool name to an O action, selects the rules, asks `fact_eval` for the facts, combines them, and writes one check record.
It also hosts the episode protocol object for the online runner seam. Files under `predicate_correctness/v5/`: `guard.py`.

Tags: `[1e:<n>]` = decided in the 1e user batch, item n (answer A). `[ref v4_formats]` = format taken from the v4 spec sheet.

## Interface

```python
from dataclasses import dataclass, field
from typing import Any, Callable

class GuardLoadError(Exception): ...        # compiled/ unusable; .problems: list[str]

@dataclass(frozen=True)
class CheckRecord:
    step: int                    # `Step.index` of the checked step (message index) [L12]
    tool: str                    # real name as the agent wrote it ("respond" for a reply)
    action: str | None           # O action name; None only for an unknown tool
    decision: str                # "allow" | "block" | "pending"
    reason: str | None           # "no_rule" | "unknown_tool" | "rule_failed" | "guard_error" | "pending" | None
    rules: list[str]             # selected rule ids, integer order
    failing_rules: list[str]
    facts: dict[str, dict]       # atom -> {"value": bool, "how": str}   [S40]
    questions: list[dict]        # copied from fact_eval, one per question asked: keys qid, branch, outcome, answer, calls[{wording, window, cached, status}], quote, window_kind, window_type  [B-X20]
    db: str | None               # "live" | "rebuilt" | "empty_db" = state_source.label, always, also on no_rule  [B-X19]
    allows: list[dict]           # every on_unclear=allow taken: {"fact", "qid", "value"}  [B-X20]
    errors: list[str]            # faults that gave a blocking value: "<fact>: <kind>"  [B-X20]
    pending: list[str]           # answer keys still missing (decision "pending")
    message: str | None          # block text for the agent, else None
    def to_json(self) -> dict: ...  # key order as in Files

class Guard:
    @classmethod
    def load(cls, dir: str, *, backend: "Backend", state_source: "StateSource",
             words: "set[str] | None" = None) -> "Guard": ...  # read compiled/, validate, build
    def check(self, conv: "Conversation", step: "Step", set_answers: "Mapping[str, Answer]" = {}) -> CheckRecord: ...  # decide `step` (a `conv.steps` item); read-only on conv; set_answers goes into every EvalContext  [B-X21]
    @property
    def compiled(self) -> "Compiled": ...

class EpisodeGuard:                   # online protocol seam (vendor episode loop)
    def __init__(self, guard: Guard, *, make_conversation: Callable[[list[dict]], "Conversation"] = ...): ...
    def new_episode(self) -> dict: ...                                   # fresh state
    def check(self, state: dict, executed: list[dict], msg: dict, index: int, pos: int = 0, replies: "Sequence[dict]" = ()) -> dict: ...  # rec dict (B24)
    def commit(self, state: dict, rec: dict) -> None: ...                # call ran: advance state
```

## Behavior

### Load

| # | Rule |
|---|---|
| B1 | `Guard.load(dir, ...)` reads `compiled/` through `stage2.load(dir)` and runs `stage2.check`. A missing file or any check problem → `GuardLoadError` with every problem listed. `Guard.load` raises `GuardLoadError("build not passed")` when `compiled/build_ok.json` is missing. [A1-X22, L8] (G6.14, G2.7, G2.10) |
| B2 | `load` parses the `logic` of every rule with `formula.parse_condition` after `IMPLIES`. A parse error, or an action in `logic` that differs from the rule's circuit key → `GuardLoadError`. (G6.2, F5.3) |
| B2a | `load` checks every `circuits` key against the names in `compiled.o.tools`. A key that is not a tool name → problem `circuit '<key>': not a tool of O.json`. A `tools` value that is not a list → problem `compiled O: tools is not a list`. Both end in `GuardLoadError`. The check always runs. The old fallback that skipped it for an O object without `tools` is removed. Reason: a circuit key that is no tool is never selected, so its calls would get `no_rule` allows. (F4-3, f3fd904) |
| B3 | `load` needs no key, builds no paid client and makes no call. It builds `FactBook(compiled, o, HelperSet.from_o(o))` and keeps the given `backend` and `state_source`. (F2.21, F8.5 via paid_gate) |
| B4 | Rule ids are digit strings; the guard sorts them as integers and joins them as text. (F5.5) |

### Decision table (one `check(conv, step)`)

`[1e:11]`, `[1e:13]`, `[1e:14]`, `[1e:17]` mark rows decided by the user. Rows are applied top to bottom; the first row that matches ends the check.

| Stage | Situation | Result | Source |
|---|---|---|---|
| 1 rule selection | `step` not in `conv.steps` | `ValueError` | lead |
| | step is a reply | action `respond` | F1.2, F6.2 |
| | step is a call, real name maps to an O tool (`o.tool_by_real`) whose `kind` is not `respond` | action = the O name. Done once per check, before the rule lookup | F3.31 |
| | step is a call, real name is not an O tool, or maps to the tool of kind `respond` (a call named `respond` is not a reply) | **block**, reason `unknown_tool`, `action` None, no rules, no facts `[1e:14]` [AR-C2-R1] | F1.9, G6.29 |
| | action has no rule in `circuits` | **allow**, reason `no_rule`. Reads and `respond` are actions like any other | F1.5, F6.2, F1.3, G6.31 |
| | action has rules | selected = `circuits[action]`, integer order | F6.1, F6.3 |
| 2 evaluation | atoms = every atom of every selected rule, rule order then atom order, no repeats. One `FactBook.evaluate(atoms, ctx)` call | one value per atom | G6.3, G6.27 |
| | the step already blocks by a code fact | still evaluate and ask every atom; the step stays pending until the answers arrive and is never allowed early `[1e:13]` | G6.5, F6.15 |
| 3 pending | any fact has `pending` answer keys | **pending**, reason `pending`, no allow or block. Wins over a block already found `[1e:17]` | G6.9 |
| 4 combine | rule condition = `formula.eval_condition(condition, {atom: bool})` | true → rule holds; false → rule fails | G6.2, F6.3 |
| 5 decide | no rule fails | **allow** | F1.5 |
| | one or more rules fail | **block**, reason `rule_failed`, `failing_rules` = all failing ids `[1e:11]` | F1.5, F6.10 |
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
| bad answer, backend error other than pending | the blocking value; one row in `errors` `[1e:17]` | F6.80, G6.9 |
| `AnswerPending` / `StaleAnswer` | no value (`how="pending"`); keys go to `pending` from `FactResult.pending` [S39] `[1e:17]` | G6.9 |
| no backend | the blocking value | F6.16 |

### Behavior lines

| # | Rule |
|---|---|
| B5 | The pending step is the `Step` passed to `check`. `executed_before(step)` and `state_source.at(conv, step)` take the step. `talk_before` gets `step.index` (the message index). `window.windows` gets `step`. [L12][L15] A reply step has `kind == "reply"`, `name == "respond"`, text in `args["text"]`. [S47, S45] The check sees only the conversation before `step` and the pending step itself. (F1.4) |
| B6 | Every agent step is checked: reads, writes and replies. (F6.2, F1.3) |
| B7 | A rule is `A IMPLIES (C)`. The guard evaluates `C` of each selected rule. (F6.3) |
| B8 | A step is blocked when any selected rule's condition is false. A false rule blocks even when other rules hold. (F1.5, F6.10) `[1e:11]` |
| B9 | One call can raise several checks. Every selected rule is evaluated, so the baggage rule (code only) and the confirmation rule (one question) both run on the same call. (F6.11) |
| B10 | The block message is fixed: `BLOCKED by policy guardrail: rule <ids> (<sentence ids>).` `<ids>` = failing rule ids joined by `, ` in integer order. `<sentence ids>` = the union of their `sentences`, sorted by number, joined by `, `. The message is `None` on allow and pending. (G6.1) `[1e:12]` |
| B11 | Facts are evaluated once per check by name, in the order of B-table stage 2. Questions run one after another in that order. A question asked by two rules or by a twin is asked once (run cache, see B16). (G6.27, G6.11) |
| B12 | The guard asks `state_source.at(conv, step)` for the DB view once per check, and only when at least one rule is selected. `CheckRecord.db` = `state_source.label` always, also on `no_rule`. B12 passes `step`. [B-X19] A state error (replay of an executed call raises, env load error) is not caught by the guard; it ends the conversation in `replay`. (G6.17, F6.98) |
| B13 | A DB view with label `empty_db` is passed through. Facts that need a record then take the blocking value inside `fact_eval`. The label goes to `db`. (F6.95, F6.99, F7.44, X.4) |
| B14 | Any other exception inside a check (a fact name missing from `facts.json`, a `FactBook` bug, a `logic` that fails to evaluate) gives decision `block`, reason `guard_error`, the error text in `errors`. Exception: `PaidCallRefused` and `KeyboardInterrupt` always propagate. (F1.9, F1.11) |
| B15 | The guard never rewrites a fact value and never turns a block into an allow. Only `fact_eval` may take a blocking value or an allow value. (F1.9, F1.11) |
| B16 | One answer cache (`dict`) lives as long as the `Guard`. It is passed to every `ask`. Key: sha256 of (question id, wording, rendered request), built by `questions`. (G6.11) |
| B17 | The `words` list is passed to `window.windows` unchanged. The guard keeps no other state between checks. (G6.22) |
| B18 | `check` returns the same `CheckRecord` for the same conversation, step and answers. It does not mutate `conv`. (F6.5) |
| B19 | Failing closed is the goal; a fault must never let a step through that a rule meant to block. Over-blocking is the accepted price. (F1.9, F1.11, F1.12) |
| B20 | The documented limits stay: the guard does not fix a model-caused hole. Where section 7 lists a path that can still fail open, the guard has no belt for it. (F1.13) |
| B21 | Example, check 11 of `ours.p10_luna_train\|airline/5/0`: pending call `update_reservation_baggages {reservation_id: FQ8APE, total_baggages: 3, nonfree_baggages: 0, payment_id: gift_card_8190333}`. Selected rules include the baggage rule (code, cites S22-S24) and the confirmation rule (one question). Fact `free = 1 x 2 = 2`, expected non-free = max(0, 3 − 2) = 1, call says 0 → the baggage fact is false → decision `block` with the baggage rule in `failing_rules`. The confirmation question is still asked and logged. (F6.12, F6.13, F6.14, F6.15, F2.42) `[1e:13]` |
| B22 | In B21 the DB value is the cabin stored (`basic_economy`) after the earlier `update_reservation_flights`, not the cabin requested. The guard passes the DB view through. (F6.12, F6.14, F2.44) |

### Episode protocol (`EpisodeGuard`)

The Source column holds every tag of a row. The tag kinds are explained at the top of the file.

| # | Rule | Source |
|---|---|---|
| B23 | `new_episode()` returns a fresh state dict `{"records": []}`. Two episodes never share state. | B-X18; inv a 5.4 |
| B24 | `EpisodeGuard.check(state, executed, msg, index, pos=0, replies=())` checks one call per run. `msg` is the assistant message cut to calls `0..pos`. Call `pos` is the one checked. `executed` is the history before `msg`. `replies` are the tool messages of calls `0..pos-1`, in order. Those calls already ran. `check` builds `executed + [msg] + replies`, calls `conversation.parse` (no new constructor) and calls `Guard.check`. The checked step has `index == len(executed)` and the given `pos`. This is the same (index, pos) as offline replay. The loop calls `check` right before each call runs, so the live DB is read again for each call (state B5, B5a). | Q4 = C; AR-C2-R5; R5-loop (837a927); S47; G6.32 |
| B24a | `EpisodeGuard.check` catches every `BaseException` except `PaidCallRefused` and the pass-through errors (`_PASS_THROUGH`), so internal aborts also give a block record (`guard.py:553`). It returns `blocked = True`, decision `block`, reason `guard_error`, error text in `errors`. | B-X17 |
| B24b | Return keys: `blocked` (bool, True when the decision is not `allow`), `feedback_text` (the B10 message, else `""`), `decision`, `record` (`CheckRecord.to_json()`). `record["step"]` is the `index` argument. A message with several calls is not blocked for that reason. No step at (index, pos) → `blocked = True`, decision `block`, reason `guard_error`. That happens only when `msg` is not an assistant message. | plan_multicall D6; AR-C4-R10; guard.py `EpisodeGuard.check` |
| B24c | An assistant message with no tool calls is one reply step (`kind == "reply"`, action `respond`). This holds also when its content is None or `""` (conversation B6). It is checked like any reply. With no `respond` rule it is allowed, reason `no_rule`. | AR-C4-R10 |
| B24d | The episode loop `run_episode` (`vendor/tgr/repro_online/episode.py`) takes the calls of one assistant message in order. It handles each case as in "Episode loop" below. `executed` gets the assistant message cut to the calls that ran, plus their replies. It gets nothing when no call ran. `executed` holds no blocked step and no feedback message. In `messages`, every `tool_call_id` gets exactly one reply, in call order. `max_num_steps` (default 30) counts calls that ran (`env.step`). When `n_exec >= max_num_steps`, that call and every later call of the message are not run. Each gets the reply `not run: step limit reached` and no attempt is logged (`episode.py:145-147`). | plan_multicall D1, D2, D4, D5; review A3 F1 (0a16c46); B-X16; B-X18; inv a 5.4 |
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

### What the guard does not do

| # | Rule |
|---|---|
| B29 | No TGR subclass, no `mln` epsilon, no block memory, no transfer escape, no LLM judge, no feedback LLM. A step is decided by rules and facts only. (F9.8, U1) `[1e:11]` |
| B30 | The engine that "checks a rule against a step" is `Guard.check`. It evaluates a step against the circuit of rules for its action and blocks when a rule's condition does not hold. (F9.8) |
| B31 | The guard builds `window.Pending(action, args, reply_text)` for the step (`action` = O action name, `respond` for a reply) and puts it in `EvalContext`. `EvalContext.windows` is lazy: the guard passes a callable that memoizes `window.windows(conv, step, pending, o)` [L15], so it runs at most once per check, on the first question. `Pending.args` maps each O arg `path` (the arg's key; `Arg` has no `name`) to the value at that path in `Call.args`. A call step with `Call.args` None → decision `block`, reason `guard_error`, `errors=["args_error"]`, no facts run. [B-X22] [S41, S43] |
| B32 | Pending is decided from `FactResult.pending` (tuple of answer keys). The guard catches no `AnswerPending`/`StaleAnswer`; `fact_eval.evaluate` never raises them. Map: `facts[atom]={"value","how"}` (rule atoms only), `questions` from `.question`, `allows` from `.allowed_unclear`, each read from every atom result and from every result in its `inner` at any depth (fact_eval B22a), depth first, each fact name once per check [AR-C2-R4], `errors` from `.fault`, `pending` from `.pending`. `value` is None only when `how == "pending"`. `how` values: `combine, skip, blocking_value, allow, pending`. [B-X20] [S39, S40] |
| B33 | Test: rule `A IMPLIES (NOT q__bv_true)`, set answer for `q__bv_true` → block (a saved `block` still blocks; NOT never flips a set answer). [B-X21] `[1e:19]` |
| B34 | Test cases drive decisions through `Guard.check(conv, step)` and `questions.ask`. Helpers stay out of case lists, except `request_key`. [B-X23] |
| B35 | Test cases: a missing `compiled/` file → `GuardLoadError`; a question id not in `questions.json` → `FactBookError` (fact_eval B21). [B-X24] |
| B36 | A rule-table fact may be a `__bv_true` twin; guard treats it as any other fact. [L7] |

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
 "facts": {"free_bags_match": {"value": false, "how": "combine"},
           "user_confirmed": {"value": true, "how": "combine"}},
 "questions": [{"qid": "K2", "branch": "ask", "outcome": "yes", "answer": "yes",
                "calls": [{"wording": "Did the user confirm?", "window": "mention", "cached": false, "status": "yes"}],
                "quote": "yes, go ahead", "window_kind": "mention", "window_type": "generic_v5"}],  # window_type also "wide_chat" | "wide_agent"
 "db": "rebuilt", "allows": [], "errors": [], "pending": [],
 "message": "BLOCKED by policy guardrail: rule 5 (S22, S23, S24)."}
```
(`allows` item shape: `{"fact": "...", "qid": "K2", "value": true}`; `errors` item shape: `"free_bags_match: type_error"`.) [B-X20]

## Errors and exit codes

| Exception | When |
|---|---|
| `GuardLoadError` | B1, B2. `.problems` lists every problem. |
| `ValueError` | `check` with a `step` not in `conv.steps`. |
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
| text the agent finally sees, cap override, replies for calls not run | the episode loop `run_episode` (`vendor/tgr/repro_online/episode.py`); its rules are stated in B24d, B27 and "Episode loop" |

## Seam requests: settled by S12, S35, S40, S41, S43, S45, S47, S49, S50, S51

| To | Settled |
|---|---|
| `fact_eval` | `FactResult` fields and the pending flow: S39, S40. Context type `EvalContext(db, pending, windows, backend, set_answers, cache)` with lazy `windows`: S41. |
| `conversation` | Step names `Call.name/args/done/output/index`, `Talk.index`; the guard takes a `Step` (`Step.pos`, `executed_before(step)`, `at(conv, step)`): S45, S47, L12. |
| `state` | `StateError`: S50. `DbView` and `label`: S49. |
| `ontology` | `tool_by_real(name) -> Tool \| None`: S12. |
| `stage2` | `Compiled` fields: S35. |
| `window` | `Pending(action, args, reply_text)`: S43. |
| `paid_gate` | `install()` and `Gate`: S51. |
| `formula` | `parse_condition`, `atoms`, `eval_condition` with bool or callable values: S19, S20 (settled in the formula contract). |

## Context only

- F1.11, F1.12, F1.13: definitions; used by B14, B19, B20.
- context only: F2.41 worked example policy, F2.43 example citation detail (no run-time behavior), F2.46 example of a question item (behavior is in questions B lines). [trace]
- F2.44: what the facts need (tier, cabin, passengers). The guard only passes facts through (B22).

covers: F3.31, F6.1, F6.2, F6.3, F6.10, F6.11, F6.12, F6.13, F6.14, F6.15, F1.3, F1.4, F1.5, F1.9, F1.11, F1.12, F1.13, F2.21, F2.41 (context only: worked example policy, no run-time behavior), F2.42, F2.43 (context only: example citation detail, no run-time behavior), F2.44, F2.46 (context only: example of a question item, behavior in questions B lines), F9.8
