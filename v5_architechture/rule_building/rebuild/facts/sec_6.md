# Facts: section 6, Stage 3, the guard at run time

Sources: `S:n` = `report/full/sec_6.tex` line n. `D:n` = `report/design_sheet.md` line n. `O:n` = `specs/O_format.md` line n. `DR:n` = `specs/draft_format.md` line n.
`specs/v4_formats.md` was NOT used (deleted, per lead). Anything that needs a v4 file format is in Gaps.
`[DND]` = tagged `[decided, not built]` in the sheet. It is spec. Where the report already states the decided behavior, both cites are given.
Kinds of pending action: update, create, write with unknown effect, read, reply (`respond`).

## Facts

### A. Check and decision
- F6.1 At each agent step (a tool call or a reply) the guard selects the rules whose action equals the pending step's action. S:4, D:316
- F6.2 Every tool is a possible rule action, reads and `respond` included. The guard checks every agent step before it happens. O:69, DR:35
- F6.3 A rule is `A IMPLIES (C)`: before action A, condition C must hold. The guard evaluates C of each selected rule. D:316 (term list "rule")
- F6.4 Code items read the live database, the pending call's arguments and the messages so far. S:6
- F6.5 Code items read the DB at the moment of the check. D:317
- F6.6 A question item is answered yes, no or unclear by an LLM. It gets the question, the pending action and a window. S:7-8, D:329
- F6.7 A yes must carry a quote from the conversation. S:9
- F6.8 Code picks the window by matching ids. The LLM never picks it. S:10, D:329
- F6.9 The window is not stored on the item. It comes from the general window rule. O:115
- F6.10 A rule whose condition fails blocks the call. Example: the baggage rule is code only and blocks the call. S:13-18, D:324
- F6.11 One call can raise several checks. The example call raises two: the baggage rule (code only) and the confirmation rule (one LLM call for its question item, the confirmation question). S:13-15, D:326
- F6.12 In the example, the baggage block rests on the cabin stored in the DB (basic economy), not on the requested change. If the change had taken effect (economy), a gold member would have 3 free bags and 0 paid would be right. S:18-23, D:325
- F6.13 Example numbers: 1 passenger, gold, basic_economy gives free = 1 x 2 = 2. Expected nonfree = max(0, 3 - 2) = 1. The call says 0, so the fact is false and C3.r5 blocks. D:324
- F6.14 Example call: `update_reservation_baggages {reservation_id: FQ8APE, total_baggages: 3, nonfree_baggages: 0, payment_id: gift_card_8190333}` at check 11 of `ours.p10_luna_train|airline/5/0`. The earlier `update_reservation_flights` (cabin economy) left its output and a fresh `get_reservation_details` at basic_economy. D:320-323
- F6.15 The same call also raised question K2 (C1.r6) at check 11. Only the window type (`generic_v5`) is saved for it. D:326, D:331
- F6.16 With no answers hook, a question fact takes its blocking value (blocks). D:333
- F6.17 Run-time faults in a code item take the blocking value: missing record, missing field read with `x['k']`, `<` or arithmetic on None, division by zero, non-boolean final value, a helper that raises, a None record into a helper. D:388
- F6.18 A helper gets deep copies of its arguments, so it cannot change a DB row. Any exception in a helper becomes a TypeError, which gives problem `type_error` and then the fact's blocking value. It never crashes the guard. O:168-172
- F6.19 The guard enters the helper scope per check, inside the worker thread. O:176
- F6.20 Helpers may import only `datetime` and `math`. O:169
- F6.21 A question item may have a `skip` code expression. When it is true the question is not asked and the item takes `skip_value`. O:115, DR:88
- F6.22 A broken item (stub) always takes the blocking value at run time (a part that raises UseBlockingValue). O:126-128
- F6.23 A `log_event` item is true when an executed call of its `tool` exists (with `args[arg]` equal to the value in context when `arg` is set; `ok` filters success). O:106

### B. The window rule (per question, per check)
- F6.24 Code runs six steps (floor, last 8, match ids, start, retry window, fallback) for each question at each check. S:47
- F6.25 Constants: SPAN = 8, MIN_KEY_LEN = 4, FALLBACK_USER_TURNS = 2, MAX_KEY_ARGS = 2. D:335, D:355
- F6.26 Floor, update: last successful earlier call of the same tool whose own target argument holds the pending target id. S:55, D:336
- F6.27 Floor, create: last successful earlier call of the same tool, any arguments. S:56, D:337
- F6.28 Floor, write with unknown effect: last successful earlier call of the same tool, any arguments. S:57, D:338
- F6.29 Floor, read: last write of any tool with one of the match ids in an argument that refers to a type. S:58, D:339
- F6.30 Floor, reply: as for a read. S:59
- F6.31 A failed call never sets the floor. S:66, D:340
- F6.32 Only write tools set a floor. A read-tool call never sets it. S:39, D:340
- F6.33 [DND P12-23, W2-A item 2] A call counts as done unless its output text starts with "Error" or "Unknown action". A non-text output counts as done. S:67-68, D:341
- F6.34 [DND P12-22, W2-A item 1] An update with no usable target value takes the same-tool floor, as a create does. S:69, D:342
- F6.35 [DND P12-22] A past call of the same tool with no target value counts as a match. S:70, D:342
- F6.36 When no call fits the floor rule, there is no floor. S:71
- F6.37 For a read or a reply, match ids are found before the floor, because the floor needs them. S:72
- F6.38 Reason for the floor: a yes before the floor lies outside the window, so one yes never approves two calls. S:34-37
- F6.39 A write mis-tagged as a read would let an earlier yes count again, so code counts every doubt about a tag as a write (section 3). S:40-41
- F6.40 Span: the last 8 user and agent messages after the floor. Tool calls and tool outputs are removed. S:74-76, D:343
- F6.41 With no floor, the span is the last 8 messages of the whole conversation. S:77
- F6.42 Match ids, update: the target id. S:55, D:344
- F6.43 Match ids, create: values of the other arguments that refer to a type. The owner argument (`owner: true`) is left out. S:56, D:344, O:82
- F6.44 Match ids, write with unknown effect: value of every non-list argument that refers to a type, owner argument included. S:57, D:344
- F6.45 Match ids, read: value of every argument that refers to a type. S:58, D:344
- F6.46 Match ids, reply: the known ids found in the reply text. An id is known when an earlier executed call passed it in an argument that refers to a type. S:59
- F6.47 A match id is ignored if shorter than 4 characters. S:82, D:345
- F6.48 A match id is ignored if letters only (no digit, `_`, `-`) and not all upper case. S:83, D:345
- F6.49 A match id is ignored if it is in the system word list, when the machine has one. With no word list only the first two tests decide. S:84, S:87, D:345
- F6.50 Examples: "refund" and "Premium" are words (ignored). "ABCDEF", "BK7731", "mia_li_3468" are ids. S:85-86
- F6.51 A message mentions a match id when it holds the id as a whole token, case ignored. Whole token = no letter, digit or `_` right before or after. Punctuation like `#` or `-` next to it is fine. S:88-90, D:346
- F6.52 No other values are matched. No loose or fuzzy match. S:91-92, D:346
- F6.53 Start: the latest mention among the 8 messages. A user message that mentions a match id counts by itself. An agent message counts only when a user message comes after it. S:95-97, D:347
- F6.54 Agent messages after the last user message never set a start. S:97-98, D:348
- F6.55 The window starts one user or agent message before the latest mention and runs to the last message before the pending step. The extra message never comes from before the floor. S:99-101, D:347
- F6.56 Retry window: made from the earliest mention, with one extra message before it the same way. It exists only when it differs from the first window. S:103-105, D:349
- F6.57 Fallback: with no mention, the window is the last agent message plus the last 2 user turns. No retry window then. S:108-110, D:350
- F6.58 The question does not list earlier writes on the same row. S:125, D:351
- F6.59 [DND CV §4 item 8, W2-A item 3] "The window only over-blocks" holds only when "yes" allows. Where "no" allows, a later floor can cut a refusal out of the window. D:352, D:448
- F6.60 Unknown-effect window: its same-tool floor is never earlier than the update floor, and the mention search runs only after the floor. D:448

### C. What the question shows
- F6.61 A question shows only the action's name and the item's key arguments (section 4). Reason: showing the whole call can make the LLM read a detail as a change. S:122-123, D:330
- F6.62 For a reply, the question shows the reply text. S:124, D:330
- F6.63 The confirmation question names no key arguments. It shows only the action's name. S:126-127
- F6.64 An item names 0 to 2 key arguments (call_arg or target_id items of one action). 0 is allowed (C1.r6 has none). D:355, O:113-114, DR:87
- F6.65 A bad `key_args` makes the item a stub. It is not defaulted to []. D:356

### D. Calls, retry and answers
- F6.66 A question gets at most 2 LLM calls per check. S:130, D:360
- F6.67 Call 1 uses the item's question (its `ask`) on the first window. S:131, D:357
- F6.68 Call 2 (merged retry) uses a wider window, the shorter `second` wording, or both. S:132-133
- F6.69 An answer is unresolved when it is unclear, fails the quote check, or is not a valid answer. S:135, D:359
- F6.70 Table: call 1 yes with passing quote gives yes. No call 2, whether a retry window exists or not. S:142
- F6.71 Table: call 1 no and no retry window gives no. No call 2. S:143, D:358
- F6.72 [DND CP Q4, P12-15, W2-B item 3] Table: call 1 no and a retry window exists: call 2 uses `ask` on the retry window. The answer is yes only if call 2 gives a yes whose quote passes. Otherwise no, a failed quote included. S:144, D:358, D:361
- F6.73 Table: call 1 unresolved and a retry window exists: call 2 uses `second` on the retry window. Answer is call 2's yes or no. Unresolved goes to `on_unclear`. S:145, D:359-360
- F6.74 Table: call 1 unresolved and no retry window: call 2 uses `second` on the first window. Same result rule as F6.73. S:146, D:359
- F6.75 If call 1 is unclear, `on_unclear` applies as before (F6.72 does not change it). D:361
- F6.76 `on_unclear` = block: the fact takes its blocking value (UseBlockingValue). S:150, D:360
- F6.77 `on_unclear` = allow: the fact takes its stored allow value, the value that differs from its blocking value. The guard logs every such allow. S:151-152, D:360
- F6.78 A fact with no stored allow value (conflicting or unknown polarity) gets no allow entry, so unclear blocks. This holds on the `on_unclear` path only, not on the empty window. S:153, D:446
- F6.79 `on_unclear` is `block` or `allow`. A bad or missing value is `block`. O:115, DR:90, D:368
- F6.80 Allow polarity: an allow answer returns the value opposite to the fact's blocking value, from the stored allow map. Any error raises the blocking value. D:449
- F6.81 A skipped item takes `skip_value` without asking (see F6.21). Bad skips are handled at build time (section 7). O:115, D:446-447

### E. Quote check
- F6.82 The quote of a yes must appear word for word inside one message of the item's speaker, within the window that call read. S:156-157, D:362
- F6.83 Speakers: user, agent, either (`quote_from` on the item). A quote from the wrong speaker fails, so the answer is unresolved. S:157, D:362, O:113
- F6.84 [DND P12-25, W1-K] A speaker value other than user, agent or either makes every quote fail. S:158, D:364
- F6.85 [DND P12-33, W1-K] For a reply step, the pending reply counts as an agent message for the quote. S:159, D:365
- F6.86 [DND P12-53, W1-K] A quote that is only a speaker label (e.g. "user") fails. S:160, D:366
- F6.87 A bad speaker field defaults to "user" at build time. D:368

### F. Empty window and set answers
- F6.88 Empty window: when the window holds no message, code makes no LLM call. The answer is "no". The check is logged as branch `empty_window`. S:162-165, D:332
- F6.89 On an empty window `on_unclear` does not apply. S:166
- F6.90 An empty window blocks only when "yes" allows. D:398
- F6.91 Set answers (code gives them in place of the model, section 8) carry no quote, so the quote check does not apply to them. S:168-170, D:363
- F6.92 [DND P12-34, W1-K item 3] A NOT around the question does not flip a set answer, so a saved block still blocks (an offline set answer under `not` keeps its sign). S:171-172, D:367

### G. Live database
- F6.93 Online, the guard reads the environment's own database. The environment is the program that holds the domain's DB and runs its tools. S:176-177, D:371
- F6.94 Offline, the guard checks a saved conversation. Code recreates the DB by replaying the saved conversation's tool calls with the environment's own tool code (label `rebuilt`). S:179-180, D:371
- F6.95 A domain with no environment package gets an empty DB (label `empty_db`). The guard then holds only the objects shown in the messages. S:182-184, D:372
- F6.96 "No package" means the domain's environment folder does not exist. S:183
- F6.97 [DND P12-89, W1-M] Only that narrow case gives the empty DB. Any FileNotFoundError or name-prefix match no longer counts. D:374
- F6.98 Any other load error stops the guard with an error. A missing file inside an existing environment package is such an error. S:184-186, D:372
- F6.99 On the empty DB, a read that needs a record takes the blocking value. D:373
- F6.100 The live-DB path is not tested against a real env. D:375

## Gaps
- G6.1 The block decision is not defined. Not stated: does one failing rule block, or all? What the guard returns per check (allow/block, rule ids, reasons). What the agent or harness sees on a block. S:13-18
- G6.2 No spec for how a rule is evaluated at run time: parsing of `IMPLIES`, how a fact value maps to "rule holds", how renamed facts (e.g. per-action split, blocking-value twin) are looked up. The v4 rule-file format it came from is gone and not in the allowed specs.
- G6.3 How a fact is built from parts and a combine expression (a question part, a skip part, `a OR b`, `NOT a AND b`), and in what order they run. Only the O item (`skip`, `skip_value`) is specified (O:115). The v4 expression evaluator and the fact file format are not specified.
- G6.4 The expression language used by code items at run time (lookups `db`, `args`, `events`, `shown`, `today`, `exists`, `get`, `item`; reserved names at O:180) is not described in section 6. Only a name list exists.
- G6.5 Order and laziness: are code items run before question items? Is a question asked when another rule at the same check already blocks? The example (D:326) shows K2 asked at a blocked check, but no rule says so.
- G6.6 D:362 says "v4's whole-span check runs first" for the quote. v4 is deleted. This check is not described anywhere.
- G6.7 Quote normalization: S:156 says "word for word". Case, whitespace, punctuation and quote-mark handling are not stated. A quote spanning two messages is not addressed.
- G6.8 What "not a valid answer" is: bad JSON, answer outside the allowed set, empty quote on yes, missing fields. The answer schema the LLM returns (answer, quote, a "missing" note) is not in the allowed specs.
- G6.9 LLM faults at run time (network error, timeout, refusal): D:449 says any error raises the blocking value, but section 6 does not say so. Build-time abort differs (D:389). No retry on API error stated.
- G6.10 LLM call content is not specified: system prompt, how window messages are rendered (speaker labels; only "user: " at D:366), how the action line and key argument values are shown, truncation of long text. DR:95 says the stored question text holds an "arguments that matter" line, definitions and "Yes ... / No ..." examples.
- G6.11 Model, effort and cache are v4 questions-file settings and not specified. Whether answers are cached across checks is not stated.
- G6.12 The set of answers: S:8 says yes, no or unclear. Whether a question can accept other answers is not stated. How yes/no maps to the fact's value (true or false) is only implied by the allow map.
- G6.13 Where the allow map is stored (file, key, shape), and how conflicting polarity is detected, is not specified (D:446, D:449). Not in O_format or draft_format.
- G6.14 Run-time inputs and files the guard loads (rule table, facts file, questions file, O): the guard's inputs, paths and loading errors are not specified. Only O and draft formats exist. D:317 and V-format sources are missing.
- G6.15 Conversation data model: message roles, how a tool call pairs with its output (needed for the "Error"/"Unknown action" test), what a "user turn" is (consecutive user messages?), how tool calls are removed (S:76), message order and ids.
- G6.16 "Executed call": calls the guard blocked never ran. Not stated whether blocked or failed steps are excluded from floors, in online and in offline runs.
- G6.17 Offline replay: replay up to which step per check (state at the moment of each step)? One replay per conversation or per check? What if a replayed call raises? Not stated.
- G6.18 Online: how the guard gets the DB handle (copy or live object), and that it must not change it, is not stated.
- G6.19 "Usable target value" (S:69) is undefined: missing, empty, non-string, list?
- G6.20 For read and reply match ids, whether list-valued arguments are expanded is not stated (unknown-effect says "non-list", S:57).
- G6.21 "Known ids" for a reply (S:59): only ids passed by earlier executed calls, or also ids seen in tool outputs? Does the key filter F6.47-49 apply to them? Not stated.
- G6.22 Word list: the report names no file (D:345 names `/usr/share/dict/words`, `american-english`, `british-english`). Case handling of the lookup is not stated (S:83 "all upper case").
- G6.23 The one-message padding (S:99-101): may the extra message lie outside the 8-message span? Only "not before the floor" is stated. Same for the retry window.
- G6.24 "Differs" for the retry window (S:104): compared by start index? Not stated.
- G6.25 Fallback details: no agent message, or fewer than 2 user turns; whether "last 2 user turns" means the last 2 user messages; order of messages.
- G6.26 For a reply step, the pending reply is not in the window (window ends before the pending step) yet counts for the quote (F6.85). How the LLM sees it is not stated.
- G6.27 Number of LLM calls per check is bounded only per question (2). The number of questions per check and whether they run in parallel is not stated.
- G6.28 Log format: where logs go and their fields (branch `empty_window`, logged allows, window type `generic_v5`, answer, quote, calls used, DB label `rebuilt`/`empty_db`). S:152 and S:165 say "the guard logs" with no format.
- G6.29 Mapping a pending call to a rule action name (original tool names, `respond`), and what an unknown tool does, is not stated.
- G6.30 Empty-DB absence tests (`db(...) is None`, `exists(...)`): behavior open (D:373 has `[TODO: source? not checked in code]`).
- G6.31 What the guard does for an action with no rules (allow, log?) is not stated.
- G6.32 Whether a reply that also carries tool calls, or several tool calls in one agent turn, are separate checks, is not stated.
- G6.33 If `second` equals `ask` (only a warning at build, O:112): what retry call 2 does is not stated.
- G6.34 `log_event` matching of `ok` and of args against context "value in context" (O:106) is not described in section 6.

## Contradictions
- C6.1 Reply match ids. Report: "The known ids found in the reply text. An id is known when an earlier executed call passed it in an argument that refers to a type" (S:59). Sheet: "ids of known types found in the reply text" (D:344).
- C6.2 Read floor. Report: "a write of any tool, with one of the match ids in an argument that refers to a type" (S:58). Sheet: "last executed write whose id arguments hold one of the keys" (D:339). "Successful" vs "executed", and "refers to a type" vs "id arguments".
- C6.3 Wording field. Report: call 1 uses the item's `ask` field (S:131). O format: the O item stores `question` (rendered from `ask` plus an arguments line, definitions, yes/no examples) and `second` (O:108, O:111, DR:95-97). Report and O use different field names, and the text call 1 sends is different (ask alone vs rendered question).
- C6.4 Quote check scope. Report: "word for word inside one message of the item's speaker, in the window that call read" (S:156-157). Sheet adds "v4's whole-span check runs first" (D:362). Report is silent.
- C6.5 What code items read. Report: DB, call arguments, messages (S:6). Sheet 6.1: DB only (D:317).
- C6.6 Allow value owner. Report: "the fact takes its stored allow value" (S:151). Sheet: allow polarity is per question (D:69 "for each question") and "per-fact allow value" (D:360). Question vs fact.
- C6.7 Key argument count. Outline said "1-2" (D:507). Sheet, O and draft say 0-2 (D:355, O:114, DR:87). Sheet wins.
- C6.8 Empty DB. Outline 6.7 "every DB read blocks" (D:503). Sheet: only reads that need a record (D:373). Report silent (S:182-184).
- C6.9 Skip wording. Report section 6 never mentions skip. O format: a skipped question is not asked and takes `skip_value` (O:115). Draft format: "When true, the question is not asked" (DR:88). The report's "A question gets at most 2 calls" and the table do not mention a skip branch.
- C6.10 Speaker values. Report: user, agent or either (S:158). Sheet: today an unknown speaker widens to "either" (D:364, DND). Decided fix matches the report. Not a spec conflict, only noted for the builder.
- C6.11 Window end. Report: window runs to "the last message before the pending step" (S:100). Sheet: "The window runs to now" (D:347).
