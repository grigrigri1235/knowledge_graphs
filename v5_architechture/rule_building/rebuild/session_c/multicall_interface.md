# Multicall interface (A1 -> A3), 2026-12-19

Plan D1-D6 (`plan_multicall.md`). Names chosen by test writer A1. Tests use only this plus `run_episode`.

## `v5/guard.py`: `online_guard(guard, *, make_conversation=...) -> OnlineGuard`
Wraps a real `Guard` in an `EpisodeGuard` and adds the keys `run_episode` reads. Methods:
- `new_episode() -> dict` (same as `EpisodeGuard`).
- `check(state, executed, msg, index, pos=0, replies=()) -> dict`
- `commit(state, rec) -> None` (same as `EpisodeGuard`).

## `EpisodeGuard.check(state, executed, msg, index, pos=0, replies=())`
- `msg`: assistant message cut to calls `0..pos` (call `pos` is the one checked). `executed`: history before `msg`.
- `replies`: tool messages of calls `0..pos-1` (already ran), in order.
- Parsed list = `executed + [msg] + replies`. The checked step is the one with `index == len(executed)` and `pos == pos`. Same (index, pos) as offline replay.
- `several_calls` block is removed (D6). `pos=0` and one call behaves as before.
- Return keys (as B24): `blocked`, `feedback_text`, `decision`, `record`.

## `OnlineGuard.check` extra return keys (what `episode.py` reads)
| key | meaning |
|---|---|
| `action_allowed` | `not blocked` |
| `usage` | `{"cost_usd": 0.0, "n_llm_calls": 0}` ($0 guard) |
| `seconds` | float, check wall time |

## Loop contract the tests pin (`run_episode`)
- Call `k` of a message: `guard.check(state, executed, msg_cut_to_k, n_exec, pos=k, replies=ran_replies)`.
- Blocked: reply = feedback (starts "BLOCKED"), to `messages` only. Later calls: reply containing "not run", `messages` only.
- `done` on a call: later calls get a reply containing "not run", no `env.step`.
- `executed` gets the assistant message cut to calls that ran, plus their replies. Nothing if none ran.
- `n_exec_steps` and `max_num_steps` count `env.step` calls; stop mid-message at the cap.
- Each `tool_call_id` has exactly one reply in `messages`, in call order.
