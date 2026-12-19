# Spec audit summary (2026-12-19)

Merged from D1-D7, R1-R4 (`RB/session_c/spec_audit/`). Deduped. One row per issue. Not re-audited.
Paths: RR = `v5_architechture/rule_building/`, RB = `RR/rebuild/`, PC = `predicate_correctness/`. Report = `RR/report/full/sec_*.tex`. Sheet = `RR/report/design_sheet.md`.

Severity: **high** = a spec says something false that an agent or the user would act on. **med** = missing or stale fact a reader needs, or an unlogged change. **low** = small gap, wording, layout, history noise.
Kind: stale / missing / conflict / readability / trap.

Totals: **59 issues. high 12, med 26, low 21.**

## Notes before the table
- Proof gates (sec_8.tex:20, sec_9.tex:21, sheet:74,476,489) are void by rule (v4 deleted, `RR/rebuild_plan.md`). Not a content gap. Listed once (SA-46) as text cleanup only.
- M1 (defer tool-output questions) needs no spec change. Nothing false. Not listed.
- M2 (a) known limit: the user asked that it be named. See SA-04.
- Run facts for the report (tests, runs 1-4, gate, limits) come from `RB/session_c/final_report.tex` (lines 34, 135-156).
- One issue often spans several files. The "spec file" column lists all of them. Fixers must split by file owner.

## Spot checks (5)
| claim | result |
|---|---|
| D2: stage2.md B29 lacks the both_polarity warning line (D5 said ok) | D2 right. `grep warn` in stage2.md: no warning line at B29. SA-36 kept. |
| D6: G8.3 `forbid_reads` not in paid_gate.md | False alarm. paid_gate.md:22, B18, B19, B23 have it. Dropped. |
| D6: sheet:395 lost chunk "exit 0 today" | Confirmed. SA-08 kept. |
| D3/D7: amendments.md has no part-4 rows | Confirmed. `grep hours_since\|P4-\|s1-5\|s1-6\|B50w` empty. SA-22 kept. |
| D7: build.md B1 order | Contract text confirmed (install, clear, load_domain). Code side not checked. SA-17 kept. |

## Issues

### User-facing: report and sheet
| id | spec file(s) | kind | sev | issue | source |
|---|---|---|---|---|---|
| SA-01 | sec_4.tex:88,328; sec_5.tex:66; sheet:185,235-236; RR/specs/draft_format.md:40,54 | conflict | high | Say `exception_subtype` is set iff `exception_of` is set, and the fold is always `subtype AND`. Part 4 (R2/R7a) allows null subtype for a record-free action (e.g. transfer, respond). Fold is then `(parent) OR (exc)`. | D3, D4, R2 |
| SA-02 | sec_6.tex:~70-133 (step 6, retry, quote check); fig/window.tex; sheet:59, :331 | conflict | high | Fallback window "last agent message + last 2 user turns" is stated as always. False for record-free writes (W2: every message after floor, capped) and agent-quoted questions (W1 widen: all agent messages, first and retry windows). 12,000-char cap and `window_type` (wide_chat/wide_agent) absent. Sheet:331 says only `generic_v5` is saved. | D3, R3, D7 |
| SA-03 | sec_8.tex | stale | high | "What has run" says Sonnet stood in "in the test" with a fake backend, four check kinds. Nothing on the from-spec rebuild, 4782 tests, stand-in runs 1-4 (runs 3-4: build exit 0, replay 0 errors), paid gate count 0, known limits. Rewrite from final_report.tex with a run table. | R3, D4 |
| SA-04 | sec_8.tex (or limits section); sheet | missing | med | M2 (a) known limit not named: a sentence about two actions (S47) is not reliably split into one rule per action. Run 3: 2 false transfer blocks; run 4: 1 wrong allow (29#5). User asked that it be noted. | D4 (M2), final_report:139 |
| SA-05 | sec_8.tex (limits); sheet | missing | med | R10 risk not named: one Stage 1 answer per chunk moves about 3 of 25 rules between runs. A paid build is one shot per chunk. Do not present 25 to 22 as a fix effect. | D4 (R10), final_report:135,143 |
| SA-06 | sec_7.tex:172-181; sheet:156 | conflict | high | Exit table has no exit 2 (bad args, env missing) or 3 (answer pending). Sheet:156 says AnswerPending "aborts the build". Contracts say pending exits 3. | D6 (U7, G7.2/7.3) |
| SA-07 | sheet:362 | conflict | high | Says "v4's whole-span check runs first". U5 removed it. Quote check is exact, one message. | D6 (U5) |
| SA-08 | sheet:393-395 | conflict | high | Lost chunk "exit 0 today". Report sec_7.tex:178 and U10/G7.2: exit 6. | D6 |
| SA-09 | sec_3.tex, sec_4.tex (function table); sheet:125, :209 | missing | med | `hours_since(x)` built-in (R1) absent from report language/function lists. Sheet:209 function list tagged [built] lacks it. | D3, D7, R2 |
| SA-10 | sec_4.tex:51-56 | stale | med | "A skip is a code expression on the question item." Prompt s1-6 P2: skip is a boolean name of O and may not name a question item, directly or via a code item. Likely stale; the ban is not stated. | R2 |
| SA-11 | sec_4.tex | missing | med | Prompt s1-6 rules absent: no NOT before a question item (P10); `not q` never inside a code item; `log_event` item for "tool was called" (P8); `date(x)==today` and `T` stored-form limits (P7); P9 "do not catch errors" (report says `try` allowed). | R2 |
| SA-12 | sec_7.tex row 4; sec_4.tex | conflict | med | Report says a wrong name in `events()` is not caught. Prompt P8 says an `events()` name that is not an O action makes the item a stub ("Build checks the name"). Needs a code check to know which is true. | R2 |
| SA-13 | sec_5.tex:39-40 and stub list; sheet:430-446 | missing | med | Stub causes omit R2 "part reaches several questions". Table says part a is "read from the database"; R6 code part runs its own expression with q. | D2, D5 |
| SA-14 | sec_0.tex:2 status line; sheet section headers ("at 179957e") | stale | med | Status cites commit 179957e and "not yet in the code". The code is built and ran. | R1, D6 |
| SA-15 | sheet:174-176 | stale | med | Splitter list-item rule: "split item loses its number", "decided, not built". Splitter B5 (AR-splitter-1, SC-O5-6) now keeps numbered items. | D1, D5 |
| SA-16 | sec_6.tex; sheet | missing | low | Silent on: empty assistant message is a reply step (R10/C4); a call named like `respond` blocks as `unknown_tool` (R1); unknown tool logs `unknown_tool` (U4); replies to skipped calls ("not run: call k was blocked", "episode ended"); step limit counts calls. | D5, D6, R3 |

### Agent-facing: contracts, formats, logs
| id | spec file(s) | kind | sev | issue | source |
|---|---|---|---|---|---|
| SA-17 | RB/contracts/build.md B1 (:76), exit table (:64); envload.md B4 | conflict | high | B1 order says install, clear old files, load_domain. Code (69e288d) exits 2 on unset TAU_BENCH_DIR before clearing `compiled/`. No exit-table row for env missing. No amendment. | D7 |
| SA-18 | RB/contracts/formula.md (evaluate signature, B16/T table); fact_eval.md B30 bare-name table | missing | high | `evaluate(allow_value=True)` for int-valued bare names (77c128e) has no text. Contract signature is stale. Bare-name binding of `call_arg`/`target_id` (f5dea36) also missing from fact_eval.md:112-124. Report silent on int-valued code items as conditions. | D7 |
| SA-19 | RB/contracts/window.md B50w (:147) | conflict | high | B50w says W2 applies to a write tool with no `refers_to` arg (today: transfer). Code (83b25f9) also covers create/update kinds. Contract narrower than code. | D7 |
| SA-20 | RR/specs/O_format.md:59, :182, :115 | conflict | high | Still forbids an all-null effect and says `skip_value` is null when skip is null. Contracts changed both (A1, A2, S9, S10). Lead follow-up never done. | D5 |
| SA-21 | RB/contracts.md (3729 lines, v1 "FROZEN") | trap | high | Stale full duplicate beside `contracts/*.md`. A builder could read it as current. Mark dead on line 1 or delete. | R4 |
| SA-22 | RB/interfaces_digest.md (1062 lines) | trap | high | Generated before most amendments. Lists dropped `assert_tgr_safe` (:627), old `EpisodeGuard.check` without `pos`/`replies` (:497-500), deleted `rewrite_events_tools` (:910), `O.save` (:77, :911) instead of `ontology.save(o, path)`. Regenerate or mark "may lag, contracts win". | R4 |
| SA-23 | RB/amendments.md | missing | med | No rows for post-freeze edits: part 4 (hours_since B5/T58a/b, ontology B14, draft B21, stage2 B9/B10, draft_checks B42, window B50w/B50x, questions B41), P4-B, P4-C, P4-R8 (B43b), prompt s1-4/s1-5/s1-6 (P3, P7, P8, P10), O5 prompt lines. | D3, D4, D7 |
| SA-24 | RB/amendments.md:56; RB/.../ar_rulings_c2.md R5 | stale | med | AR-C2-R5 row still says the seam refuses 2+ calls (`several_calls`). Row 73 (R5-loop) removed that. Mark row 56 superseded. | D2, D6 |
| SA-25 | RB/seam_decisions.md S21; formula.md:37 | stale | med | S21 adds `rewrite_events_tools`. formula.md deleted it (A2-X36, B47). Seam doc not marked superseded. Dead comment left in formula.md. | D5, R4 |
| SA-26 | RB/contracts/formula.md B37, B5; amendments (SC-F1-4, SC-F2-3) | missing | med | ACCEPTED_FORMS (only in `v5/formula/check.py:129`) has no contract text. "sum = Python sum" missing; amendment cites T44, which is `round`. NaN-into-helpers and depth cap not named. | D5, D7 |
| SA-27 | RB/contracts/paid_gate.md B11 | missing | med | F5/F6 hardening (efcf007: trap bodies, pyc, linecache, forkserver, shell tokenizer, hook depth, normpath) has no contract text beyond R11 class binding. B11 also holds test talk ("PG-106 wrong"). | D7, R4 |
| SA-28 | RB/contracts/helpers.md | missing | med | Runtime import allowlist (`_RUNTIME_STDLIB`, `__name__` marker) undocumented. B5 from-import names ok. | D7 |
| SA-29 | RB/contracts/guard.md B27, B24, B32 | missing | med | Cap per message (plan_multicall D3) not in B27. Reply texts for skipped calls (D1, D4) not specified. "tools fallback removed" (f3fd904) unstated. | D6, D7 |
| SA-30 | RB/contracts/draft_checks.md | missing | med | No row for alive_conditions/closure skipping a null subtype (part 4 R2). | D3 |
| SA-31 | RB/contracts/replay.md | missing | med | `Guard.load` takes the build dir; answers/arm-root checks (743ba54) not in the contract. | D7 |
| SA-32 | RB/contracts/stage1.md:177, S54 | stale | med | Says `question_style.md` is "not in RB/, builder must find it". File is at `RR/specs/question_style.md`. S54 asset path `PC/v5/stage1/assets/` never made. Pick one path. | D5 |
| SA-33 | RB/contracts/stage1.md | missing | med | O5 prompt lines (dadb8f8, 4aaba14: example <= 600, Silence token) not in stage1.md. Report prompt section not rechecked vs s1-6. | D7 |
| SA-34 | RB/contracts/stage2.md | missing | low | "O9 checks", "load errors", "stub spread" (a3d7f59) undocumented. | D7 |
| SA-35 | RB/contracts/draft.md B29 (:114); draft_checks.md B29 (:128) | missing | low | B43b note ("bare name resolved first") ordered by R8 is absent. `key_arg_resolved` warning not in report/sheet. | D4 |
| SA-36 | RB/contracts/stage2.md B29 (:94) | missing | low | both_polarity warning line (S2-1/S2-3, amendments:33) has no text. Spot-checked. | D2 |
| SA-37 | RR/specs/O_format.md | missing | low | No `subtype_test` edge kind (B59); no respond exemption (B16/B70); clash rule only "_2", no real-name rule. | D1 |
| SA-38 | RR/specs/draft_format.md:87,125; O_format.md:114 | missing | low | Say key_args are item names. No mention of bare-name fix-up (B43b). Reconciled only in contracts. | D4 |
| SA-39 | RB/contracts/window.md B17 (:89) | missing | low | `has_id` overlap behavior (3526fde) not stated. | D7 |
| SA-40 | RB/.../disputes.md:13-35 | stale | low | 15 rows say "applied in: not verified". D-G2-X3 smoke fixture ruled, not applied, owner open. | D2 |

### Readability
| id | spec file(s) | kind | sev | issue | source |
|---|---|---|---|---|---|
| SA-41 | sec_3.tex (3.4) | readability | med | Rated 2/5. 3.4 is ~1500 words in one block. Split into Types, Actions, Arguments, Names. Add types table (input shape, type name, id field). Add argument-to-type flow diagram (new_item_ids example). Add tag-to-effect diagram. | R1 |
| SA-42 | sec_2.tex (2.2) | readability | low | 20-line paragraph repeats the figure. "six stages" vs "Four stages are numbered" confuses. Lone sentence at top of p2. Use a per-stage table. | R1 |
| SA-43 | sec_4.tex | readability | med | Rated 3/5. No diagram: add chunk-loop flow (chunk, O, model, draft, checks, round loop, apply). Draft checks (pp 13-15) as one table (check, reads, on failure). Split multi-idea sentences. Move refused-name word dumps to an appendix. Put language intro before the example box. Group "The prompt asks..." into one list. | R2 |
| SA-44 | sec_6.tex, sec_7.tex, p16 figure | readability | low | sec_6 step 3 as a small table. Add live-DB source diagram (online, offline, no package). Group sec_7 "What code checks" (11 bullets) by build vs run. p16 box cramped ("Written by" column). Lost chunk defined twice (sec_7:87, :109). No glossary; sheet:505 lists "term gaps" open. | R3, D6 |
| SA-45 | sec_6.2; fig/runtime.tex | stale | low | "No model answered it in the test" is outdated after stand-in runs. Reword to say what the figure shows. | R3 |
| SA-46 | sec_8.tex:20; sec_9.tex:21; sheet:74, :476, :489 | stale | low | Proof gates are void by rule. Cleanup only: drop them from user text. | D6 (C8.1), rebuild_plan |
| SA-47 | sec_7.tex, sec_8.tex comments; sec_7 "Seven faults" | stale | low | `% CHECK ... once the drop gate (exit 6) is built` comments are stale (gate built). Open-fault list not rechecked vs s1-6. | R3, R1 |
| SA-48 | sec_7.tex `\iffalse` block | readability | low | Dead short-version table. Harmless in PDF. | R3 |
| SA-49 | RB/contracts/guard.md B24 (:136) | readability | med | One 2571-char row holds loop rules D1-D6, F1, review A3, Q4 and "D3 superseded" history. Split into B24/B24a-c; loop as a small table. Six tag schemes; unify into a Source column. | R4 |
| SA-50 | RB/contracts/stage2.md B16/B19/B31/B54; fact_eval.md B19/B19a/B19b/B22a/B30 | readability | med | Question-part rules are layered: base text, then R2, R6, R12 on top. A builder must merge them. Rewrite as one "question parts" section per file. fact_eval has a 2340-char line. | R4 |
| SA-51 | RB/contracts/ontology.md B14, B16 | readability | low | B16 exemption changed 3 times (E6, R1, R8). Merge to final text. Add 9-kinds and naming-rules tables. 70 prose items need headings. | R4 |
| SA-52 | RB/contracts/questions.md, formula.md, stage0.md, tagger.md | readability | low | Prose B items with stacked amendments (questions B17/B18a/B27/B28). Add headings. 9 files use prose, 12 use `\| B# \|` tables; pick one. | R4 |
| SA-53 | RB/contracts/*.md (cross-cutting) | readability | low | Amendments are folded as inline tags and "was wrong"/"superseded" notes. Agents read history they must ignore. Tag schemes (`[1e:n]`, `[B-X16]`) explained only in guard.md:6. | R4 |
| SA-54 | RB/module_map.md | missing | low | Good index, but no call diagram (paid_gate/backends base; stage0-2 chain; conversation/state/window/questions/fact_eval into guard; replay on top). Not rechecked for R5-loop `check` args. | R4 |

### Not confirmed / process
| id | spec file(s) | kind | sev | issue | source |
|---|---|---|---|---|---|
| SA-55 | RB/contracts/draft.md | missing | low | C4.5 "six keys, grouping" not found by id or phrase (my grep: empty). Not known if the rule lives elsewhere. Check draft.md key list. | D6 |
| SA-56 | design_sheet.md (whole) | stale | med | Sheet repeats many report facts above (SA-01, 02, 06-09, 13-15). It must be fixed in the same pass, or it keeps the old facts. Listed so the sheet gets one owner. | D1-D7 |
| SA-57 | process (RB/session_c/brief_fix.md) | missing | med | Root cause: behavior commits landed without contract edit or amendments row (D7: 5 missing, 8 partial of ~35). No rule or check stops it. | D7, D3 |
| SA-58 | RB/contracts/stage1.md, prompt.py | missing | low | `PROMPT_VERSION` bumps (s1-4 to s1-6) have no spec pin. Fine by design; log the bumps in amendments (part of SA-23). | D3, D4 |
| SA-59 | sec_1.tex, sec_6 | missing | low | Optional diagrams: rule = "before action A, C must hold" (sec_1); merged-retry flowchart (sec_6, table is enough). | R1, R3 |

## Counts
- high (12): SA-01, 02, 03, 06, 07, 08, 17, 18, 19, 20, 21, 22.
- med (26): SA-04, 05, 09, 10, 11, 12, 13, 14, 15, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 41, 43, 49, 50, 56, 57.
- low (21): SA-16, 34, 35, 36, 37, 38, 39, 40, 42, 44, 45, 46, 47, 48, 51, 52, 53, 54, 55, 58, 59.
- By kind: missing 26, stale 12, readability 10, conflict 9, trap 2.
