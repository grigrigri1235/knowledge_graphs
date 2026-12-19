# Spec audit: general fixes (2026-12-19)

Input: `summary.md` (59 issues: 12 high, 26 med, 21 low). This file gives the fix direction per package. It does not give the exact edits.
Flow: this file → one Opus concretizer per package writes `spec_audit/edits_<pkg>.md` (exact old text, new text, source) → Sonnet implementers apply it.
Paths: RR = `v5_architechture/rule_building/`, RB = `RR/rebuild/`, PC = `predicate_correctness/`. Worktree `/home/azureuser/code_projects/.claude/worktrees/session-c-p5`, branch `v5-extract-p5`.

## 1. Rules for every package

1. **Text only.** No package edits code under `PC/v5/` or tests. The one new code file is the check script in package ENV.
2. **Truth order when sources disagree.**
   1. User decisions: M1 defer, M2 (a) (`RB/session_c/ar_rulings_part4.md` end), void proof gates and the $0 rule (`RR/rebuild_plan.md`).
   2. Rulings: `RB/session_c/ar_rulings_*.md`, `RB/seam_decisions.md`, `RB/amendments.md`.
   3. Code at HEAD (4782 tests pass). It decides what is built. A contract narrower or older than code is the wrong side.
   4. Old spec text. It loses to all three above.
   - `rebuild_plan.md` puts the report first. That order was for building from the spec. This pass runs the other way: the spec is brought up to the decisions and the build.
3. **Every edit cites its source**: a ruling id, a user decision, or a commit sha. An edit with no source is not made. It goes on a "no source" list in the package report, for the lead.
4. **Proof gates are void.** Do not add gate content. Do not list them as gaps (see ruling r3 in section 5).
5. **Model-caused holes.** The report states them as limits. The only fix place is the Stage 1 prompt. No text may promise a code default. Prompt s1-6 stays (M2 a).
6. **Run facts come from `RB/session_c/final_report.tex` only** (lines 25-36, 125-160). Copy numbers from there, not from this file.
7. **Contract row ids are stable.** Tests quote them. Never renumber. New rows get a suffix (`B24a`).
8. **Amendments.** Only package LOG writes `RB/amendments.md`. Each other concretizer ends its edits file with a block `## Amendment rows` (id, file, row, one-line change, source). LOG copies them in.
9. **Writing style** (`~/.claude/CLAUDE.md`): one idea per sentence, point first, plain words, flat tone. Mark a guess. Name a gap as "not known".
10. **Git.** Commit only your owned files by name. Never `git add -A`. If `.git/index.lock` exists, wait 10 s and retry. Message: `Spec fix <PKG>: <one line>`.
11. **LaTeX.** Implementers test-compile into their own folder: `cd RR/report && pdflatex -output-directory=/tmp/specfix_<pkg> report_full.tex`. Nobody writes `report_full.pdf` before the final step.
12. **Size.** Each agent stays under 100k tokens. Read named lines, not whole files. Open a `D*/R*` findings file only for the rows of your package.

## 2. Shared facts (all packages say the same thing)

Each row has one truth pointer. The concretizer reads the pointer and writes the exact wording. Packages R2, R3, SHEET and FMT must use the same wording for the same fact.

| # | fact after the fix | truth pointer | issues |
|---|---|---|---|
| F1 | `exception_subtype` may be null when `exception_of` is set, only for a record-free action (no arg with `refers_to`; `respond` counts). Fold is then `(parent) OR (exc)`. With a subtype the fold is `subtype AND ...` as before. | part 4 rulings R2, R7a (`ar_rulings_part4.md`:37-41); `contracts/draft.md` B21; `stage2.md` B9, B10 | SA-01, 30 |
| F2 | The fallback window has three cases. Base: last agent message + last 2 user turns. W2: a record-free write gets every message after the floor, newest first, under the 12,000-char cap. W1 widen: a question that quotes the agent gets all agent messages, on first and retry windows. `window_type` saved: the base value plus `wide_chat`, `wide_agent`. No tool output in any window (M1). | `contracts/window.md` B50, B50w, B50x, constants; `questions.md` B41; commit 83b25f9 (P4-R2) | SA-02, 19 |
| F3 | Build exits: the full table, with 2 (bad args, env missing, checked before `compiled/` is cleared), 3 (answer pending), 6 (lost chunk). AnswerPending exits 3. It does not "abort". | `contracts/build.md` exit table after package CB fixes it; code 69e288d | SA-06, 08, 17 |
| F4 | The quote check is exact and looks at one message. No whole-span check runs first. | ruling U5 (D6 findings) | SA-07 |
| F5 | `hours_since(x)` is a built-in function. | `contracts/formula.md` B5, T58a/b; ruling R1 part 4 | SA-09 |
| F6 | `events()` names. A name that is not an O action is caught at build. The item becomes a stub. A name that is an O action but the wrong one is not caught. The list is then about the wrong tool. | `PC/v5/formula/check.py`:326-334; prompt P8, P11 item 4 | SA-12 |
| F7 | Question parts are one merged rule set (base + R2 + R6 + R12). Stub causes include "part reaches several questions". A code part runs its own expression with q. It is not "read from the database". | `contracts/stage2.md` B16/B19/B31/B54; `fact_eval.md` B19-B30 | SA-13, 50 |
| F8 | Status: built from the spec and tested. HEAD sha, test count, stand-in runs 1-4, paid calls 0. Stand-ins answered, not the paid models. A paid run needs a new explicit OK. | `final_report.tex`:25-36, 125-160 | SA-03, 14, 45 |
| F9 | Known limits, named in the report: two-action sentences (S47, M2 a); run-to-run variance (R10); 4#8 confirm question; M1 deferred. | `final_report.tex` section 6; `ar_rulings_part4.md`:412-415 | SA-04, 05 |
| F10 | The splitter keeps numbered list items. | `contracts/splitter.md` B5 (AR-splitter-1, SC-O5-6) | SA-15 |
| F11 | Skip: what the code accepts and what prompt s1-6 P2 asks (a boolean name of O, never a question item, directly or through a code item). State both. | `contracts/draft.md`, `draft_checks.md` skip rows; `PC/v5/stage1/prompt.py` P2 | SA-10 |
| F12 | Guard loop on a message with several calls: cap per message, replies for skipped calls, `unknown_tool`, empty assistant message is a reply step, step limit counts calls. | `contracts/guard.md` B24, B27 after package CR; `plan_multicall.md` D1-D6 | SA-16, 29 |

## 3. Packages

Nine packages. No file is in two. Files not listed are not edited.

| pkg | owned files | issues | Sonnets |
|---|---|---|---|
| R1 report front + results | `RR/report/report_full.tex`, `full/sec_0.tex`, `sec_1.tex`, `sec_2.tex`, `sec_8.tex`, `sec_9.tex`, `fig/pipeline.tex`, new `full/terms.tex` | SA-03, 04, 05, 14 (sec_0), 42, 44 (glossary), 46 (report), 47 (sec_8), 59 (sec_1) | 2 |
| R2 report build side | `full/sec_3.tex`, `sec_4.tex`, `sec_5.tex`, `fig/oslice.tex` | SA-01 (report), 09 (report), 10, 11, 12, 13 (report), 18 (report), 35 (report), 41, 43 | 3 |
| R3 report run side | `full/sec_6.tex`, `sec_7.tex`, `fig/window.tex`, `fig/runtime.tex` | SA-02 (report), 06 (report), 16, 44 (rest), 45, 47 (sec_7), 48 | 2 |
| SHEET | `RR/report/design_sheet.md` | SA-56; sheet parts of SA-01, 02, 04, 05, 06, 07, 08, 09, 13, 14, 15, 35, 46 | 2 |
| FMT formats | `RR/specs/O_format.md`, `RR/specs/draft_format.md` | SA-01 (format), 20, 37, 38 | 1 |
| CB contracts, build side | `RB/contracts/`: `build.md`, `envload.md`, `stage1.md`, `stage2.md`, `draft.md`, `draft_checks.md`, `ontology.md`, `stage0.md`, `tagger.md` | SA-17, 30, 32, 33, 34, 35, 36, 50 (stage2), 51, 52 (stage0, tagger), 55 | 3 |
| CR contracts, run side | `RB/contracts/`: `formula.md`, `fact_eval.md`, `helpers.md`, `window.md`, `questions.md`, `guard.md`, `replay.md`, `paid_gate.md` | SA-18, 19, 25 (formula.md), 26, 27, 28, 29, 31, 39, 49, 50 (fact_eval), 52 (questions, formula) | 3 |
| LOG | `RB/amendments.md`, `RB/seam_decisions.md`, `RB/disputes.md`, `RB/module_map.md`, `RB/session_c/ar_rulings_c2.md` | SA-23, 24, 25 (seam), 32 (S54 note), 40, 54, 58 | 1 |
| ENV | `RB/session_c/brief_fix.md`, new `PC/scripts/contract_drift.sh`, `RB/contracts.md`, `RB/interfaces_digest.md`, new `RB/contracts/README.md` | SA-21, 22, 53 (legend only), 57 | 1 |

Not edited by anyone: `contracts/backends.md`, `conversation.md`, `splitter.md`, `state.md` (no issue), `RR/rebuild_plan.md`, `PC/v5/**`.

### R1. Report front + results
- **Fix direction.**
  - `sec_8` is rewritten from `final_report.tex` (F8). It says what ran: the from-spec rebuild, the test count, stand-in runs 1-4, paid calls 0. The check-kinds table lists only checks that exist at HEAD.
  - `sec_8` gets a "Known limits" part (F9). The S47 two-action limit comes first, in a box, with the run 3 and run 4 cases and "user decision M2 = a: left as is". Then R10 variance: about 3 of 25 rules move between runs, a paid build is one shot per chunk, and 25 → 22 is not shown as a fix effect.
  - `sec_0` status line: built and run, with the HEAD sha. Drop "179957e" and "not yet in the code".
  - Proof gates: see ruling r3. Remove the `sec_8` row and the `sec_9` sentence. Add one line in `sec_8`.
  - `sec_2` 2.2: replace the 20-line paragraph with a per-stage table. Fix "six stages" against "four stages are numbered" so one count is stated and explained.
  - Drop stale `% CHECK ... drop gate` comments in `sec_8`.
  - New `full/terms.tex`: a short glossary. Source: the sheet "Term list" (lines 24-75), read-only. Add its `\input` to `report_full.tex`.
- **Readability aims.** Run table (one row per run 1-4 and part 3: prompt version, build exit, rules, stubs, replay errors, false blocks, wrong allows). Acceptance table (3 conditions, status). Limits box. Stage table in 2.2 (stage, input, output, who writes it). Optional small diagram in `sec_1`: "before action A, condition C must hold". Glossary as a two-column table.
- **Done check.** `grep -n "179957e\|not yet in the code\|Proof gates\|in the test" sec_0.tex sec_8.tex sec_9.tex` is empty. `grep -n "S47" sec_8.tex` hits. Every number in `sec_8` matches `final_report.tex`. Test compile is clean.

### R2. Report build side
- **Fix direction.**
  - F1 in `sec_4` (:88, :328) and `sec_5` (:66): null subtype for a record-free action, and the second fold form.
  - F5: add `hours_since` to the function table in `sec_4` and the language list in `sec_3`.
  - F11: fix the skip sentence in `sec_4`:51-56.
  - Prompt rules of s1-6 missing from `sec_4` (SA-11): no NOT before a question item; `not q` never inside a code item; the `log_event` item for "tool was called"; `date(x)==today` and `T` stored-form limits; "do not catch errors". Where the code allows what the prompt forbids (`try`), say both: the language allows it, the prompt asks against it, code cannot catch it.
  - F6 in `sec_4`. Package R3 fixes the matching `sec_7` row 4.
  - F7 in `sec_5`: stub cause "part reaches several questions"; fix "read from the database".
  - SA-18: one sentence in `sec_4`. A code item with an int value can be a condition name (commits 77c128e, f5dea36).
  - SA-35: the `key_arg_resolved` warning (bare name resolved first, ruling P4-R8) gets one row in the draft-checks table.
- **Readability aims.**
  - `sec_3` 3.4: split into Types, Actions, Arguments, Names. Types table (input shape, type name, id field). Diagram: argument to type flow, with the `new_item_ids` example. Diagram: tag to effect.
  - `sec_4`: chunk-loop flow diagram (chunk, O, model, draft, checks, round loop, apply). All draft checks as one table (check, reads, on failure). "The prompt asks..." lines as one list. Language intro before the example box. Refused-name word lists move to a small-font reference box at the end of `sec_4` (ruling r6). Split multi-idea sentences.
  - `sec_5`: stub causes as a table (cause, what the rule becomes). Fold table (subtype set / null → formula).
- **Done check.** `grep -n "hours_since" sec_3.tex sec_4.tex` hits both. `grep -n "iff" sec_4.tex sec_5.tex` shows no "subtype iff exception_of" claim. `sec_3` 3.4 has four sub-headings, one table, two figures. `sec_4` has the flow figure and the checks table. Test compile is clean. No overfull table on the test PDF pages.

### R3. Report run side
- **Fix direction.**
  - F2 in `sec_6` (step 6, retry, quote check) and `fig/window.tex`: three window cases, the cap, `window_type`.
  - F3 in `sec_7`:172-181: full exit table with 2, 3, 6.
  - F6 in `sec_7` row 4.
  - F12 in `sec_6` (SA-16): the five silent cases, as a small table.
  - SA-45: reword "No model answered it in the test" in 6.2 and `fig/runtime.tex`. Say what the figure shows. Stand-ins answered in runs 1-4.
  - SA-47: drop stale `% CHECK` comments. Recheck the "seven faults" list against prompt s1-6 P11. P11 at HEAD is the truth.
  - SA-48: delete the `\iffalse` block. Define "lost chunk" once.
- **Readability aims.** Window table (case, when, what the window holds, cap, `window_type`). `fig/window.tex` shows the three cases side by side. `sec_6` step 3 as a small table. Live-DB source diagram (online, offline, no package). `sec_7` "What code checks" grouped into build and run. Fix the cramped "Written by" column in the p16 box. No merged-retry flowchart (ruling r7).
- **Done check.** `grep -n "wide_chat\|wide_agent\|12,000\|12{,}000" sec_6.tex` hits. Exit table lists 2, 3, 6. `grep -n "CHECK\|iffalse" sec_6.tex sec_7.tex` is empty. "lost chunk" has one definition. Test compile is clean.

### SHEET. Design sheet
- **Fix direction.** The sheet says the same facts as the fixed report. The concretizer reads `edits_R1.md`, `edits_R2.md`, `edits_R3.md` and section 2 above, then fixes each sheet line the summary names: 59, 74, 125, 156, 174-176, 185, 209, 235-236, 331, 362, 393-395, 430-446, 476, 489, and the section headers with "at 179957e".
  - Add F9 (S47 limit, R10) to section 8 of the sheet.
  - Status tags: flip a tag only for a fact this pass touches and a commit proves. Add one line at the top: "tags not touched in the 2026-12-19 audit pass date from 179957e and were not rechecked" (ruling r4, and U2).
  - Sheet:505 "term gaps": point to the new report glossary. Close only the gaps it covers.
- **Readability aims.** None new. Keep the list form. One fact per line.
- **Done check.** `grep -n "whole-span check runs first\|exit 0 today\|aborts the build\|loses its number" design_sheet.md` is empty. `grep -n "hours_since\|wide_chat\|S47" design_sheet.md` hits. Each changed line names the same value as the report.

### FMT. Formats
- **Fix direction.** Contracts and amendments A1, A2 are the truth (spec fact F3.58, F4.151).
  - `O_format.md` :59, :182, :115: allow the all-null effect form (partly null is a problem). `skip_value` may stay when `skip` is null ("cleared skip").
  - `O_format.md`: add the `subtype_test` edge kind (ontology B59), the `respond` exemption (final text of ontology B16), and the real-name clash rule beside "_2".
  - `draft_format.md` :40, :54: F1. Lines :87, :125 and `O_format.md`:114: key_args are item names, and a bare name is resolved first (B43b).
- **Readability aims.** One small table in `draft_format.md`: `exception_of` × `exception_subtype` → valid or `exception_pair`.
- **Done check.** No sentence in either file forbids an all-null effect or a `skip_value` with null skip. `grep -n "subtype_test" O_format.md` hits. The exception table matches `draft.md` B21.

### CB. Contracts, build side
- **Fix direction.** Code at HEAD is the truth for what is built. Rulings give the reason.
  - `build.md` B1 and exit table, `envload.md` B4 (SA-17): the env check comes first. Unset `TAU_BENCH_DIR` exits 2 before `compiled/` is cleared (69e288d, 83b25f9 "exit-2 reason"). Add the exit-table row.
  - `draft_checks.md` (SA-30): alive_conditions and closure skip a null subtype (F1).
  - `stage1.md` (SA-32, 33): one path for the question style text, `RR/specs/question_style.md` (ruling r5). Add the O5 prompt lines (dadb8f8, 4aaba14). Name the current `PROMPT_VERSION` once as "at HEAD: s1-6, bumps are logged in amendments".
  - `stage2.md` (SA-34, 36): text for "O9 checks", "load errors", "stub spread" (a3d7f59). Add the both_polarity warning line at B29.
  - `draft.md`, `draft_checks.md` B29 (SA-35): the B43b note "bare name resolved first".
  - `draft.md` (SA-55): look for the "six keys, grouping" rule (C4.5). If it is absent, find its ruling and add it. If no source is found, report "not known".
  - Readability (SA-50, 51, 52): `stage2.md` gets one "Question parts" section that merges base, R2, R6, R12 into final text. `ontology.md` B14/B16 merged to final text. `stage0.md`, `tagger.md`: headings only (ruling r8).
- **Readability aims.** `ontology.md`: table of the 9 kinds, table of naming rules, headings over the 70 prose items. `stage2.md`: question-parts table (part kind, how it is evaluated, when it stubs). `build.md`: exit table complete.
- **Done check.** `build.md` B1 order matches `PC/v5/build.py`. Every code-commit sha named above is cited in a row. No row id was removed or renumbered: `diff <(git show HEAD~N:<file> | grep -o "B[0-9]\+[a-z]*" | sort -u) <(grep -o "B[0-9]\+[a-z]*" <file> | sort -u)` shows additions only. The edits file ends with amendment rows.

### CR. Contracts, run side
- **Fix direction.** Code at HEAD is the truth.
  - `formula.md` (SA-18, 25, 26): `evaluate(allow_value=True)` in the signature and B16/T table (77c128e). ACCEPTED_FORMS text from `PC/v5/formula/check.py`:129. "sum = Python sum" with the right T id (T44 is `round`). NaN into helpers and the depth cap named. Remove the dead `rewrite_events_tools` comment (:37).
  - `fact_eval.md` (SA-18, 50): bare-name binding of `call_arg` / `target_id` in the B30 table (f5dea36). One "Question parts" section. Break the 2340-char line.
  - `window.md` (SA-19, 39): B50w covers every record-free write the code covers (83b25f9, P4-R2), not only transfer. State `has_id` overlap behavior (3526fde).
  - `guard.md` (SA-29, 49): cap per message in B27. Reply texts for skipped calls. "tools fallback removed" (f3fd904). Split B24 into B24, B24a-c. History moves out (to LOG as amendment rows).
  - `paid_gate.md` B11 (SA-27): a short list of what F5/F6 block, by class (efcf007). Not the mechanism. Remove test talk ("PG-106 wrong").
  - `helpers.md` (SA-28): the runtime import allowlist and the `__name__` marker.
  - `replay.md` (SA-31): `Guard.load` takes the build dir. Answers and arm-root checks (743ba54).
  - `questions.md`, `formula.md` (SA-52): headings. Merge stacked amendments in questions B17/B18a/B27/B28 into final text.
- **Readability aims.** `guard.md`: the loop as a small table (case, what the guard does, reply text, log value). A single Source column in place of six tag schemes, in the rows it rewrites. `window.md`: the same window table as report `sec_6` (F2).
- **Done check.** `grep -n "allow_value" formula.md fact_eval.md` hits. `grep -n "rewrite_events_tools\|PG-106" formula.md paid_gate.md` is empty. B50w text matches `PC/v5/window.py`. No line over 800 chars in `guard.md` or `fact_eval.md`. Row ids: additions only. The edits file ends with amendment rows.

### LOG. Logs
- **Fix direction.**
  - `amendments.md` (SA-23, 58): add the missing post-freeze rows from the summary list (part 4, P4-B, P4-C, P4-R8, prompt s1-4/5/6, O5 prompt lines). Add the code-first rows (77c128e, 69e288d, 83b25f9, efcf007, f5dea36, 743ba54, f3fd904, 3526fde, a3d7f59). Add the rows handed over by FMT, CB, CR. Keep the file's row format.
  - `amendments.md`:56 and `ar_rulings_c2.md` R5 (SA-24): mark "superseded by row 73 (R5-loop)". One line each.
  - `seam_decisions.md` (SA-25, 32): S21 marked superseded (A2-X36, B47). S54 asset path marked dropped, pointer to `RR/specs/question_style.md`. Fix the pointer to `interfaces_digest.md` to match ENV.
  - `disputes.md` (SA-40): for the 13 "not verified" rows, run `git log --grep` on each id. Fill the commit, or write "not applied". D-G2-X3: write "ruled, not applied, owner open".
  - `module_map.md` (SA-54): add a call-edge list. Recheck the `check` arguments after R5-loop against `guard.md`.
- **Readability aims.** `module_map.md`: a plain edge block, one `A -> B` per line (paid_gate and backends at the base; stage0 → stage1 → stage2; conversation, state, window, questions, fact_eval → guard; replay on top). Agents read it, so no picture.
- **Done check.** `grep -c "hours_since\|P4-\|s1-5\|s1-6\|B50w" amendments.md` is above 0 for each term. Every amendment row from `edits_FMT.md`, `edits_CB.md`, `edits_CR.md` is present. `grep -c "not verified" disputes.md` is 0 or each one left has a reason.

### ENV. Environment (so the drift does not recur)
- **Fix direction.**
  - `brief_fix.md`, Builder part, one line: "A behavior change carries its contract edit (`RB/contracts/<module>.md`) and its `RB/amendments.md` row in the same commit. The text comes from the ruling or plan row. No ruling: stop and ask the lead. A commit that only brings code to the contract says `No-contract: <reason>` in its message." Add: "Before the report, run `PC/scripts/contract_drift.sh`."
  - New `PC/scripts/contract_drift.sh [base]`. For each commit in `base..HEAD` that touches `predicate_correctness/v5/` (tests live in `PC/tests/`, so they are out; `stage1/prompt.py` is in, prompt edits are decisions): print `MISSING <sha> <subject>` when the commit touches no `RB/contracts/` path and not `RB/amendments.md`. Print `DECLARED <sha>` when the message has `No-contract:`. Exit 1 if any MISSING. Default base: the sha in `RB/session_c/spec_audit/drift_base.txt`. The lead writes that file in the final step. Plain bash and git, about 25 lines. No hook (see U1).
  - Traps (ruling r1): `RB/contracts.md` and `RB/interfaces_digest.md` are each replaced by a short stub at the same path. The stub says: superseded; the old text is in git at `3d0a670`; current truth is `RB/contracts/<module>.md` plus `RB/amendments.md`; interfaces are the "Interface" section of each module file.
  - New `RB/contracts/README.md` (SA-53, legend only): the truth rule in three lines, the tag schemes (`[1e:n]`, `[B-X16]`, ...) explained once (source: `guard.md`:6), and "history lives in amendments.md".
- **Readability aims.** None. Short files.
- **Done check.** `wc -l RB/contracts.md RB/interfaces_digest.md` is under 10 each. `grep -rn "assert_tgr_safe" RB/*.md` is empty. `bash PC/scripts/contract_drift.sh 131fc7b` lists the known old drift (about 80 commits) and exits 1. `bash PC/scripts/contract_drift.sh HEAD` prints nothing and exits 0.

## 4. Order

| wave | what | runs in parallel |
|---|---|---|
| 1 | Opus concretizers for R1, R2, R3, FMT, CB, CR, ENV | all 7 |
| 1b | Sonnet implementers for each of those, as soon as its edits file is committed | across packages, and inside a package one Sonnet per file group |
| 2 | Opus concretizers for SHEET (needs `edits_R1-R3.md`) and LOG (needs the amendment rows of FMT, CB, CR; needs ENV's choice for the digest pointer) | both |
| 2b | Sonnet implementers for SHEET and LOG | both |
| 3 | One agent compiles `report_full.pdf` (two passes), after R1, R2, R3 are in | alone |
| 4 | One Opus reviews `report_full.pdf` page by page (`pdftoppm -r 60`, read each PNG). It checks layout faults, section 2 facts on the page, numbers against `final_report.tex`, and that S47 and R10 are named. It writes `spec_audit/review_pdf.md`: page, fault, owning file. | alone |
| 5 | Sonnets fix the review rows, split by the same file ownership. Recompile. The Opus looks again only at the changed pages. | by package |
| 6 | Lead: write `drift_base.txt` with the HEAD sha, run `contract_drift.sh`, commit. | alone |

Waits: SHEET waits for R1-R3 edit lists, not for their implementation. LOG waits for FMT, CB, CR edit lists. R3 and CR both state F2 and F12: CR's contract text is the truth, so if R3 finishes first, the step 4 review checks R3 against CR.

## 5. Rulings

### Decided here (minor)
- **r1. Traps: stub, not mark and not delete.** A line-1 mark still leaves 4800 stale lines in every grep. A delete breaks the pointers in `rebuild_plan.md`, `decisions.md`, `seam_decisions.md` and `PC/v5/__init__.py`. A stub at the same path fixes both. The digest is not regenerated: it would lag again.
- **r2. Code ahead of contract (SA-17, 18, 19, 27, 28, 31, 39).** The text follows code at HEAD and gets an amendment row with the commit sha. Each of these commits is a Session C fix or hardening that passed the test suite. 83b25f9 carries ruling tag P4-R2. No code is rolled back.
- **r3. Proof gates (SA-46).** Remove the gate row and the `sec_9` sentence. Add one line in `sec_8`: "The v4 proof gates and v4 validators of the earlier draft are void, because v4 is deleted." Reason: a silent delete hides why an approved line went.
- **r4. Sheet tags.** Flip only tags this pass touches. A full recheck is U2.
- **r5. One path for the question style text:** `RR/specs/question_style.md`. The file exists there. No code loads it (`grep question_style PC/v5/stage1/` is empty). The S54 asset folder was never made.
- **r6. No appendix file.** The refused-name lists move to a reference box at the end of `sec_4`. This keeps `sec_4` in one package.
- **r7. SA-59.** The `sec_1` rule diagram is optional and cheap: do it. The merged-retry flowchart in `sec_6`: skip, the table is enough.
- **r8. Contract layout (SA-52, 53).** No file is converted between prose and table form. Headings are added. History notes are removed only in rows this pass rewrites. The tag legend goes in one README. Reason: a full rewrite of 21 files risks changed meaning for a low-severity gain.
- **r9. SA-12.** Both statements are true for different cases. See F6. Checked in code.
- **r10. SA-10, SA-11.** Where code accepts more than the prompt allows, the report states both and names it a prompt rule. No code change (model-hole rule).
- **r11. M1.** No spec change. One line in the limits list only (F9).
- **r12. Glossary.** A new `full/terms.tex` in R1, from the sheet term list.

### For the user (major), with my pick
- **U1. A git hook that blocks a drifting commit.** Beyond the ask, and it changes how every agent commits. Pick: no hook. The lead runs the script at the end of each fix batch.
- **U2. Full recheck of every status tag in the design sheet against the code.** About 500 fact lines. Beyond the ask: a new audit. Pick: defer. This pass adds the "not rechecked" line.
- **U3. Nothing else.** No fix here changes an approved design or costs money. The open design items stay open and are named in the report as they are in `final_report.tex` section 7: coverage gate (R7/R10), O6-2, tool list in scope questions, paid run.

## 6. Not known
- SA-55: whether the "six keys, grouping" rule exists anywhere. CB checks.
- SA-17: the summary did not check the code side. CB reads `build.py`.
- SA-40: whether the 13 dispute rulings were applied. LOG checks git.
- How the report is compiled (engine, passes). The step 3 agent finds it from `report_full.tex`.
