# v5 design sheet: the fact base for the two method reports

For writers of `report_short.tex` and `report_full.tex`, and later for test writers who read the full report.
The full report is the spec of the decided design (decisions.md, session-3 lines 518-519). So where code and design differ, the design wins and the fact is tagged.
Code state: most lines date from commit 179957e. At that commit, code paths are under `predicate_correctness/tracker/extract/` unless they start with another folder.
The code is now the package `predicate_correctness/v5/` at commit 69e288d. Lines checked in the 2026-12-19 audit pass say so in their tag and give `PC/v5/` paths.
Note: tags not touched in the 2026-12-19 audit pass date from 179957e and were not rechecked. A full recheck (U2) is deferred.

## How to read the tags
- `[built]`: true in the code at 179957e (read in the code, or no P12 row touches it).
- `[decided, not built: X]`: decided by the user or a council, not in the code at 179957e. X names the decision line, the P12 row and the fix ticket.
- `[prompt only]`: the model is asked to do it in a prompt. No code stops a mistake. Each says whether the line is in the prompt at 179957e.
- `[built, 69e288d]`: checked in the 2026-12-19 audit pass against the code at 69e288d. The source names the contract row, the code line or the commit.
- One fact per line. Lines without a tag are notes for the writer, not facts.

Source short names (all under `v5_architechture/rule_building/` unless a full path is given):
- DEC = `decisions.md` (line numbers given). DEC-S3 = its session-3 lines 509-521.
- CV = `council_valid/agreed.md`. "CV list 3" = its section 3 (holes that stay open). "CV §5" = items the user's rule removes or holds.
- CP = `council_p12/agreed.md`, as changed by DEC:517 (the prompt-only rule).
- CR = `council_report/agreed.md`. CD = `council_drops/agreed.md`. CE = `council_effect/agreed.md`. CF = `council_formula/result.tex`.
- CW1, CW2, CW3 = `council_window/agreed.md`, `agreed2.md`, `agreed3.md`.
- RV = `review/p12_review.md` (RV §3 = fix plan tickets W0-A .. W3-B; RV §5 = doc corrections). P12-n = a row of RV §1, with its CV verdict.
- PL = `plan.tex` (rev 3). EX = `report/example_c3r5.md`. PROMPT = `prompts/stage1.md`. TPROMPT = `prompts/tagger.md`.

Known errors in PL that this sheet corrects: the window rule leaves out CW3 part B and the create floor (RV §5, R09-5, P12-84); "the unknown-effect window only over-blocks" is false where "no" allows (CV §4 item 8); section 9 names review commit 9365db7, the right one is a3e01fb (DEC:508); "A dropped rule ... is the one place the policy fails open" is false (CV list 3).

## Term list

| our name | plain one-line definition | first defined in block |
|---|---|---|
| guard | Code that checks each agent step before it runs and can block it. | 1.1 |
| agent step, action | One tool call (read or write) or one reply to the user (`respond`). Each is an action the guard checks. | 1.1 |
| fail closed | When something is broken or unsure, the step is blocked (or the build stops, or the run fails), never let through. | 1.3 |
| fail open | A fault that lets through a step that a rule meant to block. | 10.1 (glossary) |
| stage | One step of the pipeline. There are six: the tagger, Stage 0, the splitter, Stage 1, Stage 2 and the guard (Stage 3). | 2.1 |
| O, the object map | One JSON file of types, fields, tools, arguments and items, built by code from the DB and the tool schemas, then grown by Stage 1. | 3.1 |
| item | One named thing in O that a rule can use, such as a DB field or a call argument. | 3.1 |
| type | A kind of DB record in O, such as user or reservation. | 3.1 |
| subtype | A type narrowed by a test, such as gold member under user. Rules on the parent reach it. | 3.3 |
| derived from | The link from an item to the O names its expression uses. Code computes it. | 3.3 |
| layer 0 | The items Stage 0 makes by code: fields, call arguments, target ids, log events. | 3.4 |
| tagger | One LLM call that labels each tool read, update, create or unclear. | 3.5 |
| effect | What a tool does to stored data: read, update, create, or unknown. | 3.5 |
| target argument, target type | For an update: the argument that holds the changed row's id, and that row's type. | 3.6 |
| unknown effect | A write tool whose tag failed code's checks. It gets no target and the unknown-effect window. | 3.6 |
| splitter | Code that cuts the policy into chunks and numbers every sentence. It keeps numbered list items. | 4.1 |
| chunk | One part of the policy the model sees at a time. | 4.1 |
| sentence id | The number code gives each policy sentence (S22). Rules cite these. | 4.1 |
| draft | What the model writes for one chunk: rules, new items, subtypes, helpers. | 4.2 |
| rule | "Before action A, condition C must hold." Compiled to `A IMPLIES (C)`. | 4.2 |
| code item | A new item defined by one expression over O, checked by code. | 4.2 |
| question item | A new item that is a yes/no question about the conversation, answered by an LLM at run time. | 4.2 |
| helper | A small pure Python function the model writes, called from a code item. | 4.2 |
| skip, skip value | An optional code test on a question item. When the test is true, the item takes the skip value without asking. | 10.1 (glossary) |
| formula language | The small whitelisted expression language of code items. Not Python. | 4.4 |
| exception rule | A looser rule that names its parent rule. It names a subtype too, unless its action is record-free (no argument refers to a type; `respond` counts). | 4.7 |
| fact | The compiled form of an item, as the guard evaluates it. | 5.1 |
| rule table | Code's table of each fact's blocking value, rules and sentences. | 5.1 |
| readable id, integer id | `C3.r5` (chunk and local rule id), and the digit id `"17"` the guard files use. | 5.3 |
| window | The slice of the conversation a question item is answered on, picked by code by matching ids. | 6.3 |
| floor | The point in the conversation before which the window never reaches: the last successful earlier call of the same tool on the same row. | 6.4 |
| fallback window | The window used when no id matches. Its base is the last agent message and the last 2 user turns. Two cases widen it (6.4). | 6.4 |
| key arguments | The 0 to 2 call arguments a question shows the judge, out of the whole call. | 6.6 |
| quote check | A "yes" counts only with a word-for-word quote. The quote must sit inside one message of the right speaker in the window. | 6.6 |
| merged retry | At most one second question call, on a wider window or with shorter wording. | 6.6 |
| live DB | The guard reads the database at the moment of the check. | 6.7 |
| blocking value | The value of a fact that makes the guard stop the step. | 7.1 |
| stub | A placeholder item that replaces a broken one and always takes the blocking value. | 7.1 |
| dropped rule | A rule that failed code's checks and was removed. Its action is then not checked by it. | 7.2 (short), 7.3 (full) |
| lost chunk | A chunk whose draft has a fault tied to no single part. The whole chunk is dropped and its sentences are listed. The build exits 6. | 10.1 (glossary) |
| bad skip | A skip whose expression fails code's check. | 7.5 (used, not defined) |
| allow polarity, allow map | For each question, the answer that makes its fact differ from the blocking value, stored by code. | 7.5 |
| stub rate | Stubbed items over the items and subtypes the drafts added, in percent. Above 10%, the build exits 5. | 7.6 |
| uncited sentence | A policy sentence that no kept rule cites. A person must sort it. | 7.6 |
| stand-in | A Claude subagent that wrote a model's answers into files. Sonnet stood in for the build model. Haiku answered the run-time questions. | 8.1 |
| fake backend | Code that gives set answers in place of a model. The tests use it. | 8.4 |
| paid gate | Code that refuses network use, paid API clients and reads of v4 per-domain files. Every test run installs it first. | 8.4 |

## 0. Front

0.1
- No real model has run the pipeline. The project builds the code only ("we won't run actual runs. we just build the code"). Source: DEC:510. [built]
- The real run is out of scope for this work, not off for good. Source: `report/notes.md`. [built]
- Caution for the status line: one real gpt-5-nano judge call did happen once, from a reviewer's snippet through the vendor `TGR._step`, outside the v5 pipeline (938 in, 1828 out tokens). Source: DEC:513. [built]
- Status: v5 is built from the spec and tested at commit 69e288d. 4782 tests pass, 4 are skipped, 0 fail. Stand-ins answered in four airline runs, and runs 3 and 4 went end to end. Paid calls: 0. A paid run needs a new explicit OK from the user. Source: `RB/session_c/final_report.tex`:23-36 (F8). [built, 69e288d]

0.2
- Code builds O from the DB and tool schemas before any model call. Source: PL §1, `stage0.py`. [built]
- The model writes rules only in O's terms; every name a rule uses must exist in O or be added in the same draft. Source: `draft.py` docstring, PROMPT line 28. [built]
- "Anything broken blocks" is not exact. What code finds broken at build time becomes a stub or a drop, and a drop fails the build (exit 6). Source: CD, CR Q13a, `contracts/build.md` B13, `PC/v5/build.py`:250-263. [built, 69e288d]
- Some faults the model can write still let a step through with no code stop (seven rows). Source: CV list 3. [prompt only]

## 1. The problem

1.1
- The guard checks every agent step: any tool call (read or write) and every reply `respond(text)`. Source: PL §1, PROMPT line 8, `wiki/dec-guard-every-action.md`. [built]
- A rule says: before action A, condition C must hold. If C does not hold, the guard blocks the step. Source: PROMPT line 8. [built]

1.2
- v4 used hand-made files per domain (a hand-made tool table, hand-written question windows, model-invented facts). Source: PL §2, `wiki/method-ground-first.md`. [built]

1.3
- v5 inputs are three: policy text, DB JSON, tool schemas. No per-domain hand data on the v5 path. Source: PL §2, `wiki/method-pipeline-stages.md`. [built]
- A test on a made-up library domain runs Stage 0 through the guard arm with a tripwire on every v4 file read (`tests/test_v5_no_v4_deps.py`, 8 tests). Source: DEC log 2-B6, `report/pile_digest.md` §3. [built]
- Writers: define "fail closed" here as the goal. Section 7 says where it holds and where it does not. Source: CV list 3.

## 2. The pipeline

2.1-2.2
- Order: DB and tool schemas -> tagger (LLM, 1 call per domain) -> Stage 0 (code) -> O. Policy -> splitter (code) -> Stage 1 (LLM, 1 call per chunk, reads O and adds to it) -> Stage 2 (code) -> rule files -> guard (code, plus an LLM for question items). Source: PL §1 figure. [built]
- Stage 2 runs the v4 validators on the compiled files. Source: `scripts/v5_standin.py` `compile_stage2` (`SF.check`). [built]
- The real extraction model is gpt-5.3-codex. It has never been called. Source: `wiki/method-pipeline-stages.md`, `stage1.py` docstring. [built]

2.3
- The LLM is used in three places only: tagging tools, writing rules (one call per chunk), answering question items at run time. Source: PL §1. [built]
- Bookkeeping fields (blocking value, rules, policy, rule table) are filled by code, never by the LLM. Source: `wiki/method-pipeline-stages.md`, PL §6. [built]

2.4
- The worked example rule C3.r5 cites three sentences, S22, S23 and S24, not one. Source: EX §1. [built]
- S22: "Checked bag allowance: If the booking user is a regular member, 0 free checked bag for each basic economy passenger, 1 free checked bag for each economy passenger, and 2 free checked bags for each business passenger." S23 and S24 give silver and gold. Source: EX §1. [built]
- The next policy line, "Each extra baggage is 50 dollars.", is not cited by C3.r5. Source: EX §1. [built]
- The example comes from the stand-in run 2c (airline), labelled as an example. Source: `report/notes.md`, EX header. [built]

## 3. Stage 0: the object map

3.1
- O is one JSON file, `schema_version` 1, with types, subtypes, tools and items. Source: `specs/O_format.md` "Top level". [built]
- Item names are lower case: a letter, then letters, digits and `_`. Unused items stay in O. Source: PL §3, PROMPT "Names you add". [built]
- Policy constants (such as 5 passengers or 24 hours) stay literals in expressions; they are not O items. Source: `wiki/method-o-type-tree.md`. [built]
- A time window uses the built-in function `hours_since(x)`. It gives the hours from a stored time to `today`, negative when the time is after `today`. The limit stays a literal: `hours_since(x) <= 24`. Source: `contracts/formula.md` B5, T58a, T58b; ruling R1 part 4; commit fac7e42. [built, 69e288d]

3.2 (the example slice; facts from run 2c)
- Tool `update_reservation_baggages` has arguments `reservation_id`, `total_baggages`, `nonfree_baggages`, `payment_id`. Source: EX §5. [built]
- The rule reads `reservation.passengers`, `reservation.cabin`, `reservation.user_id` and `user.membership` from the DB. Source: EX §2. [built]

3.3
- "Subtype of": a subtype stores its parent (a type or a subtype). Rules on the parent reach the subtype. Source: `wiki/method-o-type-tree.md`, PROMPT "Subtypes". [built]
- A subtype has exactly one test: `test_expr` (code) or `test_item` (a question item). Source: PROMPT "Subtypes". [built]
- "Derived from" is stored on the item and computed by code: the O names the expression uses, nothing else. Helpers and key arguments are not listed. Source: DEC D1/D2 (lines 482-494), PROMPT line 121. [built]

3.4
- Layer 0 items, made by code: a field per DB leaf field; a call argument per tool argument (objects dotted, arrays as `[]`); a target id per update tool; a log event per tool. Source: PL §3, `stage0.py` docstring. [built]
- O holds every tool (read and write) and one generic `respond(text)` action. Source: `wiki/method-o-type-tree.md`, `stage0.py` `respond_tool`. [built]
- The guard looks up rules by the real tool name, so a camelCase tool name (atom `renew_loan`, call `renewLoan`) finds no rule and is allowed. Fix: map the real call name to the rule atom once per check, before the rule lookup. Source: P12-20, P12-42. [decided, not built: P12-20/P12-42, ticket W1-A]
- Reserve every real tool name before giving out safe names (the `date` / `date_tool` case). Source: P12-21. [decided, not built: P12-21, ticket W1-I]
- The reply reaches the facts under `text` (today the step carries `content`, so `args['text']` reads fail). Source: P12-3. [decided, not built: P12-3, ticket W1-A item 3]

3.5
- One tagger call per domain, key `tag_<domain>`. It sees only each tool's name, description and argument schema. Source: `tagger.py` docstring, TPROMPT. [built]
- Per tool it answers `tag` (read, update, create or unclear), `target_arg`, `target_type` and a one-line `reason`. Source: `tagger.py` SCHEMA. [built]
- Reason for the tag: it sets the approval floor, the target row, and create versus update. It does not decide what gets checked. Treating every tool as read would fail open at the floor. Source: PL §3, `wiki/dec-tagger-effect.md`. [built]

3.6 (code's acceptance rules for the tag)
- Only the exact string `read` counts as read. A missing, unclear or invalid label is a write with unknown effect. Source: `tagger.py` docstring. [built]
- A whole unusable tagger answer makes every tool a write. Source: `tagger.py` docstring. [built]
- With no tags and no tagger, every tool is a write. Source: `stage0.py` `resolve_tags_full`. [built]
- `update` is accepted only if `target_arg` is one of the tool's arguments, is not a list, has `refers_to`, and `refers_to` equals `target_type`. Source: `stage0.py` lines 26-28, 374-388. [built]
- `create` is accepted when `target_type` is a type in O. Source: `stage0.py` line 28, 392-400. [built]
- Anything else (unclear, no tag, a failed check, a plain `write` tag, a bool) is unknown: effect, target_type and target_arg stay empty. Source: `stage0.py` lines 28-29, DEC H1. [built]
- Each unknown is logged per tool and counted ("effect unknown: N of M write tools"). Source: `stage0.py` line 503. [built]
- A pending tagger answer (`AnswerPending`, `StaleAnswer`) stops the build with exit 3 and prints `PENDING at tagger`. Pending is not a failure: the build waits for the answer. Source: `contracts/build.md` B8, `PC/v5/build.py`:305. [built, 69e288d]
- Any other backend or network error at the tagger stops the build with exit 2, reason `aborted at tagger`. It never counts as a drop. Source: `contracts/build.md` B9, `PC/v5/build.py`:307. [built, 69e288d]
- Through the `tags=` path, only the exact `read` counts (today `as_write` strips and lower-cases, so " READ " is read, and a model "write" is not logged). Source: P12-81. [decided, not built: P12-81, ticket W1-H]
- The tagger answer is checked against SCHEMA: extra keys and missing required keys are refused (today extra keys are ignored and missing ones accepted). Source: P12-82. [decided, not built: P12-82, ticket W1-H]
- Two tagger rows for one tool that differ in target give unclear (today the first row wins). Source: P12-12. [decided, not built: P12-12, ticket W1-H]
- A repeated JSON key in the tagger answer is refused (today the last one wins, so a write can become read). Source: P12-13. [decided, not built: P12-13, ticket W1-H]
- An update needs its target argument in the schema's `required` list. Source: P12-22. [decided, not built: P12-22, ticket W1-I]
- A nullable `anyOf` list argument is read as a list. Source: P12-24. [decided, not built: P12-24, ticket W1-I]
- The Stage 0 log is kept in the run folder, with a fallback-line count in summary.json. Source: P12-90. [decided, not built: P12-90, ticket W3-B]
- Prompt line: "Adding a record under a parent is create, even if the parent's id is an argument." Present in TPROMPT at 179957e. Source: CE decision, TPROMPT. [prompt only]
- Prompt line: ask for the kind of row the call changes (TPROMPT line 13). Not in TPROMPT at 179957e. Source: P12-11. [prompt only]
- Hole that stays: a tagger answer wrong in both fields (wrong target argument and a matching wrong type) passes the type compare. Source: CV list 3, P12-11. [prompt only]
- Prompt line: a call that sends, notifies or pays outside the system is not a read. Not in TPROMPT at 179957e. Source: P12-83. [prompt only]

## 4. Stage 1: the model writes rules

4.1
- Chunks: by markdown `#` headings; else by heading-like lines; else by blank-line paragraphs. Source: `splitter.py` docstring. [built]
- A heading-like line has at most 10 words (`_MAX_HEADING_WORDS = 10`); the full test for "heading-like" is not checked here. Source: `splitter.py` line 17. [built]
- Sentences are numbered S1, S2 ... across the whole policy. Each bullet or list item is its own unit, then split at sentence ends, except after abbreviations, initials and inside decimals. Source: `splitter.py` docstring. [built]
- Heading lines become chunk titles, not sentences. Nothing is cut out. Source: `splitter.py` docstring. [built]
- A line that starts `1.` or `1)` is a new list item only after a blank line, a heading, a numbered item, a `-`/`*`/`+` item that ends in `.`, `?`, `!` or `:`, or a plain line that ends in `:`. Otherwise it continues the line before. So a split "at most\n50" keeps its 50. Source: P12-27, `contracts/splitter.md` B5 (AR-splitter-1, SC-O5-6), `PC/v5/splitter.py`:72-80, commit 4aaba14. [built, 69e288d]
- "The answer is no. Cancel only with consent." must become two sentences (today one). Source: P12-47. [decided, not built: P12-47, ticket W1-L]
- The model sees one chunk, O so far, and the rules of earlier chunks. Source: PROMPT user part. [built]
- O grows chunk by chunk: each draft is applied before the next chunk. Source: `stage1.py` docstring. [built]
- The model may answer "no rule here": `rules` empty and a one-line `no_rule_reason`. Additions are still allowed then. Source: `draft.py` docstring, PROMPT line 21. [built]
- The prompt has no few-shot examples and carries v4's question-writing lessons. Source: PL §4. [built]

4.2
- A draft has six keys: `no_rule_reason`, `rules`, `code_items`, `question_items`, `subtypes`, `helper_items`. Source: `draft.py` TOP_KEYS. [built]
- A rule has `id` (local), `action` (any O tool: read, write or respond), `condition`, `sentences`, and optional `description`, `exception_of`, `exception_subtype`. The global id is `<chunk_id>.<local id>`. Source: `draft.py` RULE_REQ/RULE_OPT. [built]
- `exception_of` and `exception_subtype` are both set or both null, with one case: on a record-free action, `exception_subtype` is null while `exception_of` is set. A record-free action is a tool of O with no argument that refers to a type; `respond` counts. Source: `ar_rulings_part4.md` R2, R7a; `contracts/draft.md` B21; commit e4d725e. [built, 69e288d]
- A condition uses NOT, AND, OR, parentheses, TRUE, FALSE over boolean O names. IMPLIES, ALWAYS, EVENTUALLY, NEXT, UNTIL are refused. Source: `draft.py` COND_OPS, COND_NOT_ALLOWED. [built]
- A code item has `name`, `expr`, `value_type`, `derived_from`, `sentences`, optional `about`. Items used in a condition must be boolean. Source: `draft.py` CODE_REQ, PROMPT line 122. [built]
- A question item has `name`, `speaker` (user, agent or either), `ask`, `yes_forms`, `no`, `default`, `second`, `sentences`, and optional `definitions`, `key_args`, `skip`, `skip_value`, `on_unclear`, `about`. Source: `draft.py` QUESTION_REQ/OPT. [built]
- `second` is required and non-empty. A `second` that is not shorter than `ask`, or not different, is only a wording warning; the part is kept. Source: DEC:120, DEC:230, DEC:234. [built]
- A helper has `name`, `params`, `docstring`, `python`, `sentences`. Source: `draft.py` HELPER_REQ. [built]
- Every rule and added part cites sentence ids of this chunk. Source: `draft.py` docstring. [built]
- The model cannot set `broken`. The runner strips that key. Source: PL §4 box. [built]
- `strip_runner_keys` skips a value that is not a list. Source: P12-35. [decided, not built: P12-35, ticket W1-E item 3]

4.3 (as run in stand-in run 2c; CP says re-check after prompt batch 2 or label "as run")
- Rule C3.r5: action `update_reservation_baggages`, condition `baggage_update_count_correct`, sentences S22 S23 S24. Source: EX §2. [built]
- Code item `baggage_update_count_correct` (boolean): `args['nonfree_baggages'] == max(0, args['total_baggages'] - len(db('reservation', args['reservation_id'])['passengers']) * free_bags_per_passenger(db('user', db('reservation', args['reservation_id'])['user_id'])['membership'], db('reservation', args['reservation_id'])['cabin']))`. Source: EX §2. [built]
- Helper `free_bags_per_passenger(membership, cabin)`: a 3 by 3 table, regular/silver/gold by basic_economy/economy/business. Gold basic_economy gives 2. All nine cells match S22-S24. Source: EX §2. [built]
- Question item `user_confirmed_listed_action` (rule C1.r6, sentence S3): speaker user; ask "Does the user explicitly confirm with a yes that the agent should go ahead with the action the agent just listed?"; default "If no user message gives a clear go-ahead to the listed action, answer no. Silence is not agreement. Judge only what is written; do not guess."; on_unclear block; key_args none. Source: EX §4. [built]
- Show the question and window, no answer: the fake backend gave it. Source: CR Q23. [built]

4.4
- A code item is one expression in a small whitelisted language, not Python. A checker reads it before anything runs. Source: PROMPT "Code items", CF. [built]
- An expression that fails the checker makes the item an always-block stub; it is not dropped. Source: PROMPT line 50. [built]
- Reason: keep v4's language and fix the prompt; the wave-5 failure was a prompt gap, not a language gap; full Python and `{}` stay out. Source: CF box. [built]

4.5 (allowed and rejected forms; exact lists from the generated PROMPT section, lines 50-117)
- Values: `args` (the pending call's arguments), `today` (the policy's current time, or None), O names as bare values, literals. Source: PROMPT. [built]
- Functions with argument counts: `db` 2; `db_all` 1; `shown` 2; `shown_all` 1; `events` 0-1 plus keywords `tool`, `ok`; `date` 1; `hours_since` 1; `len` 1; `sum` 1; `any` 1; `all` 1; `min` 1-2; `max` 1-2; `abs` 1; `round` 1-2; `exists` 1. O helpers take exactly their number of arguments. Source: `contracts/formula.md` B5; `PC/v5/formula/check.py`:81-96; commit fac7e42 (hours_since). [built, 69e288d]
- `date()` does not read the stored form with a `T` (it gives None). `hours_since` reads `YYYY-MM-DD`, `YYYY-MM-DD HH:MM:SS` and `YYYY-MM-DDTHH:MM:SS`. A bad value, or `today` None, gives the blocking value. Source: `contracts/formula.md` T58a, T58b; `PC/v5/formula/check.py`:86-87. [built, 69e288d]
- A bare O name inside an expression reads that item's value. Read this way, a code item's value may be a number or a text, not only True or False. A name in a rule's condition is different: its value must be True or False. Source: commit 77c128e; `contracts/fact_eval.md` B30. [built, 69e288d]
- Comparisons `==` `!=` `<` `<=` `>` `>=` `in` `not in` `is` `is not`. Logic `and` `or` `not`. Arithmetic `+ - * / % // **` and unary minus, on numbers. Source: PROMPT. [built]
- Allowed forms: comparisons, calls of the listed functions, text, number, True, False, None, `x[key]`, `x[index]`, `x[-1]`, list display, tuple display, list comprehension, a generator inside a call, a name, `x.get(key)`, `x.get(key, default)`. Source: PROMPT. [built]
- Refused operators: `@` `&` `|` `^` `<<` `>>` `~` `+x`. Source: PROMPT, `language_spec.py` REFUSED_OPERATORS. [built]
- Refused forms: attribute access `x.name`, methods other than `.get`, `a if c else b`, dict display, set display, set and dict comprehension, lambda, `:=`, f-string, slice `x[a:b]`, `*x`, any other function name such as `str(x)`. Source: PROMPT. [built]
- No size limit on `**`. Source: DEC B1 (line 451). [built]
- `None` compares plain with `==` and `!=`: `x.get('m') != 'gold'` is True when `m` is absent. The user reverted the council's vote to block here. Source: DEC B3/B5 (lines 466-468). [built]
- These give the blocking value: `<` `<=` `>` `>=` or arithmetic on None or a non-number; division or `%` or `//` by zero; `0 ** -1`, float overflow, a complex result; a final value that is not True or False; a missing record; a missing field read as `x['k']`. Source: PROMPT line 90, DEC B1. [built]
- `min`, `max`, `abs`, `round` take numbers only; a bool is not a number there. `min`/`max` of an empty list gives the blocking value. Source: DEC B1. [built]
- Unary minus on a non-number gives the blocking value. Source: DEC 2-C. [built]
- A number that is not finite (NaN, infinity) is refused in expressions. Source: P12-18. [decided, not built: P12-18, ticket W1-D]
- `min(r['price'] for r in rows)` passes the build but gives type_error at every check, so every rule that uses it blocks and it is not counted as a stub. The fix makes the build and the run agree. Source: P12-40. [decided, not built: P12-40, ticket W1-D]
- A huge number (`10 ** 400 / 3`, a 5000-digit int as a part result) must give the blocking value, not raise out of `evaluate()` (today the guard's catch-all blocks; the docstrings say "never a raise"). Source: P12-41. [decided, not built: P12-41, tickets W1-D and W1-P]
- True or False is required under `not`, `and`, `or`, `any`/`all` and `if`, not only for the final value. Source: P12-17 (2-1). [decided, not built: P12-17, ticket W1-P item 1]
- A None inside a list argument blocks a helper call. Source: P12-26. [decided, not built: P12-26, ticket W1-P]
- Prompt correction: `<` on two texts compares letters, and a bool counts as 1 or 0 in `sum`. At 179957e PROMPT says "A bool is not a number", the claim to correct. Source: P12-76. [prompt only]
- Prompt correction: `date()` gives a date-time at midnight and `today` has a clock time, so `date(x) == today` is always False. Not in PROMPT at 179957e. Source: P12-77. [prompt only]

4.6
- The prompt's language section is built from the checker's own tables by `language_spec.py`, between BEGIN and END marker lines in PROMPT. Source: `language_spec.py` docstring, DEC B3. [built]
- `tests/test_language_spec.py` (20 tests) fails if the section differs from the generator output, or a FUNCTIONS name has no note line. Source: DEC B3, B5, PL §5. [built]
- The "Not allowed" operator line is built from REFUSED_OPERATORS; NODE_SAMPLES holds several samples per label; a table of (prompt claim, expression, expected problem) is run through the checker. Source: P12-73, P12-74. [decided, not built: P12-73/P12-74, ticket W2-J item 3]
- Stale prompt lines are fixed: `derived_from` "lists exactly" (code computes it now), the generator label, no loop-variable rule, a DISCOURAGED example that does block. Source: P12-91. [decided, not built: P12-91, ticket W2-J]
- Reason: the model must be told exactly what the checker accepts. Source: CF box item 2. [built]

4.7
- An exception rule names its parent (`exception_of`: a local id earlier in the draft or a global id of earlier rules) and its subtype (`exception_subtype`). The subtype is null only on a record-free action (4.2). Reason: such an action names no record, so a subtype could never match one. Source: PROMPT line 30; `ar_rulings_part4.md` R2, R7a; `contracts/draft.md` B21; commit e4d725e. [built, 69e288d]
- With a subtype, Stage 2 rewrites the parent to `(parent_cond) OR (exception_subtype AND (exception_cond))`. The exception condition may be TRUE. Source: `contracts/stage2.md` B10. [built, 69e288d]
- With a null subtype, Stage 2 rewrites the parent to `(parent_cond) OR (exception_cond)`. A null subtype on an action that is not record-free fails the check: the exception is dropped and the parent stays in force. Two exceptions on one parent nest left to right. Source: `contracts/stage2.md` B9, B10; commit e4d725e. [built, 69e288d]
- An exception that cites a sentence id that does not exist (S99) is an error (today the citation is silently lost). Source: P12-46. [decided, not built: P12-46, ticket W1-L]
- A rule with no link stays a plain rule and blocks. A broken exception is dropped and the parent stays in force. Source: CD, PL §3. [built]
- The blocking-value check must see an exception subtype's test item (today a bad skip there can be cleared and the exception can turn on). Source: P12-19. [decided, not built: P12-19, ticket W1-E item 1]

4.8 (helper limits; exact values from PROMPT "Helper items" and `helpers.py`)
- Exactly one function, named like the item, whose arguments are exactly `params` (no defaults, no `*args`). Source: PROMPT. [built]
- Imports only `datetime` and `math`, at the top. No file or network access, no clock, no randomness. So the outline's "no imports" is not exact. Source: PROMPT, `helpers.py:43`. [built]
- Refused syntax: class, global, lambda, nested function, nonlocal, while, with, async for, async def, async with, await, yield, yield from, decorators, annotations. Source: PROMPT. [built]
- Refused names and attributes: the fixed lists in PROMPT (for example `eval`, `open`, `getattr`, `type`; any attribute starting with `_`; `.now`, `.today`, `.random`). Source: PROMPT. [built]
- Only the listed builtins (abs ... zip, and nine exception classes). Source: PROMPT. [built]
- Size limits: at most 80 lines, 4000 characters and 600 syntax nodes. PL leaves out the 80 lines. Source: PROMPT, `helpers.py:44-46`. [built]
- No number cap: big literals, large `range()` bounds and `**` are allowed. A huge loop can freeze the guard; the user accepts this and set no time limit. Source: DEC L2 (lines 440-444). [built]
- A helper that raises gives the blocking value. A helper given a missing record (None) is not run and gives the blocking value. Source: PROMPT lines 116-117, DEC B1. [built]
- `raise` is allowed. `try` is allowed at 179957e and stays allowed: refusing `try` in code was removed by the user's prompt-only rule. Source: DEC:517, CV §5 item 2. [built]
- A NaN or infinite value in a helper result raises at any depth. Source: P12-18. [decided, not built: P12-18, ticket W2-E item 2]
- The line limit counts `splitlines()`. Source: P12-52. [decided, not built: P12-52, ticket W2-E item 3]
- A `match` pattern's attribute names are checked like other attributes (today they pass as plain text, so a helper can return `os.environ` text). Source: P12-29. [decided, not built: P12-29, ticket W1-C]
- Assigning to a module attribute (`math.pi = 0`, `datetime.datetime = datetime.date`) is refused (today it passes and changes the module for the whole process, v4 arms included). Source: P12-30. [decided, not built: P12-30, ticket W1-C]
- `from datetime import sys as s` is refused (today it passes the check; on Python 3.12 the load fails). Source: P12-31. [decided, not built: P12-31, ticket W1-C]
- Prompt line: do not catch errors in a helper; a raised error already blocks. Not in PROMPT at 179957e. Source: P12-16, CP Q3 as changed by DEC:517. [prompt only]
- Prompt line: every path of a helper returns True or False. Not in PROMPT at 179957e. Source: P12-17 prompt half. [prompt only]

4.9 (checks code runs on each draft)
- Field check: every literal key read after `db`, `db_all`, `shown` or `shown_all` (also `.get`, index, and loops over typed values) must be a field of that O type at that path. Otherwise the item becomes a stub. It covers code expressions, question skips and subtype test expressions. Source: DEC B5 (line 471). [built]
- The field check skips: a record whose type is unknown (passed to an O helper, a loop over an untyped list, a DB row in a list display), args-rooted values, inside free-form leaf fields, and helper bodies. Skips are logged at INFO. Source: DEC B5 (line 472). [built]
- So "every field named exists in O" is not exact; say "every field the check can type". Source: DEC B5, P12-7, P12-8.
- The field check must also catch a field name used as a data key. Source: P12-7. [decided, not built: P12-7 code half, ticket W1-O]
- The field check must also cover a row in a list display and a row held by a code item, and still give no new problem on the run 2c O files. Source: P12-8 (2-1), CV §4 item 5. [decided, not built: P12-8 code half, ticket W1-O item 2]
- The count of field-check skips goes into summary.json. Source: P12-55. [decided, not built: P12-55, tickets W1-O and W3-B item 2]
- Prompt line: read a field with `x['k']`; use `.get` only when the policy speaks about absence. Present in PROMPT at 179957e ("A missing record or field"). Source: P12-7, P12-8. [prompt only]
- Prompt correction: "every field name is checked" holds only for the shapes the check covers. At 179957e PROMPT line 90 says every field name after `db(...)` must be a field, also inside loops. Source: P12-8 prompt half, W2-J item 1. [prompt only]
- Prompt line: the same `x['k']` rule for argument elements. Not in PROMPT at 179957e. Source: P12-9. [prompt only]
- Hole that stays: an argument element read with `.get` and a wrong key is always False; no check covers argument elements. A build check for this (W2-F item 1) is held for the user. Source: CV list 3, CV §5 item 3. [prompt only]
- `derived_from` is computed by code. A model-written list that differs gives only a warning. Source: DEC D1 (lines 483-484). [built]
- Args per rule: an `args['k']` read that a rule on action A reaches is valid only if A (by safe or original name) has argument k (the path itself or its top segment). Otherwise the rule is dropped and listed. Source: DEC D2 (lines 489-490). [built]
- Stubs are applied before an args-read rule drop, so the result does not depend on round order. Source: P12-80. [decided, not built: P12-80, ticket W1-F]
- Prompt line: an item that reads `args['k']` serves only actions with argument k. At 179957e PROMPT line 261 says only "each rule's arguments belong to its own action". Source: P12-78. [prompt only]
- The cycle graph and the reach walk use the expression names as well as the stored `derived_from`. Source: P12-45. [decided, not built: P12-45, ticket W2-F item 3]
- Safe tool names are rewritten to the real name inside `events()` calls, as for log events. Source: P12-10 safe-name half. [decided, not built: P12-10, ticket W3-A item 3]
- Prompt line: use the O log_event item; a raw name in `events()` must be an O action name. Not in PROMPT at 179957e. Source: P12-10. [prompt only]
- Hole that stays: a wrong tool name in `events()` gives an always-empty list. A build check (W2-F item 2) is held for the user. Source: CV list 3, CV §5 item 4. [prompt only]

4.10
- One pass, no fix loop: a failed part is never sent back to the model. No second model call. Source: `stage1.py` docstring, CD. [built]
- A backend error in Stage 1 stops the build with exit 2 (status `aborted at <chunk>`). It is not a drop. Source: DEC:237; `contracts/build.md` B9; `PC/v5/build.py`:338-344. [built, 69e288d]
- A pending Stage 1 answer stops the build with exit 3 (status `pending at <chunk>`). It is not an abort. Source: `contracts/build.md` B8; `PC/v5/build.py`:332-337. [built, 69e288d]
- An empty or whitespace-only file answer counts as not written yet. So the build is pending (exit 3). Source: P12-2; `PC/v5/backends.py`:122; `contracts/build.md` B8. [built, 69e288d]
- A real backend answer that is empty, a refusal, or a status other than "completed" raises a backend error. Source: P12-2 real half. [decided, not built: P12-2, ticket W2-C item 2]
- A rerun into a finished folder clears the old O.json, rules.json and summary.json first. An abort writes "aborted" and re-raises. Source: P12-35, P12-61. [decided, not built: P12-35/P12-61, ticket W2-C item 1]
- Reason: [TODO: reason?] `wiki/dec-no-fix-loop.md` records only the user's decision ("No fix loop", decisions.md "Flow"), with no reason.

## 5. Stage 2: compile

5.1
- Stage 2 writes `rule_set.json`, `facts.json`, `questions.json` and `rule_table_<domain>.json`, plus `O.json` and `policy.txt`, into `compiled/`. Source: `scripts/v5_standin.py` `compile_stage2`. [built]
- Rules are `action IMPLIES (condition)`. Each atom of the condition is one boolean fact. Source: `draft.py` docstring. [built]
- A missing row blocks. An unbindable fact becomes a stub. Source: PL §6. [built]
- A broken fact compiles to one part `v5_broken('<name>')` that raises UseBlockingValue (kind `broken_item`). A fact whose closure holds a broken name is stubbed whole. Source: DEC:231. [built]
- Each fact's `if_nonexistent` is set to the blocking side. Source: DEC B1 (line 454), EX §3. [built]
- Each question entry stores `allow: {fact: value}`: the answer that makes the fact differ from its blocking value. A site with conflicting or unknown polarity gets no entry. Source: DEC 2-B5 (line 282). [built]
- A respond rule whose fact Stage 2 stubs is dropped and listed with reason "respond rule names a Stage 2 stub", so the drop gate fires. Source: CP Q2(c), RV W2-D item 3. [decided, not built: CP Q2(c), ticket W2-D item 3]
- Both runners pass `warnings=`; Stage 2 stubs join `summary["stubs"]` and the stub rate. Source: P12-75. [decided, not built: P12-75, ticket W2-D item 2]
- A code item or subtype can reach one question item `q`. Its part then has the source `question`. It still runs its own expression. Inside it, the name `q` reads the answer: yes is True, no is False. Source: P12-32; `contracts/stage2.md` B19, B31; `contracts/fact_eval.md` B19a; commit 3b82584. [built, 69e288d]
- An unclear answer blocks such a fact, even when `q` lets an unclear answer through. Reason: only the facts of `q` itself carry that permission. Source: `contracts/fact_eval.md` B19a; commit 3b82584. [built, 69e288d]
- A part that reaches two or more question items, or two parts that each reach one, make the fact a stub with reason `reaches several questions`. Source: `contracts/stage2.md` B19 (AR-C2-R2); `PC/v5/stage2/__init__.py`:100; commit a3d7f59. [built, 69e288d]
- Each fact's `missing` text says the part takes the blocking side (today it says false). Source: P12-85. [decided, not built: P12-85, ticket W1-J]
- Stage 2 does not stub "no allows" question sites, and the guard adds no belt on an empty window. Both were removed by the user's prompt-only rule. Source: DEC:517, CV §5 item 1.

5.2 (as compiled in run 2c)
- `rule_set.json` rule id `"17"`, `model_id` and `rule_id` "C3.r5", logic `update_reservation_baggages IMPLIES (baggage_update_count_correct)`, actions [`update_reservation_baggages`]. Source: EX §3. [built]
- `facts.json` fact `baggage_update_count_correct`: one part "a", source "database", combine "a", blocking_value false, if_nonexistent false, policy [S22, S23, S24], rules ["17"]. Source: EX §3. [built]
- `rule_table_airline.json`: blocking_values `{baggage_update_count_correct: [false]}`. Source: EX §3. [built]
- Redraw the example if prompt batch 1 changes how it compiles. Source: CP "Report" line.

5.3
- Files use digit-string ids "1".."n" (not JSON ints), because the vendor guard sorts ids as integers and joins them as text. Source: DEC 2-C (line 291). [built]
- The readable id is kept in `rules[i].rule_id` and `model_id`, plus a top-level `rule_ids` map {"1": "C1.r2"}. Source: DEC 2-C. [built]
- Exception rules are folded into their parents in Stage 2. Source: `stage2_rules.apply_exceptions`, PL §6. [built]

## 6. Stage 3: the guard at run time

6.1
- For each agent step the guard takes the rules for that action and evaluates their conditions. Source: PL §1, `tracker/guard/arms.py` (arm `tracker_v5`). [built]
- Code items read the DB at the moment of the check. Source: PL §7, `tracker/guard/arms.py` docstring. [built]

6.2 (run-time example; mechanics only, CR Q24)
- Conversation `ours.p10_luna_train|airline/5/0`, check 11. Gold member `omar_rossi_1241`, reservation FQ8APE, one way EWR to ORD, basic_economy, 1 passenger. Source: EX §5. [built]
- The user asked to add 3 checked bags, change the passenger, and upgrade to economy. Keep the cabin-change request visible. Source: EX §5, CR Q24. [built]
- The agent called `update_reservation_flights` (cabin economy). The tool result and a fresh `get_reservation_details` both still show basic_economy. Source: EX §5. [built]
- Call: `update_reservation_baggages {reservation_id: FQ8APE, total_baggages: 3, nonfree_baggages: 0, payment_id: gift_card_8190333}`. Source: EX §5. [built]
- Guard: 1 passenger, gold, basic_economy, so free = 1 x 2 = 2 and expected nonfree = max(0, 3 - 2) = 1. The call says 0, so the fact is false and C3.r5 blocks. Source: EX §5. [built]
- Caveat sentence: the block rests on the stored cabin. If the cabin change had taken effect, 0 would be right. Do not write "under-charge" (PL §9 has it). Source: CR "Actions: report", EX §5. [built]
- The same call also raised question K2 (C1.r6). Source: EX §7. [built]

6.3
- A question item is answered yes or no by an LLM, on the window. Code picks the window by matching ids; the LLM does not pick it. Source: `window.py` docstring. [built]
- The question shows the action name and only its key arguments (respond: the reply text). Other arguments are not sent. Source: DEC:214, `wiki/dec-key-args-only.md`. [built]
- K2 was asked at check 11 (run 2c, at 179957e). That run saved only the window's type (`generic_v5`). If the report shows that window text, label it rebuilt from the rule. Source: EX §7, CR Q23 check. [built]
- At 69e288d each asked question is logged in `checks.jsonl` with the window of each call, `window_kind` (mention, fallback or empty) and `window_type`. `window_type` is `generic_v5`, `wide_chat` or `wide_agent`. Source: `contracts/questions.md` B41; `contracts/guard.md` CheckResult `questions`; commit 267c9c6. [built, 69e288d]
- Empty window: no call, the answer is "no", logged as branch `empty_window`. Source: `runtime_v5.py` docstring, DEC 2-B5. [built]
- With no answers hook, a question fact blocks. Source: DEC H2 (FU12). [built]

6.4-6.5 (the window rule; numbers in `window.py`: SPAN = 8, MIN_KEY_LEN = 4, FALLBACK_USER_TURNS = 2)
- Step 1, floor for an update: the last successful executed call of the same tool whose own target argument holds the same id. Source: CW3, `window.py` docstring. [built]
- Step 1, floor for a create: the last successful executed call of the same tool, any arguments. PL leaves this out. Source: CW2 step 1, CW3, `window.py`. [built]
- Step 1, floor for an unknown-effect write: as for a create (same tool, any arguments). Source: CE Q2, DEC H2. [built]
- Step 1, floor for a read or a reply: the last executed write whose id arguments hold one of the keys. Reads never set a floor. Source: `window.py` docstring. [built]
- A failed call never sets the floor. Only write tools count. Source: CW3 (A), `window.py`. [built]
- For the floor, a call counts as done unless its output text starts with "Error" or "Unknown action". An output that is not text counts as done. Source: P12-23. [decided, not built: P12-23, ticket W2-A item 2]
- An update with no usable target value takes the same-tool floor. A past call of the same tool with no target value counts as a match. Source: P12-22. [decided, not built: P12-22, ticket W2-A item 1]
- Step 2, span: the last 8 user and agent messages after the floor. Tool calls and outputs are removed. Source: CW2 step 2, `window.py` SPAN. [built]
- Step 3, keys: update -> the target id; create -> the other arguments with `refers_to`, owner argument skipped; unknown effect -> every non-list argument with `refers_to`, owner arguments included; read -> every argument that holds a type id; respond -> ids of known types found in the reply text. Source: `window.py` docstring, CE Q2. [built]
- Key filter: a key is ignored if shorter than 4 characters, or letters only and not all upper case, or found in a disk word list (`/usr/share/dict/words`, `american-english`, `british-english`) when one exists. Source: `window.py` `usable_key`. [built]
- Matching is an exact whole token, case-insensitive: not glued to a letter, digit or `_` on either side. No value matching, no fuzzy matching. Source: `window.py` docstring, CW2. [built]
- Step 4, start: the latest mention in the span, padded one message back. A user message that names the id counts by itself. An agent mention counts only with a user message after it. The window runs to now. PL leaves out the user-message rule. Source: CW2 user decision, CW3 (B), `window.py`. [built]
- Agent messages after the last user message never set a start. Source: CW2 step 5, `window.py`. [built]
- Step 5, retry window: from the earliest such mention, padded one back, only when it differs from the first window. Source: CW2 user decision, `window.py`. [built]
- Step 6, fallback: no mention gives the fallback window, with no retry window. It has three cases. It takes its messages from all user and agent messages after the floor, not only the last 8. Source: CW2 step 7; `contracts/window.md` B50, B50w; commit 267c9c6. [built, 69e288d]
- Base case: the last agent message and the last 2 user messages after the floor. `window_type` `generic_v5`. Source: `contracts/window.md` B50. [built, 69e288d]
- Wide chat: no mention, and the pending call is a write with no argument that refers to a type (today: transfer). The window is the base messages plus earlier user and agent messages after the floor, newest first. `window_type` `wide_chat`. Source: `contracts/window.md` B50w; `ar_rulings_part4.md` R4 (W2); commits 267c9c6, 83b25f9 (P4-R2). [built, 69e288d]
- Wide agent: the question quotes the agent. The first window and the retry window each get the agent messages after the floor added, newest first. This holds on mention and fallback windows. Never for a reply step, never on top of wide chat. `window_type` `wide_agent`. Source: `contracts/window.md` B50x; `contracts/questions.md` B41; `ar_rulings_part4.md` R4 (W1); commit 267c9c6. [built, 69e288d]
- Both wide cases stop at the first message that does not fit under a cap of 12,000 characters of added text. The base messages are always kept and do not count toward the cap. Source: `contracts/window.md` constants (`WIDE_CHARS`), B50w, B50x. [built, 69e288d]
- No window holds a tool call or a tool output, in any case. Tool output in question windows is deferred (user decision M1). Source: `contracts/window.md` B50; `ar_rulings_part4.md`:412-415 (M1). [built, 69e288d]
- A mention window that is not widened is logged as `generic_v5`. A question that quotes the user, or either speaker, is never widened. Source: `contracts/questions.md` B41; `contracts/window.md` B50x. [built, 69e288d]
- The question does not list earlier writes on the same id (CW3 part C is off unless planted tests show the judge accepting a broad "yes"). Source: CW3 user decision. [built]
- "The window only over-blocks" holds only when "yes" allows. For a question where "no" allows, a later floor can cut a refusal out of the window. The `window.py` docstring line 32 is fixed to say so. Source: CV §4 item 8, RV §5. [decided, not built: CV §4 item 8, ticket W2-A item 3]

6.6
- A question names 0 to 2 key arguments (`MAX_KEY_ARGS = 2`), each a call argument or target id item of one action. 0 is allowed (C1.r6 has none), so the outline's "1-2" is not exact. Source: `draft.py`, `wiki/dec-key-args-only.md`. [built]
- A bad `key_args` makes the item a stub. It is not defaulted to [], since one answer reused for all calls would fail open. Source: CD, DEC:234. [built]
- A `key_args` entry that is not an item name (such as `order_id`) is looked up among the call arguments of the actions whose rules in this draft name the question. Exactly one match: the entry becomes that call-argument item, and code logs a `key_arg_resolved` warning. Else the entry stays, and the question-text check stubs the item. Source: `contracts/draft.md` B43b (AR-P4-R8); commit 34cbbc2. [built, 69e288d]
- Call 1: first wording, first window. "yes" passes. Source: `runtime_v5.py` docstring. [built]
- After "no": if a retry window exists, call 2 uses the first wording on it; else the answer is "no". Source: `runtime_v5.py` docstring. [built]
- After an unresolved answer (unclear, quote failed, bad output): call 2 uses the `second` wording, on the retry window if one exists, else the same window. Source: `runtime_v5.py` docstring. [built]
- Call 2 wins: yes passes, no gives no, unresolved goes to the question's `on_unclear` (block raises UseBlockingValue; allow gives the stored per-fact allow value and logs it). At most 2 calls. Source: `runtime_v5.py` docstring. [built]
- After a "no" on call 1, any call 2 that is not a quoted "yes" gives "no", a failed quote check included. If call 1 is unclear, `on_unclear` applies as before. Source: CP Q4, P12-15. [decided, not built: CP Q4, P12-15, ticket W2-B item 3]
- A "yes" counts only when its quote is word for word inside one message of `quote_speaker`, in the window that call read. Code checks only that one message. No check over the whole window runs first. A wrong speaker is a failed quote, so unresolved. Speakers: user, agent, either. In a widened window the quote may come from an added message. Source: ruling U5; `contracts/questions.md` B21; `PC/v5/questions.py`:185-197 (`quote_ok`). [built, 69e288d]
- Stand-in answers carry no quote and skip the quote check. Source: PL §7. [built]
- An unknown `quote_speaker` fails the quote (today it widens to "either"). Source: P12-25. [decided, not built: P12-25, ticket W1-K]
- The pending reply counts as an agent message for the quote (today a "yes" about a first reply can never pass: over-block). Source: P12-33, the only row hit today. [decided, not built: P12-33, ticket W1-K]
- A quote must be more than a speaker label: a "yes" whose quote is just "user" must fail (today it passes, since every user message holds "user: "). Source: P12-53. [decided, not built: P12-53, ticket W1-K]
- An offline stand-in answer under `not` keeps its sign. Source: P12-34. [decided, not built: P12-34, ticket W1-K item 3]
- Field defaults for a bad value: speaker "user", on_unclear "block". Source: DEC:234, CD. [built]

6.7
- Online, the guard reads the live env DB. Offline, the DB is rebuilt by replaying the saved run with the env's own tool code (label `rebuilt`). Source: `tracker/guard/arms.py:99-124, 149`. [built]
- Only "the domain has no env package" gives the empty DB (label `empty_db`): the state then holds the shown objects only. Any other load error is raised, so the run stops. PL's "if that fails, the DB is empty" is not exact. Source: `tracker/guard/arms.py:99-124` docstring. [built]
- On the empty DB, a read that needs a record takes the blocking value (the docstring says "database reads fail closed"). An expression that tests absence (`db(...) is None`, `exists(...)`) is not checked here; by 4.5 it likely sees None and may allow. Source: `tracker/guard/arms.py` docstring, PROMPT line 90. [TODO: source? not checked in code]
- "No env package" is decided narrowly: today any FileNotFoundError under `envs/<domain>/`, or a name-prefix match ("air"), counts as no package and gives the empty DB. Source: P12-89. [decided, not built: P12-89, ticket W1-M]
- The live-DB path is not tested against a real env. Source: PL "Open gaps". [built]

## 7. When something fails

Do not write "every failure takes the blocking value". It is false. Write the three lists below.

7.1 What code guarantees (each takes the blocking value, stops the build, or fails the build; each line's tag says which commit it holds at)
- A broken item or subtype becomes a stub. A rule that reads it is kept, so it blocks. Source: CD, DEC:231. [built]
- At run time: a missing record, a missing field read with `x['k']`, `<` or arithmetic on None, division by zero, a non-boolean final value, a helper that raises, and a None record into a helper all give the blocking value. Source: PROMPT line 90, DEC B1. [built]
- A tag other than exactly `read` makes a write. A tag that fails code's checks makes an unknown effect. Source: `tagger.py`, `stage0.py`. [built]
- A backend or network error stops the build with exit 2. It never counts as a drop and never reaches the gates. Source: `contracts/build.md` B9; `PC/v5/build.py`:307, 338-344. [built, 69e288d]
- A file answer that is missing, blank or stale stops the build with exit 3. The build is pending: it waits for the answer. It is not an abort. Source: `contracts/build.md` B8; `PC/v5/build.py`:305, 332-337. [built, 69e288d]
- With no answers hook, a question fact blocks. A default or bad `on_unclear` is "block". Source: DEC H2, DEC:234. [built]
- A question site with conflicting or unknown polarity gets no allow entry, so an unclear answer blocks. This holds on the `on_unclear` path only, not on the empty window. Source: DEC 2-B5, RV §5 (R12-1). [built]
- With no env package offline, the DB is empty and reads that need a record block. Other load errors stop the run. Source: `tracker/guard/arms.py:99-124`. [built]
- Stub rate above the limit (default 10%) fails the build (exit 5). Source: `contracts/build.md` B17; `PC/v5/build.py`:264-266. [built, 69e288d]
- Any dropped rule, lost chunk, Stage 1 status not "complete", or 0 rules fails the build (exit 6). Source: CR Q13a-b; `contracts/build.md` B13; `PC/v5/build.py`:254-263. [built, 69e288d]
- Definitions: blocking value = the value that makes the guard stop the step; stub = the placeholder a failed definition becomes, which always takes it. Source: CF box. [built]

7.1 What does not take the blocking value (each line's tag says which commit it holds at)
- A dropped rule: its action is no longer checked by that rule. Source: PL §4, DEC D2. [built]
- A lost chunk: its sentences give no rules; status "incomplete", sentences listed under `lost_sentences`. The build exits 6, so a person sees it. Source: P12-2, DEC:236; `contracts/build.md` B13, B16; `PC/v5/build.py`:256-257. [built, 69e288d]
- A rule never written: nothing sees it. Source: CR "Actions: report" 7.4. [built]
- A wording fault: warning, part kept. A field fault: fixed default, logged. Source: CD. [built]
- An empty window answers "no". This blocks only when "yes" allows. Source: `runtime_v5.py`, P12-1. [built]
- `.get` on an absent key gives a plain None, so `x.get('m') != 'gold'` is True. Source: DEC B5. [built]

7.1 What the prompt asks for (the user's rule: holes caused by what the model writes are fixed in the Stage 1 prompt only)
- Note: the rule itself is the user's decision (DEC:517). It replaces the code parts of CP Q1 and Q3.
- Word every question so that "yes" allows. Never put NOT on a question item, also not inside a code item (`not q`). Not in PROMPT at 179957e. Source: P12-1, CP Q1 as changed by DEC:517, CV §4 item 1. [prompt only]
- A skip may not name a question item, directly or through a code item. At 179957e PROMPT line 133 says only "It may not use the question item itself". Source: P12-6. [prompt only]
- The other prompt lines are listed in 3.6, 4.5, 4.8 and 4.9 (P12-7, 8, 9, 10, 11, 16, 17, 76, 77, 78, 83). All lines go in one batch per prompt: Stage 1 language section (W2-J) and tagger prompt (W2-G). Each edit makes the saved stand-in answers stale. Source: CV §4 item 4. [decided, not built: CV §4 item 4, tickets W2-J, W2-G]

7.1 Holes that stay open after the prompt fix, with no code stop (CV list 3; the report must not say they are closed)
- P12-1: a rule with NOT on a question item, or a code item `not q`. Then an empty window, a refusal before the floor, or an unquoted "no" lets the step through. [prompt only]
- P12-11 (in part): a tagger answer wrong in both target argument and type. [prompt only]
- P12-9: an argument element read with `.get` and a wrong key; the item is always False. [prompt only]
- P12-10 (typo half): a wrong tool name in `events()`; the list is always empty. [prompt only]
- P12-16: a helper that catches its own error and returns a default. [prompt only]
- P12-76: `<` on two texts, or `sum` over bools. Needs a domain that stores numbers as text. [prompt only]
- P12-77: `date(x) == today`; always False. [prompt only]
- Plus: a dropped rule leaves its action unchecked. The drop gate (exit 6) makes a person see it. Source: CV list 3 "Not in this list"; `contracts/build.md` B13. [built, 69e288d]
- Not decided yet: W2-F items 1-2 (new build checks for P12-9 and P12-10) are held for the user; W1-E item 2 (P12-6 code half) is not agreed. Source: CV §5 items 3-5.

7.2 (short table; check each row)
- Broken item -> stub. Source: CD. [built]
- Rule that reads a stub -> kept, so it blocks. A respond rule that reads a stub -> dropped and listed. Source: CD, DEC:236. [built]
- Unknown tool effect -> not "the strictest window". It gets the same-tool floor with any arguments and every id argument as a key; there is no target row, so facts on it take the blocking value. Source: CE Q2, DEC H2. [built]
- Error at run time -> blocking value, for the expression faults in 7.1. Not for an empty window, a NaN compare (P12-18), or a non-boolean value under `not`/`and` (P12-17). Source: DEC B1, P12-17, P12-18. [built]
- Broken rule -> dropped and listed. Source: CD, DEC D2. [built]
- ... and the build fails (exit 6). Source: CR Q13a; `contracts/build.md` B13. [built, 69e288d]

7.3 (full table: 8 rows, as PL §4, corrected)
- Row 1. Wording fault (such as `second` not shorter) -> warning, part kept. Source: CD, DEC:230. [built]
- Row 2. Field fault -> fixed default, logged in `warnings.jsonl`: speaker "user", on_unclear "block", a name already in O -> the draft's copy is dropped, a name twice in the draft -> the first is kept. Source: DEC:234. [built]
- Row 3. Bad `key_args` -> the item becomes a stub. Source: DEC:234. [built]
- Row 4. Broken item or subtype (failed checker, failed field check, `{placeholder}` in question text) -> stub. Source: DEC:234-236, DEC B5. [built]
- Row 4a. Stage 2 can also make a stub. Causes and reason texts: the fact reaches a Stage 1 stub (`reaches broken <name>`); its skip reaches a question item (`skip reads a question`); one part reaches two or more question items, or two parts each reach one (`reaches several questions`); a field or subtype cannot be tied to exactly one record of the rule's call (`unbound name`); a condition name is not an O item or subtype (`unknown name`); a cleared skip kept a value equal to the blocking value (`kept skip value is blocking`); the fact reaches a Stage 2 stub (`reaches stub <name>`). Source: `contracts/stage2.md` B18, B19, B32-B39; `PC/v5/stage2/__init__.py`:81-120; commit a3d7f59. [built, 69e288d]
- Row 5. Rule that reads a stub -> kept; it fails closed. Source: CD. [built]
- Row 6. Respond rule that reads a stub -> dropped and listed, because a stub would block every reply. Source: CD, DEC:236. [built]
- Row 7. Broken rule, helper or exception -> dropped and listed. Items that call a dropped helper become stubs. A dropped exception leaves the parent in force. A part already a stub that still fails is dropped. A bad name (not lower case, a tool name) drops the part with no stub. Source: CD, DEC:234-236, DEC B3. [built]
- Row 8. Problem tied to no part -> chunk lost: status "incomplete", its sentences listed as `lost_sentences`. Source: CD, DEC:236. [built]
- Row 8, design: the build then fails (exit 6). CD's "run continues" is replaced. Source: CR Q13b; `contracts/build.md` B16. [built, 69e288d]
- Extra Stage 2 row: respond rule whose fact Stage 2 stubs -> dropped and listed. Source: CP Q2(c). [decided, not built: CP Q2(c), ticket W2-D item 3]
- Prune keeps a stub whose fault outlives it (today round 2 drops it and round 3 drops the rule that needs it). Source: P12-4. [decided, not built: P12-4, ticket W1-F]

7.4
- A dropped rule leaves its action unchecked by that rule. So every drop is listed and fails the build (exit 6). Source: CR Q13a, PL §4; `contracts/build.md` B13; `PC/v5/build.py`:254-255. [built, 69e288d]
- The old rule (drops listed, run continues) is gone. Source: P12-37; `contracts/build.md` B16. [built, 69e288d]
- A rule never written raises no drop. Source: CR. [built]
- "The one open door" is true only as "the one open door code can see". The seven holes of CV list 3 are open doors code cannot see. Section 7 must name them (full version) or at least say they exist (short). Source: CV list 3.

7.5
- Bad skip: if its `skip_value` is the blocking value, or the blocking value is not known, the whole item becomes a stub; otherwise the skip is cleared and the question is asked every time. Source: PL §4 box, PROMPT "Skip rules". [built]
- The bad-skip test must see all rules, not one chunk's: a cleared value is kept on the item, and after the rule table is filled any fact whose final blocking value equals it is stubbed. Source: P12-5. [decided, not built: P12-5, ticket W3-A items 1-2]
- Unknown-effect window: the same-tool floor is never earlier than the update floor, and mention search runs only after the floor. So it over-blocks when "yes" allows. It can let a step through when "no" allows. Source: CE Q2, CV §4 item 8. [built]
- Allow polarity: an allow answer returns the value opposite to the fact's blocking value, from the stored allow map. Conflicting or unknown polarity blocks on the `on_unclear` path. Any error raises the blocking value. Source: PL §7 box, DEC 2-B5. [built]

7.6
- Exit codes of the build: 0 no gate fires (only then the build writes `compiled/build_ok.json`, as its last step); 1 `stage2.check` or `ontology.validate` finds a problem; 2 the build stops early (bad arguments, `TAU_BENCH_DIR` not set, an env that fails to load, an out folder that is not a build folder, a bad tags file, a backend or network error, a refused paid call, an internal error); 3 a file answer is missing, blank or stale (pending); 5 stub rate above the limit; 6 a dropped rule, a lost chunk, Stage 1 status not "complete", or 0 rules. Exits 2 and 3 never reach the gates, so they never combine with 1, 5 or 6. Source: `contracts/build.md` exit table, B1, B8-B13; `PC/v5/build.py`:250-345; report `sec_7.tex` block 7.6. [built, 69e288d]
- Stub rate = stubbed items / (items + subtypes the drafts added), in percent. The gate compares the exact value, never a rounded one. Source: P12-48; `contracts/build.md` B17; `PC/v5/build.py`:229, 264. [built, 69e288d]
- Above `--max-stub-rate` (default 10) the build exits 5 and prints `STUB RATE x% above limit y%`. The files are still written; summary.json has `failed: true`. Exactly 10% passes (the test is `>`). Source: `contracts/build.md` B17; `PC/v5/build.py`:264, 422. [built, 69e288d]
- A `--max-stub-rate` that is not a finite number (`nan`, `inf`, `abc`), or is negative, is refused at argument parsing with exit 2. It never turns the gate off. Source: P12-48; `contracts/build.md` B19; `PC/v5/build.py`:433. [built, 69e288d]
- `failed` is true for exit 1, 2, 5 and 6. `pending` is true for exit 3 only. Source: P12-36; `contracts/build.md` B22; `PC/v5/build.py`:398-399. [built, 69e288d]
- No test covers the case at exactly the limit. Source: P12-72. [decided, not built: P12-72, ticket W2-D]
- The driver also reports `rules_reaching_stub`, the share of rules that reach a stub. Source: `scripts/v5_standin.py`. [built]
- `summary.json` lists every dropped rule (id, action, sentences, reason, problems). Ids are printed in the summary line, plus one `DROPPED RULE` line each. Source: DEC G4, `scripts/v5_standin.py`. [built]
- Exit 6 on any dropped rule, any lost chunk, Stage 1 status not "complete", or 0 rules. Files are still written. Source: CR Q13a-b; `contracts/build.md` B13; `PC/v5/build.py`:254-263. [built, 69e288d]
- summary.json lists `exit_code` and the reason of every fired gate. 6 wins over 5, 5 over 1. Source: `contracts/build.md` B22; `PC/v5/build.py`:262-270. [built, 69e288d]
- Old summary.json and every file under compiled/ are deleted at build start. Three exit-2 cases are found before that delete and write no file: bad arguments, `TAU_BENCH_DIR` not set, an out folder that is not a build folder. So the old files stay, an old pass included. Source: `contracts/build.md` B3, B11a; `PC/v5/build.py`:109-115, 283-285. [built, 69e288d]
- On-purpose respond drops count, under their own reason. Source: CR Q13c. [decided, not built: CR Q13c, ticket W2-D]
- If a real model drops often: a per-rule accept list signed by a person, never a count limit. Source: CR. [decided, not built: CR Q13]
- Uncited sentences: per chunk, the sentence ids no kept rule cites. They only warn. Code cannot tell a descriptive sentence from a missed rule; a person sorts them. Source: DEC G4, CR "Actions: code" (F4). [built]
- A sentence cited only by an exception rule is not listed as uncited. Source: P12-38. [decided, not built: P12-38, ticket W1-N]
- `unknown_effect_tools` lists the write tools with unknown effect. Source: `scripts/v5_standin.py`. [built]

## 8. What has run

8.1 (status; copy numbers from `RB/session_c/final_report.tex` only)
- v5 is built from the spec, not from older code. The code is the package `predicate_correctness/v5/` at commit 69e288d. Source: `final_report.tex`:23-24; `git log -- predicate_correctness/v5` (F8). [built, 69e288d]
- The test suite gives 4782 passed, 4 skipped and 0 failed. Source: `final_report.tex`:28, 72. [built, 69e288d]
- Every run used stand-in answers, not the paid models. Claude Sonnet stood in for the build model (gpt-5.3-codex). Claude Haiku answered the run-time questions. Source: `final_report.tex`:24, 89. [built, 69e288d]
- The paid gate counted 0 refused calls. So the cost so far is $0. Source: `final_report.tex`:24, 73. [built, 69e288d]
- No paid model has run the pipeline. A paid run needs a new explicit OK from the user. Source: `final_report.tex`:34, 157. [built, 69e288d]

8.2 (the stand-in runs: airline policy rows 0 to 14, 15 saved chats; each stand-in answered once; replay runs the guard offline over the saved chats, which ran with no guard)
- Run 1 (prompt s1-4): build exit 3, answer pending at C3, 0 rules, no replay. Source: `final_report.tex`:89-101. [built, 69e288d]
- Run 2 (prompt s1-5): build exit 5, stub rate 21.7% above 10%, 24 rules, 5 stubs (all bad `key_args`), no replay. Source: `final_report.tex`:89-101. [built, 69e288d]
- Run 3 (prompt s1-5): build exit 0, 22 rules, 0 stubs, replay 0 errors, 2 false blocks, 0 wrong allows. Source: `final_report.tex`:89-101. [built, 69e288d]
- Run 4 (prompt s1-6): build exit 0, 25 rules, 0 stubs, replay 0 errors, 2 false blocks, 1 wrong allow (29#5). Source: `final_report.tex`:89-101. [built, 69e288d]
- Fix after run 4: case 19#7 s26 (`book_reservation`) was a false block from a formula bug. The integer helper `free_baggage_allowance` was refused as not a boolean (77c128e). Replay ran again (a0705d1), with no new build: 1 false block, 1 wrong allow. Source: `final_report.tex`:110-133. [built, 69e288d]
- Each replay made 168 checks. Recovery after a block is not measured, because the saved chats ran with no guard. Source: `final_report.tex`:89-101. [built, 69e288d]
- Writer note: the full run table (part 3 included) and the verdict table are in report `sec_8.tex` block 8.3. Copy from there; do not restate here.

8.3 (the checks; say when each check fails, never that it passes)
- Unit tests: each piece of code on small fixed inputs, under `predicate_correctness/tests/v5/`. One fails when a piece gives a result other than the one the test expects. Source: `tests/v5` at 69e288d. [built, 69e288d]
- End-to-end tests: slice A (a made-up library domain, Stage 0 to the guard), slices B and C (airline and retail with ready-made drafts), slice D (allow and block with the real fact evaluation, questions and formula code). Only the LLM is faked, at the backend. A case fails when its result differs from its case file. Source: `tests/v5/test_e2e_a.py`, `test_e2e_bc.py`, `test_e2e_d.py`. [built, 69e288d]
- $0 gate: every test run installs the paid gate first. It refuses network use, paid API clients, LLM disk caches and reads of v4 per-domain files. Its own tests make each bad call on purpose; one fails when such a call is not refused. The run summary prints the refusal count, which must be 0. Source: `tests/v5/conftest.py`, `test_zero_cost_guard.py`, `test_paid_gate_*.py`. [built, 69e288d]
- Stand-in runs: a full airline build with stand-in answers, then offline replay. Not a pass or fail check. Only these runs say anything about rule quality, and they cover one domain with one answer per chunk. Source: `final_report.tex`:89-133. [built, 69e288d]
- The v4 proof gates and v4 validators of the earlier draft are void, because v4 is deleted. No smoke script exists (`PC/scripts/` has no `v5_smoke.py`). Source: ruling r3; `edits_R1.md` sources. [built, 69e288d]

8.4 (known limits; the report names each one)
- Two-action sentences (S47). S47 says a cancel is not allowed, and a transfer is needed if a segment was flown. Stage 1 does not reliably split such a sentence into one rule per action. Run 3 (s1-5) had 2 false transfer blocks: 26#4 and 26#13. In run 4 (s1-6) the S47 branch fires, but its fact reads any shown record, so 29#5 got a wrong allow. User decision M2 = a: left as is, prompt s1-6 stays, no code change. Source: `final_report.tex`:137-150; `ar_rulings_part4.md`:412-415 (M2 a). [prompt only]
- Run-to-run variance (ruling R10). One Stage 1 answer per chunk moves about 3 of 25 rules between runs (part 3 against run 3). A paid build is also one shot per chunk, so this is a risk. Source: `final_report.tex`:135, 143; ruling R10. [built, 69e288d]
- Part 3 had 25 rules and run 3 had 22. That drop is sampling variance, not a fix effect: runs 2 and 3 used the same prompt and still differ. Run 4 had 25 rules, but it used a new prompt (s1-6), so the run 3 to run 4 change is not variance alone. Source: `final_report.tex`:135-143. [built, 69e288d]
- Case 4#8 s18: a false block, open. The confirm question shows no call arguments. Ruling: note only. Source: `final_report.tex`:137-150. [built, 69e288d]
- M1 deferred: tool output stays out of every question window. The user's reason: a tool result is a fact, and facts read records. Source: `ar_rulings_part4.md`:412-415 (M1). [built, 69e288d]
- Not known: whether the test conftest (69e288d, which sets `TAU_BENCH_DIR`) hides env bugs.
- Not known: the run 4 status of the part 3 rule gaps (cancel confirm, S43, compensation, S33 and S34).

8.5 (open items; notes, not facts of the code)
- O6-2: a broken subtype skips `parent_unknown`. No fix was found. The log says it is caught later. Whether it is caught is not known. Source: `final_report.tex`:152-158.
- Coverage gate (R7, R10): no build warning or gate on lost rule coverage against a baseline. It needs a design. A gate would be a design change, so it is the user's call. Source: `final_report.tex`:152-158.
- Tool list in scope questions: render the O tool list into scope questions. The part 4 rulings name this the real fix. Not done. Source: `ar_rulings_part4.md`:410.
- Paid run: needs a new explicit OK from the user. Nothing paid has run. Source: `final_report.tex`:157.
- Still open from the old 8.2: a new test suite beside the old one, old tests pruned by mutation testing. Source: DEC:518-519. [decided, not built: DEC:518 (Q27), DEC:519 (Q28)]


## 9. Against v4

9.1
- Rules and facts: v4 model writes rules and invents facts; v5 builds O first, rules over O. Per-domain data: v4 hand-made files; v5 none. Read or change: v4 hand-made tool table; v5 LLM tagger. Expressions: v4 no arithmetic; v5 arithmetic, a few functions, model-written helpers. DB reads: v4 private copy, replayed; v5 live DB at check time. Source: PL §2. [built]

9.2
- The rule form `action IMPLIES condition` is unchanged. Source: PL §2. [built]
- "The guard engine is unchanged" is not exact. v5 edited v4's expression engine (`tracker/facts/fact_eval.py`, `tracker/facts/expr.py`): a non-boolean value gives the blocking value, `% // **` and `min max abs round exists` are new, a None record into a scoped helper blocks. Source: DEC B1 (line 455), B5 (line 475), PL §5. [built]
- More v4-file edits are decided (W1-D, W1-P). Source: CV §4 item 6. [decided, not built: CV §4 item 6, tickets W1-D, W1-P]
- The v4 proof gates are void, because v4 is deleted. Source: ruling r3. [built, 69e288d]
- A fair v4 comparison needs a v4 rerun on the live DB. Not done. Source: PL §2. [built]

## Outline blocks the sources contradict

- 0.2 "anything broken blocks": false. Drops let the action through (the build then exits 6), and seven model-written holes stay open (CV list 3).
- 2.4 "one airline policy sentence": C3.r5 cites three sentences, S22-S24 (EX §1).
- 4.8 "no imports": `datetime` and `math` are allowed.
- 6.7 "if that fails, the DB is empty and every DB read blocks": only a missing env package gives the empty DB; other load errors stop the run; reads that test absence are not checked.
- 4.9 "every field named exists in O": the field check skips several shapes (DEC B5); P12-7 and P12-8 fixes are decided, P12-9 is held.
- 6.6 "1-2 key arguments": the code allows 0 to 2, and the example C1.r6 has 0.
- 7.1 "every failure takes the blocking value": false (see 7.1 lists).
- 7.2 "unknown tool effect -> the strictest window": inexact; and "error at run time -> blocking value" has exceptions (empty window, P12-17, P12-18). "The run fails" is built: the build exits 6 (`contracts/build.md` B13).
- 7.4 "the one open door": true only as "the one open door code can see"; CV list 3 has seven more.
- 7.5 "the unknown-effect window" as a safeguard: it over-blocks only when "yes" allows.
- 9.2 "the guard engine stays the same": v4's expression engine was edited (DEC B1, B5).
- Term gaps: closed. The report glossary (`full/terms.tex`, block 10.1) defines "fail open", "skip", "lost chunk" and "floor" (ruling r12).
