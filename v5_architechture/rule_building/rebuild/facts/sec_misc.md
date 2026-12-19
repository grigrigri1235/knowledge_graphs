# Facts: sections 0, 1, 2, 8, 9 (front, problem, pipeline overview, what has run, against v4)

Source short names. Paths are under `v5_architechture/rule_building/` (RB).
- `S0`..`S9` = `report/full/sec_N.tex:line`. `DS` = `report/design_sheet.md:line`. `VF` = `specs/v4_formats.md`: DELETED (commit 1722bfb), not a source. Any fact that needed it is now a gap.
- `[decided, not built]` = the design sheet says the decision is made and the code at 179957e lacks it. Treat it as required.
- `[void]` = no longer applies, because v4 code is deleted at step 0.

## Section 0 and 1: front and problem

- F0.1 The build turns a written policy into rule files that a guard checks before each step of an LLM agent, with no hand work per domain. (S0:6)
- F0.2 The build's only inputs are three: the policy text, the database records and the tool schemas. No per-domain hand data. (S1:32, DS:99)
- F0.3 Code builds the object map O from the database and tool schemas before any model call. (S0:7, DS:84)
- F0.4 The model writes rules only in O's terms. Every name a rule uses must exist in O, or be added to O in the same draft. (S0:7, DS:85)
- F0.5 Code finding a broken test inside a rule blocks the steps that need that test (the item becomes a stub that takes the blocking value). (S0:8, DS:65)
- F0.6 For a larger fault, such as a broken rule, the guard uses none of the rules. (S0:9)
- F0.7 [decided, not built] A dropped rule fails the build with exit code 6. Source: CR Q13a. (DS:86)
- F0.8 Seven kinds of LLM-written fault pass every code check (section 7). They are "prompt only" holes. (S0:10, DS:87)
- F0.9 Status line facts: no real model has run the pipeline; built for gpt-5.3-codex. (S0:2, DS:79)
- F1.1 A domain is one policy plus its database and tools. (S1:8)
- F1.2 An agent step (action) is one tool call, read or write, or one reply to the user. The reply is the action `respond`. (S1:12-13, DS:92)
- F1.3 The guard checks reads too, because a policy can limit what the agent looks up. (S1:14)
- F1.4 The step being checked is the pending step. (S1:15)
- F1.5 A rule says: before action A, condition C must hold. If C does not hold, the guard blocks the step. (S1:18-19, DS:93)
- F1.6 Each English condition becomes a test on something the guard reads: a database field, an argument of the call, or what was said in the conversation. (S1:24)
- F1.7 The build makes the rule files once per domain. (S1:31)
- F1.8 No person reads every rule before the guard uses it. A fault in a rule, or in anything it uses, can reach the guard unseen. (S1:33-34)
- F1.9 Goal: every fault fails closed. Fail closed = the step is blocked or the build fails. Never let the step through. (S1:36-38)
- F1.10 A failed build ends with an error. The guard does not use its rule files. (S1:39-40)
- F1.11 Fail open = a fault lets through a step that a rule meant to block. (S1:41)
- F1.12 Over-blocking = a step that should pass is blocked. It is the price of failing closed. (S1:42-43)
- F1.13 Section 7 says where faults fail closed and where v5 can still fail open. (S1:44-45)

## Section 2: the pipeline

Stages and files
- F2.1 Six stages in order: tagger, Stage 0, splitter, Stage 1, Stage 2, guard. Numbered stages are 0, 1, 2 and 3. The guard is Stage 3. (S2:4-6)
- F2.2 Every stage before the guard belongs to the build. (S2:13)
- F2.3 Flow: DB + tool schemas -> tagger -> Stage 0 -> O. Policy -> splitter -> chunks. Stage 1 reads each chunk and O. Stage 2 compiles Stage 1's output into rule files. The guard reads the rule files. (S2:14-27, DS:106)
- F2.4 Tagger: one LLM call per domain (not per tool). It gives each tool one tag: read, update, create or unclear. (S2:14-15, DS:106)
- F2.5 Tagger is an LLM stage. Real model is gpt-5.3-codex. (S2:42, DS:108)
- F2.6 Stage 0 is code. Inputs: database records, tool schemas, tags. Output: O. (S2:16-17)
- F2.7 O lists the record types with their fields, and the tools with their arguments. (S2:18)
- F2.8 O holds every tool, read and write, plus one generic `respond(text)` action. (DS:138)
- F2.9 O is one JSON file with `schema_version` 1 and types, subtypes, tools and items. Item names are lower case: a letter, then letters, digits and `_`. Unused items stay in O. (DS:123-124)
- F2.10 Policy constants (5 passengers, 24 hours) stay literals in expressions. They are not O items. (DS:125)
- F2.11 Splitter is code. Input: policy text. Output: chunks, the passages the model reads one at a time. It numbers every sentence (S1, S2, ...). (S2:19-21)
- F2.12 Rules cite sentence ids (e.g. S22). (DS:44)
- F2.13 Stage 1 makes one LLM call per chunk. It reads the chunk and O. (S2:22-23)
- F2.14 Stage 1 writes rules in O's terms. It also adds to O what the chunk needs and O lacks. (S2:24-25)
- F2.15 A draft is what Stage 1 writes for one chunk: rules, new items, subtypes, helpers. (DS:46)
- F2.16 Stage 2 is code. It compiles Stage 1's output into the rule files the guard reads. (S2:26-27)
- F2.19 The build also writes a log (one line per notable step) and a build summary (counts, lists, result). (S2:29-30)
- F2.20 Bookkeeping fields (blocking value, rules, policy, rule table) are filled by code, never by the LLM. (DS:112)
- F2.21 Run time is later, while the agent serves a customer. The guard checks each agent step against the rule files. (S2:32-33)
- F2.22 At run time the guard reads the live database: the database at the moment of the check. (S2:34)
- F2.23 A condition about the conversation goes to an LLM as a yes/no question. Then the guard allows or blocks the step. (S2:35-36)

Cross-stage rules
- F2.24 The LLM is used in three places only: the tagger, Stage 1, and the run-time yes/no questions. Code builds everything it can read from structure. (S2:40-42, DS:111)
- F2.25 A rule names only what O holds, or what Stage 1 adds to O along with the rule. So code can check, before any step runs, that every name a rule uses exists in O. (S2:43-44)
- F2.26 Each LLM call goes through a backend: the connection that sends the call and returns the model's answer. (S2:45)
- F2.27 A fake backend is code with set answers and no model. It answers run-time questions in tests. (S8:6)
- F2.40 [void] "The file validators carried over from v4 check the compiled files" (S2:28, DS:107). v4 is deleted. See G2.10.

Example (the test oracle for sections 2 to 7)
- F2.41 Example policy: S22 to S24 give the free checked-bag allowance by tier (regular, silver, gold) and cabin (basic economy, economy, business). Regular: 0/1/2. Silver: 1/2/3. Gold: 2/3/3. (S2:50-56)
- F2.42 The baggage rule (C3.r5) cites S22, S23 and S24. It checks the number of paid bags each time the agent sets the bags on a booking. (S2:58-59, DS:115)
- F2.43 The next policy line, "Each extra baggage is 50 dollars.", is not cited by C3.r5. (DS:117)
- F2.44 The guard needs the booking user's tier, the cabin and the number of passengers. None is in the call. (S2:61-62)
- F2.45 Example tool `update_reservation_baggages` has arguments `reservation_id`, `total_baggages`, `nonfree_baggages`, `payment_id`. The rule reads `reservation.passengers`, `reservation.cabin`, `reservation.user_id`, `user.membership` from the DB. (DS:128-129)
- F2.46 The confirmation rule (C1.r6 in the example, from S3) covers any action that updates the booking database. Before it, the agent must list the action, then get the user's explicit yes. No database field holds that yes, so it is a question item. (S2:63-67, DS:499)

## Section 8: what has run

- F8.1 In the airline test, Claude Sonnet 5.5 stood in for gpt-5.3-codex. It wrote the tagger and Stage 1 answers into files. A fake backend answered run-time questions. No real model has run the pipeline. (S8:4-6, DS:471)
- F8.2 The report gives no numbers from the stand-in runs. (DS:472)
- F8.3 Four kinds of check test the code. None of them measures rule quality. (S8:9-10)
- F8.4 Unit tests cover each piece on small fixed inputs: splitter, tagger, Stage 0, draft checks, helper checks, Stage 1, Stage 2, window rule, question flow, formula language, guard, and the prompt's language section against the formula checker's tables. A test fails when a piece gives a result other than the expected one. (S8:19)
- F8.5 No-v4-data test: a made-up library domain runs from Stage 0 to the guard, online and offline. Any read of a v4 per-domain file or hand-made table raises an error, and the test fails on any such read, even one the code catches. (S8:21, DS:100, DS:477)
- F8.6 The same test also fails unless a plain read is allowed, a bad write is blocked, and the question goes through the window rule. (S8:21)
- F8.7 Smoke test: ready-made drafts for the airline and retail policies run through Stage 0, Stage 1 and Stage 2. No model call, no guard. It exits with code 1 on any problem, or any drop or stub. (S8:22, DS:478)
- F8.8 In the smoke test a chunk with no ready-made draft gets a "no rule here" draft. That is not a drop. (S8:22)
- F8.9 [decided, not built] A new test suite is built beside the old one from the full report. Old tests that mutation testing shows add nothing are pruned later. (DS:479; S8 omits it)
- F8.10 [void] "Proof gates": v4 checks on saved conversations against a stored baseline, run after each change to a v4 file; fail when any v4 result row differs. (S8:20, DS:476). v4 is deleted. Not a gap.
- F8.11 [void] "Validators carried over from v4" in the smoke row (S8:22). Not a gap.

## Section 9: against v4

What v5 changes (each is a testable behavior of the rebuild)
- F9.1 Rule terms: code builds O first. The model writes rules in O's terms and adds only what O lacks. (S9:8)
- F9.2 Per-domain data: none. (S9:9)
- F9.3 Read or change: the tagger labels each tool. Code checks the label. (S9:10)
- F9.4 Question windows: one rule for every question. Code picks the window by matching ids. (S9:11)
- F9.5 Expressions: arithmetic, a few functions, and helpers the model writes. New operators/functions: `% // **` and `min max abs round exists`. A non-boolean value gives the blocking value. A None record into a scoped helper blocks. (S9:12, DS:488)
- F9.6 Database reads: the live database, not a private copy updated by replaying calls. (S9:13)

Parts v5 keeps from v4, and what each must do
- F9.7 Rule form `action IMPLIES condition`. A rule's `logic` text parses as `<action> IMPLIES (<condition>)`. (S9:18, DS:487)
- F9.8 The code that checks a rule against a step (the guard engine). It must evaluate a step against the circuit of rules for its action, and block when a rule's condition does not hold. (S9:19; behavior stated only via S1:18-19)
- F9.9 The formula language, plus the table's additions and the run-time rules of section 4. (S9:20)
- F9.11 [decided, not built] More v4-file edits (tickets W1-D, W1-P). Source: CV §4 item 6. (DS:489)
- F9.12 [void] "The proof gates of section 8 fail if these changes alter any v4 result." (S9:21)
- F9.13 Section 9 compares designs, not results. A fair v4 comparison needs a v4 rerun on the live DB. Not done. (S9:22, DS:490)

## Gaps

- G2.6 [was VF] Stage 2 output files. S2:27 says "rule files the guard reads" with no file names, formats, keys, hashes or required fields. A previous draft took these from `v4_formats.md` (now deleted): four files (`rule_set.json`, `rule_table_<domain>.json`, `facts.json`, `questions.json`) in `data/v5/<domain>/`. All of that is unsourced. Needs a user or spec decision.
- G2.7 [was VF] Which directory the guard reads rule files from. Unstated.
- G2.10 [was VF] The checks Stage 2 runs on its files (v4 validators are void). No list of checks, error types, or what a problem triggers (stub, drop, exit 6).
- G2.12 [was VF] Naming and id rules for rule files: original tool names in `logic`, global dotted rule ids (`C1.r1`), name suffixes, question ids, quote and hash rules, run-time question model/effort/price. All came from the deleted formats doc.

- G0.1 What a "fault in anything a rule uses" covers, and which of the seven holes (S0:10) a test must show passing through, is in section 7, not here. Another reader owns it.
- G1.1 What the guard does when a pending action has no rule: S1 does not say. DS:139 implies "allowed". Not stated as a rule.
- G1.2 Exact form of the `respond` action's argument (`respond(text)`) and how a rule refers to it. Only the name is given (S1:13).
- G2.1 File names and paths for O, chunks, drafts, tags, log and build summary. S2 names none. 
- G2.2 Whether Stage 1 chunks run in order and each sees O as grown by earlier chunks, or all see the Stage 0 O. S2:23-25 says each call "reads O" and "adds to O". Not stated.
- G2.3 How added O items from two chunks that collide (same name) are merged or refused.
- G2.4 Chunking rule: how the splitter picks chunk boundaries, size, and how it splits sentences. S2:19-21 says only "cuts" and "numbers every sentence".
- G2.5 What the tagger receives and returns exactly (per-tool tag only? a reason?), and how code "checks the label" (S9:10). Sheet 3.6 says a failed check gives "unknown effect". Not in my sections.
- G2.8 What the build log lines and the build summary contain (field names, result values). S2:29-30 names them only.
- G2.9 Backend interface: what a backend receives and returns, how it is chosen, offline mode. S2:45 gives a one-line definition.
- G2.11 Exit codes of the build beyond 6 (decided) and 1 (smoke). Unstated.
- G8.1 Smoke test has "ready-made drafts for the airline and retail policies". Their content and location are not in the spec. The builder must write them.
- G8.2 Unit test list names modules only. S8:19 gives no per-test inputs. Test content belongs to the blind test writers.
- G8.3 How the no-v4-data test's "tripwire" works now that v4 per-domain files are deleted (every read would already fail). Whether it should still run is not stated.
- G8.4 Library domain's data (DB, tools, policy). Not in the spec.
- G9.1 Behavior of the v4 guard engine (rule check against a step, circuit lookup, `ltlf.parse`, `to_aspm`) is called "v4's" (S9:19) but the code is deleted. No remaining source states engine semantics. Whether the rebuild must reimplement it from VF alone, or from another spec, is not stated.
- G9.2 The formula language grammar, the "table" of additions (S9:20) and run-time rules are in section 4. Not read by this reader.
- G9.3 "Live database" source and format at run time. DS places it in 6.7, which this reader does not own.

## Contradictions

- C0.1 S0:8-9 says broken tests block steps and larger faults make the guard use no rules. DS:86 says "anything broken blocks" is not exact: drops fail the run, and exit 6 is decided, not built. S0:2 itself says some decided design is not in the code. Which behavior to build for a dropped rule: fail the build (DS:86) or "guard uses none of the rules" (S0:9)? S1:39-40 supports the build failing.
- C1.1 DS:31 says "fail open" has no defining block. S1:41 defines it. The report is newer; use S1:41.
- C2.1 Tag name: S2:15 says tags are read, update, create or unclear. DS:42 (term list) and DS:139 call the fourth value "unknown effect". Same thing under two names. Not stated which string the tagger returns.
- C2.2 S2:28 says Stage 2 file validators are "carried over from v4". DS:107 says Stage 2 runs v4 validators (`SF.check`). Both void now (v4 deleted); no source describes the checks now (G2.10).
- C2.3 S2:63 names the confirmation rule without an id. DS:499 says the example C1.r6 has 0 key arguments. The example's rule id for the confirmation rule is thus C1.r6 only via DS. Weak.
- C8.1 S8:20-22 and DS:476-478 describe checks tied to v4 (proof gates, validators). DS:479 adds a decided new test suite that S8 omits. S8 is also tagged [F] (full) only for 8.2.
- C8.2 DS:474 says 8.2 says "when each check fails, never that it passes". S8:9-10 says "None of them measures rule quality", a claim not in DS.
- C9.1 S9:19 says the code that checks a rule against a step is v4's, unchanged. DS:488 says "the guard engine is unchanged" is inexact: v5 edited the expression engine (`fact_eval.py`, `expr.py`). S9:20 says only "the formula language is v4's, with additions", which fits DS.
- C9.2 S9:21 says proof gates fail if changes alter any v4 result. DS:489 says more edits (W1-D, W1-P) are decided. Both void now.

## Sheet contradiction block

Each item is one line of DS:"Outline blocks the sources contradict" (DS:494-505). For the user.

- X.1 (0.2) Outline: "anything broken blocks". Sheet: false. Drops let the action through (exit 6 decided, not built, DS:494), and seven model-written holes stay open (CV list 3). Report side: S0:8-10 says broken tests block and some faults still pass (section 7); S1:36-38 states the goal as fail closed. User must pick: dropped rule = build fails (exit 6), as decided.
- X.2 (2.4) Outline: "one airline policy sentence". Sheet: C3.r5 cites three sentences, S22-S24 (DS:495, EX §1). Report side: S2:50 already says three sentences. Sheet and report agree.
- X.3 (4.8) Outline: "no imports". Sheet: `datetime` and `math` are allowed (DS:496). Report side: section 4, not in my files.
- X.4 (6.7) Outline: "if that fails, the DB is empty and every DB read blocks". Sheet: only a missing env package gives the empty DB; other load errors stop the run; reads that test absence are not checked (DS:497). Report side: section 6, not in my files.
- X.5 (4.9) Outline: "every field named exists in O". Sheet: the field check skips several shapes (DEC B5); P12-7 and P12-8 fixes decided, P12-9 held (DS:498). Report side: S2:43-44 says code can check that every name exists in O. This overstates it.
- X.6 (6.6) Outline: "1-2 key arguments". Sheet: code allows 0 to 2, and example C1.r6 has 0 (DS:499). Report side: section 6.
- X.7 (7.1) Outline: "every failure takes the blocking value". Sheet: false (see 7.1 lists) (DS:500). Report side: S0:8 and S1:36-38 lean on this.
- X.8 (7.2) Outline: "unknown tool effect -> the strictest window". Sheet: inexact; and "error at run time -> blocking value" has exceptions (empty window, P12-17, P12-18). "The run fails" is decided, not built (DS:501). Report side: section 7.
- X.9 (7.4) Outline: "the one open door". Sheet: true only as "the one open door code can see"; CV list 3 has seven more (DS:502). Report side: S0:10 says seven faults pass.
- X.10 (7.5) Outline: "the unknown-effect window" as a safeguard. Sheet: it over-blocks only when "yes" allows (DS:503).
- X.11 (9.2) Outline: "the guard engine stays the same". Sheet: v4's expression engine was edited (DEC B1, B5) (DS:504). Report side: S9:18-20 says rule form, checker and formula language are v4's. Sheet lists `% // **`, `min max abs round exists`, non-boolean blocks, None-into-scoped-helper blocks as the edits (DS:488).
- X.12 (term gaps) "fail open", "skip" and "lost chunk" have no defining block in the outline; "floor" is defined only in the full version (6.4) (DS:505). Report side: S1:41 now defines "fail open". "Skip" and "lost chunk" are not defined in S0, S1, S2, S8 or S9.
