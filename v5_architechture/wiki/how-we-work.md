# How we work: subagents, token budget, councils, build log

Category: Method. Related: [token budget problem](prob-token-budget.md), [parallel edits](prob-parallel-edits.md), [councils](pref-councils.md), [delegation](pref-delegation.md), [approval](pref-approval-paid-runs.md).

## Subagent rules (user's global instructions, read 2026-12-18)
- Plans are split into many tiny parts that allow parallel subagents.
- Each subagent aims at 100k tokens. More means another subagent.
- The coordinator's context is sacred. It knows enough to delegate and to answer a subagent.
- No code edit or execution before the user approves the plan.
- Agents do not write report files. They return findings in their final message.

## Roles used in v5 (plan.md, 2026-12-18)
- Opus medium: format design (P1, P6, L3, F1a), Stage 1 prompt (P7), review (P11).
- Sonnet medium or high: builders (P2-P5, P8-P10), lesson mining (L1, L2).
- Councils of Fable, Opus, Sonnet: see [councils](pref-councils.md).
- Skills the user named on 2026-12-18: `/chief-of-staff` for general subagent work, `/write-claude-leads` for the final report.

## Parts and order (plan.md, 2026-12-18)
P1 (O schema) first. Then P2 to P5 in parallel, then P6, then P7 and P8, then P9, P10, P11. L1 and L2 start at once. L3 must finish before P7. F1a and F1b were inserted after the user's Q3 and Q4 answers.

## Build log, by date
- 2026-12-15: workflow brainstorm (`rule_building/workflow.md`), [method](method-ground-first.md).
- 2026-12-17/18: grilling, rounds 1 to 7, decisions logged in `rule_building/decisions.md`.
- 2026-12-17/18: window councils 1 to 3, [record](council-window.md).
- 2026-12-18: plan approved. Parts P1-P10a, F1a, F1b, fixes and review P11a built or logged (all in `decisions.md`, "Build log" sections). Retro on budget overruns written.
- 2026-12-18: council on failed parts produced `council_drops/agreed.md`. Later that day the user APPROVED it and implementation began (PENDING is SUPERSEDED).
- 2026-12-18: window rates measured twice ($0), [fallback problem](prob-window-fallback.md).
- Code state on 2026-12-18: all v5 code was uncommitted in the working tree. Last commits were "sync" commits.

## Open as of 2026-12-18
- Approve or change `council_drops/agreed.md`.
- Review gaps not logged as fixed: [list](prob-review-gaps.md).
- Final report writing; first paid Stage 1 run (needs approval); v4 rerun with live DB.

## Session 2, 2026-12-18
- On 2026-12-18 all v5 code was committed as `27540c7` on branch `v5-extract` (not pushed). This supersedes "Code state on 2026-12-18: all v5 code was uncommitted" above.
- On 2026-12-18 the user approved run plan rev 2: `rule_building/run_plan_finish.md` (PDF beside it). User decisions logged in decisions.md, "User decisions 2026-12-18 (session 2)".
- On 2026-12-18 the coordinator changed one habit: study agents write notes to `rule_building/study/*.md` and return a short summary, so later briefs can point to the notes.
- Token use per run (harness numbers): `rule_building/retro/usage_session2.md`.
