# Council B (run time), Fable

Read whole: conversation, state, window, questions, fact_eval, guard, replay; facts sec_6, sec_7 run-time rows; traps rows for the slice; editor_open; module_map; amendments; plan rules.
Not read (budget hit at about 100k): `seam_decisions.md`, `gaps_resolved.md` section A, `codebase-design` SKILL.md, v4 inventories, other modules' `## Interface` (only three greps: `PaidCallRefused`, `bind_sources`, `ReadUnknown`). Rows that rest on an unread file say "not checked".

## Findings

| id | severity | contract:B line | problem | fix (one line, concrete) | source |
|---|---|---|---|---|---|
| B-F1 | blocker | guard:B24 | Online seam can pass an unchecked step. `EpisodeGuard.check` "finds the pending step" and checks one. A `msg` with 2+ tool calls has 2+ steps. A `msg` that parses to zero steps (see B-F3) has none. Neither case is ruled. | B24: check every step of `msg` in order; `blocked = True` if any decision is not `allow`; zero steps → `blocked = True`, reason `guard_error`. | F6.2, G6.32, F1.9 |
| B-F2 | major | guard:B12, B24, B14 | Online, `StateError` and `ConversationError` (parse runs in `EpisodeGuard.check`, before `Guard.check`) leave the seam as raw exceptions. What the vendor loop does then is not in any contract. | New B line: `EpisodeGuard.check` catches every `Exception` except `PaidCallRefused`; returns `blocked = True`, decision `block`, reason `guard_error`. | F1.9, F1.11 |
| B-F3 | major | conversation:B6, B14 | An assistant message with no tool calls and no str text makes no step. Non-str content is turned into `""`. So that agent turn is never checked, and list-form text silently leaves the window. | B6: always one reply step, `args={"text": ""}` when no text. B14: non-str, non-None content → `ConversationError`. | F6.2 |
| B-F4 | major | guard:B31 (missing line) | A pending call with `args=None` (conversation B7, bad JSON) has no rule. `Pending.args` is a Mapping. A builder will write `args or {}`; question-only rules then allow a malformed call. | New guard B line: call step with `args is None` → `block`, reason `guard_error`, `errors=[args_error]`, no facts run. | conversation B7, F1.9 |
| B-F5 | major | guard:B31, state:B22, fact_eval:B24, window:B22 | Arg-name seam is not pinned. questions says `Pending.args` uses O arg names. State events carry raw `Call.args`. fact_eval B24 does `event.args[arg] == pending.args[arg]` with an O arg name. If an O arg name differs from its real path, a `log_event` fact is silently False, and under NOT that allows. (S43/S49 text not checked.) | guard B31: state how `Pending.args` is built (O name ← value at the arg's `path`). state B22: event `args` built the same way. fact_eval B24: event with `args` None or lacking `arg` → does not match. | F6.23, G6.34 |
| B-F6 | major | questions:B37, fact_eval fault 19 | `PaidCallRefused` is a plain `Exception` (paid_gate.md:9). questions B37 catches any `Exception` from `backend.complete`; fact_eval row 19 catches any `Exception` in a part. Both swallow a refusal. guard B14 and replay B3 say it always propagates. | questions B37 and fact_eval row 19: re-raise `PaidCallRefused` unchanged. | F8.5, replay B3 |
| B-F7 | major | fact_eval fault table rows 1–9, 11, 12; B1 | B1 says `Fault.kind = result.kind` from formula. The table names differ from formula's kinds: `empty_db` vs formula B24 `read_unknown`; `div_zero`, `non_bool`, `none_to_helper`, `not_finite` vs `zero_division`, `not_bool`, `helper_none_arg`, `non_finite` (formula names as cited in traps P12-18, P12-58, P12-74). Two test writers will pin different strings. | fact_eval table: copy formula's kind strings verbatim for expression faults; row 12 kind = `read_unknown`. | S17, formula B24 |
| B-F8 | major | fact_eval rows 6, 7 | Rows say NaN and a non-bool `not/and/or` operand give the blocking value. F7.34 says these do NOT take the blocking value and tags it a documented limit. The plan forbids fixing documented limits. Not checked whether a gap decision overrides F7.34; formula (slice A2) owns it. | Lead: settle F7.34 once in formula; make fact_eval rows 6–7 point to formula rows, no restated behavior. | F7.34 |
| B-F9 | major | questions:B17, B18; fact_eval:B19; guard interface | Set answers have no path through the guard. `Guard.load` and `Guard.check` take no `set_answers`; replay never names them. F6.91 and F6.92 are testable only by calling `ask` or building `EvalContext` by hand. Trap P12-34 is marked covered on that basis. | Add `set_answers: Mapping[str, Answer] = {}` to `Guard.check` (passed into `EvalContext`); add a guard test line: rule `A IMPLIES (NOT q__bv_true)`, set answer `yes` → block. See user item 1. | F6.91, F6.92, P12-34 |
| B-F10 | major | questions:B16, B14 | A reply right after a write that names the same id has an empty window (floor = that write, nothing after). No LLM call, answer `no`. So a "no allows" reply rule passes with the reply never read, and a "yes allows" reply rule blocks every confirmation message. F6.85 lets the reply be quoted, so the model is meant to see it. G6.26 leaves this open; S44 chose. | See user item 2. Recommended: a `respond` step with non-empty reply text is never `empty_window`; call 1 is sent with the `pending reply:` block and zero window lines. | F6.85, F6.88, G6.26 |
| B-F11 | major | guard Files example; `CheckRecord` | The JSON example contradicts S40 and questions. `how` shows `code`/`question`; legal values are `combine, skip, blocking_value, allow, pending`. The question entry shows `id, fact, branch:"ask", calls:1, window`; questions writes `qid, branch, outcome, answer, calls[...], quote, window_kind`. Item shapes of `errors` (list[str] from a `Fault`) and `allows` (list[dict]) are not defined. | Redo the example from fact_eval/questions "Writes"; define `errors` item = `"<fact>: <kind>"` and `allows` item = `{"fact", "qid", "value"}`. | S40, G6.28 |
| B-F12 | major | replay:B28 + expect example; window Files note; questions:B41 | Expectation `"window": "generic_v5"` can never match. `window_kind` is `mention`, `fallback` or `empty`. F6.15 says the saved window type is `generic_v5`. | Question log entry gets constant `window_type: "generic_v5"` plus `window_kind`; replay B28 `"window"` matches `window_kind`; example uses `mention`. | F6.15, S44 |
| B-F13 | major | guard:B23, B24, B26; replay:B8 | Two histories online: the `executed` argument and `state["messages"]`. B24 uses `executed`; `state["messages"]` never gets tool outputs and is never read. If a history holds a blocked call with its feedback as the tool message, `is_done` is True ("BLOCKED…" is not "Error"), so it sets floors and is replayed into the rebuilt DB. Offline, a guarded-arm row without `executed` falls back to `messages` the same way. | guard: drop `state["messages"]`, state that `executed` holds no blocked step and no feedback message. replay B8: arm other than `none` and no `executed` key → `ReplayError`. | G6.16, F6.31 |
| B-F14 | major | fact_eval:B30 | Not testable. No fault kind, no example, no observable. It also adds a run-time call to `stage2.bind_sources`; stage2 B35 already rejects unbindable names at build. | Delete B30, or rewrite as: input fact, the `Fault.kind` (`unbound_source`), and the table row. | S36 |
| B-F15 | major | state:B18, B20 | `str(record[id_field])` assumes every record holds its id field. Tables that are dicts keyed by id may not (tau user records). Then `db('user', id)` finds nothing and every user fact blocks; `shown` never sees those records. Not checked against ontology F3.12/F3.17. | B18: say what the id is when the record lacks `id_field` (the dict key), or that such a record is skipped; same rule in B20. | F3.12, F3.17 |
| B-F16 | minor | conversation:B5, B13; guard:B5 | Steps from one multi-call message share `Step.index`. The check of call 2 gets `executed_before(index)`, which leaves out call 1. State and floor for call 2 miss call 1. | conversation B5: state this as a limit, or order by `(index, pos)`. | G6.32 |
| B-F17 | minor | questions:B14, B35, B17 | Order inside `ask` is not pinned for "empty window and no backend". F7.38 (no hook blocks) must win over the empty-window `no`. | One line: order is set answer, then no backend → `error`, then empty window. | F7.38, F6.88 |
| B-F18 | minor | replay:B22; fact_eval:B5 | The `:stale` suffix has no source. fact_eval puts the bare key in `pending` for both exceptions. | fact_eval B5: `StaleAnswer` → `key + ":stale"`. | U7 |
| B-F19 | minor | guard:B12; replay example | B12 asks the view only when a rule is selected, so `db` would be null on `no_rule`. The replay example shows `"db": "rebuilt"` with `no_rule`. B12 also says `at(conv, i)`; B5 says message index. | `db` = `state_source.label` always; B12 passes `conv.steps[i].index`. | G6.28 |
| B-F20 | minor | state:B12–B14 | "Same conversation" has no definition. Online, each check parses a new `Conversation`. | One cache per `StateSource`; "next `at()` on this source"; prefix compare by `(name, args)` as B13 says. | G6.17 |
| B-F21 | minor | fact_eval header, B23; questions `QOutcome` | "`evaluate` never raises" vs B23 raises `UnknownFact`. `"pending"` in `QOutcome` is never returned. | Header: "never raises for a fault; `UnknownFact` only". Drop `"pending"` from `QOutcome`. | — |
| B-F22 | minor | conversation interface; replay:B23 | `Call.output` comment says None = no output yet; B2 says None can be a present output. replay `--policy yes` does not say what raw text the callable returns (a yes with no valid quote ends as `unclear`). | Comment: use `executed` for "has output". B23: give the exact raw reply per policy. | F6.33 |
| B-F23 | minor | window:B15 (create row), B41/B46/B54, `Windows.retry` comment; state:B8 | "Non-list values only" for create is not in F6.43; tag it `[lead]`. "main" still used after S44. state B8 says `ok`; the field is `Call.done`. | Tag the create row; replace "main" with "first"; B8 → "`done` true". | F6.43, S44 |
| B-F24 | minor | questions interface; guard `EpisodeGuard` | Shallow spots: `ask` plus four helper functions and the prompt are all public; episode state is a bare dict with a dead key. No redesign asked. | Test cases go through `ask` and `Guard.check`; keep helpers out of the case lists except `request_key`. | deep-module |

## Editor open items, rulings

| item | ruling |
|---|---|
| state B8 "`ok` true" | Reword to `done` (B-F23). Meaning is right. |
| window B15 "(ok or not…)" | Keep the meaning: failed executed calls count for known ids. Reword to "done or not". |
| S49 event keys, `step` dropped | Keep it dropped. No slice-B consumer reads it; order is "oldest first". |
| window `reply_text`, `first` | Accept. Finish the rename (B-F23). |
| guard not re-read after edit | Example is stale: B-F11, B-F12. `[pending U..]` tags stay until the user answers. |
| conversation `Step.index` = message index | Accept, with the limit in B-F16. |
| questions B13, on_unclear table (all-or-nothing `allow`) | Accept. It is stricter than per-fact and fails closed. |
| questions B20/B23/B41, fact_eval B1/B7/B19/B29 | Accept. B19 must pass the memoized `Windows`, not the callable, to `ask`. |
| fact_eval B30 | Reject as written: B-F14. |
| fact_eval Files → stage2 Part | Not checked. Both fact_eval examples omit keys the text calls required; stage2 must list `log_event` as required, nullable. A2 reviewer confirms. |
| S41 callable returns None → fault 17 | Accept. |

## Traps

| trap | ruling |
|---|---|
| P12-1 (not covered) | Accepted limit, correct. The build warning belongs to draft_checks (A2), minor. |
| P12-54 (not covered) | Test-plan rule, not a contract line. Put it in the test designer brief: decision cases go through `Guard.check`. |
| P12-69 (not covered) | Wrong verdict. guard B1 (missing file → `GuardLoadError`) and fact_eval B21 (question id not in `questions.json` → `FactBookError`) cover it. Add one case for each. |
| P12-34 (covered) | Only at `ask` level: B-F9. |
| Spot checks | P12-15 (questions B5, B11), P12-22 (window B23, B24), P12-23 (conversation B1–B3, window B20): cited lines say what the verdict claims. |

## User items

1. Set answers under NOT (F6.92, "a saved block still blocks"). The contracts take a set answer as `yes`/`no` for the question; the rule's NOT then acts on the fact as usual. With twins, one `yes`/`no` cannot block both a plain and a negated use. Recommendation: keep `yes`/`no` only, no `block` value. A stand-in that wants "always block" uses `--backend fake --policy unclear` with `on_unclear = block`.
2. Reply step with an empty window (B-F10). Recommendation: ask the model, showing only the pending reply. Otherwise reply rules are either never checked or always block after a write.
3. `shown` extraction rule (state B20, drafter's own rule, spec silent). Recommendation: keep B20 with the B-F15 fix, and log it as a lead decision in `gaps_resolved.md`.
