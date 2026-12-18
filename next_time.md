# Next time: start here (written 2026-12-18, end of v5 session 2)

Older content of this file (lit review, governance score, paper notes) is in git history: `git show 12ce8a2:next_time.md`.

## First message to the user (send this right after reading this file)
Send the user this, as your first message, before doing anything else:

> Last session (2026-12-18) ended with these reports:
> - Method, current (rev 3): `/home/azureuser/code_projects/v5_architechture/rule_building/plan.pdf`
> - Formula language + council result: `/home/azureuser/code_projects/v5_architechture/rule_building/formula/formula_and_council.pdf`
> - Session-2 run plan: `/home/azureuser/code_projects/v5_architechture/rule_building/run_plan_finish.pdf`
>
> Open questions for you:
> 1. Should a dropped rule fail the stand-in run? (I recommend yes.)
> 2. A fail-open review of the code after `a3e01fb` before any paid run? (I recommend yes.)
> 3. The report: on stand-in results now, or after the paid gpt-5.3-codex run?
> 4. The paid run (after $0 checks).
> 5. Commit the stand-in run folders under `predicate_correctness/output/` or leave them untracked?

## State in one paragraph
Branch `v5-extract`, local commits `a3e01fb` .. `12ce8a2` (7 commits), plus the commit of this file. NOT pushed: the remote only has the 13:56 "sync" commit `667bfd0`. A sync job on this machine commits and pushes by itself sometimes. No paid call was made; the user said no paid runs in session 2. Last full check (commit `8e2bd1a`): 46 modules, 1253 tests pass, `proof_gates.sh light` passes, G1 equals the baseline. `85cb9b1` only added the run-summary lists in `scripts/v5_standin.py`; its module tests pass; the full suite was not rerun after it.

## Read first (pointers, don't copy)
- **Memory:** `v5_architechture/wiki/index.md`. It has dated pages. Start with `how-we-work.md` ("End of session 2"), `res-standin-runs.md` and `prob-silent-rule-loss.md`.
- **Decisions:** `v5_architechture/rule_building/decisions.md`. The newest line wins. Session 2 starts at "User decisions 2026-12-18 (session 2)". The open questions are the last lines.
- **Method, current:** `rule_building/plan.pdf` and `plan.tex`, rev 3. `plan.md` is the session-1 history.
- **Session-2 run plan:** `rule_building/run_plan_finish.md`. Waves 0-6 are done. Wave 7, the report, is open.
- **Results:** `rule_building/study/5a`..`5e`. Run 2c is in `5e_standin_run2c_e2e.md`.
- **Councils:** `council_effect/agreed.md` (create vs update) and `council_formula/result.tex` (formula language).
- **Reviews:** `review/p11b_review.md`, the triage plus follow-ups FU1-FU13.
- **Agent rules:** `predicate_correctness/tracker/extract/AGENTS.md`, plus `rule_building/briefs/common.md` (fix agents), `briefs/review_common.md` (reviewers) and `briefs/standin.md` (stand-in model).
- **Document style:** `rule_building/style/v5doc.sty`. Use it for every user PDF.
- **Retro and token use:** `retro/retro_session2.md` and `retro/usage_session2.md`.

## Open, ask the user first (pipeline matters go to the user)
1. Should a dropped rule fail the stand-in run, like the stub-rate gate (exit 5)? A dropped rule fails open. Coordinator: yes.
2. Run a fail-open review of the code after `a3e01fb`, before any paid run. p11b reviewed `a3e01fb`, so the wave-4 fixes in `9365db7` and everything later are unreviewed. Use 5-6 reviewers with at most 3-4 modules each, covering at least:
   - `fact_eval.py` (`_run_part`, `_bind`) and `expr.py`;
   - `ontology.py` (`field_problems`, `computed_derived_from`) and `draft.py` (`_args_reads`);
   - `tagger.py`, `stage0.py` and the unknown-effect path in `window.py`.

   Also cover the wave-4 fixes: `if_nonexistent` polarity, the bad-skip stub rule, and the stand-in quote-check skip. Reason: D1 put in a fail-open bug (9 retail rules dropped) that only a stand-in run caught. Coordinator: yes.
3. The report via `/write-claude-leads`: on stand-in results now, or after the paid gpt-5.3-codex run?
4. The paid run. First, at $0:
   - check that the tagger has a gated real-backend path;
   - check the tagger and draft schemas against Azure strict-mode rules;
   - propose a 1-chunk canary.
5. Commit the stand-in run folders, or leave them untracked (see "Run folders")?

## Known gaps (not checked or not fixed)
- Rule quality is not measured. The fake question backend decides 19 of the 20 run-2c blocks.
- About 28 airline and about 25 retail policy sentences are uncited. They are not sorted into descriptions vs real misses.
- Known misses:
  - airline run 2 wrote no transfer rule;
  - retail "modify items only once" (S33) has no rule.
- The claim that retail variants have no product field in O comes from the stand-in only. It is not checked.
- Helpers have no time limit. The user chose that knowingly, and all council members flagged it as a risk.

## Run folders (untracked, under `predicate_correctness/output/`; a stand-in will not write the same answers twice)
- `v5_standin/` = run 1; `v5_standin_run2/` = original run-2 answers; `v5_standin_run2b/` = failed build (D1 bug); `v5_standin_run2c/` = the one to use (run-2 answers recompiled after D2); `v5_e2e/` = smoke-rule guard run.
- `output/` is excluded from commits by the agreed rule, so these folders hold the only copy of the stand-in answers.

## How the user works (also in wiki: pref-*.md, how-we-work.md)
- Chief-of-staff mode: all work goes to background subagents.
  - Briefs have at most 3 deliverables and 1-2 modules, point to files, and aim at about 100k tokens.
  - Agents run only their own tests. One named checker runs the full suite and proof gates while nothing else runs.
  - Expect a follow-up round for cross-file wiring after a parallel fix round.
- Code matters: the coordinator decides. Pipeline matters: the user decides. Explain in plain words with a concrete example. The user asks again when a term is unclear.
- Councils are Fable/Opus/Sonnet, or 2 Fable + 1 Opus, in phases: alone, then meet. An independent Fable can break a tie.
- User PDFs: `.tex` with `v5doc.sty`, no shrunken fonts, a page limit means cutting content, and render to PNG and look before handing over.
- Commits: local at checkpoints, named paths only, never `git add -A`. Keep `output/` and `refactor_baseline/runs/` out. No push without asking.
- Chat: very short, point first, plain words.

## Suggested skills
- `chief-of-staff`: load at the start. It is the working mode.
- `write-claude-leads`: for the report, open question 3. Subagent writers also use it.
- `grilling`: if a new design question needs stress-testing before a council.
- `handoff`: at the end of the next session.
