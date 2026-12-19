# Next time: start here (end of v5 session A, 2026-12-19)

Older versions: `git log -- next_time.md`.

## What v5 is
v5 turns a written policy (airline, retail) into rules that a guard checks before each agent step. Code builds an object map from the database and tool schemas. An LLM tags tools and writes rules, one policy chunk at a time. Code compiles the rules.
We only build code. No real-model runs. Every test and run is $0.

## State (branch `v5-extract`; local commits after bd10199 not pushed)
- Plan: `v5_architechture/rule_building/rebuild_plan.md`. Session A (phase 1) is DONE. Next is "Session B: phase 2", changed by "Speed changes" below.
- RB = `v5_architechture/rule_building/rebuild/`.
- Contracts v1 FROZEN (`3d0a670`): `RB/contracts/<module>.md` (21), merged `RB/contracts.md` (generated, do not edit). Post-freeze changes go in `RB/amendments.md` "Post-freeze" first, with a reason.
- Council merged: `RB/council/fixes.md` (lead rulings L1-L15) + `fixes_A1/A2/B.md` (158 rows). Every editor report and judgment call: `RB/council/fix_log.md`.
- User answered batch 1e: all A (`RB/user_batch/answers_1e.md`). Applied as `[1e:<n>]` tags. No `[pending` tags left.
- `RB/tools/trace.py` (run from RB) prints nothing: every fact has a B line or a `context only:` note.
- Skeleton (`fcfaef6`): `predicate_correctness/v5/`, 34 files, stdlib only, every body `raise NotImplementedError`. `pyproject.toml` = package `v5`, pytest `testpaths = tests/v5`.
- pytest: `~/.venvs/v5/bin/python -m pytest` (Python 3.12). Today 16 pass, 1 skip (`azure.identity` absent in the venv).
- `v5_architechture/rule_building/specs/question_style.md` restored from `v5-old` (Stage 1 prompt asset, stage1 P10).
- Skeleton placeholders are not contract. Builders replace them (`fix_log.md` "Step 1f"): guessed field names (ontology `Item.extra`: check `specs/O_format.md`; formula `Cond` nodes), empty tables (`FUNCTIONS`, `REFUSED_FORMS`, `PROMPT_CLAIMS`, `RUNTIME_CLAIMS`), `PROMPT_VERSION="0"`, stage2 submodule split, approximate B numbers in error text.

## Phase 2 DONE (2026-12-19, end of day)
- All three groups merged into `v5-extract` (last merge `d7d76bb`). Suite: 4444 pass, 1 fail, a few skips. The one failure is BLD-121: it needs the canned airline drafts fixture `tests/fixtures/v5_smoke/airline/`. That belongs to the Session C end-to-end lane.
- Group handoffs with their open items: `next_time_g1.md`, `next_time_g2.md`, `next_time_g3.md` (repo root). Read only their "open" sections.
- Arbiter batch for Session C (one Opus arbiter; it reads the spec, the contract and the test, never the code). Tests were changed on the test side after builder-side diagnoses, so check each change was right: G2 `372161e` (6 tests), G2 D-G2-X1..X3 (BLD-22/58/59 setup), G3 `a804c61` (tests fixed against the real backends).
- paid_gate merged with no Fable re-review (user said continue). Its 7 fixes are in `RB/p2/g3/reviews/paid_gate_fixes.md`. Session C's Fable spec-gap pass on paid_gate covers them.
- Next: Session C, using the first message below under "After phase 2". Apply "Revised cuts". Start in a fresh session at the next 5-hour window.

## Speed changes (user, 2026-12-19, from the planning session)
- No more design rounds on the contracts. No second council. (Done: fixes and 1e answers applied, frozen.)
- Keep the test case design round in phase 2 (Sonnet drafts the case list, Opus reviews it).
- Phase 2 runs as 3 parallel sessions, each in its own git worktree, each owning one lane group (below).
- Expected wall time: phase 2 about 2-3 h, phase 3 about 1-2 h.
- Skills: `disable-model-invocation` was removed from every skill, so leads and agents can load `chief-of-staff`, `tdd`, `improve-codebase-architecture` etc. Briefs may point agents to `~/.claude/skills/<name>/SKILL.md`.
- User batch rule: only questions whose answer changes what the guard blocks or allows, the cost, or the run shape go to the user. Anything a fact settles, or with no behavior effect, goes in the "lead decided" list.

## Phase 2: three parallel sessions (lane groups)
Every phase-2 lead and subagent reads `RB/briefs/phase2_common.md`. It holds the walls (blind tests, builders never edit tests, Fable arbiter, per-group files).
Each session owns its modules' files in `predicate_correctness/v5/` and `tests/v5/test_<module>_*.py`, and `RB/cases/<module>.md`. It never edits another group's files.
| group | modules | worktree branch |
|---|---|---|
| G1 Stage 0 + Stage 1 | envload, ontology, backends, tagger, stage0, splitter, draft, draft_checks, stage1 | `v5-p2-g1` |
| G2 Stage 2 + formula | formula, helpers, stage2, build | `v5-p2-g2` |
| G3 guard + runtime + paid gate | paid_gate (first), conversation, state, window, questions, fact_eval, guard, replay | `v5-p2-g3` |
Cross-group rules:
- Tests use only the public interface of the module under test. Where it calls another group's module, the test passes a fake through the contract's seam (callable, dataclass). It never waits on the other group's code.
- A needed contract change goes into the group's `RB/p2/gN/amendment_requests.md`. The item it blocks stops until the main session rules. Groups never edit the shared `RB/trace.md`, `RB/amendments.md`, `RB/contracts/` or `RB/disputes.md`. Never edit a frozen contract silently.
- Each group merges into `v5-extract` when its lanes are green. The end-to-end lane (plan Session B) runs after all three merge.
- G3 lands `paid_gate` before any agent runs guard code outside pytest.

First messages (one per session; each starts in its own terminal):
```
/chief-of-staff Phase 2, group G1 (Stage 0 + Stage 1) of v5_architechture/rule_building/rebuild_plan.md, per next_time.md "Phase 2". Make worktree branch v5-p2-g1 from v5-extract. Modules: envload, ontology, backends, tagger, stage0, splitter, draft, draft_checks, stage1, in module-map order. Per lane: Sonnet case designer, Opus case reviewer, Sonnet test writers, Sonnet builder, Opus code reviewer. Subagents under 100k tokens and well under 10 minutes, lead context under 200k. Read RB/briefs/phase2_common.md first and follow it (blind tests, tests worktree v5-p2-g1-tests, per-group files RB/p2/g1/). Merge into v5-extract when green. End with the handoff steps in next_time_g1.md.
```
```
/chief-of-staff Phase 2, group G2 (Stage 2 + formula) of v5_architechture/rule_building/rebuild_plan.md, per next_time.md "Phase 2". Make worktree branch v5-p2-g2 from v5-extract. Modules: formula (Opus builder), helpers, stage2, build. Per lane: Sonnet case designer, Opus case reviewer, Sonnet test writers, builder, Opus code reviewer (Fable for formula). Subagents under 100k tokens and well under 10 minutes, lead context under 200k. Read RB/briefs/phase2_common.md first and follow it (blind tests, tests worktree v5-p2-g2-tests, per-group files RB/p2/g2/). Merge into v5-extract when green. End with the handoff steps in next_time_g2.md.
```
```
/chief-of-staff Phase 2, group G3 (paid gate + guard + runtime) of v5_architechture/rule_building/rebuild_plan.md, per next_time.md "Phase 2". Make worktree branch v5-p2-g3 from v5-extract. paid_gate first (Opus builder), then conversation, state, window, questions, fact_eval, guard (Opus builder), replay. Per lane: Sonnet case designer, Opus case reviewer, Sonnet test writers, builder, Opus code reviewer (Fable for paid_gate and guard). Subagents under 100k tokens and well under 10 minutes, lead context under 200k. Read RB/briefs/phase2_common.md first and follow it (blind tests, tests worktree v5-p2-g3-tests, per-group files RB/p2/g3/). Merge into v5-extract when green. End with the handoff steps in next_time_g3.md.
```

## Session C status (2026-12-19)
Session C part 1 handed off. Next lead: start at `v5_architechture/rule_building/rebuild/session_c/handoff.md`.

## After phase 2: Session C (one session)
Runs only after G1, G2 and G3 have all merged into `v5-extract`.
```
/chief-of-staff Session C (end-to-end lane + phase 3) of v5_architechture/rule_building/rebuild_plan.md, per next_time.md "After phase 2". Read RB/briefs/phase2_common.md first and follow it. Start only if G1, G2 and G3 are all merged into v5-extract. (1) Merge the per-group files RB/p2/g*/ into the shared RB/trace.md, RB/amendments.md and RB/disputes.md, rule on the open amendment requests, and send one user batch only if the batch rule lets anything through. (2) End-to-end lane with the same lane roles as phase 2: cases from Stage 0 to the guard, on a made-up domain and on airline and retail with canned drafts. (3) Phase 3 in parallel: Fable spec-gap reviewers, one per slice of about 300-600 lines of new code, high or xhigh effort, reading the spec and the new code, blocker gaps go back as a case plus a fix; then the stand-in run: replay about 10 saved airline conversations from data/partner_runs, Sonnet 5.5 medium plays gpt-5.3-codex for the tagger and Stage 1 answers, Haiku 5.5 plays gpt-6-luna for the run-time questions, many agents in parallel, output in a new folder predicate_correctness/output/v5_rebuild_standin/. (4) Short report: Sonnet writes .tex to PDF, Opus reviews it, check the rendered pages. Subagents under 100k tokens and well under 10 minutes, lead context under 200k.
```

## Suggested skills
- `chief-of-staff` (lead role; wiki at `v5_architechture/wiki/`).
- `tdd` for case designers and test writers.
- `codebase-design` as review criteria only.
- `handoff` at the end of each session.

## Revised cuts (user, 2026-12-19, after the usage spike)
Reviews found real bugs that green tests missed, so one review per module stays. Everything else is cut:
- No new case lists or tests in phase 2. Session C writes end-to-end cases only.
- One builder agent per module. One code review per module (Opus low or medium; Fable only for formula, guard, paid_gate). No re-review after fixes: tests plus a grep of the fixed lines decide.
- Disputes: one Opus arbiter, batched.
- Leads take few turns, launch agents in batches, and read only short reports.
- Session C: the Fable spec-gap review covers only formula, guard and paid_gate. The other modules get one Opus pass against the spec, sliced by stage.
- Run at most two groups at a time. Watch the 5-hour usage window.

## Lessons from session A
- Small slices work: merge agents about 62k tokens / 2 min; editors 40-70k / under 90 s.
- Parallel editors drift on shared seams (step index `i` vs `Step`, yes/no vs block/allow). After any interface change, grep every contract and file for the old form.
- Sonnet editors often do not re-read. Lead grep checks catch stale lines.
- Earlier: 9 agents passed 100k when slices were too big; the 6-agent council cost about 850k tokens.

## Hard limits (user, 2026-12-19)
- Main session context never past 200k. Hand off before. Read reports, not files. Log reports in RB files, not chat.
- Subagents under 100k tokens and well under 10 minutes. Cut work smaller, run more in parallel.
- Reviews: one reviewer per slice (Fable for subtle modules, Opus otherwise). Slices about 300-600 lines.

## The user's rules
- Many subagents in parallel. Sonnet writes, Opus and Fable judge.
- Design questions go to the user, batched, numbered, each with a recommendation. The user does not review contracts.
- A hole caused by what the model writes is fixed in the Stage 1 prompt only.
- Anything the user reads: `.tex` to PDF. Check rendered pages first.
- Chat is short and plain.
- Commits are local, with named paths. Never `git add -A`. Ask before pushing.
- Never write to `predicate_correctness/output/` except a new run folder.
- No agent imports or runs `vendor/`, `third_party/` or `v5-old` code outside pytest with the conftest guard.

## Key paths
| Path | What |
|---|---|
| `v5_architechture/rule_building/rebuild_plan.md` | The plan (Session B = phase 2). |
| `RB/contracts.md`, `RB/contracts/` | Contracts v1 (frozen). |
| `RB/amendments.md` | Changes after freeze. |
| `RB/council/fixes.md`, `fix_log.md` | Rulings and edit log. |
| `RB/module_map.md` | Modules, files, lane order. |
| `RB/briefs/` | Agent briefs (merge, editor_fix, followup, apply_1e, skeleton, ...). |
| `v5_architechture/rule_building/decisions.md` | Decision log. |
| `v5_architechture/wiki/index.md` | Wiki (prefs + history). |

## Added 2026-12-19 (Session C part 3, wiki pass)
- Before any paid run, apply the stand-in top 3 fixes (`RB/session_c/standin_results.md` section 5): cancel_within_24h as DB code, rule 5 S47 branch + K2 + window, K3 window search. Not applied as of 2026-12-19.
- A3 review items await the user (`RB/session_c/reviews/review_A3_multicall.md`): F1 bad JSON args mid-list, F2 cap override per call vs per message, F3 old guards run all N calls.
- zero_cost_guard footer noise (found 2026-12-19, at 9f0d33c): `tests/v5/test_zero_cost_guard.py::test_reset_counter_keeps_guard_on` opens a socket on purpose, and the guard refuses it. It is the last test to reset the counter, so the full-run footer always shows "refused 1 (socket=1)". A real leak would hide behind it. Fix (awaiting user yes): reset the counter in teardown. The guard log (conftest.py:44) has counts only, no stack trace. test_backends_c.py and test_build_xgroup.py each add "other=1", not checked.
