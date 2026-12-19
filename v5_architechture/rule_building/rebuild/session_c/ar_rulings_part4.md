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
