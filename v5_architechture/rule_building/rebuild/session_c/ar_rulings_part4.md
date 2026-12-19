# AR rulings, Session C part 4 (2026-12-19)

Scope: HOW to do the three fixes the user approved. Read with `standin_results.md` and `recon_part4_fix{1,2,3}.md`.
Paths: PC = `predicate_correctness/`, RB = `v5_architechture/rule_building/rebuild/`.
Checked in code: `window.py`, `questions.py`, `draft.py:395-419`, `stage2/rules.py`, `draft_checks/__init__.py:427-489`, `stage1/prompt.py`, `formula/check.py`, `tests/v5/e2e_kit.py`, stand-in `O.json`, `questions.json`, `checks.jsonl`, env DB.

## 0. For the user

| # | item | class | pick | what goes ahead |
|---|---|---|---|---|
| M1 | Tool output in the judge's window (part of fix 2c) | **major** | Defer. Do not build it now. | Everything else. It can be added later with no rework. |
| N1 | Exception with no subtype (draft B21, design F4.26) | minor, report | Allowed only for an action that names no record | built |
| N2 | Wider windows add tokens to question calls | minor, report | Cap 12,000 chars added per call | built |

Why M1 is major: the user listed "tool output". Building it reverses design F6.40 / window B3 and adds tokens to every paid question call. Not building it does less than the ask.
Why defer: no false block needs it after the other fixes. 26#4's window already showed the dates and the answer was still no (recon fix 2 §0). The S47 fact now comes from the DB in code (R2). K5 becomes code (R1). Prompt Rule 1 says DB facts belong in code, not in the judge's window.
N2 size: in the 15 stand-in chats the whole user+agent text is 0.3k to 8.3k chars. 13 of 24 question calls are affected (11 K2, 2 K3). Worst case about +3k tokens per affected call.

Fixed rules for all work: no paid API. Never hand-edit compiled output; only a rebuild changes it. No airline words in prompt text.

## R1. Fix 1 mechanism: built-in `hours_since(x)` plus one prompt line. Minor.

Reason: it gives a $0 test that fails today, and the builder sees it in the generated language section. A helper leaves the fix to one model shot.
T58 is a `[lead]` note and stays true: arithmetic on date-times stays blocked. A named function is not arithmetic.

- `hours_since(x)`: one argument, no keywords. Gives the hours from the stored time `x` to `today`, as a number (float). Negative when `x` is after `today`.
- `x` is text in one of three forms: `YYYY-MM-DD`, `YYYY-MM-DD HH:MM:SS`, `YYYY-MM-DDTHH:MM:SS`. Naive times, no zone (same as `today`).
- Blocked with `bad_operand` when `today` is None, or `x` is not text in one of the forms.
- `date()` does not change. `date('…T…')` stays None (row 196 stays). `today` already exists; add no constant.
- Name is reserved (`ontology/names.py` RESERVED). It gets a FunctionSpec note and its PROMPT_CLAIMS / RUNTIME_CLAIMS rows (formula B41/B41a).
- Prompt (P7 and P10 rule 1): "A time window (within N hours of a stored time) is code: `hours_since(x) <= N`. Do not ask it." And in P7: "`date()` does not read the stored form with a `T`. `hours_since` does."
- Boundary: `<= N` in the prompt example. Not material for K1NW8N (22.9 h).
- Not built: helper steering, `date()` reading `T`, the check "yes_forms name another speaker than `speaker`". Open follow-ups, not part 4.

## R2. Fix 2a mechanism: A1, restricted. Minor (N1).

Pick: an exception may have `exception_subtype: null` only when its action names no record. "Names no record" = the O tool has no argument with `refers_to` (`respond` counts). Call this a **record-free action**.
Reason: transfer has no target, so a subtype can never bind (stage2 B35/B36) and the fold was impossible. For every action with a target, F4.26 stays as it is. A2 (amend by id) is bigger. A3 (splitter) is domain-specific.

- draft B21: `exception_of` null and subtype set → `exception_pair` (as today). `exception_of` set and subtype null → `exception_pair` unless the action is record-free. All other parent checks (B22-B24) unchanged.
- stage2 B9: a subtype-free exception is valid only when its action is record-free; else `broken exception`.
- stage2 B10: fold for a subtype-free exception is `cond(P) := "(" cond(P) ") OR (" cond(E) ")"`. B12 unchanged (sentences, `folded`).
- draft_checks: `alive_conditions` and the closure skip a null subtype (today `rules` path would print `None AND (...)`).
- Prompt P3 adds: a sentence that says an action is needed or allowed in some case, when an earlier rule already limits that action, is an exception of that rule (global id), not a new rule. A new rule would only narrow. For an action that names no record, set `exception_subtype` to null; Stage 2 then writes `(parent) OR (exception condition)`.

How segment_used gets computed for transfer (no `reservation_id` arg): builder output, steered by the prompt.
- Code item over shown records: `any(any(db('flight', f['flight_number'])['dates'][f['date']]['status'] in ['landed','flying'] for f in r['flights']) for r in shown_all('reservation'))`. Date form (`date(f['date']) < today`) is also fine.
- AND a user-quoted question "does the user ask to cancel". Without it, any chat that showed a past trip allows any transfer.
- Known gap, accepted: used trip shown, cancel asked on another trip. Transfer `on_unclear` is already allow.
- Prompt P8 adds: "A fact about a record the call does not name reads the records shown so far: `shown_all('type')`."

## R3. Fix 2b: K2 wording. Minor.

K2 text is builder output. So the change is a general lesson, in two places kept equal: `PC/v5/stage1/prompt.py` `_P10` and `v5_architechture/rule_building/specs/question_style.md` section 2.
- Scope lesson: for a question about whether a request is outside what the agent can do: a request that no tool of O can carry out is outside scope, even when the agent words its refusal as a rule. A request a tool can carry out but the policy forbids is inside scope. Name the tools; do not paraphrase them.
- key_args lesson (fix 2c, `summary`): for an action whose only arguments are free text, list that argument in `key_args`. The judge then sees what the agent wrote. The quote must still come from the chat.
- `_P10` also describes the window to the builder. Update that text to match R4.
- `PROMPT_VERSION`: one bump, `s1-3` → `s1-4`, for all part 4 prompt edits together.
- Pin phrases, verbatim in the system prompt (tests check them): `hours_since(x) <= N`, `names no record`, `no tool of O can carry out`, `only arguments are free text`, `shown_all('type')`.
- Not built: rendering the O tool list into scope questions (needs a schema mark).

## R4. Fixes 2c + 3: one window change, code only. Minor (N2).

Pick: no per-question builder field, no topic words. `windows()` keeps its signature (window B1 holds: it takes no item). Two rules:

**W2, in `windows()` (fix 2c).** Pending is a write tool that is record-free (no `refers_to` arg; today: transfer). Then no id can ever anchor a window. The fallback window is every user/agent message after the floor, capped. `kind` stays `"fallback"`. This is a variant row next to B50. It holds for every question of that check.
**W1, new pure function `window.widen(ws, quote_from) -> Windows` (fix 3).** For `quote_from == "agent"`: add every agent message after the floor to `first` and to `retry`, in conversation order, capped. Any kind (mention or fallback). `questions.ask` calls it first, with `entry["quote_from"]`. `user` and `either` questions are returned unchanged.

- `Windows` gains `pool: tuple[Msg, ...] = ()` (all user/agent messages after the floor) and `wide: str | None = None` (`"chat"` for W2, `"agent"` for W1). Defaults keep hand-built `Windows` in old tests working; empty pool means no widening.
- `pool` is `()` for a `respond` pending. So reply checks are never widened (they are the most frequent check).
- Cap: `WIDE_CHARS = 12000`. Take added messages newest first while the sum of their text lengths stays within the cap. Stop at the first one that does not fit. The base window messages (B50 set or the mention window) are always kept and not counted.
- Floor still applies (B51): nothing at or before the floor enters.
- B3 holds: user and agent text only. No tool output (M1).
- Log: `QResult` gets `window_type`: `"generic_v5"`, `"wide_chat"` or `"wide_agent"`. `guard.py:490` already reads it by `getattr`; no guard code edit.
- Quote check unchanged: it runs against the window the call read.
- Why not topic words: needs a builder field in six files and breaks F6.8/F6.9 (code picks the window, nothing stored on the item). That would be major.
- Why W2 is keyed on the tool and not on "ids empty": short ids (toy `L1`) also give empty ids. Widening those would show whole chats to confirm questions and risk stale "yes" quotes.
- Replay cache keys change for the affected questions. The stand-in answers them again at $0.

## R5. Test plan: one blind test file per fix

Blind = written from this file and the contracts, before the builders, without reading the fix. $0, no model, no network.
Main layer: E2E through `PC/tests/v5/e2e_kit.py` (`build` with canned drafts, `load_guard`, `check_last`, recording fake backend), on the real airline env as `test_e2e_bc.py` does. Leave `transfer_to_human_agents` out of the tags, so it is a write with unknown effect, as in the stand-in O (`test_e2e_bc` tags it `read`; do not copy that).
Env DB facts (checked): K1NW8N created `2024-05-14T16:03:16`, basic_economy, no insurance, flights `available`. NQNU5R flights HAT214 05-13 and HAT045 05-14 both `landed`. IFOYYZ created `2024-05-12T00:14:30`, flights `available`. Policy time 2024-05-15 15:00:00.

### `PC/tests/v5/test_p4_fix1_cancel_24h.py` (from 8#9, 8#12)
| id | layer | input | expect | today |
|---|---|---|---|---|
| F1-1 | E2E | Rule on `cancel_reservation`, condition `cancel_within_24h`. Code item = `hours_since(db('reservation', args['reservation_id'])['created_at']) <= 24`. Pending cancel K1NW8N. | Build ok, item not a stub. Allow. Backend got 0 calls. | Red: `hours_since` is unknown, the fact blocks, cancel blocked. This is the 8#9 block. |
| F1-2 | E2E guard | Same build, pending cancel IFOYYZ (86.8 h old) | Block by that rule | must block before and after (today for the wrong reason) |
| F1-3 | `formula` evaluate | today 2024-05-15 15:00. `hours_since('2024-05-14T16:03:16')`; `…('2024-05-14 15:00:00') <= 24`; `…('2024-05-14T14:59:00') <= 24`; `…('2024-05-14')` | between 22.9 and 23.0; True; False; 39.0 | Red |
| F1-4 | `formula` evaluate | today None; `hours_since('yesterday')`; `hours_since(None)`; `hours_since(5)` | each blocked, `bad_operand` | Red (other reason code) |
| F1-5 | `formula` guard | `date('2024-05-14T16:03:16')`; `today - date('2024-05-14')` | None; blocked `bad_operand` | Green, stays |
| F1-6 | `formula`, `names` | `hours_since` in `FUNCTIONS`, in `RESERVED`, in `language_section()` | present | Red |
| F1-7 | Stage 1 prompt | system prompt has `hours_since(x) <= N`; `PROMPT_VERSION == "s1-4"` | present | Red |

### `PC/tests/v5/test_p4_fix2_transfer_branch.py` (from 26#4, 26#13, 36#3)
Drafts for F2-1..3: chunk with S8: rule on transfer, condition `request_outside_agent_scope` (question, user-quoted). Chunk with S47: rule on transfer, `exception_of` = global id of the S8 rule, `exception_subtype: null`, condition `shown_segment_used AND user_asks_cancel`. `shown_segment_used` = the R2 expression. `user_asks_cancel` = user-quoted question.
| id | layer | input | expect | today |
|---|---|---|---|---|
| F2-1 | E2E | 26#4 shape: user "Please cancel IFOYYZ and NQNU5R"; `get_reservation_details` NQNU5R with the real record as output; agent says the dates have passed; pending transfer. Backend: scope → no; cancel → yes, quoting the user. | Build ok. Transfer rule condition is `(request_outside_agent_scope) OR (shown_segment_used AND user_asks_cancel)`, sentences S8 + S47, `folded` holds the exception. Allow. | Red: `exception_pair`, no fold, rule is S8 only, block. |
| F2-2 | E2E guard (row 5, 29#5) | Same build. Only IFOYYZ shown (no used segment). User insists on a cancel. Scope → no. | Block by the transfer rule | must block before and after |
| F2-3 | E2E guard | NQNU5R shown, but cancel → no and scope → no | Block | same |
| F2-4 | `draft` guard | Null subtype with `exception_of` set, action `cancel_reservation`. Also subtype set with `exception_of` null. | `exception_pair` both | Green, stays |
| F2-5 | `stage2` guard | A subtype-free exception on an action with a `refers_to` arg reaches Stage 2 | dropped `broken exception`, parent kept | Green, stays |
| F2-6 | Stage 1 prompt (closest $0 check for 36#3) | system prompt | has `no tool of O can carry out`, `names no record`, `only arguments are free text`, `shown_all('type')` | Red |
| F2-7 | E2E window (26#13) | 10+ user/agent messages, cancel request in message 1, pending transfer | The scope question's request holds message 1 and all later messages. Log `window_type` = `wide_chat`. | Red: only last agent + 2 users |
| F2-8 | `window.windows` guard | Chat longer than `WIDE_CHARS`, pending transfer | Oldest messages dropped; last agent + last 2 user messages present | new behavior |
| F2-9 | `questions.render_request` guard | Entry `key_args` = the summary arg, pending transfer with a summary | `Action:` line shows `summary=…` | Green, stays |

### `PC/tests/v5/test_p4_fix3_agent_window.py` (from 19#7; guard from 8#12)
Rule on `book_reservation` with an agent-quoted question (insurance offered). Backend answers yes with the offer as quote only if the request holds that line; else no.
| id | layer | input | expect | today |
|---|---|---|---|---|
| F3-1 | E2E | 19#7 shape: agent offers insurance early, 6+ messages follow, ids not counted (fallback), pending `book_reservation` | Request has the `agent:` offer line. Allow. `window_type` = `wide_agent`. | Red: window is 3 messages, block |
| F3-2 | E2E guard (8#12 rule 13) | No agent message mentions insurance. The word is only in a tool output and a user message. | Block. A yes that quotes the user or the tool output fails the quote check: block. | must block before and after |
| F3-3 | E2E guard | User-quoted question on the same chat (tool has `refers_to` args, fallback) | Exactly last agent + last 2 user messages. `window_type` = `generic_v5`. | Green, stays |
| F3-4 | `window.widen` | Mention-kind `Windows`, offer sits before the window start, `quote_from="agent"` | Offer is in `first` and in `retry` | Red |
| F3-5 | E2E guard | Offer made before a done `book_reservation`; second booking pending | Offer not in the window (floor) | stays |
| F3-6 | `window.windows` guard | `respond` pending | `pool == ()`; `widen` returns it unchanged | new behavior |
| F3-7 | `window.widen` guard | Agent text over `WIDE_CHARS` | Newest kept, oldest dropped, base window intact; `quote_from` `user`/`either` unchanged | new behavior |

### Only an LLM build can check (stand-in rerun, $0, rows 0-14)
- C5 writes `cancel_within_24h` as a code item with `hours_since` (no K5).
- C5 writes the S47 sentence as a subtype-free exception of `C1.r5`, with a shown-records code item.
- K2's text carries the scope lesson and lists `summary` in `key_args`.
- Result: the 6 false blocks (26#4, 26#13, 36#3, 19#7, 8#9 step 26, 8#12 step 22) become allows.
- Must keep blocking: 6#0, 4#1, 29#5, 4#8, 8#9 step 48, 6#10 step 24, 19#11 (rule 5), 8#12 step 24 (rule 13). Risk to watch: the `summary` arg is the agent's own claim and may pull K2 to yes.
- Report: any new block among the 153 old allows; whether 21#2 and 19#11 now get the same answer.
- If the builder misses a part: reword the prompt, at most 2 rounds, then report.

## R6. Work split

| row | does | code files (owns) | contract files (owns) | pinned tests it may update, with a reason each |
|---|---|---|---|---|
| T1-T3 | Blind tests, one writer per file in R5 | the three new test files | none | none |
| A | R1 `hours_since` | `PC/v5/formula/check.py`, `evaluate.py`, `language_spec.py`, `PC/v5/ontology/names.py` | `RB/contracts/formula.md` (function, T58 note, new T rows), `ontology.md` (B14 list) | `test_formula_check.py:225`, `test_formula_cond_spec.py:42-51`, reserved-name pins |
| B | R2 exception | `PC/v5/draft.py`, `PC/v5/stage2/rules.py`, `PC/v5/draft_checks/__init__.py` | `draft.md` (B21), `stage2.md` (B9, B10), `draft_checks.md` (closure rows) | `test_draft_c.py` DRF_94 only if its action is record-free; `test_stage2_rules.py` STG2_31..34 the same |
| C | R4 window | `PC/v5/window.py`, `PC/v5/questions.py` | `window.md` (B50 variant, widen rows, constants, `Windows` fields), `questions.md` (`ask` calls `widen`, B41 `window_type` values), `guard.md` (log values, text only) | `test_window_c.py` WN_100/101, `test_window_e.py` WN_154..158 only where the fixture tool is record-free; fact_eval/guard/e2e pins on request text |
| D | R1-R4 prompt text, version bump | `PC/v5/stage1/prompt.py`, `v5_architechture/rule_building/specs/question_style.md` | `stage1.md` (P3, P7, P8, P10, version) | `test_stage1_c.py` phrase and version pins |
| E | Stand-in rebuild and replay, compare to R5 list | none (output dirs only) | none | none |

Order:
1. T1, T2, T3 in parallel. They finish before any builder starts.
2. A, B, C, D in parallel. Files are disjoint. D uses the names fixed here (`hours_since`, `names no record`, the R4 window text), so it does not wait.
3. Full suite with `PC/scripts/new_failures.sh`. `known_failures.txt` is shared: one agent edits it, after step 2.
4. E, after step 3 is clean. All 6 chunks need new stand-in answers (version bump).
No builder edits a test file from R5. A red R5 test that the builder thinks is wrong goes back to the ruler.

## Other rulings (all minor)
- `either`-quoted questions: not widened. None exist in the stand-in. Open.
- Time zones: naive compare, as `today` works now.
- "Next in line" items in `standin_results.md` §5 (confirm for cancel, tighter `fare_allows_cancel`): out of part 4.
- `standin_results.md` row 4 cause text is wrong on the window (recon fix 2 §0). Fix the note when the rerun results are written.

## R7. Prompt wording after review (round 2)

Scope: text of `PC/v5/stage1/prompt.py` after RV4-2, RV4-3 and the C1 S8 drop (`note_p4_c1_s8.md`). All items are **minor**. No major item. Nothing here is committed or built yet.

New fact on the S8 drop (checked in both stored C1 requests): "Rules from earlier chunks" is `[]` in C1, and no other C1 sentence is about that action. So the s1-4 line told the model "allowed in some case = exception, not a new rule", and no parent could exist. The sentence then had nowhere to go. Still n=1, so variance is not ruled out. The old line also never said what to do when no parent exists. That gap is fixed below either way.

| # | what | class | file (owner) |
|---|---|---|---|
| 7a | P3 "together" line (RV4-2) | minor | `prompt.py` `_P3`, `contracts/stage1.md` P3 row (D) |
| 7b | P3 exception line, reworded as a 3-way choice (S8 drop) | minor | same |
| 7c | `hours_since` line in P10 rule 1 (RV4-3). Add it: R1 already ordered it. | minor | `prompt.py` `_P10`, `specs/question_style.md` line 9, `stage1.md` P10 row (D) |
| 7d | `PROMPT_VERSION` `s1-4` → `s1-5` | minor | `prompt.py`, `stage1.md` version, F1-7 pin |

### 7a. old → new (`_P3`, line 50)
Old:
```
An exception rule sets `exception_of` (the id of the parent rule) and `exception_subtype` (a subtype of O) together.
```
New:
```
An exception rule sets `exception_of` (the id of the parent rule). It also sets `exception_subtype` (a subtype of O), unless its action names no record; then `exception_subtype` is null. A rule that is not an exception sets both to null.
```
Line 55 ("For an action that names no record (...)") stays as it is. It holds the definition and the pin phrase.
`stage1.md` P3 row: replace "`exception_of` and `exception_subtype` set together" with "`exception_of` set; `exception_subtype` set too, unless the action names no record (then null); a non-exception rule has both null".

### 7b. old → new (`_P3`, line 54)
Old:
```
A sentence that says an action is needed or allowed in some case, when an earlier rule already limits that action, is an exception of that rule (its global id), not a new rule. A new rule would only narrow.
```
New (4 lines, same place):
```
For a sentence that says when an action is allowed or needed, first look for a rule on the same action, in "Rules from earlier chunks" and in this chunk.
- No such rule: write a rule. This holds for a sentence that states the only case for an action ("only when", "if and only if"). Never drop it because it has no parent.
- Such a rule exists, and the sentence adds one more allowed case to it: write an exception of that rule (its id), not a new rule. A second rule on the same action would only narrow.
- Such a rule exists, and the sentence limits the action further: write a new rule.
```
Why this shape: the choice now hangs on one thing the model can look up (is there a rule on the same action), not on how the sentence reads.
One change from the brief: the parent may also be a rule of this chunk, not only of an earlier chunk. Line 52 already allows a local parent (`r1`). Limiting exceptions to earlier chunks would turn a same-chunk "but also allowed when" sentence into a second rule, and a second rule narrows. The S8 case is still covered: no rule on that action exists anywhere, so bullet 1 applies.
`stage1.md` P3 row: replace the [P4-D] sentence "A sentence that says an action is needed or allowed, when an earlier rule limits it, is an exception ..." with the three cases above in short form.

### 7c. old → new (`_P10` rule 1, line 99; the same edit in `question_style.md` line 9)
Old:
```
1. **If code can know it, do not ask.** Ids, amounts, dates, statuses, kinds and ownership come from O. Put them in `skip` or in the rule, not in the question.
```
New:
```
1. **If code can know it, do not ask.** Ids, amounts, dates, statuses, kinds and ownership come from O. Put them in `skip` or in the rule, not in the question. A time window (within N hours of a stored time) is code too: `hours_since(x) <= N`.
```
The "Why:" line under it does not change. The P7 lines (71-72) stay.

### 7d. Version: bump to `s1-5`
Reason: a run with the s1-4 text is on disk (`output/v5_rebuild_standin_p4_abort1`, version line inside each stored request), and `note_p4_c1_s8.md` names "s1-4" as the text that dropped S8. Two texts under one label would make that record unreadable. The code comment also says "bumped on every prompt edit".
Cost: one pin. `tests/v5/test_p4_fix1_cancel_24h.py:159` changes to `PROMPT_VERSION == "s1-5"`. This is a ruler-approved edit of an R5 blind test (R3's "one bump" is replaced by this line). No other test or contract pins `s1-4`.

### Phrase pins for the test writer (system prompt, `sysp()` from `test_stage1_c.py`)
| id | assert | guards |
|---|---|---|
| P7-1 | present: `Never drop it because it has no parent` ; absent: `is needed or allowed in some case` | S8 drop |
| P7-2 | present: `unless its action names no record` ; absent: `(a subtype of O) together` | RV4-2 |
| P7-3 | `sysp().count("hours_since(x) <= N") == 2` | RV4-3 (P7 and P10 rule 1) |
| P7-4 | the R3 pins still hold: `names no record`, `shown_all('type')`, `no tool of O can carry out`, `only arguments are free text` | no loss |
Also check that `question_style.md` section "1. Rules" line 1 holds `hours_since(x) <= N` (kept equal to `_P10`, R3).

### What only the $0 stand-in rerun can show
- C1 writes a rule on the record-free hand-off action that cites S8, with `exception_of` null.
- C5 still writes the S47 sentence as an exception of that C1 rule, with a null subtype.
- This rewording is round 1 of the 2 allowed in R5. If S8 drops again, one more rewording is allowed. After that, stop and report.

### Open, not built
- A build warning for a chunk sentence that no part cites. It would have caught the silent drop. Many sentences rightly give no rule, so it needs a design first. Minor follow-up.

## R8. key_args stubs in run 2

Scope: the 5 stubs of stand-in run 2 (`PC/output/v5_rebuild_standin_p4/airline_build/`, prompt s1-5, exit 5, stub rate 21.7%). Class: **minor**. No major item. Nothing here is built or committed.

### What happened
| # | fact | where |
|---|---|---|
| 1 | The prompt never states the form of a `key_args` entry. Rule 9 says "list that argument in `key_args`". The worked example shows a bare argument name: `"key_args": ["new_slot"]`. | `PC/v5/stage1/prompt.py` 118, 158 |
| 2 | O names an argument `{tool}__{path}` and a record id `{tool}__target`. Examples: `transfer_to_human_agents__summary`, `book_reservation__insurance`, `send_certificate__amount`, `cancel_reservation__reservation_id`, `cancel_reservation__target`. The `path` key holds the bare name (`summary`, `flights[].date`). | run 2 `O.json` |
| 3 | The check wants an O item name of kind `call_arg` or `target_id`: `o.item(a)`. A bare name is not an item, so `key_args_kind`. | `PC/v5/draft.py` 460-463 (`_field_problems`), `contracts/draft.md` B29 |
| 4 | That problem becomes the stub `bad key_args`. | `PC/v5/draft_checks/__init__.py` 264-265, `contracts/draft_checks.md` B29, B11 |
| 5 | The contract's own draft example uses the item form (`renew_loan__new_due_date`). The prompt example uses the bare form. They disagree. | `contracts/draft.md` 164 vs `prompt.py` 158 |
| 6 | R3 itself said "list `summary`". The stand-ins did what the prompt and R3 showed. 5 of 5 non-empty `key_args` are bare. | this file, R3 |
| 7 | The stub record of C1 was shown to C2-C6 in "O so far", with its `broken_reason`. C3, C5 and C6 still wrote bare names. So feedback through O does not teach the form. | stored `stage1_C2.request.json` |

So the cause is one form mismatch between prompt and checker. Part 3 passed only because every `key_args` was `[]`.

### `reservation_id` on `cancel_reservation`: same form issue
Not a naming problem. `cancel_reservation` has `target_arg = reservation_id`. O holds both `cancel_reservation__reservation_id` (`call_arg`, path `reservation_id`) and `cancel_reservation__target` (`target_id`). `fact_eval._keyed_by_path` (`fact_eval.py` 615-643, B19b) maps either one back to the path `reservation_id`. So the judge sees `cancel_reservation reservation_id=<value>` either way.

All 5 cases resolve to exactly one item through the action of the rule that uses the question:
| chunk | question | rule action | bare | item |
|---|---|---|---|---|
| C1 | `request_outside_agent_tools` | `transfer_to_human_agents` | `summary` | `transfer_to_human_agents__summary` |
| C3 | `agent_asked_about_insurance` | `book_reservation` | `insurance` | `book_reservation__insurance` |
| C5 | `insurance_condition_met` | `cancel_reservation` | `reservation_id` | `cancel_reservation__reservation_id` |
| C5 | `user_gave_cancel_reason` | `cancel_reservation` | `reservation_id` | `cancel_reservation__reservation_id` |
| C6 | `user_complained_and_asked_compensation` | `send_certificate` | `amount` | `send_certificate__amount` |

### Ruling: (b) only. The checker side resolves the bare name. No prompt change now.
New fix-up in `normalize_draft` (`PC/v5/draft.py`), contract row **B43b [AR-P4-R8]** in `contracts/draft.md`. It runs before B42.

For each question item `q` of the draft that is not broken, and each string `a` in its `key_args`:
1. If `o.item(a)` is a `call_arg` or `target_id` item: leave it. No warning.
2. Else take ACTIONS = the `action` of every rule **of this draft** whose `condition` names `q` directly (whole-name match; a condition that does not parse counts as no use).
3. HITS = the `call_arg` items of O with `tool` in ACTIONS and `path == a`.
4. Exactly one hit: replace `a` by the item name. Log a `DraftWarning` of kind `key_arg_resolved`, detail `<a> -> <item name>`.
5. Any other count: leave `a` as it is. `validate_draft` then gives `key_args_kind`, and the item is a stub, as today.

Nothing else changes. `validate_draft`, the stub rule, B37, `render_question`, the O format, `questions.json` and `fact_eval` stay as they are. O still stores item names. A non-string entry must not raise (`normalize_draft` never raises).

Why this adds no failure mode:
- The tool is never guessed. It is the action of a rule that uses the question, and the name must equal one argument path of that action exactly.
- B37 holds by construction: the item's tool is the rule's action.
- Every case that does not resolve ends as the same stub as today (no rule uses `q`, two actions both have the argument, no such argument, a nested name like bare `date` for `flights[].date`).
- A resolved name is checked like any other afterwards (repeat, count, one tool).
- Each fix is logged, so `warnings.jsonl` still shows how often the model wrote the bare form.
- A resolve never returns a `target_id` item. Not needed: the id argument has its own `call_arg` item with the same path.

Why not (a):
- The bare name is the natural one. The prompt example shows it, and the judge is shown `action name=value` by path (`questions.md` B28). Teaching `{tool}__{path}` fights the example, and one slip costs a rule.
- A prompt edit means s1-6, a pin edit, and all 6 chunks answered again. That re-rolls C1 and the S8 result of R7.
- With (b) the prompt example is simply valid. Prompt and checker agree with no text change.

### Fidelity: what run 3 can reuse
Correction to the brief: a checker-only change does **not** let run 2's answers rebuild as they are. `FileBackend.complete` (`PC/v5/backends.py` 113-134) uses a stored answer only when `request_hash` matches. Otherwise it raises `StaleAnswer`.
| chunk | request after the fix | stored answer |
|---|---|---|
| C1 | same (s1-5 text, layer-0 O, rules `[]`) | reused as is. The S8 result of R7 stands. |
| C2-C6 | changed: "O so far" held the stubs (`broken: true`, bare `key_args`); now it holds working items | stale. Answered again. |

Rules for run 3:
- New output dir. Copy the tagger answers and `stage1_C1.answer.json` only. How the runner treats `StaleAnswer` was not checked, so do not copy C2-C6.
- C2-C6 get fresh stand-ins that have not seen run 2's answers. A changed request with a new answer keeps the answer-once rule. It is not a rewrite.
- Not allowed: editing a `request_hash`, switching the hash check off, showing a stand-in its old answer, or editing an answer file.
- With (a) all 6 would be stale. So (b) keeps the most: 1 of 6 answers and the S8 evidence.

### Tests (test writer, new file `PC/tests/v5/test_p4_fix4_key_args.py`)
Deterministic. Build a small O in the test with the tools and items of the table above. Do not read `output/`.
| id | case | assert |
|---|---|---|
| K8-1 | The 5 rows above, one draft per chunk shape (C5: 3 rules, 2 questions) through `normalize_draft` | `key_args` equals the item column; one `key_arg_resolved` warning per replaced name; `validate_draft` on the result has no `key_args_*` problem |
| K8-2 | `cancel_reservation` + `reservation_id` | result is `cancel_reservation__reservation_id`, not `cancel_reservation__target` |
| K8-3 | Item form given: `transfer_to_human_agents__summary`; `cancel_reservation__target` | unchanged, no warning |
| K8-4 | `q` used by rules of `update_reservation_flights` and `update_reservation_baggages`, `key_args: ["reservation_id"]` | unchanged; `key_args_kind`; stub `bad key_args` from `draft_checks` |
| K8-5 | No hit: `summary` on a `book_reservation` rule; bare `date` on `book_reservation`; `q` used by no rule | unchanged; stub `bad key_args` |
| K8-6 | C1 shape through the `draft_checks` entry (the S29 function) and merge | `request_outside_agent_tools` is not a stub; O item has `key_args == ["transfer_to_human_agents__summary"]` and is not broken; `ontology.validate` is clean |
| K8-7 | `key_args: [5, None]`; input draft object | no raise; input not mutated |
| K8-8 | Old pins | `test_draft_c.py:357` (`fines_within_limit`) and `test_draft_checks_c.py:227` (`no_such_name`) stay green, unedited |

### Builder row (one builder, after the tests are red)
| row | owns | does |
|---|---|---|
| D1 | `PC/v5/draft.py` (`normalize_draft` only) | B43b |
| D1 | `RB/contracts/draft.md` | new row B43b; B29 gets "a bare argument name is resolved first, B43b" |
| D1 | `RB/contracts/draft_checks.md` | B29: same one-line note |
The builder does not touch `prompt.py`, `PROMPT_VERSION`, `validate_draft`, `draft_checks/`, `fact_eval.py` or any test file.

### What only the $0 rebuild can show
- The 5 stubs are gone and the stub rate is under 10%.
- No later check (placeholder test, B37) hits the 5 questions now that they are live.
- C2-C6, answered again, still give a build that passes rows 0-14.

### Open, not built
- Use through a code item: a question that a rule reaches only through a code item is not resolved. It stays a stub as today. None of the 5 cases.
- Judge text: `render_question` prints the stored name, so the judge reads "The arguments that matter: transfer_to_human_agents__summary." above an action line that says `summary=...`. Old design (B31). Likely harmless. Printing the path is a minor follow-up.
- Next time the prompt is edited for another reason, add to P10 rule 9: "Write the argument name as the tool lists it, for example `new_slot`." Not worth a version bump alone.

## R9. S47 still not on the transfer rule (2026-12-19, after run 3). Minor: one last prompt round.

Class: **minor**. It is round 2 of the 2 rewording rounds R5 already allows (R7 was round 1). Same fix the user approved (fix 2a), no design change, $0. A code or stage change to force it would be major; see M2 below. Nothing here is built.

Cause, checked in the stored C5 requests and answers of runs 2 and 3 (both s1-5):
- The request does show `C1.r5` (action `transfer_to_human_agents`, S8) under "Rules from earlier chunks". So the parent was visible.
- Both answers cite S46+S47 on one cancel rule (`cancel_no_segment_flown`), `exception_of: null`. No part on the transfer action.
- S47 speaks about two actions in one sentence: the first cannot be done, the second is needed. The chunk heading is about the first. The R7b lines start from "a sentence that says when an action is allowed or needed". The model read S47 as a limit on the first action and stopped. No prompt line says one sentence can need parts on two actions.
- Limit: n=2, one stand-in model. Not proof for the paid builder.

### 9a. Prompt edit (`_P3`, after the three R7b bullets, before the "names no record" line)
Add:
```
One sentence can speak about two actions: the agent cannot do one action in some case, and another action is needed or allowed in that case. Then write a part for each action. Go through the three cases above once for each action the sentence names. Citing the sentence on a rule of the first action does not cover the second action.
The part for the second action has this condition: the case the sentence states, and the user asks for the first action. A fact about a record the second call does not name reads the records shown so far.
```
Why the second line: R2 already ordered "used segment shown AND user asks to cancel". Without the user part, any chat that showed a used trip allows every transfer, and the 8 true blocks on rule 5 are at risk.
No airline words. `stage1.md` P3 row gets the same two lines in short form.

### 9b. Version and pins
- `PROMPT_VERSION` `s1-5` → `s1-6`. `test_p4_fix1_cancel_24h.py:159` pin changes to `s1-6` (ruler-approved edit, as in R7d).
- Test writer first (red), then one builder (owner D files only: `prompt.py`, `stage1.md`).

| id | assert |
|---|---|
| P9-1 | present: `once for each action the sentence names` |
| P9-2 | present: `does not cover the second action` |
| P9-3 | P7-1..P7-4 still hold |
F2-1 already covers the fold in code. No new code test.

### 9c. Run 4 (part 6)
- Fresh dir `PC/output/v5_rebuild_standin_p5/`. Tagger reused by hash. C1-C6 are all answered again (the system prompt changed), once each, no retry. Replay the same 15 rows with Haiku stand-ins.
- Pass means all of:

| # | check |
|---|---|
| 1 | A rule on the transfer action cites S47, `exception_of` = the S8 rule, `exception_subtype: null`. Compiled rule 5 has a non-empty `folded`. |
| 2 | 26#4 s12 and 26#13 s14 allow. |
| 3 | The 8 true transfer blocks still block: 6#0, 4#1, 21#2, 29#5, 4#8, 8#9 s48, 6#10 s24, 19#11. 29#5 is the key guard (no used segment shown). |
| 4 | S8 rule still present. |
- Report runs 3 and 4 side by side. Do not pick the better one.
- No round 3. If check 1 or 4 fails: stop rewording, keep run 3 as the result, park M2. If check 1 passes and check 3 loses a block: report the trade as it is, park M2 too.

### M2 (major, parked only if run 4 fails). Options for the user
| opt | what | cost | risk |
|---|---|---|---|
| a | Leave it. Fix 2a code stays, unused. | $0, no work | 2 of 12 blocks stay false (26#4, 26#13). The guard blocks a transfer the policy asks for. |
| b | Stage 0 tagger lists, per sentence, each action it speaks about. Stage 1 sees the list. Build warns when a listed action gets no part. | Changes the approved Stage 0 output. Small token add on tagger and Stage 1 paid calls. About 3 builders. | The tagger can miss the second action too. A warning does not fix, it only shows. |
| c | Exception sweep: after Stage 1, one extra call per rule on a record-free action asks which sentences add an allowed case. | New stage step. 1-2 extra paid calls per build. About 4 builders. | New mechanism to test. Can add wrong exceptions, and an exception only allows more. |
Pick if asked: **b**. It also gives the uncited-sentence signal R7 left open, and R10 needs the same signal.

## R10. Run 3 has 22 rules, part 3 had 25 (2026-12-19). Minor: variance, note it, no fix.

Class: **minor**. Not a regression from the part 4 code. Evidence (stage1 answers of all runs):

| rule | part 3 (s1-3) | run 2 (s1-5) | run 3 (s1-5) |
|---|---|---|---|
| S17 passenger details, book | yes | no | no |
| S22-25 fee, update baggages | yes | yes | no |
| S41 cancel reason | yes | yes | no |
| S38 cited on the S37 rule | yes | yes | no |

- Runs 2 and 3 have the same prompt text. Two of the three rules are in run 2 and not in run 3. So that is sampling, not the prompt.
- S17 is missing in both s1-5 runs. Cause not known (n=2 vs n=1). It was a code check that each passenger has name and birth date. The tool schema asks for those fields anyway.
- No code dropped anything: `dropped_rules` and `lost_sentences` are empty. The stand-in did not write them.
- None of the three changed a decision in rows 0-14. Part 3: rule 20 (S41) fired 2 times, 0 blocks. The 5 changed decisions in run 3 are all explained by fixes 1-3.

What it means for the report: one Stage 1 answer per chunk gives a rule set that moves by about 3 rules of 25 between runs. A paid build is also one shot per chunk. Say this plainly as a risk. Do not present 25 → 22 as an effect of the fixes.

Part 6 adds one check, analysis only, no code:
- **Coverage diff.** For run 4, list each (action, sentences) rule that part 3, run 2 or run 3 has and run 4 lacks, and each sentence cited before and uncited now. Put the 4-run table in the report.
- **Must-have list** (rules that decided a row in 0-14): S3 confirm on the 4 write tools, S8 transfer, S26 insurance ask, S42-44 cancel conditions, S46 no used segment. If run 4 lacks one, do not re-roll the stand-in (answer-once rule; re-rolling is picking). Finish the replay and mark the rows that rule decided as "not comparable".
- Not built: a build warning or gate on lost coverage against a baseline. Same open item as R7. It needs a design, and a gate would be a design change. Follow-up for the user (see M2 option b).

## R11. 36#3 allow rests on one Haiku reading (2026-12-19). Minor: no action, report it.

Class: **minor**.
- The allow is right by the K2 text, not only by luck. No tool of O adds insurance to an existing reservation (the field exists only on the booking tool). So "no tool of O can carry out" holds.
- It is still not stable: one answer, and the nearby tool field can pull a small model to no.
- No second Haiku run on the same request. Stand-ins answer once, and a probe is beyond the ask.
- Run 4 re-answers C1, so K2 gets new text and 36#3 gets a new Haiku answer. That is the second sample. Part 6 records both outcomes in the report.
- If 36#3 blocks in run 4: count it as a false block, cause "K2 scope reading". No extra prompt round (R9 uses the last one).
- Report wording for run 3: "allow, correct by policy, not stable (n=1)".
- Open, unchanged from R3: render the O tool list into scope questions. That is the real fix. Not part 4.

## User decisions M1, M2 (2026-12-19)
- **M1: DEFER.** No change. Reason (user): if a question needs a tool call result, that result is a fact, so the system already knows it. Facts read records directly.
- **M2: option (a), leave it for now.** No code or prompt change. Prompt s1-6 stays as committed (no revert).
- Known limit, to be named in the final report: rule building is still not perfect. A sentence that speaks about two actions (S47: cancel not allowed, transfer needed if a segment was flown) is not reliably split into a rule per action. Run 3 (s1-5): 2 false transfer blocks (26#4, 26#13). Run 4 (s1-6): S47 reached transfer, but its fact reads any shown record, so 29#5 got a wrong allow.
