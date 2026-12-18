# Problem: parallel agents breaking each other's tests

Category: Problems. Related: [token budget](prob-token-budget.md), [how we work](how-we-work.md).

- On 2026-12-18, the retro brief noted that parallel agents broke each other's full test runs, because edits were in progress (`v5_architechture/rule_building/retro/brief.md`, last line).
- The P11a review (2026-12-18) left `arms.py`, `tracker.py` and the runner out of scope, because "another agent is editing them" (`review/p11a_review.md`, "Scope").
- Mitigations seen in the logs, 2026-12-18: parts were given disjoint files (plan.md, "Parallel group"). F1a made minimal edits to `draft.py` (F1b's file) so tests stayed green. P5 added a new module instead of editing existing ones.
- Not recorded: a rule that says who runs the full suite and when. Not checked whether the later P9 and P10 agents hit the same issue.
