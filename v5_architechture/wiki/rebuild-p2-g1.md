# Rebuild phase 2, group G1 (Stage 0 + Stage 1), 2026-12-19

History page. Sources: `rule_building/rebuild/p2/g1/log.md` (full event log), `next_time_g1.md`, the reviews in `p2/g1/reviews/`.

- On 2026-12-19, G1 built 9 modules blind (cases → Opus case review → Sonnet tests in a separate worktree → Sonnet builder → Opus code review): envload, ontology, backends, tagger, stage0, splitter, draft, draft_checks, stage1. Merged into `v5-extract` at the end of the day.
- About 1,800 G1 tests. All passed at merge, except 6 backends tests that wait on G3's `paid_gate`.
- Disputes: 5. The arbiter ruled every one "test wrong" (D-splitter-1, D-ontology-1, D-S1-1, D-draft_checks-1/2). The tests were fixed and the code kept.
- User ruling (UQ-G1-1): the generic `respond` tool is exempt from the ontology B16 original-name check.
- Incidents: the disk filled up (6 full worktrees, so use sparse checkout); a builder deleted /tmp pytest dirs; a reviewer ran third_party code outside pytest; usage credits ran out once; the lead context passed 120k. Lessons are in [pref-delegation](pref-delegation.md) and `next_time_g1.md`.
- Cost cuts from the planning session (user OK, 2026-12-19): reports at most 100 words, one builder per module, one review per module with no re-review, batched disputes, a lead hand-off at 120k.
- Open items for Session C: the amendment requests in `p2/g1/amendment_requests.md`, the conftest `_llmcache` flake, and the envload `_tools` seam.
