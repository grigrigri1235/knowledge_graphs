# Rebuild phase 2, group G2 (Stage 2 + formula), 2026-12-19

History page. Claims are dated and tied to commits. Details: `next_time_g2.md`, `rule_building/rebuild/p2/g2/log.md` (both at `v5-extract@f2c38bd`).

- On 2026-12-19, G2 built formula, helpers, stage2 and build with blind tests (about 1570 tests, all G2 non-XG tests passing at `f2c38bd`). Early merge of formula and helpers at `39c5c34` unblocked G1.
- Code reviews found fail-open holes the blind tests missed: a helper attribute store rewrote `math` for the whole process; NaN inside list operands; `events` positional plus `tool=`; stage2 reading kind keys only from `extra`. Each got blind tests before its fix.
- Shared test fakes written only from case lists drifted from the faked modules' contracts (build disputes D-G2-1..3). Lesson: a fakes writer reads the faked modules' contracts.
- Six full worktrees (1.4G each) filled the disk on 2026-12-19. Lesson: make phase worktrees sparse (skip tracked `predicate_correctness/output/`).
- Cost: the planning session set hard cuts on 2026-12-19 (lead hand-off at 120k, reports at most 100 words, no re-reviews). See `next_time.md` at `4d006b1`.
- Related: [rebuild-session-a](rebuild-session-a.md), [pref-delegation](pref-delegation.md).
