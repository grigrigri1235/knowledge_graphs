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

## Wave 4 (added 2026-12-18)
| Run | Tokens | Tool calls | Likely root cause |
|---|---|---|---|
| R1 review | 143k | 29 | 7 modules plus specs in one context. |
| R2 review | 181k | 43 | 6 modules plus the prompt plus the lessons file; 11 findings run as snippets. |
| R3 review | 163k | 59 | 8 files, never reviewed before; deep v4 glue (tracker.py, block_message.py). |
- Pattern: split into 3 was still too coarse. A reviewer that confirms findings by running snippets costs about 15-20k per module.
- In budget: all 9 fix agents and 3 follow-ups (53k-97k). Each pointed at one review section and owned 1-2 files.
- Cross-talk: F1a ran tests.test_extract_stage0 while F1b edited stage0.py, and saw 4 false failures. Coordinator error in the brief.
- Two agents (F1a, F2) tried `git stash` to get a clean tree. Auto mode denied it. A stash would have taken every parallel agent's uncommitted work.
- Fixes leave wiring for each other (F4 -> v5_smoke and tracker.py; F3b -> stage1.py; F6a -> arms.py). A follow-up round of 3 agents closed them. Plan for it.

## Changes made (coordinator, 2026-12-18)
- briefs/common.md: never git stash/checkout/reset/restore/clean.
- Coordinator rule: reviews at most 3-4 modules per reviewer (so 5-6 reviewers for v5), and briefs list only the test modules the agent owns.
- Coordinator rule: after a parallel fix round, expect one follow-up round for cross-file wiring.

## After wave 4 (added 2026-12-18)
- D1 put in a fail-open bug (9 retail rules dropped in run 2b). Cause: the coordinator's own brief told the agent to map args['k'] to call-arg items, with no fixture where several tools share an argument name. Lesson: any check that resolves names across tools needs a fixture with shared argument names. A stand-in run caught it, not a test.
- The stub-rate gate only catches over-blocking. Lost rules (dropped or never written) pass silently. G4 now lists them, but nothing fails on them yet (open question to the user).
