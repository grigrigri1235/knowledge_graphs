# Report pile digest: v5 ground-first rule extraction

Paths are relative to `v5_architechture/` unless stated. Code lives in `predicate_correctness/` (PC). All dates are 2026-12-18 unless stated. The git log shows every commit on that one date.
Stand-in = a Sonnet 5.5 subagent that played the extraction model. No real-model run was made. User, session 3: "we won't run actual runs. we just build the code." (`rule_building/decisions.md`, last section.)

## 1. Inventory

- `wiki/index.md`: list of all wiki pages by category. Header lists session-2 commits.
- `wiki/how-we-work.md`: subagent rules, roles, waves, build log, open lists (old and current), two lint lists.
- `wiki/res-standin-runs.md`: results of stand-in runs 1, 2, 2b, 2c.
- `wiki/prob-silent-rule-loss.md`: lost or dropped rules pass every gate. G4 reporting. Open questions.
- `wiki/prob-fake-answers.md`: the fake question backend decides most blocks.
- `wiki/prob-source-conflicts.md`: 11 conflicts between early sources, 6 resolved. Not extended for session 2.
- `wiki/prob-prompt-checker-drift.md`: Stage 1 prompt and checker disagreed, two rounds.
- `wiki/prob-token-budget.md`: first retro table of over-budget runs.
- `wiki/prob-parallel-edits.md`: parallel agents broke each other's test runs.
- `wiki/prob-review-gaps.md`, `prob-window-fallback.md`: review findings status; window fallback rates. Skimmed via grep only.
- `wiki/method-ground-first.md`, `method-o-type-tree.md`, `method-pipeline-stages.md`: the method, O, stages 0 to 3.
- `wiki/dec-*.md`, `council-*.md`, `sub-*.md`, `pref-*.md`: one decision, council record, module note or user preference each. Not read in full.
- `rule_building/decisions.md` (about 100 KB): all user decisions and build logs. Newest line wins. Session 2 starts at line 242. Session 3 lines are at the end (line 509).
- `rule_building/plan.tex` (rev 3, end of session 2): method, results table, open questions, open gaps. `plan.md`: session-1 plan, kept as history.
- `rule_building/run_plan_finish.md`: run plan rev 2 for session 2 (waves 0 to 7). The `.pdf` and `.tex` beside it are not current (see section 7).
- `rule_building/study/0a_tag_uses.md`: 12 uses of the read/write tag at 27540c7.
- `study/0b_v4_deps.md`: audit of v4 hand-made files on the v5 path (ids D1 to D19 inside that note; unrelated to build log D1).
- `study/0c_standin_entry.md`: how a stand-in answer can enter Stage 1.
- `study/1_e2e_result.md`: first end-to-end guard run on smoke rules.
- `study/5a` to `5e`: stand-in build and end-to-end evaluations, runs 1, 2, 2c.
- `rule_building/review/p11a_review.md`, `p11b_R1.md`, `p11b_R2.md`, `p11b_R3.md`, `p11b_review.md`: two reviews. p11b_review.md is the index and triage.
- `rule_building/retro/retro_2026-12-18.md`, `retro/brief.md`: session-1 retro (4 over-budget runs). `retro_session2.md`, `usage_session2.md`: session-2 retro and per-run token table.
- `rule_building/council_drops/agreed.md`, `council_effect/agreed.md`, `council_window/agreed*.md`, `council_formula/result.tex`: council results.

## 2. Timeline

Dates are all 2026-12-18 in git. Earlier work is dated by the wiki.

- 2026-12-15: workflow brainstorm, `rule_building/workflow.md` (`wiki/method-ground-first.md`).
- 2026-12-17/18: grilling rounds 1 to 7, window councils 1 to 3, plan approved with parts P1 to P11, L1 to L3, F1a, F1b (`wiki/how-we-work.md`).
- `27540c7`, session 1: all v5 code committed. 132 files, 16657 insertions (git show). Pipeline, guard arm, tests, docs. Suite 37 modules, 1026 tests (baseline, `decisions.md` line 325).
- Session 2 plan rev 2 approved (`run_plan_finish.md`). Waves 0 to 7. Studies 0a, 0b, 0c, then wave 1 end-to-end run.
- `a3e01fb`, waves 0 to 3: no v4 domain data on the v5 path, LLM tool tagger, stand-in file backend, e2e guard run, acceptance test on a made-up library domain. Wave 1 found 6 bugs (`wiki/sub-arm-v5.md`). Suite 42 modules, 1099 tests.
- `9365db7`, wave 4: second review p11b (code at a3e01fb), then fixes F1a to F6b and follow-ups. Suite 43 modules, 1177 tests.
- `c276ad6`: tagger decides effect (council_effect), unknown-effect window (H2), stand-in driver `scripts/v5_standin.py`. Suite 44 modules, 1192 tests.
- `cbd4385`, wave 5: stand-in run 1, formula council (2 Fable, 1 Opus, 3 phases), language changes (B1 engine, B3 prompt generated from checker, B4 stub-rate gate, B5 build-time field check, helper number cap removed on user order). Suite 46 modules, 1245 tests.
- `8e2bd1a`: stand-in run 2 and 2c. D1 (`derived_from` computed by code) caused a fail-open bug seen in run 2b. D2 fixed it. Suite 46 modules, 1253 tests.
- `85cb9b1`: close-out. Run summary lists dropped rules and uncited sentences (G4). Docs.
- `12ce8a2`: handoff fixes. Review boundary corrected to a3e01fb. Run folders. Retro on D1.
- `179957e` (HEAD, 18:40 UTC): `next_time.md` handoff.
- Session 3 (decisions.md end): no real runs, build code only. Report on stand-in results now.

## 3. Code state at HEAD

Source for all: `decisions.md` build logs, `wiki/res-standin-runs.md`. Test numbers come from the build logs' final checks, not from a run by this digest.

Built (wiki `sub-*` pages hold the per-module notes):
- Stage 0 (code builds O from DB and tool schemas), tagger (LLM tags read/update/create plus target arg and type, code checks it), ontology, splitter, window rule, draft validator, Stage 1 runner with file ("standin") backend, helpers, Stage 2 rules and facts, `runtime_v5`, live DB, guard arm `tracker_v5`, `scripts/v5_smoke.py`, `v5_e2e.py`, `v5_standin.py`.
- No v4 domain data on the v5 path. Proven by `tests/test_v5_no_v4_deps.py` (8 tests) on a made-up library domain, at a3e01fb (log 2-B6).
- Failed draft parts: stubs and drops per the approved drops council (`council_drops/agreed.md`), at 9365db7 and after.
- Formula language: arithmetic, `min max abs round exists`, no helper number cap; prompt language section generated from the checker, with a drift test (`plan.tex` rev 3, 20 cases).

Gates, last known state (D-check, at 8e2bd1a or working tree then; G4 added later):
- Suite: 46 modules, 1253 tests, 0 failures (log D-check).
- `proof_gates.sh light`: OVERALL PASS. G1 rows equal baseline (hashes c59687f9eaa5 and 544ad5e6cc0f).
- Smoke fixtures: airline 5 rules, 7 facts, 3 questions, 1 helper, 0 drops. Retail 6/7/2/0/0.
- e2e compile smoke: 6 conversations, 11 blocks, 26 asks, all 5 criteria PASS.
- Stub-rate gate: exits 5 above 10% (B4). Run 2 retail failed it at 32.1%. Run 2c passes at 0 stubs.
- Not checked: tests after G4 and the 3 later commits. The pile has no suite count after D-check.

Code work still open (code only, no paid run):
1. Should a dropped rule fail the stand-in run. Reported now, not blocked (`wiki/prob-silent-rule-loss.md`). Coordinator: yes. User has not decided.
2. Narrow fail-open review of code after a3e01fb: wave-4 fixes (9365db7) and later code are unreviewed (`decisions.md` Correction line). Scope 5-6 reviewers at 3-4 modules each.
3. Airline: no rule on `transfer_to_human_agents` in run 2 and 2c (`study/5c`, `5e`).
4. Retail O has no `product` field on variants, so two same-product checks became stubs in run 2b. Not verified against O0.json (`wiki/prob-silent-rule-loss.md`).
5. Uncited sentences are listed but not sorted into descriptive versus missed (`plan.tex` Open gaps).
6. Untested paths: live-DB path against a real run, real judge model, Azure strict-schema fit (`wiki/res-standin-runs.md`, `run_plan_finish.md` "Not covered").
7. Whether to commit the untracked stand-in run folders in `PC/output/` (decisions.md Correction line). They hold the only copy of the stand-in answers.
8. Not fixed, logged from p11b: R2-9 helper run time (a huge loop can freeze the guard), R3-9, R3-11 (`review/p11b_review.md`).
9. Wiki lint leftovers: per-file commit on `sub-*` Path lines, `prob-source-conflicts` not extended, smoke counts in `sub-arm-v5`, test counts (`wiki/how-we-work.md` lint lists).
10. v4 rerun with the live DB, needed for a fair comparison (`plan.tex` section 9). Run-related, so likely out of scope now.

## 4. Numbers

All run numbers are stand-in, $0 API cost, on the same 14 saved v4 conversations, 173 actions. The fake backend decides most blocks. Agreement with v4 is not a quality measure.

| Claim | Number | Source | Commit / date |
|---|---|---|---|
| Stand-in tags agree with v4 table | airline 13 of 14, retail 15 of 16 | `study/5a_standin_build.md` | c276ad6 |
| Write tagged read (dangerous) | 0 | `study/5a` | c276ad6 |
| Only tag disagreement | `transfer_to_human_agents` | `study/5a` | c276ad6 |
| Run 1 build airline | 28 rules, 36 facts, 18 stubs | `wiki/res-standin-runs.md` | c276ad6 |
| Run 1 build retail | 52 rules, 28 facts, 2 stubs | same | c276ad6 |
| Run 1 e2e | 15 blocks (airline 9, retail 6), 14 stub-only, agree 159/173 (92%) | same; `plan.tex` table | c276ad6 |
| Run 2 build airline | 30 rules, 27 facts, 0 stubs | `study/5c` | cbd4385 |
| Run 2 build retail | 60 rules, 30 facts, 9 stubs, rate 32.1% (gate 10%) | `study/5c` | cbd4385 |
| Run 2 e2e | 28 blocks (airline 2, retail 26); 8 stub-only, 1 real rule on DB, 19 fake-decided; agree 146/173 (84%) | `study/5d`; `wiki/prob-fake-answers.md` | cbd4385 |
| Run 2b | 9 retail rules dropped (D1 bug), build stopped at STALE C6 | `wiki/res-standin-runs.md` | working tree |
| Run 2c airline | 30 rules, 27 facts, 5 questions, 3 helpers, 0 drops, 0 stubs | same; log D-check | after D2 |
| Run 2c retail | 60 rules, 30 facts, 12 questions, 0 drops, 0 stubs | same | after D2 |
| Run 2c e2e | 20 blocks (airline 2, retail 18); 0 stub, 19 fake-decided, 1 real; agree 150/173 (87%) | `study/5e`; `wiki/prob-fake-answers.md` | after D2 |
| Run 2c ask branches | yes 78, no 7, empty_window 13 | `wiki/prob-fake-answers.md` | after D2 |
| Real catch | airline 5/0 action 11, rule C3.r5, reservation FQ8APE, hand-checked; v4 allowed it; v4's reason not checked; ground-truth final DB not checked | `wiki/res-standin-runs.md` | 2026-12-18 |
| v4-only blocks run 2c | 3 (airline transfer, two retail reminder rules) | same | after D2 |
| Airline questions run 1 to 2 | 11 to 5 | `study/5c` | cbd4385 |
| Sentences cited, airline | run 1: 28, run 2: 25 | `study/5c` | - |
| Test suite by checkpoint | 37/1026 (27540c7), 42/1099 (a3e01fb), 43/1177 (9365db7), 44/1192 (c276ad6), 46/1245 (cbd4385), 46/1253 (8e2bd1a) | `decisions.md` lines 325, 405, 432, 477, 496 | as listed |
| Wave-1 e2e smoke | 6 conversations, 11 blocks (not 13), 26 asks | `study/5b`; decisions.md FU13 | a3e01fb |
| First e2e run (study 1) | 6 bugs found, 50 fake calls | `study/1_e2e_result.md`; `wiki/sub-arm-v5.md` | a3e01fb |
| p11a review findings | 2 bug, 6 risk, 4 generality, 2 mismatch (plus 13, 14) | `review/p11a_review.md` | session 1 |
| p11b review findings | 35 (R1 11, R2 12, R3 12); 9 fail-open items | `review/p11b_review.md` | a3e01fb |
| Window fallback airline write | 26.8% then 8.5% after floor change; retail 0.6% then 0% | `wiki/prob-source-conflicts.md` | session 1 |
| Session-1 over-budget runs | F1a 186k, P11a 153k, P8b 148k, P7 136k (agent said 95k) | `retro/retro_2026-12-18.md` | session 1 |
| Session-2 over-budget runs | 0b 165k, 2-B6 133k, wave 1 126k, 2-B3 112k, R1 143k, R2 181k, R3 163k | `retro/retro_session2.md`, `usage_session2.md` | session 2 |
| Other over 100k | 6a plan.tex 107k, B3 109k, B5 115k, rundown writer 124k, 6b wiki 130k, H1 100k | `retro/usage_session2.md` | session 2 |
| Typical in-budget fix agent | 53k to 97k | `retro/retro_session2.md` | session 2 |
| Reviews in budget? | no: 3 reviewers 143k to 181k | same | wave 4 |
| Dollar cost | none recorded; no paid run | `decisions.md` | - |

Per-run totals for session 2: the pile has no sum. The usage table has about 100 rows, some "n/a".

## 5. Surprises, changes midway, mistakes

1. D1 fail-open bug. The coordinator's own brief told the agent to map `args['k']` to call-arg items of every tool with that argument name. Test fixtures had no shared names. Run 2b dropped 9 retail rules and no gate failed. A stand-in run caught it, not a test. Fixed by D2. (`retro/retro_session2.md` "After wave 4"; `decisions.md` D1, D2.)
2. Dropped rules are silent. Gates only catch over-blocking. G4 now lists drops, but nothing fails on them. (`wiki/prob-silent-rule-loss.md`.)
3. Prompt and checker drift, two rounds. Run 1: 18 airline stubs, all "Dict is not allowed". Run 2: 9 retail stubs from `derived_from` versus `args['k']`. The stand-in followed the prompt; the prompt was wrong. Response: generate the prompt section from the checker. (`wiki/prob-prompt-checker-drift.md`.)
4. Fake answers hide quality. 19 of 20 run-2c blocks come from a fake answer. 18 are `reply_neutral` answered "no". Agreement fell from 92% to 84% because of this, not rule quality. Earlier fake bugs: "yes" quoted the first source. (`wiki/prob-fake-answers.md`.)
5. Token overruns, both sessions. Cause: too many modules per agent, v4 glue, a brief naming a path that did not exist (wave 1, coordinator error). Agents misreport their tokens (P7 said 95k, harness 136k). (`retro/*`.)
6. Review split of 3 was still too coarse. Reviewers that confirm findings by running snippets cost 15 to 20k per module. (`retro/retro_session2.md`.)
7. `git stash` attempted by two agents (F1a, F2). Auto mode denied it. A stash would have taken all parallel work. Rule added to `briefs/common.md`. (`retro/retro_session2.md`.)
8. Cross-talk: F1a saw 4 false failures while F1b edited stage0.py. Fixes left wiring for each other, so one follow-up round of 3 agents was needed. (`retro/retro_session2.md`.)
9. User reversals: helper number cap called "ridiculous" and removed after run 1. Formula rundown rejected by the user (source is coordinator talk, not a file; `wiki/how-we-work.md` lint item 7). User: bad skips "shouldnt happen at all", so make them hard to write (FU2). (`decisions.md`.)
10. Design changes midway: tool tags moved from v4's table to an LLM tagger (a3e01fb); create/update guess by an English verb list (CREATE_WORDS) replaced by tagger plus type check after the effect council; drop policy changed from dropping to stubs (council_drops, user approved). (`decisions.md`; `council_effect/agreed.md`; `council_drops/agreed.md`.)
11. Run 2 airline lost the transfer rule that run 1 had, because questions were merged. v4 blocked it, v5 allowed. (`study/5c`, `5d`.)
12. Review boundary mislabelled. Open question said "after 9365db7"; p11b reviewed a3e01fb, so wave-4 fixes are unreviewed. (`decisions.md` Correction line.)
13. Block count 13 versus 11, traced to a stale number copied around. (`decisions.md` FU13 in `review/p11b_review.md`.)

## 6. Unsaid (questions for the user)

1. Is the "report" about the code and method only, or does it also present stand-in numbers as evidence? Session 3 says "report on stand-in results"; the pile says agreement is not a quality measure. Which claim should the report make?
2. "No real runs": off for good, or only out of scope for this work? (`decisions.md` says "not yet asked".)
3. Who reads the report, and what should they decide after reading it? The pile has no audience or goal.
4. Is the fake backend's weakness to be fixed in code (a better fake) before the report, or only disclosed?
5. Should the 3 open code items (dropped rule fails run, fail-open review after a3e01fb, airline transfer rule) be done first, or listed as open? The user said the code build is not finished.
6. Does the report compare v5 with v4 at all? A fair comparison needs the v4 live-DB rerun, which is a run.
7. What counts as "done" for the code build? The pile has no exit criteria.
8. Was C3.r5 really a v4 miss? The ground-truth final DB for that task was not checked.
9. What is the total cost of the build in tokens or dollars? The pile has per-run tokens, no sum, no dollars.
10. Is Sonnet 5.5 a fair stand-in for `gpt-5.3-codex`? Not known (`run_plan_finish.md`).
11. Commit the untracked run folders? They hold the only copy of the stand-in answers.
12. How were the 14 conversations picked, and are they representative? The pile does not say.
13. What did session 1 cost and find? Session 1 has a plan and logs but no result summary.
14. Which user wording may be quoted? Some user quotes live only in coordinator talk.

## 7. Contradictions

1. `rule_building/run_plan_finish.pdf` and `.tex`: stale rev 2 draft. `run_plan_finish.md` header also says "DRAFT rev 2, waiting for user approval", but `decisions.md` line 242 says rev 2 APPROVED. Treat the `.md` text as approved and the PDF as superseded.
2. `rule_building/plan.tex` line 228 says review "after commit 9365db7". `decisions.md` (Correction line) says "after a3e01fb". Confirmed. `wiki/how-we-work.md` line 56 and `wiki/prob-silent-rule-loss.md` line 22 repeat the wrong hash. Newest line (decisions.md) wins.
3. Blocks in the wave-2/3/4 smoke e2e: `decisions.md` wave 3 and wave 4 logs say 13 blocks; the pre-wave-5 log and `study/5b` say 11. 11 is right. Lines 327 and 406 were not corrected. Wiki lint item 3 names lines 313, 328, 408 (line numbers differ by one).
4. `wiki/sub-helpers.md` says at 9365db7 the helper cap on int literals, `range()` bounds and `**` exists. The user ordered it removed later; `wiki/dec-arithmetic.md` and `decisions.md` (L2) say removed at cbd4385. Consistent only if read by commit.
5. `wiki/sub-runtime-v5.md` says 17 tests; build log B1 reports 45. `language_spec` tests: 19 at cbd4385, 20 later (`wiki/how-we-work.md` lint item 6).
6. `wiki/sub-arm-v5.md` and `sub-smoke.md` describe smoke fixtures as 5 and 6 rules; `decisions.md` D-check gives airline 5/7/3/1/0, retail 6/7/2/0/0. Lint item 4, open.
7. `wiki/prob-source-conflicts.md` items 3 and 4 and `wiki/how-we-work.md` "Open as of" still show old states. Both carry SUPERSEDED marks, so the history is intact. The page was not extended for session 2.
8. `decisions.md` credits the helper cap to p11a F4; the council brief says session 1 (`wiki/how-we-work.md` lint item 3).
9. `wiki/index.md` header says session-2 commits are 5 and later docs are working tree. Git shows 3 more commits (85cb9b1, 12ce8a2, 179957e). The index is behind HEAD.
10. `wiki/prob-silent-rule-loss.md` says G4 is working tree; `git log` shows it was likely in 85cb9b1 ("run summary lists dropped rules and uncited sentences"). Not verified by diff.
11. Run 1 block split: `wiki/res-standin-runs.md` says 15 blocks, 14 from stubs only. `plan.tex` says airline/retail 9/6. They agree in total. The split between airline and retail is only in `plan.tex`.
12. Session 1 token claim: P7 95k (agent) versus 136k (harness). Resolved in `wiki/prob-token-budget.md`.
