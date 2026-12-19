# Edits SHEET: design sheet (2026-12-19)

Package SHEET of `fixes_general.md` section 3. Concretizer: Opus. Implementers: 2 Sonnets, one per group.
Paths: RR = `v5_architechture/rule_building/`, RB = `RR/rebuild/`, PC = `predicate_correctness/`.
Worktree `/home/azureuser/code_projects/.claude/worktrees/session-c-p5`, branch `v5-extract-p5`.
Owned file: `RR/report/design_sheet.md` only.

## Rules for the implementer
1. Both groups edit the same file. So run them one after the other: S1 first, commit, then S2. Never at the same time.
2. Use exact string replace. Each `Old` block below is one full line (or a run of full lines) of the sheet as it is at commit 2f695d3. Line numbers are a guide only.
3. Copy each `New` block exactly. Keep the sheet's list form: one fact per line, `Source:` then the tag at the end.
4. No compile step (md file).
5. Commit only the sheet: `git add v5_architechture/rule_building/report/design_sheet.md && git commit -m "Spec fix SHEET: <group line>"`. Never `git add -A`. If `.git/index.lock` exists, wait 10 s and retry.

## Sources used
- Report wording: `edits_R1.md` (sec_0, sec_8, terms.tex), `edits_R2.md` (sec_3-5), `edits_R3.md` (sec_6-7). All are applied.
- Shared facts F1-F12: `fixes_general.md` section 2. Rulings r3, r4, r12 and U2 (deferred): section 5.
- Contracts after CB/CR fixes: `RB/contracts/build.md` B3, B8, B9, B11a, B13, B16, B17, B19, B22; `splitter.md` B5; `window.md` B50, B50w, B50x; `questions.md` B21, B41; `stage2.md` B9, B10, B18, B19, B31; `fact_eval.md` B19a, B30; `draft.md` B21, B43b.
- Code at 69e288d (last commit under `PC/v5`, checked with `git log -1 -- predicate_correctness/v5`): `build.py`:109-115, 229, 250-276, 283-285, 305-307, 332-344, 398-399, 433; `backends.py`:122; `splitter.py`:72-80; `formula/check.py`:81-96; `questions.py`:185-197 (`quote_ok`); `stage2/__init__.py`:100.
- Commits: fac7e42 (hours_since), e4d725e (null subtype), 267c9c6 (window widen), 83b25f9 (P4-R2), 34cbbc2 (key_arg_resolved), a3d7f59 (reaches several questions), 3b82584 (question part runs its expression), 77c128e (code item value as a bare name), 4aaba14 (splitter colon lead-in).
- Run facts: `RB/session_c/final_report.tex`:23-36, 70-74, 89-160, as copied in `edits_R1.md` A1.

## New tag
Lines this pass checks against code get the tag `[built, 69e288d]`.
Untouched lines keep their old tag. The top note says those date from 179957e (ruling r4).

---

## Group S1: header, term list, sections 0 to 5 (sheet lines 1-312)

### S1.1 Code state line (SA-14, r4, U2)
Old:
```
Code state: commit 179957e. Code paths are under `predicate_correctness/tracker/extract/` unless they start with another folder.
```
New:
```
Code state: most lines date from commit 179957e. At that commit, code paths are under `predicate_correctness/tracker/extract/` unless they start with another folder.
The code is now the package `predicate_correctness/v5/` at commit 69e288d. Lines checked in the 2026-12-19 audit pass say so in their tag and give `PC/v5/` paths.
Note: tags not touched in the 2026-12-19 audit pass date from 179957e and were not rechecked. A full recheck (U2) is deferred.
```

### S1.2 Tag legend: the new tag (r4)
Old:
```
- `[prompt only]`: the model is asked to do it in a prompt. No code stops a mistake. Each says whether the line is in the prompt at 179957e.
```
New:
```
- `[prompt only]`: the model is asked to do it in a prompt. No code stops a mistake. Each says whether the line is in the prompt at 179957e.
- `[built, 69e288d]`: checked in the 2026-12-19 audit pass against the code at 69e288d. The source names the contract row, the code line or the commit.
```

### S1.3 Term list rows (SA-44 glossary, r3, r12, F1, F2, F3, F4, F10)
Source: `RR/report/full/terms.tex` (R1 B5, applied). The block column points to the report glossary, block 10.1, where the outline had no block.
Edit a. Old:
```
| fail open | A fault that lets a step through that a rule meant to block. No outline block defines it; 1.3 should, beside "fail closed". | none (gap) |
```
New:
```
| fail open | A fault that lets through a step that a rule meant to block. | 10.1 (glossary) |
```
Edit b. Old:
```
| stage | One step of the pipeline: Stage 0, tagger, splitter, Stage 1, Stage 2, guard (Stage 3). | 2.1 |
```
New:
```
| stage | One step of the pipeline. There are six: the tagger, Stage 0, the splitter, Stage 1, Stage 2 and the guard (Stage 3). | 2.1 |
```
Edit c. Old:
```
| splitter | Code that cuts the policy into chunks of numbered sentences. | 4.1 |
```
New:
```
| splitter | Code that cuts the policy into chunks and numbers every sentence. It keeps numbered list items. | 4.1 |
```
Edit d. Old:
```
| skip, skip value | An optional code test on a question item. When it is true, the item takes the skip value without asking. No outline block defines it; 7.5 uses it ("bad skips"). | none (gap) |
```
New:
```
| skip, skip value | An optional code test on a question item. When the test is true, the item takes the skip value without asking. | 10.1 (glossary) |
```
Edit e. Old:
```
| exception rule | A looser rule for a subtype that names its parent rule. | 4.7 |
```
New:
```
| exception rule | A looser rule that names its parent rule. It names a subtype too, unless its action is record-free (no argument refers to a type; `respond` counts). | 4.7 |
```
Edit f. Old:
```
| fallback window | The window used when no id is mentioned: the last agent message and the last 2 user turns. | 6.4 |
```
New:
```
| fallback window | The window used when no id matches. Its base is the last agent message and the last 2 user turns. Two cases widen it (6.4). | 6.4 |
```
Edit g. Old:
```
| quote check | A "yes" counts only with a word-for-word quote from the right speaker inside the window. | 6.6 |
```
New:
```
| quote check | A "yes" counts only with a word-for-word quote. The quote must sit inside one message of the right speaker in the window. | 6.6 |
```
Edit h. Old:
```
| lost chunk | A chunk whose draft has a fault tied to no single part. The whole chunk is dropped and its sentences are listed. No outline block defines it; 7.3 has the row. 7.2 (short) has no row for it. | none (gap) |
```
New:
```
| lost chunk | A chunk whose draft has a fault tied to no single part. The whole chunk is dropped and its sentences are listed. The build exits 6. | 10.1 (glossary) |
```
Edit i. Old:
```
| stub rate | Stubbed items over items and subtypes the drafts added, in percent. | 7.6 |
```
New:
```
| stub rate | Stubbed items over the items and subtypes the drafts added, in percent. Above 10%, the build exits 5. | 7.6 |
```
Edit j. Old (three rows):
```
| stand-in | A Claude Sonnet 5.5 subagent that wrote the model's answers into files. | 8.1 |
| fake backend | Code that answers run-time questions with set answers, no model. | 8.1 |
| proof gate | A check that fails if any v4 result row changes. | 8.2 |
```
New (the proof gate row is dropped, ruling r3; a paid gate row is added):
```
| stand-in | A Claude subagent that wrote a model's answers into files. Sonnet stood in for the build model. Haiku answered the run-time questions. | 8.1 |
| fake backend | Code that gives set answers in place of a model. The tests use it. | 8.4 |
| paid gate | Code that refuses network use, paid API clients and reads of v4 per-domain files. Every test run installs it first. | 8.4 |
```

### S1.4 Section 0.1: status line (SA-14, F8)
Old:
```
- Caution for the status line: one real gpt-5-nano judge call did happen once, from a reviewer's snippet through the vendor `TGR._step`, outside the v5 pipeline (938 in, 1828 out tokens). Source: DEC:513. [built]
```
New:
```
- Caution for the status line: one real gpt-5-nano judge call did happen once, from a reviewer's snippet through the vendor `TGR._step`, outside the v5 pipeline (938 in, 1828 out tokens). Source: DEC:513. [built]
- Status: v5 is built from the spec and tested at commit 69e288d. 4782 tests pass, 4 are skipped, 0 fail. Stand-ins answered in four airline runs, and runs 3 and 4 went end to end. Paid calls: 0. A paid run needs a new explicit OK from the user. Source: `RB/session_c/final_report.tex`:23-36 (F8). [built, 69e288d]
```

### S1.5 Section 0.2: drop gate is built (F3)
Old:
```
- "Anything broken blocks" is not exact. What code finds broken at build time becomes a stub or a drop, and a drop fails the run. Source: CD, CR Q13a. [decided, not built: CR Q13a exit 6]
```
New:
```
- "Anything broken blocks" is not exact. What code finds broken at build time becomes a stub or a drop, and a drop fails the build (exit 6). Source: CD, CR Q13a, `contracts/build.md` B13, `PC/v5/build.py`:250-263. [built, 69e288d]
```

### S1.6 Section 3.1: hours_since (SA-09, F5)
Old:
```
- Policy constants (such as 5 passengers or 24 hours) stay literals in expressions; they are not O items. Source: `wiki/method-o-type-tree.md`. [built]
```
New:
```
- Policy constants (such as 5 passengers or 24 hours) stay literals in expressions; they are not O items. Source: `wiki/method-o-type-tree.md`. [built]
- A time window uses the built-in function `hours_since(x)`. It gives the hours from a stored time to `today`, negative when the time is after `today`. The limit stays a literal: `hours_since(x) <= 24`. Source: `contracts/formula.md` B5, T58a, T58b; ruling R1 part 4; commit fac7e42. [built, 69e288d]
```

### S1.7 Section 3.x: tagger pending and abort (SA-06, F3)
Old:
```
- A backend or network error (AnswerPending, StaleAnswer, API error) is not caught. It aborts the build. Source: `tagger.py` docstring. [built]
```
New:
```
- A pending tagger answer (`AnswerPending`, `StaleAnswer`) stops the build with exit 3 and prints `PENDING at tagger`. Pending is not a failure: the build waits for the answer. Source: `contracts/build.md` B8, `PC/v5/build.py`:305. [built, 69e288d]
- Any other backend or network error at the tagger stops the build with exit 2, reason `aborted at tagger`. It never counts as a drop. Source: `contracts/build.md` B9, `PC/v5/build.py`:307. [built, 69e288d]
```

### S1.8 Section 4.1: splitter keeps numbered items (SA-15, F10)
Old:
```
- A list item split across lines must keep its number ("at most\n50" loses "50" today). Source: P12-27. [decided, not built: P12-27, ticket W1-L]
```
New:
```
- A line that starts `1.` or `1)` is a new list item only after a blank line, a heading, a numbered item, a `-`/`*`/`+` item that ends in `.`, `?`, `!` or `:`, or a plain line that ends in `:`. Otherwise it continues the line before. So a split "at most\n50" keeps its 50. Source: P12-27, `contracts/splitter.md` B5 (AR-splitter-1, SC-O5-6), `PC/v5/splitter.py`:72-80, commit 4aaba14. [built, 69e288d]
```

### S1.9 Section 4.2: null exception subtype (SA-01, F1)
Old:
```
- A rule has `id` (local), `action` (any O tool: read, write or respond), `condition`, `sentences`, and optional `description`, `exception_of`, `exception_subtype`. The global id is `<chunk_id>.<local id>`. Source: `draft.py` RULE_REQ/RULE_OPT. [built]
```
New:
```
- A rule has `id` (local), `action` (any O tool: read, write or respond), `condition`, `sentences`, and optional `description`, `exception_of`, `exception_subtype`. The global id is `<chunk_id>.<local id>`. Source: `draft.py` RULE_REQ/RULE_OPT. [built]
- `exception_of` and `exception_subtype` are both set or both null, with one case: on a record-free action, `exception_subtype` is null while `exception_of` is set. A record-free action is a tool of O with no argument that refers to a type; `respond` counts. Source: `ar_rulings_part4.md` R2, R7a; `contracts/draft.md` B21; commit e4d725e. [built, 69e288d]
```

### S1.10 Section 4.5: function list gets hours_since; bare names (SA-09, F5; SA-18 per 77c128e)
Note: `fixes_general.md` says an int-valued code item can be a condition name. Code says otherwise (R2 note, commit 77c128e). A number or text value is allowed only where a code item is read by name inside another expression. A condition name still needs True or False. The text below follows code.
Old:
```
- Functions with argument counts: `db` 2; `db_all` 1; `shown` 2; `shown_all` 1; `events` 0-1 plus keywords `tool`, `ok`; `date` 1; `len` 1; `sum` 1; `any` 1; `all` 1; `min` 1-2; `max` 1-2; `abs` 1; `round` 1-2; `exists` 1. O helpers take exactly their number of arguments. Source: PROMPT. [built]
```
New:
```
- Functions with argument counts: `db` 2; `db_all` 1; `shown` 2; `shown_all` 1; `events` 0-1 plus keywords `tool`, `ok`; `date` 1; `hours_since` 1; `len` 1; `sum` 1; `any` 1; `all` 1; `min` 1-2; `max` 1-2; `abs` 1; `round` 1-2; `exists` 1. O helpers take exactly their number of arguments. Source: `contracts/formula.md` B5; `PC/v5/formula/check.py`:81-96; commit fac7e42 (hours_since). [built, 69e288d]
- `date()` does not read the stored form with a `T` (it gives None). `hours_since` reads `YYYY-MM-DD`, `YYYY-MM-DD HH:MM:SS` and `YYYY-MM-DDTHH:MM:SS`. A bad value, or `today` None, gives the blocking value. Source: `contracts/formula.md` T58a, T58b; `PC/v5/formula/check.py`:86-87. [built, 69e288d]
- A bare O name inside an expression reads that item's value. Read this way, a code item's value may be a number or a text, not only True or False. A name in a rule's condition is different: its value must be True or False. Source: commit 77c128e; `contracts/fact_eval.md` B30. [built, 69e288d]
```

### S1.11 Section 4.7: exception subtype and fold (SA-01, F1)
Old (two lines):
```
- An exception rule names its parent (`exception_of`: a local id earlier in the draft or a global id of earlier rules) and its subtype (`exception_subtype`). Source: PROMPT line 30. [built]
- Stage 2 rewrites the parent to `parent_cond OR (exception_subtype AND exception_cond)`. The exception condition may be TRUE. Source: `draft.py` docstring, `stage2_rules.apply_exceptions`. [built]
```
New:
```
- An exception rule names its parent (`exception_of`: a local id earlier in the draft or a global id of earlier rules) and its subtype (`exception_subtype`). The subtype is null only on a record-free action (4.2). Reason: such an action names no record, so a subtype could never match one. Source: PROMPT line 30; `ar_rulings_part4.md` R2, R7a; `contracts/draft.md` B21; commit e4d725e. [built, 69e288d]
- With a subtype, Stage 2 rewrites the parent to `(parent_cond) OR (exception_subtype AND (exception_cond))`. The exception condition may be TRUE. Source: `contracts/stage2.md` B10. [built, 69e288d]
- With a null subtype, Stage 2 rewrites the parent to `(parent_cond) OR (exception_cond)`. A null subtype on an action that is not record-free fails the check: the exception is dropped and the parent stays in force. Two exceptions on one parent nest left to right. Source: `contracts/stage2.md` B9, B10; commit e4d725e. [built, 69e288d]
```

### S1.12 Section 4.x: Stage 1 abort and pending (SA-06, F3)
Old (two lines):
```
- A backend error aborts the run (status "aborted at ..."); it is not a drop. Source: `stage1.py` docstring, DEC:237. [built]
- An empty or whitespace-only stand-in answer counts as not written yet (today the chunk is dropped and the run can exit 0 with 0 rules). Source: P12-2. [decided, not built: P12-2, ticket W1-G]
```
New:
```
- A backend error in Stage 1 stops the build with exit 2 (status `aborted at <chunk>`). It is not a drop. Source: DEC:237; `contracts/build.md` B9; `PC/v5/build.py`:338-344. [built, 69e288d]
- A pending Stage 1 answer stops the build with exit 3 (status `pending at <chunk>`). It is not an abort. Source: `contracts/build.md` B8; `PC/v5/build.py`:332-337. [built, 69e288d]
- An empty or whitespace-only file answer counts as not written yet. So the build is pending (exit 3). Source: P12-2; `PC/v5/backends.py`:122; `contracts/build.md` B8. [built, 69e288d]
```

### S1.13 Section 5.1: a code part that reaches a question (SA-13, F7)
Old:
```
- A code part with one ask site gets a question id. It lands together with the P12-6 fix and W1-K item 3. Until then a skip part with source "question" stays refused. Source: P12-32, CV §4 item 1. [decided, not built: P12-32, ticket W1-J item 1]
```
New:
```
- A code item or subtype can reach one question item `q`. Its part then has the source `question`. It still runs its own expression. Inside it, the name `q` reads the answer: yes is True, no is False. Source: P12-32; `contracts/stage2.md` B19, B31; `contracts/fact_eval.md` B19a; commit 3b82584. [built, 69e288d]
- An unclear answer blocks such a fact, even when `q` lets an unclear answer through. Reason: only the facts of `q` itself carry that permission. Source: `contracts/fact_eval.md` B19a; commit 3b82584. [built, 69e288d]
- A part that reaches two or more question items, or two parts that each reach one, make the fact a stub with reason `reaches several questions`. Source: `contracts/stage2.md` B19 (AR-C2-R2); `PC/v5/stage2/__init__.py`:100; commit a3d7f59. [built, 69e288d]
```

### Group S1 done check
Run in `RR/report/`:
- `grep -n "aborts the build\|loses \"50\" today\|none (gap)\|proof gate |" design_sheet.md` prints nothing.
- `grep -c "built, 69e288d" design_sheet.md` is at least 20.
- `grep -n "hours_since" design_sheet.md` hits 3.1 and 4.5. `grep -n "record-free" design_sheet.md` hits the term list, 4.2 and 4.7.
- `grep -n "were not rechecked" design_sheet.md` hits once, near the top.
- `grep -n "reaches several questions" design_sheet.md` hits 5.1.

---

## Group S2: sections 6 to the end (sheet lines 313-505)

### S2.1 Section 6.3: saved window type (SA-02, F2)
Old:
```
- K2 was asked at check 11. Only the window's type is saved (`generic_v5`). If the report shows window text, label it rebuilt from the rule. Source: EX §7, CR Q23 check. [built]
```
New:
```
- K2 was asked at check 11 (run 2c, at 179957e). That run saved only the window's type (`generic_v5`). If the report shows that window text, label it rebuilt from the rule. Source: EX §7, CR Q23 check. [built]
- At 69e288d each asked question is logged in `checks.jsonl` with the window of each call, `window_kind` (mention, fallback or empty) and `window_type`. `window_type` is `generic_v5`, `wide_chat` or `wide_agent`. Source: `contracts/questions.md` B41; `contracts/guard.md` CheckResult `questions`; commit 267c9c6. [built, 69e288d]
```

### S2.2 Section 6.4-6.5: bare key_args name (SA-35)
Old:
```
- A bad `key_args` makes the item a stub. It is not defaulted to [], since one answer reused for all calls would fail open. Source: CD, DEC:234. [built]
```
New:
```
- A bad `key_args` makes the item a stub. It is not defaulted to [], since one answer reused for all calls would fail open. Source: CD, DEC:234. [built]
- A `key_args` entry that is not an item name (such as `order_id`) is looked up among the call arguments of the actions whose rules in this draft name the question. Exactly one match: the entry becomes that call-argument item, and code logs a `key_arg_resolved` warning. Else the entry stays, and the question-text check stubs the item. Source: `contracts/draft.md` B43b (AR-P4-R8); commit 34cbbc2. [built, 69e288d]
```

### S2.3 Section 6.4-6.5: the three fallback cases (SA-02, F2; M1)
Old:
```
- Step 6, fallback: no mention gives the last agent message and the last 2 user turns, with no retry window. Source: CW2 step 7, `window.py`. [built]
```
New:
```
- Step 6, fallback: no mention gives the fallback window, with no retry window. It has three cases. It takes its messages from all user and agent messages after the floor, not only the last 8. Source: CW2 step 7; `contracts/window.md` B50, B50w; commit 267c9c6. [built, 69e288d]
- Base case: the last agent message and the last 2 user messages after the floor. `window_type` `generic_v5`. Source: `contracts/window.md` B50. [built, 69e288d]
- Wide chat: no mention, and the pending call is a write with no argument that refers to a type (today: transfer). The window is the base messages plus earlier user and agent messages after the floor, newest first. `window_type` `wide_chat`. Source: `contracts/window.md` B50w; `ar_rulings_part4.md` R4 (W2); commits 267c9c6, 83b25f9 (P4-R2). [built, 69e288d]
- Wide agent: the question quotes the agent. The first window and the retry window each get the agent messages after the floor added, newest first. This holds on mention and fallback windows. Never for a reply step, never on top of wide chat. `window_type` `wide_agent`. Source: `contracts/window.md` B50x; `contracts/questions.md` B41; `ar_rulings_part4.md` R4 (W1); commit 267c9c6. [built, 69e288d]
- Both wide cases stop at the first message that does not fit under a cap of 12,000 characters of added text. The base messages are always kept and do not count toward the cap. Source: `contracts/window.md` constants (`WIDE_CHARS`), B50w, B50x. [built, 69e288d]
- No window holds a tool call or a tool output, in any case. Tool output in question windows is deferred (user decision M1). Source: `contracts/window.md` B50; `ar_rulings_part4.md`:412-415 (M1). [built, 69e288d]
- A mention window that is not widened is logged as `generic_v5`. A question that quotes the user, or either speaker, is never widened. Source: `contracts/questions.md` B41; `contracts/window.md` B50x. [built, 69e288d]
```

### S2.4 Section 6.6: quote check on one message (SA-07, F4)
Old:
```
- A "yes" counts only when its quote is in one message of `quote_speaker` inside the window (v4's whole-span check runs first). A wrong speaker is a failed quote, so unresolved. Speakers: user, agent, either. Source: `runtime_v5.py` docstring. [built]
```
New:
```
- A "yes" counts only when its quote is word for word inside one message of `quote_speaker`, in the window that call read. Code checks only that one message. No check over the whole window runs first. A wrong speaker is a failed quote, so unresolved. Speakers: user, agent, either. In a widened window the quote may come from an added message. Source: ruling U5; `contracts/questions.md` B21; `PC/v5/questions.py`:185-197 (`quote_ok`). [built, 69e288d]
```
Note: the three lines after it (P12-25, P12-33, P12-53) look built in `quote_ok` too. They are not flipped here (ruling r4: only facts this pass touches). They are U2 candidates.

### S2.5 Section 7.1 headers (SA-14)
Edit a. Old:
```
7.1 What code guarantees at 179957e (each takes the blocking value, stops the build, or fails the run)
```
New:
```
7.1 What code guarantees (each takes the blocking value, stops the build, or fails the build; each line's tag says which commit it holds at)
```
Edit b. Old:
```
7.1 What does not take the blocking value at 179957e
```
New:
```
7.1 What does not take the blocking value (each line's tag says which commit it holds at)
```

### S2.6 Section 7.1 guarantees: exits 2, 3, 5, 6 (SA-06, F3)
Edit a. Old:
```
- A backend or network error aborts the build or the Stage 1 run. Source: `tagger.py`, `stage1.py`. [built]
```
New:
```
- A backend or network error stops the build with exit 2. It never counts as a drop and never reaches the gates. Source: `contracts/build.md` B9; `PC/v5/build.py`:307, 338-344. [built, 69e288d]
- A file answer that is missing, blank or stale stops the build with exit 3. The build is pending: it waits for the answer. It is not an abort. Source: `contracts/build.md` B8; `PC/v5/build.py`:305, 332-337. [built, 69e288d]
```
Edit b. Old:
```
- Stub rate above 10% fails the run (exit 5). Source: `scripts/v5_standin.py`. [built]
```
New:
```
- Stub rate above the limit (default 10%) fails the build (exit 5). Source: `contracts/build.md` B17; `PC/v5/build.py`:264-266. [built, 69e288d]
```
Edit c. Old:
```
- Any dropped rule, lost sentence, status not "complete", or 0 rules fails the run (exit 6). Source: CR Q13a-b. [decided, not built: CR Q13, ticket W2-D]
```
New:
```
- Any dropped rule, lost chunk, Stage 1 status not "complete", or 0 rules fails the build (exit 6). Source: CR Q13a-b; `contracts/build.md` B13; `PC/v5/build.py`:254-263. [built, 69e288d]
```

### S2.7 Section 7.1 does-not-block: lost chunk (SA-08, F3)
Old:
```
- A lost chunk: its sentences give no rules; status "incomplete", sentences listed; exit 0 today. Source: P12-2, DEC:236. [built]
```
New:
```
- A lost chunk: its sentences give no rules; status "incomplete", sentences listed under `lost_sentences`. The build exits 6, so a person sees it. Source: P12-2, DEC:236; `contracts/build.md` B13, B16; `PC/v5/build.py`:256-257. [built, 69e288d]
```

### S2.8 Section 7.1 open holes: the drop gate line (F3)
Old:
```
- Plus: a dropped rule leaves its action unchecked. The drop gate makes a person see it. Source: CV list 3 "Not in this list". [decided, not built: CR Q13a exit 6]
```
New:
```
- Plus: a dropped rule leaves its action unchecked. The drop gate (exit 6) makes a person see it. Source: CV list 3 "Not in this list"; `contracts/build.md` B13. [built, 69e288d]
```

### S2.9 Section 7.2: the build fails (F3)
Old:
```
- ... and the run fails. Source: CR Q13a. [decided, not built: CR Q13a exit 6, ticket W2-D]
```
New:
```
- ... and the build fails (exit 6). Source: CR Q13a; `contracts/build.md` B13. [built, 69e288d]
```

### S2.10 Section 7.3: Stage 2 stub causes and row 8 (SA-13, F7, F3)
Edit a. Old:
```
- Row 4. Broken item or subtype (failed checker, failed field check, `{placeholder}` in question text) -> stub. Source: DEC:234-236, DEC B5. [built]
```
New:
```
- Row 4. Broken item or subtype (failed checker, failed field check, `{placeholder}` in question text) -> stub. Source: DEC:234-236, DEC B5. [built]
- Row 4a. Stage 2 can also make a stub. Causes and reason texts: the fact reaches a Stage 1 stub (`reaches broken <name>`); its skip reaches a question item (`skip reads a question`); one part reaches two or more question items, or two parts each reach one (`reaches several questions`); a field or subtype cannot be tied to exactly one record of the rule's call (`unbound name`); a condition name is not an O item or subtype (`unknown name`); a cleared skip kept a value equal to the blocking value (`kept skip value is blocking`); the fact reaches a Stage 2 stub (`reaches stub <name>`). Source: `contracts/stage2.md` B18, B19, B32-B39; `PC/v5/stage2/__init__.py`:81-120; commit a3d7f59. [built, 69e288d]
```
Edit b. Old:
```
- Row 8, design: the run then fails (exit 6). CD's "run continues" is replaced. Source: CR Q13b. [decided, not built: CR Q13b, ticket W2-D]
```
New:
```
- Row 8, design: the build then fails (exit 6). CD's "run continues" is replaced. Source: CR Q13b; `contracts/build.md` B16. [built, 69e288d]
```

### S2.11 Section 7.4: drops fail the build (SA-08, F3)
Old (two lines):
```
- A dropped rule leaves its action unchecked by that rule. So every drop is listed and fails the run. Source: CR Q13a, PL §4. [decided, not built: CR Q13a exit 6]
- At 179957e drops are listed in summary.json but the run exits 0. Source: `scripts/v5_standin.py`, P12-37. [built]
```
New:
```
- A dropped rule leaves its action unchecked by that rule. So every drop is listed and fails the build (exit 6). Source: CR Q13a, PL §4; `contracts/build.md` B13; `PC/v5/build.py`:254-255. [built, 69e288d]
- The old rule (drops listed, run continues) is gone. Source: P12-37; `contracts/build.md` B16. [built, 69e288d]
```

### S2.12 Section 7.6: the exit table and gate lines (SA-06, F3)
Edit a. Old:
```
- Stub rate = stubbed items / (items + subtypes the drafts added), in percent, rounded to 0.1 before the compare. Source: `scripts/v5_standin.py` `run`. [built]
- Above `--max-stub-rate` (default 10) the driver exits 5 and prints `STUB RATE x% above limit y%`. The files are still written; summary.json has `failed: true`. Exactly 10% passes (the test is `>`). Source: `scripts/v5_standin.py`. [built]
- The gate must not round before the compare (today 21 of 209 = 10.05% shows 10.0 and passes), and `--max-stub-rate nan` must not turn the gate off. Source: P12-48. [decided, not built: P12-48, ticket W1-N]
- `failed` must be true when the exit code is 1 (today exit 1 with validator problems says `failed: false`). Source: P12-36. [decided, not built: P12-36, ticket W1-N]
```
New:
```
- Exit codes of the build: 0 no gate fires (only then the build writes `compiled/build_ok.json`, as its last step); 1 `stage2.check` or `ontology.validate` finds a problem; 2 the build stops early (bad arguments, `TAU_BENCH_DIR` not set, an env that fails to load, an out folder that is not a build folder, a bad tags file, a backend or network error, a refused paid call, an internal error); 3 a file answer is missing, blank or stale (pending); 5 stub rate above the limit; 6 a dropped rule, a lost chunk, Stage 1 status not "complete", or 0 rules. Exits 2 and 3 never reach the gates, so they never combine with 1, 5 or 6. Source: `contracts/build.md` exit table, B1, B8-B13; `PC/v5/build.py`:250-345; report `sec_7.tex` block 7.6. [built, 69e288d]
- Stub rate = stubbed items / (items + subtypes the drafts added), in percent. The gate compares the exact value, never a rounded one. Source: P12-48; `contracts/build.md` B17; `PC/v5/build.py`:229, 264. [built, 69e288d]
- Above `--max-stub-rate` (default 10) the build exits 5 and prints `STUB RATE x% above limit y%`. The files are still written; summary.json has `failed: true`. Exactly 10% passes (the test is `>`). Source: `contracts/build.md` B17; `PC/v5/build.py`:264, 422. [built, 69e288d]
- A `--max-stub-rate` that is not a finite number (`nan`, `inf`, `abc`), or is negative, is refused at argument parsing with exit 2. It never turns the gate off. Source: P12-48; `contracts/build.md` B19; `PC/v5/build.py`:433. [built, 69e288d]
- `failed` is true for exit 1, 2, 5 and 6. `pending` is true for exit 3 only. Source: P12-36; `contracts/build.md` B22; `PC/v5/build.py`:398-399. [built, 69e288d]
```
Edit b. Old (three lines):
```
- Exit 6 on any dropped rule, any lost sentence, a rule-drop count above 0, status not "complete", or 0 rules. Files are still written. Source: CR Q13a-b, "Actions: code". [decided, not built: CR Q13d, ticket W2-D]
- `failed` matches the exit code. summary.json lists `exit_code` and every reason. 6 wins over 5, 5 over 1. Source: CR "Actions: code". [decided, not built: CR Q13d, ticket W2-D]
- Old summary.json and compiled/ are deleted at run start. Source: CR "Actions: code" (F2). [decided, not built: CR Q13d, ticket W2-D]
```
New:
```
- Exit 6 on any dropped rule, any lost chunk, Stage 1 status not "complete", or 0 rules. Files are still written. Source: CR Q13a-b; `contracts/build.md` B13; `PC/v5/build.py`:254-263. [built, 69e288d]
- summary.json lists `exit_code` and the reason of every fired gate. 6 wins over 5, 5 over 1. Source: `contracts/build.md` B22; `PC/v5/build.py`:262-270. [built, 69e288d]
- Old summary.json and every file under compiled/ are deleted at build start. Three exit-2 cases are found before that delete and write no file: bad arguments, `TAU_BENCH_DIR` not set, an out folder that is not a build folder. So the old files stay, an old pass included. Source: `contracts/build.md` B3, B11a; `PC/v5/build.py`:109-115, 283-285. [built, 69e288d]
```

### S2.13 Section 8: replace the whole section (SA-03, SA-04, SA-05, SA-14, SA-46; F8, F9, r3)
Old: every line from `## 8. What has run` up to, not including, `## 9. Against v4`. That is blocks 8.1 and 8.2 (12 lines at 2f695d3). It holds the stale "no real model / no numbers" lines, the proof-gate line, the smoke-run line and the old test paths.
New:
```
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

```
Writer check for S2.13: every number above must match `edits_R1.md` A1 (block 8.1 to 8.6). If the implementer finds a mismatch with `final_report.tex`, `final_report.tex` wins and the mismatch is reported.

### S2.14 Section 9: proof gate sentences (SA-46, r3)
Edit a. Old (end of the line):
```
a None record into a scoped helper blocks. Proof gates showed no v4 row change. Source: DEC B1 (line 455), B5 (line 475), PL §5. [built]
```
New:
```
a None record into a scoped helper blocks. Source: DEC B1 (line 455), B5 (line 475), PL §5. [built]
```
Edit b. Old:
```
- More v4-file edits are decided (W1-D, W1-P); proof gates run after them. Source: CV §4 item 6. [decided, not built: CV §4 item 6, tickets W1-D, W1-P]
```
New:
```
- More v4-file edits are decided (W1-D, W1-P). Source: CV §4 item 6. [decided, not built: CV §4 item 6, tickets W1-D, W1-P]
- The v4 proof gates are void, because v4 is deleted. Source: ruling r3. [built, 69e288d]
```

### S2.15 Outline blocks the sources contradict (F3, SA-44)
Edit a. Old:
```
- 0.2 "anything broken blocks": false. Drops let the action through (exit 6 decided, not built), and seven model-written holes stay open (CV list 3).
```
New:
```
- 0.2 "anything broken blocks": false. Drops let the action through (the build then exits 6), and seven model-written holes stay open (CV list 3).
```
Edit b. Old:
```
- 7.2 "unknown tool effect -> the strictest window": inexact; and "error at run time -> blocking value" has exceptions (empty window, P12-17, P12-18). "The run fails" is decided, not built.
```
New:
```
- 7.2 "unknown tool effect -> the strictest window": inexact; and "error at run time -> blocking value" has exceptions (empty window, P12-17, P12-18). "The run fails" is built: the build exits 6 (`contracts/build.md` B13).
```
Edit c. Old:
```
- Term gaps: "fail open", "skip" and "lost chunk" have no defining block; "floor" is defined only in the full version (6.4).
```
New:
```
- Term gaps: closed. The report glossary (`full/terms.tex`, block 10.1) defines "fail open", "skip", "lost chunk" and "floor" (ruling r12).
```

### Group S2 done check
Run in `RR/report/`:
- `grep -n "whole-span check runs first\|exit 0 today\|aborts the build\|loses its number\|exits 0\|Proof gates fail\|scripts/v5_smoke.py\|No numbers from the stand-in" design_sheet.md` prints nothing.
- `grep -n "hours_since\|wide_chat\|S47" design_sheet.md` hits each.
- `grep -n "wide_agent\|12,000\|key_arg_resolved\|R10\|M2 = a\|4782" design_sheet.md` hits each.
- `grep -n "^## 8\.\|^8\.[1-5]" design_sheet.md` shows the heading and 8.1 to 8.5. `grep -n "^## 9\. Against v4" design_sheet.md` still hits once.
- `grep -c "at 179957e (each\|value at 179957e" design_sheet.md` is 0.
- Same value as the report: exit codes match `full/sec_7.tex` block 7.6; run numbers match `full/sec_8.tex`; window cases match `full/sec_6.tex` table "The three window cases".

## Whole-file done check (after S2)
- `grep -n "whole-span check runs first\|exit 0 today\|aborts the build\|loses its number" design_sheet.md` is empty.
- `grep -n "hours_since\|wide_chat\|S47" design_sheet.md` hits.

## Not changed here, for the lead
- SA-10 (skip, F11), SA-12 (`events()` names, F6), SA-16 (several calls per message, F12) are not SHEET issues in `fixes_general.md`. Sheet lines 276, 404, 411 still state the old skip and `events()` facts at 179957e. They are dated by the top note. A U2 recheck should take them.
- Sheet lines on quote checks P12-25, P12-33, P12-53 and stub rate test P12-72 look built at 69e288d. Not flipped (ruling r4). U2 candidates.
- Many other `[decided, not built]` lines likely became built in Session C. Not checked (U2 deferred).
- `fixes_general.md` F2 says W1 adds "all agent messages". The contract and the report (R3 A5) say agent messages after the floor, under the 12,000 cap. The sheet follows the contract.

## No-source list
None.

## Amendment rows
None. SHEET edits no contract.
