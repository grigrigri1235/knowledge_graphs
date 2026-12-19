# Facts: section 7 (when something fails)

Source short names: TEX = `report/full/sec_7.tex`; SHEET = `report/design_sheet.md` (line numbers are file lines); OF = `specs/O_format.md`; DF = `specs/draft_format.md`.
Tags: `[built]` = sheet says true at 179957e (still spec). `[DNB]` = `[decided, not built]` (spec). `[prompt only]` = model is asked, no code check.
Void spec (not listed): section 8 proof gates; "validators carried over from v4" (exit 1 row).

## A. Build-time failures: what happens to a failed draft part

- F7.1 A wording fault (`second` equal to `question` ignoring case/spacing, or not shorter) gives a warning. The part is kept. The build does not fail. Src: TEX:122, SHEET:397,427, OF:112,129. [built]
- F7.2 An empty `second` is still required (not a wording warning). Src: OF:129. (see G7.1)
- F7.3 A bad `speaker` value is logged to `warnings.jsonl`; the speaker becomes `user`. Build does not fail. Src: TEX:123, SHEET:428. [built]
- F7.4 A bad `on_unclear` value is logged; it becomes `block`. Build does not fail. Src: TEX:123, SHEET:428. [built]
- F7.5 A missing `on_unclear` counts as `block`. Src: TEX:25, OF:115, SHEET:386. [built]
- F7.6 A draft item/subtype name already in O is logged; the draft's copy is dropped (O's copy stays). Build does not fail. Src: TEX:124, SHEET:428. [built]
- F7.7 A name given twice in one draft is logged; the first copy is kept. Build does not fail. Src: TEX:125, SHEET:428. [built]
- F7.8 Bad `key_args` makes the item a stub (reason: an empty default would reuse one answer for every call, which fails open). Counts toward the stub rate. Src: TEX:126, SHEET:429. [built]
- F7.9 A broken item or subtype becomes a stub. "Broken" = fails the formula checker, fails the field check, or its question text holds a `{placeholder}`. Counts toward the stub rate. Src: TEX:127, SHEET:430. [built]
- F7.10 A stub is a record with `broken: true` and non-empty `broken_reason`. Other fields (`expr`, `value_type`, `question`, `second`, `quote_from`, `test`) may be missing or null. Helpers and layer-0 items cannot be broken. Src: OF:126.
- F7.11 `validate` skips content checks of a broken record (expression, question, helper calls, derived_from = names used, value_type, test). It still checks structure: name, provenance, sentences, parent, derived_from names exist, cycles. Src: OF:127.
- F7.12 Stage 2 compiles a stub to a fact that always takes its blocking value: one part `v5_broken('<name>')`, source `structure`, raises UseBlockingValue, problem kind `broken_item`. Src: OF:128.
- F7.13 Any fact whose closure reaches a broken name (inside an expression, a `skip`, `key_args`, or a parent subtype) is compiled the same way, whole, so the outer fact fails closed. Src: OF:128.
- F7.14 A stub asks no question. Src: OF:128.
- F7.15 A rule that reads a stub is kept. It blocks its action. Does not fail the build. Src: TEX:128, SHEET:382,420,431. [built]
- F7.16 A rule on the reply (`respond`) action that reads a stub is dropped and listed, because a stub would block every reply. Applies to stubs found in Stage 1 and Stage 2. Src: TEX:129, SHEET:420,432. [built for Stage 1]
- F7.17 Stage 2 version of F7.16: the drop reason is the text "respond rule names a Stage 2 stub". Src: TEX:129, SHEET:436. [DNB: CP Q2(c), W2-D item 3]
- F7.18 A respond-rule drop fails the build, counted under its own reason (exit 6 gate; "on-purpose respond drops count"). Src: TEX:129, SHEET:462. [DNB: CR Q13c, W2-D]
- F7.19 A broken rule is dropped and listed. Src: TEX:130, SHEET:423,433. [built]
- F7.20 A broken rule drop fails the build (exit 6). Src: TEX:130, SHEET:424,440. [DNB: CR Q13a, W2-D]
- F7.21 A broken helper is dropped and listed. Items that call it become stubs (and count toward the stub rate). Src: TEX:131, SHEET:433. [built]
- F7.22 A broken helper is "not a rule drop" for the gate: it does not by itself fail the build; its callers count toward stub rate. Src: TEX:131. (see C7.1)
- F7.23 A broken exception rule is dropped and listed; its parent rule stays in force. Src: TEX:138, SHEET:433. [built]
- F7.24 A part with no usable name (not lower case, or a tool's name) is dropped with no stub. Src: TEX:139, SHEET:433. [built]
- F7.25 A part that is already a stub and still fails a later check is dropped (not stubbed again). Src: SHEET:433.
- F7.26 A stub can fail again in a later round (section 4). It then stays a stub. The rules that read it stay too. Src: TEX:140. [built per sheet:433 "drops"; see C7.2]
- F7.27 A fault tied to no single part (example: answer not JSON) loses the whole chunk: the chunk's draft is dropped, its sentences are listed as `lost_sentences`, Stage 1 status becomes "incomplete". Src: TEX:132,109-111, SHEET:395,434. [built]
- F7.28 A lost chunk fails the build (exit 6). The old rule "run continues, exit 0" is replaced. Src: TEX:132,177, SHEET:435. [DNB: CR Q13b, W2-D]
- F7.29 An empty model answer (no rules, with `no_rule_reason`) is never a lost chunk. Src: TEX:141. See also DF validation rule 1.
- F7.30 A rule dropped inside a chunk that is later lost still counts: the drop gate reads the list of dropped rules and the count of rule drops. Src: TEX:185. [DNB: CR Q13, W2-D; sheet:459]
- F7.31 Prune must keep a stub whose fault outlives the prune. Today round 2 drops it and round 3 drops the rule that needs it. Src: SHEET:437. [DNB: P12-4, W1-F]
- F7.32 Example behavior: if the helper giving free bags per passenger is dropped, the baggage code item becomes a stub, the baggage rule stays, every bag-update call blocks. Src: TEX:144-146 (follows F7.21, F7.9, F7.15).

## B. Run-time failures (guard)

- F7.33 At run time these give the blocking value: missing record; missing field read with `x['k']`; `<` or arithmetic on None; division by zero; non-boolean final value; a helper that raises; a None record passed into a helper. Src: TEX:24, SHEET:383,422. [built]
- F7.34 A NaN compare (P12-18) and a non-boolean value under `not`/`and` (P12-17) do NOT take the blocking value (no raise). Src: SHEET:422. [built] (documented limit)
- F7.35 `.get` on an absent key gives plain None. So `x.get('m') != 'gold'` is True when `m` is absent. Specified, not a bug. Src: TEX:38, SHEET:399. [built]
- F7.36 `<` on two texts compares letters (e.g. `'1000' <= '90'` is True). `sum` over bools counts True as 1, False as 0. Nothing raises. Specified limit. Needs a domain that stores numbers as text. Src: TEX:76, SHEET:413. [prompt only]
- F7.37 `date(x) == today` is always False (`date()` gives midnight, `today` has a clock time). Specified limit. Src: TEX:77, SHEET:414. [prompt only]
- F7.38 With no answers hook set up, a question fact blocks. Src: TEX:25, SHEET:386. [built]
- F7.39 A default or bad `on_unclear` is "block". Src: TEX:25, SHEET:386. [built]
- F7.40 A question with conflicting or unknown allow polarity across its uses gets no allow entry. An unclear answer then blocks, even if `on_unclear` is `allow`. Any error on this path gives the blocking value. Src: TEX:31, SHEET:387,449. [built]
- F7.41 F7.40 holds on the `on_unclear` path only, not on the empty window. Src: SHEET:387.
- F7.42 Allow polarity: an allow answer returns the value opposite to the fact's blocking value, taken from the stored allow map. Src: SHEET:449. [built]
- F7.43 An empty window answers "no". This blocks only when "yes" allows. When "no" allows, the step goes through. Specified limit. Src: TEX:37, SHEET:398. [built]
- F7.44 With no env package offline, the DB is empty. A read that needs a record takes the blocking value. Other load errors stop the run. Src: TEX:26, SHEET:388 (`tracker/guard/arms.py:99-124`). [built]
- F7.45 Unknown tool effect (a write tool whose tag failed code's checks): no target row. Every fact that needs the row takes the blocking value. Src: TEX:30, SHEET:421. [built]
- F7.46 Unknown-effect window: floor = last successful call of the same tool with any arguments; every id argument is a key; floor is never earlier than the update floor; mention search runs only after the floor. Not "the strictest window". Src: SHEET:421,448, TEX:41. [built]
- F7.47 Consequence of F7.46: it over-blocks when "yes" allows. When "no" allows, a later floor can cut a refusal out of the window and the step goes through. Specified limit. Src: TEX:41, SHEET:448. [built]
- F7.48 A tag other than exactly `read` makes a write. A tag that fails code's checks makes an unknown effect (gets no target). Src: SHEET:384. [built]
- F7.49 A rule never written raises no drop and nothing sees it. Only appears as uncited sentences if no other kept rule cites them. Src: TEX:153-156, SHEET:396,442. [built]

## C. Build aborts

- F7.50 A backend or network error aborts the build or the Stage 1 run. It never counts as a drop. It never reaches the gates. Src: TEX:23,168, SHEET:385. [built]

## D. Skips

- F7.51 A skip that fails its check never loosens a rule. Src: TEX:29.
- F7.52 Bad skip: if its `skip_value` is the blocking value, or the blocking value is not known, the whole item becomes a stub. Otherwise the skip is cleared and the question is asked every time. Src: SHEET:446. [built]
- F7.53 The bad-skip test must see all rules, not one chunk's: a cleared value is kept on the item; after the rule table is filled, any fact whose final blocking value equals it is stubbed. Src: SHEET:447. [DNB: P12-5, W3-A items 1-2]
- F7.54 A skip may not name a question item, directly or through a code item. Prompt line only (at 179957e PROMPT line 133 says only "It may not use the question item itself"). Src: TEX:54, SHEET:404. [prompt only] [DNB prompt batch W2-J]

## E. Prompt-only rules and open holes (stay open; the report must say they are not closed)

- F7.55 Prompt asks: word every question so "yes" allows; no NOT on a question item in a rule; no `not q` inside a code item. Src: TEX:53, SHEET:403. [prompt only] [DNB: DEC:517, CV §4 item 1]
- F7.56 No code default or override covers faults that come only from what the model writes. Src: TEX:46, SHEET:401-402, plan rule.
- F7.57 Open hole 1: NOT on a question item (or `not q`): an empty window, a refusal before the floor, or an unquoted "no" lets the step through. Prompt: as F7.55. Src: TEX:71, SHEET:408. [prompt only]
- F7.58 Open hole 2: a tagger answer with a wrong target argument and a target type that fits it. Code accepts the update; floor and match ids follow the wrong argument. Prompt: section 3 target type. Src: TEX:72, SHEET:409. [prompt only]
- F7.59 Open hole 3: argument element read with `.get` and a wrong key; item always False. Prompt: read with `x['k']`. Src: TEX:73, SHEET:410. [prompt only]
- F7.60 Open hole 4: wrong tool name in `events()`; list always empty. Prompt: use O's log-event item; a raw name must be an O action name. Src: TEX:74, SHEET:411. [prompt only]
- F7.61 Open hole 5: helper that catches its own error and returns a default; guard never sees the error. Prompt: do not catch errors in a helper. Src: TEX:75, SHEET:412. [prompt only]
- F7.62 Open hole 6: `<` on texts or `sum` over bools (see F7.36). Prompt: language section states both facts. Src: TEX:76, SHEET:413. [prompt only]
- F7.63 Open hole 7: `date(x) == today` (see F7.37). Prompt: language section states it. Src: TEX:77, SHEET:414. [prompt only]
- F7.64 A dropped rule leaves its action unchecked by that rule. The drop gate (exit 6) makes a person see it. Src: TEX:107-108, SHEET:394,415,440. [DNB: CR Q13a]
- F7.65 Held, not in this design: build checks for rows 3 and 4 (P12-9, P12-10, W2-F items 1-2); the code half of P12-6 (W1-E item 2). Src: TEX:64, SHEET:416.
- F7.66 All prompt edits go in one batch per prompt: Stage 1 language section (W2-J) and tagger prompt (W2-G). Each edit makes saved stand-in answers stale. Src: SHEET:405. [DNB: CV §4 item 4]

## F. Gates and reports (end of build)

- F7.67 Gates run only when the build reaches its end. A failed build still writes all its files. Src: TEX:164-167, SHEET:459. 
- F7.68 Exit 0: no gate fires. Src: TEX:174.
- F7.69 Exit 5: stub rate above the limit. Prints `STUB RATE x% above limit y%`. Src: TEX:176, SHEET:453. [built]
- F7.70 Exit 6: a rule is dropped, a sentence is lost, Stage 1 status is not "complete", or the build has 0 rules. Src: TEX:177, SHEET:390,459. [DNB: CR Q13a-b,d, W2-D]
- F7.71 At 179957e drops are listed in summary.json but the run exits 0. (Superseded by F7.70.) Src: SHEET:441. [built]
- F7.72 Stub rate = stubbed items / (items + subtypes the drafts added) x 100. Src: TEX:113, SHEET:452. [built]
- F7.73 Stage 2 stubs count toward the stub rate. Src: TEX:182.
- F7.74 Default limit is 10 (`--max-stub-rate`); can be given another. Rate exactly at the limit passes (test is `>`). Src: TEX:182,184, SHEET:453. [built]
- F7.75 The gate compares the exact rate, not a rounded one. Today it rounds to 0.1 first (21 of 209 = 10.05% shows 10.0 and passes). Src: TEX:184, SHEET:452,454. [DNB: P12-48, W1-N]
- F7.76 A limit that is not a number (e.g. `nan`) is refused; it never turns the gate off. Src: TEX:184, SHEET:454. [DNB: P12-48, W1-N item 3]
- F7.77 When several gates fire, the higher code wins: 6 over 5, 5 over 1. Src: TEX:186, SHEET:460. [DNB: W2-D]
- F7.78 summary `failed` is true for exit 1, 5 and 6, and matches the exit code. summary lists `exit_code` and every reason. Src: TEX:187, SHEET:455,460. [DNB: P12-36, W1-N; W2-D]
- F7.79 A build first deletes the old O, rule list, compiled files and build summary, so a failed build never leaves an old pass. Src: TEX:188, SHEET:461. [DNB: CR F2, W2-D]
- F7.80 A test must cover the case at exactly the limit. Src: SHEET:456. [DNB: P12-72, W2-D]
- F7.81 If a real model drops often: a per-rule accept list signed by a person, never a count limit. Src: SHEET:463. [DNB: CR Q13]
- F7.82 Report `dropped_rules` in the summary: each with id, action, sentences, reason, problems. The build prints one `DROPPED RULE` line per drop; ids are in the summary line. Src: TEX:194, SHEET:458. [built]
- F7.83 Report `rules_reaching_stub`: the share of all rules that reach a stub. Src: TEX:195, SHEET:457. [built]
- F7.84 Report uncited sentences: ids per chunk of sentences no kept rule cites. Warn only; never fails the build. A person sorts them. Src: TEX:196, SHEET:464. [built]
- F7.85 A sentence cited only by an exception rule counts as cited. Src: TEX:196, SHEET:465. [DNB: P12-38, W1-N]
- F7.86 Report `unknown_effect_tools`: the write tools with unknown effect. Src: TEX:197, SHEET:466. [built]
- F7.87 Report unchecked reads: number of reads the field check could not type (section 4). Src: TEX:198. (see C7.3)
- F7.88 No report alone fails the build. Src: TEX:192.

## Gaps

- G7.1 Empty or missing `second` (OF:129 says still required): the spec does not say whether this is a stub, a dropped part, or a lost chunk.
- G7.2 Exit code and `failed` value for an aborted build (backend/network error, F7.50). Spec says only that gates are not reached.
- G7.3 What "refused" means for a non-numeric `--max-stub-rate` (F7.76): exit code, message, whether files are written.
- G7.4 Stub-rate denominator when Stage 2 adds stubs (F7.73): the formula counts items the drafts added; spec does not say if Stage 2 stubs of earlier-kept items are in the numerator only, and what happens when the denominator is 0.
- G7.5 Does a stubbed helper-caller (F7.21) fail the build only via stub rate? Spec says "not a rule drop" but does not say if the dropped helper is listed in `dropped_rules` or elsewhere.
- G7.6 Format of `warnings.jsonl` (fields, one line per fault) and where it is written. Only its name appears.
- G7.7 Format and field names of the summary file beyond `failed`, `exit_code`, `dropped_rules`, `lost_sentences`, `rules_reaching_stub`, `unknown_effect_tools`; the key names for uncited sentences, unchecked reads, stub rate, reasons list.
- G7.8 Reason strings for drops other than "respond rule names a Stage 2 stub" (F7.17). The `reason` field values for broken rule, respond stub in Stage 1, etc. are not stated.
- G7.9 How the accept list (F7.81) is stored, signed, or read. Decided but no format.
- G7.10 Which "later rounds" (F7.26, F7.31) exist and how many; section 4 is the owner but section 7 depends on it.
- G7.11 Unknown-effect tool at run time: how "no target row" is exposed to a fact (what value a target-needing fact sees). Spec only says it blocks.
- G7.12 Stage 1 status values other than "complete" and "incomplete".
- G7.13 Whether a Stage 2 respond-stub drop (F7.17) happens in Stage 2 code or by re-running prune; and whether the dropped rule's chunk is marked incomplete.
- G7.14 Prompt wording itself: only the intent of the prompt lines is specified, not the text (the plan says Stage 1 prompt is where model holes are fixed).

## Contradictions

- C7.1 Broken helper: TEX:131 says "Not a rule drop" for the exit-6 gate. SHEET:433 row 7 groups "broken rule, helper or exception -> dropped and listed", and SHEET:459 fails the run on "any dropped rule". Unclear if a dropped helper trips exit 6.
- C7.2 Stub failing again: TEX:140 says it "stays a stub; the rules that read it stay". SHEET:433 says "A part already a stub that still fails is dropped", and SHEET:437 says today round 2 drops it and round 3 drops the rule (to be fixed by W1-F to keep the stub). SHEET:433 is a [built] line, TEX describes the fixed state. TEX wins by precedence; the built line is the old behavior.
- C7.3 Reports: TEX:191-198 lists five reports including "Unchecked reads". SHEET:457-466 lists dropped rules, rules_reaching_stub, uncited, unknown_effect_tools but no unchecked reads. TEX wins.
- C7.4 Deleted files at build start: TEX:188 lists old O, rule list, compiled files and summary. SHEET:461 lists only summary.json and compiled/. TEX wins.
- C7.5 Field fault vs draft validation: TEX:123-125 and SHEET:428 say bad speaker/`on_unclear`, existing name, duplicate name are logged and defaulted (build goes on). DF:119-121 (rules 3, 5) say names must be new to O and unique, and speaker must be user/agent/either, as `validate_draft` problems. Not stated how the two agree (likely the fix-up runs before or around validation). TEX wins.
- C7.6 Open hole 2 scope: TEX:62,72 lists the tagger hole (wrong target argument with a type that fits) as whole; SHEET:409 says P12-11 "in part". Minor.
- C7.7 Exit-6 trigger for "rule-drop count above 0": SHEET:459 lists it as separate from "any dropped rule"; TEX:177,185 treats list and count together. No behavior difference known.
- C7.8 Stub-rate gate "exit 5" text: TEX:176 prints "STUB RATE x% above limit y%" with plain x; SHEET:452 says rate rounded to 0.1 for the compare (built) while TEX:184 says exact. Resolved by F7.75 (TEX/DNB wins); printed precision of x is not stated.
