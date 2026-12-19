# Plan: Session C part 3 (2026-12-19). Status: approved by user 2026-12-19, D1 = skip confirmed.

Inputs: `recon_multicall.md`, `recon_standin_tasks.md`, `retro_part3.md`. Ruling R5 / Q4 = C. Suite green at 9f0d33c (4695 pass, 4 skip).

## A. Live loop runs every call (R5)
Target: `vendor/tgr/repro_online/episode.py run_episode`, `v5/guard.py EpisodeGuard.check`, a new adapter.
Per assistant message with calls 0..N-1, in order:
1. Guard checks call k against the live DB. History = executed + msg + replies of calls 0..k-1.
2. Allowed -> `env.step`, reply to both lists. Stop at once on `done` (reward overwrites data).
3. Blocked -> feedback reply to `messages` only. Calls after it do not run.

Design calls (lead recommends; user may change):
| id | question | pick | reason |
|---|---|---|---|
| D1 | calls after a blocked one | not run; each gets reply "not run: call k was blocked" | later calls may depend on it; ran calls stay a prefix, so (index, pos) match offline replay |
| D2 | `max_num_steps` counts | calls (`env.step`), as today | tau-bench meaning unchanged |
| D3 | `cap` / `consecutive` | per call | with D1 same as per message (superseded 2026-12-19: per message, see review_A3) |
| D4 | calls after mid-list `done` | not run; reply "not run: episode ended" in log | `calculate_reward` overwrote data |
| D5 | `executed` holds | assistant msg cut to calls that ran + their replies | guard history = what ran |
| D6 | `several_calls` block | removed | replaced by per-call check |

Every tool_call_id gets exactly one reply (OpenAI rule).

Tickets:
- A1 (Sonnet test writer, blind): `tests/v5/test_episode_multicall.py`. Real `EpisodeGuard` + `bind_live`, fake tau env.
  - `A1_r5`: two writes in one message. Call 1 changes the DB so call 2 breaks a rule. Call 2 is checked after call 1 ran and is blocked. Control: same call 2 alone passes.
  - `A1_ids`: one reply per tool_call_id, in order.
  - `A1_block_stops`: call 1 blocked -> call 2 not run, 0 `env.step`.
  - `A1_done_stops`: `done` on call 1 -> no more `env.step`.
  - `A1_executed_prefix`, `A1_steps_count_calls`.
  - Rewrite `test_gd_119` and `test_guard_sc_review.py:130` to D6.
- A2 (contracts, Sonnet): guard B24, state B5a, B28 adapter text; amendments row R5-loop.
- A3 (builder, after A1): episode.py loop, `EpisodeGuard.check(pos=)`, adapter. Reads diagnosing-bugs skill on seam failures.

## B. Stand-in run prep
- B1 runbook: `--data .../luna_val/airline --limit 15`; fix §3 table (row vs task ids); fix §2 `compiled/` line.
- B2 test + B3 fix: `replay --domain` must filter by domain or fail on mismatch, never relabel (`v5/replay.py:107`). Pick: fail on mismatch.

## C. Retro fixes (from `retro_part3.md`)
- C1: brief_fix.md gets the pytest line in each section. Prompts say "read the whole brief".
- C2: `tests/v5/known_failures.txt` + `scripts/new_failures.sh` (shows only failures not on the list). Done rule in brief points to it.
- C3: hook that blocks `pytest` / `python -m pytest` outside `~/.venvs/v5`. Settings change, separate yes needed.
- C4: convention: rulers get 2-3 rulings each; big rows split in halves.
- Skip: spec as text with section index (cost high, gain low).

## D. Loose end
- D-sock: find which test opened a socket in the full run ($0 guard footer). Report only.

## Waves (max 8 agents)
1. A1, A2, B1, B2, C1, C2, D-sock (7 agents).
2. A3, B3 (after their tests are red).
3. Lead: full suite, then stand-in run C3.2-C3.4, then report (plan step 4), wiki, handoff.
