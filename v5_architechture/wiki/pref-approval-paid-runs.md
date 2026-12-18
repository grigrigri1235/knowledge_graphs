# Preference: approval before plans, edits and paid runs

Category: User preferences. Related: [how we work](how-we-work.md), [stage 1 sub](sub-stage1.md).

- User's global instructions, read 2026-12-18: do not edit code or execute without manually approving the plan. After writing a plan, present it and wait for explicit confirmation.
- `next_time.md` (read 2026-12-18): grill first, then plan, then stop for approval before any edit or run. No paid call or push without asking.
- v5 logs: no runs in the plan. The plan was approved on 2026-12-18 with $0 smoke tests only. A Stage 1 real run costs cents and needs a separate ask (plan.md, "Not in this plan").
- Enforced in code, 2026-12-18 (P7 log): the real backend refuses to start unless `--i-approve-paid-run` is given, the approval words check passes, and `--max-usd`, `--max-calls`, `--effort` and both prices are set. None are assumed.
