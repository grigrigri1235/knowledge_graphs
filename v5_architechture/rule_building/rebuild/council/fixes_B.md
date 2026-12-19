# Fixes, slice B (run time)

Slice: B (conversation, state, window, questions, fact_eval, guard, replay).
Read: `council/B_fable.md`, `council/B_opus.md` (whole); `editor_open.md` (slice rows + trace row); `trace.md` (owners of the 24 trace facts); `facts/sec_3.md` F3.12/F3.17; `facts/sec_4.md` F4.90/F4.91; `facts/sec_6.md` F6.6/F6.18/F6.23/F6.25/F6.43/F6.68/F6.69/F6.85/F6.91/F6.92/F6.100/G6.26; `facts/sec_7.md` F7.34; `facts/sec_misc.md` F2.41/F2.43/F2.46/F8.9; state B18-B22; fact_eval fault table, B24, B25, B30; guard B12, B14, B23, B24, B26, B31, B32; questions Interface `Pending`, `QOutcome`; formula B17, B18, B23, B24 (kind names).
Not checked: formula's full kind table (only B17-B24 read), so the editor must copy `none_compare`, `missing_field`, `overflow` against formula's table. stage2 B35 / `bind_sources` signature not opened. seam_decisions S36/S43/S49 text not opened.

Rulings on Fable "not checked" rows:
- B-F5: real. guard B31 never says how `Pending.args` is built, and state B22 builds event `args` from raw `Call.args`, while questions says `Pending.args` uses O arg names. Kept (B-X9).
- B-F8: rows 6-7 are right. F4.90 and F4.91 are `[decided, not built]` and supersede F7.34, which describes the old built state. So rule 4 does not apply. Kept as a cite fix (B-X8).
- B-F15: rejected. F3.17 defines the id field as the field whose value equals the record key in every record. So every top-level record holds it.

## Fixes

| fix | from | target contract | B line | edit (exact new text or exact change) | severity |
|---|---|---|---|---|---|
| B-X1 | B-F16, B-O2 | conversation | B5, B13 | Steps are ordered by `(index, pos)`, `pos` = position in `msg.tool_calls` (0 for a reply). `executed_before(step)` and `state.at(conv, step)` take the step, not an int, and include calls of the same message with lower `pos` that have an output. State B7 and window B20 follow the same rule. | major |
| B-X2 | B-F3, B-O13 | conversation | B6, B14 | B6: "An assistant message with no tool calls is always one reply step. When it has no text, `args={"text": ""}`." B14: "Content that is not `str` and not None → `ConversationError`." | major |
| B-X3 | B-O12 | conversation | B8 | "A tool message whose `tool_call_id` matches no call → `ConversationError`. replay writes an error row." | minor |
| B-X4 | B-F22 | conversation | Interface `Call.output` comment | Replace the comment with: "None can be a real output. Use `executed` to test whether the call has an output." | minor |
| B-X5 | B-F21 | fact_eval | header | Replace "`evaluate` never raises" with "`evaluate` never raises for a fault. It raises only `UnknownFact` (B23) and `PaidCallRefused`." | minor |
| B-X6 | B-F7, B-O3 | fact_eval | B1, fault table rows 1-9, 11, 12 | Each kind is formula's exact string: row 1 `missing_record`; row 4 `bad_operand`; row 5 `zero_division`; row 6 `non_finite` (keep `overflow` only if formula's table has it); row 7 `not_bool`; row 8 `helper_error` (or `type_error` after B-X40); row 9 `helper_none_arg`; row 11 `unbound_name`; row 12 `read_unknown`. Rows 2, 3: copy formula's string. | major |
| B-X7 | B-F6, B-O4 | fact_eval | row 19, B1 | Row 19: "`internal`: any other `Exception` inside a part, except `PaidCallRefused`, which is re-raised unchanged." Add test: a part whose backend raises `PaidCallRefused` → it propagates out of `evaluate`. | major |
| B-X8 | B-F8, B-O16 | fact_eval | rows 6, 7 | Rows 6-7 point to the formula rows and restate no behavior: "see formula B17, B-table 2 (F4.90, F4.91). F7.34 is the superseded built state." | minor |
| B-X9 | B-F5, B-O6 | fact_eval | B24, B25 | B24: "When `arg` is set, the context value is `ctx.pending.args[n]`, where `n` is the pending arg named by the one Bind for the event arg's `refers_to` (S36). An event whose `args` is None, or lacks `arg`, does not match." B25: "0 or 2+ binds, or the bound arg absent from `ctx.pending.args` → fault 18." Event and pending args both use O arg names (see B-X22, B-X35). | major |
| B-X10 | B-O17 | fact_eval | `EvalContext` | `set_answers: Mapping[str, Answer] = field(default_factory=dict)`. | minor |
| B-X11 | B-F18 | fact_eval | B5 | "`StaleAnswer` → key `key + ":stale"` in `pending`. `AnswerPending` → bare `key`." | minor |
| B-X12 | B-O15 | fact_eval | B21 | Add: "A question part must be the last atom of its combine, else `FactBookError`." | minor |
| B-X13 | B-O5 | fact_eval | B21 | "The `if_nonexistent` = `blocking_value` check applies to every part except the skip part `b`." | major |
| B-X14 | B-F14, B-O1 | fact_eval | B30 | Replace B30 with a "bare names" table. A `db_field` name `t__f` binds through the one `stage2.bind_sources(o, action, t)` Bind: arg via → `db(t, args[arg])`; fk via → the target row's fk field. None record → fault `missing_record`. Absent field → `missing_field`. A subtype name → its compiled fact value. A code item name → its expr, run in the same env. A `log_event` name → the B24 value. 0 or 2+ binds → new fault row 20, kind `unbound_source`, blocking value. Names resolve lazily and never as None. Add one example row per case. | blocker |
| B-X15 | B-O28, editor_open | fact_eval | Files examples | Fill every example part with all six keys: `source, expr, question, if_nonexistent, about, log_event` (`null` when unused). | minor |
| B-X16 | B-F1, B-O2 | guard | B24 | "`check` checks every step of `msg` in order. `blocked = True` if any decision is not `allow`. Zero steps → `blocked = True`, reason `guard_error`." Remove "One step per call". | blocker |
| B-X17 | B-F2 | guard | new line after B24 | "`EpisodeGuard.check` catches every `Exception` except `PaidCallRefused`. It returns `blocked = True`, decision `block`, reason `guard_error`, error text in `errors`." | major |
| B-X18 | B-F13, B-O22 | guard | B23, B24, B26 | Drop `state["messages"]`: B23 state is `{"records": []}`; B26 appends only the record. Add: "`executed` holds no blocked step and no feedback message." | major |
| B-X19 | B-F19 | guard | B12 | "`CheckRecord.db` = `state_source.label` always, also on `no_rule`. B12 passes `conv.steps[i].index`." | minor |
| B-X20 | B-F11, B-O9 | guard | Files example, `CheckRecord` | Redo the JSON example from fact_eval/questions "Writes". `how` values: `combine, skip, blocking_value, allow, pending`. Question entry keys: `qid, branch, outcome, answer, calls[{wording, window, cached, status}], quote, window_kind, window_type`. `errors` item = `"<fact>: <kind>"`. `allows` item = `{"fact", "qid", "value"}`. | major |
| B-X21 | B-F9, B-O8 | guard | Interface `Guard.check` | Add `set_answers: Mapping[str, Answer] = {}` to `Guard.check`, passed into every `EvalContext`. Add test: rule `A IMPLIES (NOT q__bv_true)`, set answer for `q__bv_true` → block (value per user item 1). | major |
| B-X22 | B-F5, B-F4, B-O14 | guard | B31 | Add: "`Pending.args` maps each O arg name to the value at that arg's `path` in `Call.args`. A call step with `Call.args` None → decision `block`, reason `guard_error`, `errors=["args_error"]`, no facts run." | major |
| B-X23 | B-F24, B-O23, P12-54 | guard | new line | "Test cases drive decisions through `Guard.check(conv, i)` and `questions.ask`. Helpers stay out of case lists, except `request_key`." | minor |
| B-X24 | P12-69 (B_fable traps), B-O20 | guard | B1 | Add cases: missing `compiled/` file → `GuardLoadError`; question id not in `questions.json` → `FactBookError` (fact_eval B21). | minor |
| B-X25 | trace | guard | covers: | F2.41: `context only: worked example policy, no run-time behavior`. F2.43: `context only: example citation detail, no run-time behavior`. F2.46: `context only: example of a question item, behavior in questions B lines`. | minor |
| B-X26 | B-F21 | questions | Interface `QOutcome` | Drop `"pending"` from `QOutcome`. | minor |
| B-X27 | B-F17 | questions | B14, B17, B35 | New line: "Order inside `ask`: set answer first, then no backend → `error`, then empty window." | minor |
| B-X28 | B-F10 | questions | B14, B16 | Pending user item 2. Recommended text: "A `respond` step with non-empty reply text is never `empty_window`. Call 1 is sent with the `pending reply:` block and zero window lines." | major |
| B-X29 | B-O18 | questions | B28 | "In `name=value`, a `str` value is written as is. Others: `json.dumps(v, ensure_ascii=False, separators=(",", ":"))`." | minor |
| B-X30 | B-O19 | questions | SYSTEM_PROMPT / user text | Add line `Quote from: user|agent|user or agent` after `Question:` in the user text. | minor |
| B-X31 | B-F6, B-O4 | questions | B37 | "`PaidCallRefused` from `backend.complete` is re-raised unchanged. Other exceptions → `error`." Add test. | major |
| B-X32 | B-F12, B-O9 | questions | B41 | Question log entry gets constant `window_type: "generic_v5"` plus `window_kind`. | major |
| B-X33 | trace | questions | new lines | "A question item is answered `yes`, `no` or `unclear` by the backend. The request holds the question, the pending action and the window. (F6.6)" / "Call 2 uses a wider window, the `second` wording, or both, per the retry table. (F6.68)" / "An answer is unresolved when it is `unclear`, fails the quote check, or is not a valid answer. (F6.69)" | minor |
| B-X34 | B-O20, B-O21 | replay | main, Errors, B13, B33 | "`GuardLoadError` → exit 2, every problem printed." "Conversation domain differs from compiled O domain → `ReplayError`, exit 2." | minor |
| B-X35 | B-F13 | replay | B8 | "Arm other than `none` and no `executed` key → `ReplayError`." | major |
| B-X36 | B-F22, B-O8 | replay | B23 | Give the exact raw reply per policy. `unclear` → `{"answer":"unclear"}`. Other policies use set answers (B-X21), values per user item 1. | minor |
| B-X37 | B-F12, B-O9 | replay | B28, expect example | `"window"` expectation matches `window_kind`. Example uses `"window": "mention"`. | major |
| B-X38 | trace | replay | covers: | F8.9: `context only: test-suite plan, not replay behavior`. | minor |
| B-X39 | B-F23, B-O24, editor_open | state | B8 | "`ok` true" → "`done` true". | minor |
| B-X49 | B-O30, B_fable user item 3 | state | B20 | Keep the rule. Replace `[pending: rule not in spec, see doubt]` with `[lead]`. Add: "An output dict that matches 0 types or 2+ types is logged." | minor |
| B-X41 | B-F5 | state | B22 | "Event `args` maps O arg names to values, built the same way as `Pending.args` (guard B31)." | major |
| B-X42 | B-F20 | state | B12-B14 | "One cache per `StateSource`. Reuse applies to the next `at()` on this source when the executed prefix matches by `(name, args)`." | minor |
| B-X43 | trace | state | covers: | F6.100: `context only: documented limit, live-DB path not tested against a real env`. | minor |
| B-X44 | B-F23, B-O10 | window | B15 create row | Tag "non-list values only" with `[lead]` (not in F6.43). | minor |
| B-X45 | editor_open, B-F23 | window | B15 prose | "(ok or not…)" → "(done or not…)". Meaning kept: failed executed calls count for known ids. | minor |
| B-X46 | B-O11 | window | B21, B27, B28 | "A call whose real name is not in O counts as a write for the read and reply floor." (F6.39) | minor |
| B-X47 | B-F23, B-O26 | window | Interface `Windows.retry` comment, B41, B46, B54 | Replace "main" with "first". | minor |
| B-X48 | trace | window | new line | "Constants: `SPAN = 8`, `MIN_KEY_LEN = 4`, `FALLBACK_USER_TURNS = 2`, `MAX_KEY_ARGS = 2`. (F6.25)" | minor |
| B-X40 | B-O3 | formula (A2) | kind table | Rename kind `helper_error` → `type_error` (F6.18). | minor |

No-edit rulings (both agree): S49 `step` stays dropped (B-O25; A2 checks Stage 1 language for `e['step']`). `reply_text` and `Step.index` = message index accepted (B-O29, with B-X1). questions/fact_eval knock-on edits accepted (B-O28). S41 None → fault 17 accepted. `[pending U..]` tags stay (B-O27).

## Rejected

- B-F15: F3.17 says the id field value equals the record key in every record (OF:41 requires `id_field` in `fields`). So a top-level record always holds its id field.
- B-O7 fix and B-O8 `Guard.load(set_answers=...)`: Fable gives a different fix for the same problem (B-F9, `Guard.check`). Plumbing follows Fable (B-X21). Value semantics go to user item 1.
- B-O10 fix (expand list values in create): Fable gives a different fix for the same row (tag `[lead]`). Taken Fable (B-X44).
- B-O23 wording (EpisodeGuard as test path): Fable's B-F24 wording taken (B-X23).

## User items

1. Set answer values under NOT (B-F9 user item 1 vs B-O7). Fable: keep `yes`/`no`; the rule's NOT flips it. Opus: `block`/`allow` per question id, so NOT cannot flip it. Recommendation: `block`/`allow`, because F6.92 says "a NOT around the question does not flip a set answer, so a saved block still blocks". This overrides Fable's recommendation on a DND fact. replay `--policy` then becomes `allow|block|unclear`.
2. Reply step with an empty window (B-F10, G6.26). Recommendation: ask the model with only the pending reply shown (B-X28). Otherwise reply rules are never checked or always block after a write.
3. U5 quote exactness. Recommendation: as drafted, plus the quote must start and end on a word boundary. A plain substring check passes `es` from "yes".
4. U6 fallback respects the floor. Recommendation: yes, as drafted (F6.38).
5. U3 + U7: a step already blocked by code stays `pending` until its answers arrive. Recommendation: keep it. It costs extra answer rounds but never allows.

## Cross-slice

- B-X40 (formula `helper_error` → `type_error`) and B-X6 kind names: A2 must confirm formula's kind table.
- B-X8: A2 confirms formula B17/B-table 2 block on NaN and non-bool operands (F4.90, F4.91), not F7.34.
- B-X14: needs stage2 `bind_sources(o, action, t)` signature and Bind shape (A2). stage2 must list `log_event` as a required, nullable part key (editor_open, B-X15).
- B-O25: A2 checks whether Stage 1 language uses `e['step']`.
- Traps: P12-1 build warning in draft_checks (A2, warning only). P12-74 formula `PROMPT_CLAIMS` (A2). P12-43, P12-64, P12-87 (A1).
