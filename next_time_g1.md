# Next time: G1 (Stage 0 + Stage 1), stopped 2026-12-19 on usage limit

Worktrees: W = /home/azureuser/wt/v5-p2-g1 (branch v5-p2-g1), T = /home/azureuser/wt/v5-p2-g1-tests (branch v5-p2-g1-tests). Both sparse: output/ and handbook/ left out (disk was full).
Read first: RB/briefs/phase2_common.md, RB/p2/g1/README.md, RB/p2/g1/log.md (full history), the role briefs in RB/p2/g1/.

## State
- Cases: all 9 modules written and Opus-reviewed (RB/cases/*.md).
- Tests: all 9 modules written blind, committed in T, merged into W.
- Done and review-accepted: envload 123/123, backends 133/139 (6 wait on G3 paid_gate), splitter 130/130, tagger 129/129.
- ontology: builder died on the usage limit. Uncommitted partial `v5/ontology/names.py` in W. 63/364 pass. Next: Sonnet builder continues (names.py, then from_dict/to_dict/load/save, then validate), then Opus review.
- stage0: tests ready (160). Builder starts after ontology is green.
- draft, draft_checks, stage1: tests ready (314, 190, 129). Blocked on G2 formula (G2 helpers green at v5-p2-g2 f99d60f). Bring G2 code in only once G2 merges formula+helpers into v5-extract (merge v5-extract into W).
- Open, for the main session: AR-splitter-1, AR-ontology-1/2, AR-stage1-1/2, AR-draft-1, AR-stage0-1 (RB/p2/g1/amendment_requests.md); UQ-G1-1 (user_questions.md). No dispute is open (D-splitter-1 ruled).
- trace_rows.md not filled yet: copy each case file's `## Trace` section in.
- Retro candidates: stage1 case reviewer (132k) and stage0 case reviewer (112k) went over budget.

## Then
Merge v5-p2-g1 into v5-extract with named paths when all G1 tests pass and reviews accept. Add a wiki history page (v5_architechture/wiki/) and index line.
