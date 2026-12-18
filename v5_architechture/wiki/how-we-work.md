# How we work: subagents, token budget, councils, build log

Category: Method. Related: [token budget problem](prob-token-budget.md), [parallel edits](prob-parallel-edits.md), [councils](pref-councils.md), [delegation](pref-delegation.md), [approval](pref-approval-paid-runs.md).

## Subagent rules (user's global instructions, read 2026-12-18)
- Plans are split into many tiny parts that allow parallel subagents.
- Each subagent aims at 100k tokens. More means another subagent.
- The coordinator's context is sacred. It knows enough to delegate and to answer a subagent.
- No code edit or execution before the user approves the plan.
- Agents do not write report files. They return findings in their final message.

## Roles used in v5 (plan.md, 2026-12-18)
- Opus medium: format design (P1, P6, L3, F1a), Stage 1 prompt (P7), review (P11).
- Sonnet medium or high: builders (P2-P5, P8-P10), lesson mining (L1, L2).
- Councils of Fable, Opus, Sonnet: see [councils](pref-councils.md).
- Skills the user named on 2026-12-18: `/chief-of-staff` for general subagent work, `/write-claude-leads` for the final report.

## Parts and order (plan.md, 2026-12-18)
P1 (O schema) first. Then P2 to P5 in parallel, then P6, then P7 and P8, then P9, P10, P11. L1 and L2 start at once. L3 must finish before P7. F1a and F1b were inserted after the user's Q3 and Q4 answers.

## Build log, by date
- 2026-12-15: workflow brainstorm (`rule_building/workflow.md`), [method](method-ground-first.md).
- 2026-12-17/18: grilling, rounds 1 to 7, decisions logged in `rule_building/decisions.md`.
- 2026-12-17/18: window councils 1 to 3, [record](council-window.md).
- 2026-12-18: plan approved. Parts P1-P10a, F1a, F1b, fixes and review P11a built or logged (all in `decisions.md`, "Build log" sections). Retro on budget overruns written.
- 2026-12-18: council on failed parts produced `council_drops/agreed.md`. Later that day the user APPROVED it and implementation began (PENDING is SUPERSEDED).
- 2026-12-18: window rates measured twice ($0), [fallback problem](prob-window-fallback.md).
- Code state on 2026-12-18: all v5 code was uncommitted in the working tree. Last commits were "sync" commits.

## Open as of 2026-12-18
- Approve or change `council_drops/agreed.md`. SUPERSEDED: approved the same day (see Lint 2026-12-18, item 2).
- Review gaps not logged as fixed: [list](prob-review-gaps.md).
- Final report writing; first paid Stage 1 run (needs approval); v4 rerun with live DB.

## Session 2, 2026-12-18
- On 2026-12-18 all v5 code was committed as `27540c7` on branch `v5-extract` (not pushed). This supersedes "Code state on 2026-12-18: all v5 code was uncommitted" above.
- On 2026-12-18 the user approved run plan rev 2: `rule_building/run_plan_finish.md` (PDF beside it). User decisions logged in decisions.md, "User decisions 2026-12-18 (session 2)".
- On 2026-12-18 the coordinator changed one habit: study agents write notes to `rule_building/study/*.md` and return a short summary, so later briefs can point to the notes.
- Token use per run (harness numbers): `rule_building/retro/usage_session2.md`.

## Session 2 working method, 2026-12-18
- Briefs: every fix agent reads `rule_building/briefs/common.md` (rules, binding user decisions, one shell append for build logs, about 100k tokens, stop after about 40 tool calls). Reviews use `briefs/review_common.md`; stand-in runs use `briefs/standin.md`.
- Waves (`run_plan_finish.md`): 0 studies, 1 e2e, 2 fixes, 3 checker and commit, 4 second review and fixes, 5 stand-in runs, 6 docs and wiki, 7 report. Commits: a3e01fb (waves 0 to 3), 9365db7 (wave 4 review and fixes), c276ad6 (tagger decides effect, unknown-effect window, stand-in driver), cbd4385 (stand-in run 1, formula council, language changes), 8e2bd1a (stand-in run 2 and 2c, D1 and D2). G4 and the wiki edits are working tree, 2026-12-18. SUPERSEDES the "27540c7" line above for where session 2 ended; 27540c7 was the start.
- Retro (`retro/retro_session2.md`): over-budget runs were audits and reviews that held too many layers (0b 165k, R1 143k, R2 181k, R3 163k tokens) and a brief that named a path that did not exist (wave 1). Fixes: split audits and reviews by layer, at most 3 to 4 modules per reviewer, grep the entry point before a run brief, and list only the test modules an agent owns. Token numbers per run: `retro/usage_session2.md`.
- Review split lesson: three reviewers were still too coarse (a reviewer that confirms findings by running snippets costs 15 to 20k tokens per module).
- Follow-up rounds: parallel fixes leave wiring for each other (F4 to smoke script and tracker, F3b to stage1, F6a to arms). Plan one follow-up round of about three agents after a parallel fix round (G1 to G3).
- Agents must never run git stash, checkout, reset, restore or clean. Two agents tried `git stash` and auto mode denied it.
- Study agents write notes to `rule_building/study/*.md` and return a short summary ([how we work](how-we-work.md) above; still true).
- Open as of 2026-12-18 end of session 2 (first version; see "End of session 2" below for the current list): the real-model run (needs OK); run 2b retail recompile (needs a fresh C6 answer, [results](res-standin-runs.md); SUPERSEDED by run 2c); v4 rerun with the live DB; the stub-rate gate on retail (32% against 10%) before a new `derived_from` run.

## End of session 2, 2026-12-18 (decisions.md, "Build log D1" to the end)
- Built after cbd4385, commit 8e2bd1a: D1 (`derived_from` computed by code), its regression in run 2b (9 retail rules dropped, fail open), D2 (args resolved per rule), run 2c. Results: [stand-in runs](res-standin-runs.md). Language side: [formula decision](dec-formula-language.md).
- Run 2c: airline 30 rules, retail 60, 0 stubs, 0 drops. Guard: 20 blocks, 0 from stubs, 19 decided by fake answers ([fake answers](prob-fake-answers.md)), 1 real catch (C3.r5, confirmed by hand).
- G4 (working tree, 2026-12-18): dropped rules and uncited sentences in the run summary ([driver](sub-standin-driver.md), [silent rule loss](prob-silent-rule-loss.md)).
- User, end of session 2: no paid runs this session.
- Open for next session: (1) should a dropped rule fail the stand-in run (coordinator: yes); (2) a narrow fail-open review of the code after 9365db7 before any paid run (coordinator: yes); (3) stand-in report now or after the paid run. Still open from earlier: the real-model run (needs OK), the v4 rerun with the live DB, the airline transfer rule gap, the retail `product` O gap.
- This list replaces the older "Open as of 2026-12-18" lists above as the current one.

## Lint 2026-12-18
Run at the end of session 2 ingest. Checked: broken links (none), pages missing from index (none after update), pages with no inbound link (`pref-doc-style` fixed by a link from `pref-output-format`), claims overtaken by session 2.

Fixed with dated notes: tool_table.json claims (`sub-stage0`, `dec-full-automation`, `dec-guard-every-action`, `pref-general-method`, `dec-live-db`); unary minus and `% // **` (`dec-arithmetic`); helper cap (`sub-helpers`); window floor for untyped writes (`sub-window`); review gap statuses (`prob-review-gaps`); "code uncommitted" (index header, how-we-work).

Left open:
1. Most `sub-*` pages still open with "working tree, uncommitted, 2026-12-18" in the Path line. True on that date, false after commit 27540c7 (session 1) and a3e01fb to cbd4385 (session 2). The session 2 notes carry the commit; the Path lines were not rewritten.
2. `how-we-work` "Open as of 2026-12-18" still lists "Approve or change council_drops/agreed.md". The same page and `council-drops` say it was approved. The Open list was not edited, as a history record.
3. `prob-source-conflicts` was not extended. New drift found in session 2: the 13 vs 11 block count in `study/1_e2e_result.md` and `decisions.md` lines 313, 328, 408 (11 is right, per `study/5b_standin_e2e.md`); `decisions.md` says the cap was added by p11a F4 while the council brief says session 1.
4. `sub-arm-v5` and `sub-smoke` still describe smoke fixtures as 5 and 6 rules. Counts: airline 5/7/3/1/0 and retail 6/7/2/0/0 as of the formula-change check; not rechecked after run 2.
5. `dec-formula-language` item 6 (`derived_from` computed) is working tree, 2026-12-18 and not confirmed by a clean run: the retail recompile stops at STALE C6. The wiki records it as built, not as working.
6. Number of tests: `language_spec` tests are 19 in cbd4385 and 20 in the working tree; `sub-runtime-v5` still says 17 tests for `test_extract_runtime_v5` (45 reported in log B1). Not corrected.
7. The user's exact wording on the formula rundown rejection comes from the coordinator conversation, not from a file in the repo. `pref-doc-style` has no file source for the rejection date beyond 2026-12-18.
8. `res-standin-runs` run 2b has no result. Update it after the C6 answer.

## Lint update, end of session 2 ingest, 2026-12-18
- Item 1 FIXED: the "working tree, uncommitted" Path lines in the `sub-*` pages now cite the commits (27540c7, later a3e01fb to 8e2bd1a). The exact commit per file was not checked.
- Item 2 FIXED: the old Open list now carries a SUPERSEDED mark and points to "End of session 2".
- Item 5 FIXED: `derived_from` is confirmed by run 2c (0 drops, 0 stubs) and by D2; see [formula decision](dec-formula-language.md).
- Item 8 FIXED: run 2b is a failed build (D1 regression) and run 2c replaced it; see [results](res-standin-runs.md).
- Still open: items 3 (extend `prob-source-conflicts`), 4 (smoke fixture counts in `sub-arm-v5` and `sub-smoke`; D-check gives airline 5/7/3/1/0 and retail 6/7/2/0/0, matching the formula-change check), 6 (test counts), 7 (user wording source).
- New, not checked: the per-file commit for each `sub-*` Path; why v4 allowed airline 5/0 #11; the dataset's ground-truth DB for that task.
