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
