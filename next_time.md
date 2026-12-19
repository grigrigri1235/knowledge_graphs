# Next time: start here (end of v5 session A, 2026-12-19)

Older versions: `git log -- next_time.md`.

## What v5 is
v5 turns a written policy (airline, retail) into rules that a guard checks before each agent step. Code builds an object map from the database and tool schemas. An LLM tags tools and writes rules, one policy chunk at a time. Code compiles the rules.
We only build code. No real-model runs. Every test and run is $0.

## State (branch `v5-extract`, not pushed after bd10199)
- The plan is `v5_architechture/rule_building/rebuild_plan.md`. Read it whole. This session owns it now (the planning session stopped editing it).
- Step 0 is done. Old code is at tag `v5-old`.
- Phase 1 work lives in `v5_architechture/rule_building/rebuild/` (call it RB). Done:
  - 1a/1a': `facts/sec_*.md` (564 facts), `v4_inventory_a.md`, `v4_inventory_b.md`.
  - 1b: `module_map.md` (21 modules; Opus builders: `paid_gate`, `formula`, `guard`), `gaps_resolved.md` (section A = user items), `contracts/<module>.md` v0 after the seam merge (`seam_decisions.md` S1-S54), merged `contracts.md` (generated; edit the per-module files).
  - 1c: `traps.md` (92 findings: 74 covered, 8 void, 10 not covered).
  - 1f part: `predicate_correctness/tests/v5/conftest.py` $0 guard + `test_zero_cost_guard.py` (17 pass). `trace.md` + `tools/trace.py` (24 facts still MISSING, listed in `editor_open.md`).
- 1d council: all 6 files in and committed (`A1_fable`, `A1_opus`, `A2_fable`, `A2_opus`, `B_fable`, `B_opus`). Fable wins disagreements.
- A2 Fable blockers: A2-F1 (atom used plain and under NOT in one rule gets no twin; fail open), A2-F2 (all-dropped chunk gets three different results), A2-F3 (= A2-O1; Fable fix: drop the `events(tool=)` rewrite, needs amendment A3).
  - Known blockers: A1-F1 (guard loads a failed build; fix: `build_ok.json` marker), A1-F2 (Stage 2 drops miss gate 6), A2-O1 (`events(tool=)` real vs O names; scope + state filter), A2-O2 (draft_checks round cap too low), B-F1 (multi-call or zero-step message not ruled).
- Extra blockers from the late files: B-O1 (bare item names have no run-time binding rule; a missing record must give `missing_record`, never None), A1-O2 (child processes escape the paid gate; `sitecustomize` bootstrap).
- Not done: 1d merge + fixes, 1e user batch, 1f skeleton + final commit.

## Next: finish Session A (one short session)
1. Merge council files into `RB/council/fixes.md`. Rule: Fable wins a disagreement. Split the merge by slice (A1, A2, B): one Opus medium agent per slice, reading only that slice's two `council/*.md` files and its `editor_open.md` rows. It also rules on B-F5, B-F8, B-F15 that B_fable left "not checked".
2. Sonnet editors apply `fixes.md` to the contracts, one per drafter group (same groups as `briefs/editor.md` used). Then rerun `tools/trace.py` and regenerate `contracts.md`.
3. 1e: one numbered user batch as `.tex` to PDF: `gaps_resolved.md` section A (U1-U10, X.1-X.12), council user items, plus: restore `lessons/question_style.md` from `v5-old` as a Stage 1 prompt asset (S54); install pytest into which env (none has it; the test used `PYTHONPATH=/tmp/v5_pytest_pkgs`). Each item with a recommendation.
4. After the answers: apply them, freeze contracts v1 (later changes go in `amendments.md`), skeleton by 3-4 Sonnet low agents (`predicate_correctness/v5/`, bodies `raise NotImplementedError`, `pyproject.toml` package `v5`), check `pytest` collects `tests/v5/`, commit.

Suggested first message:
```
/chief-of-staff Finish Session A of v5_architechture/rule_building/rebuild_plan.md from next_time.md: merge council files into fixes.md, apply fixes, user batch PDF, then freeze + skeleton. One reviewer per slice, small slices, subagents under 100k tokens and well under 10 minutes, lead context under 200k. End with the handoff steps.
```

## Speed changes (user, 2026-12-19, from the planning session)
- No more design rounds on the contracts. Apply the council fixes and the 1e answers, then freeze. No second council.
- Keep the test case design round in phase 2 (Sonnet drafts the case list, Opus reviews it).
- Phase 2 runs as 3 parallel sessions, each in its own git worktree, each owning one lane group: (1) Stage 0 + Stage 1, (2) Stage 2 + formula, (3) guard + runtime + paid gate. The lead of Session A writes the three first messages into this file at freeze time.
- Expected wall time: finishing Session A about 1 h, phase 2 about 2-3 h, phase 3 about 1-2 h.
- Skills: `disable-model-invocation` was removed from every skill (2026-12-19), so leads and agents can load `chief-of-staff`, `improve-codebase-architecture` etc. themselves. Briefs may also point agents to `~/.claude/skills/<name>/SKILL.md`.
- User batch rule from now on: only questions whose answer changes what the guard blocks or allows, the cost, or the run shape go to the user. Anything a numbered fact already settles, or with no behavior effect, goes in the "lead decided" list.

## Lessons from session A
- Subagent slices were too big. 9 agents passed 100k tokens. Keep each reader to about 600 contract lines plus its facts.
- The 6-agent council cost about 850k tokens.

## Hard limits (user, 2026-12-19, end of session A)
- The main session's context must never grow past 200k. Hand off before that. Read reports, not files. Log reports in RB files (`seam_log.md`, `editor_open.md`), not in chat.
- Subagents must be short: under 100k tokens and well under 10 minutes each. 10 minutes and 200k tokens is far too much. Cut the work into smaller slices and run more agents in parallel.
- Reviews: one reviewer per slice (Fable for subtle modules, Opus otherwise), no paired Fable+Opus council. Slices small (about 300-600 contract lines each), so use more reviewers. User confirmed 2026-12-19.

## The user's rules
- Use many subagents in parallel. Sonnet writes, Opus and Fable judge (commit 4838d33). Details in the plan.
- Design questions go to the user, batched, numbered, each with a recommendation. The user does not review the contracts.
- A hole caused by what the model writes is fixed in the Stage 1 prompt only.
- Anything the user reads: `.tex` to PDF. Check the rendered pages first.
- Chat is short and plain.
- Commits are local, with named paths. Never `git add -A`. Ask before pushing.
- Never write to `predicate_correctness/output/` except a new run folder.
- No agent imports or runs `vendor/`, `third_party/` or `v5-old` code outside pytest with the conftest guard.

## Key paths
| Path | What |
|---|---|
| `v5_architechture/rule_building/rebuild_plan.md` | The plan. |
| `v5_architechture/rule_building/report/report_full.tex`, `report/full/sec_*.tex` | The spec. |
| `RB/briefs/` | Agent briefs (common, design lead, drafter, editor, council). |
| `RB/contracts/`, `RB/contracts.md` | Contracts v0. |
| `RB/council/` | Council findings. |
| `v5_architechture/rule_building/decisions.md` | Decision log, "Session A". |
| `v5_architechture/wiki/index.md` | Wiki (prefs + history). |
