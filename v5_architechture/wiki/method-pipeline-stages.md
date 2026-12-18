# Method: pipeline stages 0 to 3

Category: Method. Related: [ground first](method-ground-first.md), [O type tree](method-o-type-tree.md), [sub: stage0](sub-stage0.md), [sub: stage1](sub-stage1.md), [sub: stage2 rules](sub-stage2-rules.md), [sub: stage2 facts](sub-stage2-facts.md), [sub: arm v5](sub-arm-v5.md).

Source: `v5_architechture/rule_building/plan.md` (approved 2026-12-18) and the "Settled" list in `decisions.md`.

| Stage | Who | Input | Output |
|---|---|---|---|
| 0 | code | DB JSON + tool schemas, domain name | O layer 0 (`O0.json`) |
| 1 | LLM, per policy chunk | O so far + one chunk | a draft: rules, added O items, subtypes, helpers |
| 2 | code | drafts | v4's three files (rule set, facts, questions) + rule table, checked by v4 validators |
| 3 | code | those files | guard arm `tracker_v5` |

## History
- On 2026-12-17/18, the order of work was set: build stages 2-3 first against a small hand-made O and a fake draft. Stages 0-1 came after the deep pass on O.
- On 2026-12-17/18, paths were set: design notes in `v5_architechture/`; code in `predicate_correctness/tracker/extract/`; outputs in `predicate_correctness/data/v5/{domain}/`. `data/rules/` is frozen by a hash manifest.
- Domains: airline and retail, same pipeline, no per-domain hand edits.
- Bookkeeping fields (blocking_value, rules, policy, rule table) are filled by code, not the LLM.
- On 2026-12-18, the plan split work into parts P1-P11, L1-L3, F1a-F1b. See [how we work](how-we-work.md).
- No paid call was made as of 2026-12-18. Smoke tests use a fake LLM. See [sub: smoke](sub-smoke.md).
- Stage 1 model: `gpt-5.3-codex` (user decision, 2026-12-18). The plan text said the model would be chosen at the first paid run. That line is SUPERSEDED by the decision.
