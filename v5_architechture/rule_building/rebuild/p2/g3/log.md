# G3 log (lead)

## 2026-12-19
- Worktrees: `/home/azureuser/wt/v5-p2-g3` (branch `v5-p2-g3`), `/home/azureuser/wt/v5-p2-g3-tests` (branch `v5-p2-g3-tests`), both from `v5-extract@bae2e0c`.
- Lane brief: `RB/p2/g3/lane_brief.md`.
- Lead decided: trace rows are written at the end of each case file; the lead joins them into `trace_rows.md`. Case-side open points go to `RB/p2/g3/notes/<module>.md` in the tests worktree; the lead moves them to `amendment_requests.md` / `user_questions.md`.
- Lead decided: Opus builder for paid_gate and guard only (as the user's first message says). fact_eval gets a Sonnet builder and an Opus reviewer, even though `module_map.md` pairs it with guard.
- conversation LEAD-1..3 ruled (see tests worktree `RB/p2/g3/notes/conversation.md`). LEAD-3: a dict `arguments` is taken as args, because real saved runs may store dicts and treating them as errors would change guard results.
