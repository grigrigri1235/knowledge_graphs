# G1 log

## Lead decisions (2026-12-19)
- L-G1-1. Worktrees live at `/home/azureuser/wt/v5-p2-g1` (W) and `/home/azureuser/wt/v5-p2-g1-tests` (T), both from `v5-extract@bae2e0c` (code = skeleton `fcfaef6`).
- L-G1-2. Case files and `RB/p2/g1/` live in W. Only the lead commits, with named paths. Subagents never commit. Reason: parallel agents in one worktree fight over the git index.
- L-G1-3. `RB/briefs/common.md` says RB = `rule_building/`. `phase2_common.md` says RB = `rule_building/rebuild/`. Phase 2 brief wins.
- L-G1-4. draft, draft_checks and stage1 call `formula` and `helpers` (group G2) directly, not through an injected seam. Their tests use the real `formula`/`helpers` public interface as their contracts describe it. Those tests fail until G2 lands formula and helpers. Their builders start after G2's code is merged into W. backends B18 needs `paid_gate.refuse` (G3) the same way.
- L-G1-5. Test agents may also read the contracts of the modules the module under test calls (for example `contracts/formula.md` for draft). Contracts are not code.
- L-G1-6. Each case file ends with a `## Trace` section (fact id → case ids). The lead copies them into `trace_rows.md`.

## Events
- 2026-12-19 backends cases: designer 125, Opus review 123 live (+2, -4, 20 fixed). Ready. Slices A 1-41, B 42-68+116-127, C 69-115. Gaps: RealBackend check order, callable exception wrap, B9 'differs' (no amendment).
- 2026-12-19 envload cases: 110 live after Opus review (12 fixed, +1, -8). Slices A 1-31, B 32-78, C 79-118. Gaps Q1 TAU_BENCH_DIR='' , Q3/Q4 tool file imports litellm / non-static invoke: no behavior effect on guard; lead leaves untested.
- 2026-12-19 tagger cases: 125 live after Opus review (20 fixed, +1, -2). Slices A 1-36, B 37-59+112-127, C 60-111. Open (no behavior effect): Q1 Tag.reason = log detail?, Q2 empty name, Q3 tagger_request raises?, Q4 TagResult.answer for non-text backend answer (build writes answer.txt: note for G2 build/Session C).
- 2026-12-19 backends tests committed in T (a 40, b 55 collected, c 44). 3 pass on skeleton (class hierarchy, import scan): accepted. Writers note AnswerPending/StaleAnswer attrs must be set by builder.
- 2026-12-19 splitter cases: 128 live after Opus review. AR-splitter-1 filed (B5 self-contradiction; SPL-48 held). Literal B9 kept: 'Plan B. Next step.' is one sentence (SPL-127). Slices A 1-34, B 35-82+126-129, C 83-125.
- 2026-12-19 DISK FULL incident: / hit 0 bytes (6 phase-2 worktrees x 1.4G, mostly tracked predicate_correctness/output). Lead removed output/ and handbook/ from W and T and set sparse-checkout excluding them (git sparse-checkout disable restores). Freed about 2.6G. envload builder deleted old /tmp/pytest-of-azureuser dirs: may touch other sessions' pytest temp dirs (reported to user).
- 2026-12-19 splitter tests (130; SPL-92 passes on skeleton: frozen dataclass, accepted) committed in T, merged.
- 2026-12-19 backends built 8383c90: 133/139, 6 fail only on paid_gate (G3). envload built 730bfc2: 123/123. Tests-path check clean for both.
- 2026-12-19 ontology cases: 353 after Opus review (29 fixed, +4). B20/B22 no contradiction (ONT-99 stays). AR-ontology-1, -2 filed. 6 writer slices of about 60.
- 2026-12-19 stage1 cases: 131 live after Opus review (42 fixed, +1, -4). O_BASE fixture was wrong (fixed). AR-stage1-1, -2 filed. Lead decides: P10 "section 2" = template + worked example (S1-125/127 pin it); `.partial.calls` on a raising call not pinned. Reviewer used 132k tokens (over budget): retro candidate.
