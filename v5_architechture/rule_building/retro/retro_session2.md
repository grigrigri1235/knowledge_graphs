# Retro, session 2 (2026-12-18): over-budget runs in waves 0-3
Sources: retro/usage_session2.md (harness numbers), the briefs (briefs/common.md and the Agent prompts), the agents' final reports, decisions.md build logs 2-*.
Coverage: 4 of 15 runs (the over-budget ones). Transcripts were not read.

## Over budget
| Run | Tokens | Tool calls | Likely root cause |
|---|---|---|---|
| 0b v4 deps audit | 165k | 51 | Breadth: "everything reachable from Stage 0 through the arm" is a whole-repo trace, like the P11a review. One context held both build-time and run-time layers. |
| 2-B6 acceptance test | 133k | 30 | Built a new fixture env package from nothing (DB, tools, policy, tagger answer, drafts) and the full chain in one brief. |
| wave 1 e2e | 126k | 40 | The brief named a path that does not exist ("offline runner with --arms"). The agent had to find offline_eval, learn it, and patch around 3 bugs. Coordinator error. |
| 2-B3 guard wiring | 112k | 36 | v4 glue (guard/tracker.py), the known cost driver (first retro). Slightly over. |

## In budget (57k-95k, 5-21 tool calls)
2-B1, 2-B2, 2-B4, 2-B4a, 2-B5, 2-C, 2-S2, wave 3 checker. All had: one study note or build log as the API source, briefs/common.md for rules, 1-2 modules, 3 deliverables.

## Changes made (coordinator, 2026-12-18)
- AGENTS.md: reuse the made-up fixture domain (tests/fixtures/v5_nodeps) instead of building new ones; how v5 runs end to end (scripts/v5_e2e.py, scripts/v5_smoke.py; the τ-bench runner cmd_run is two-domain only).
- Coordinator rule: audits and reviews split by layer (build time vs run time), as reviews already are.
- Coordinator rule: before a run brief, confirm the entry point exists (one grep), or tell the agent to stop and report at once if it does not.
