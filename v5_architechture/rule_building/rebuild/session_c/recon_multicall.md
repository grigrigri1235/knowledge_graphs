# Recon: run every tool call in the live loop (2026-12-19, Session C part 3)

Source: Explore agent report, written down by lead (agent was read-only, ran no pytest). Paths relative to `predicate_correctness/`. True as of commit 9f0d33c.

## 1. Where the loop lives
- Only live loop: `vendor/tgr/repro_online/episode.py:51 run_episode`. Called from `repro_online/run.py:73`, `exp_core/run_online.py:119`.
- Guard at `:77` `guard.check(state, executed, msg, n_exec)`. Calls 2+ dropped at `:75-76`. Tool runs at `:102 env.step(action)`; action = `tool_calls[0]` (tau_bench `tool_calling_agent.py:86-87`).
- Blocked call: feedback tool message with same tool_call_id (`:94-95`), in `messages` only, not `executed`. Blocked reply: system note (`:97`). After `cap` blocks in a row the call runs anyway (`:84`, `:99-100`).
- v5 has no loop ("online runner not built", `contracts.md:3499, 3709`). Seams only: `EpisodeGuard` (`v5/guard.py:525-578`; `check` blocks 2+ call steps as `several_calls` at `:545-546`), `bind_live` (`v5/replay.py:272`), live source `state.py:43-48` re-reads `live_env.data` each read (state B5, `contracts.md:2654`).
- Mismatch: episode.py reads `rec["usage"]`, `rec["seconds"]`, `rec["action_allowed"]` (`:80-83`). EpisodeGuard returns `blocked`, `feedback_text`, `decision`, `record`. Adapter needed (contracts B28, `:3424`).

## 2. tau-bench scoring (`/home/azureuser/opt/tau-bench-59a200c/tau_bench`)
- Reward only on `done` (terminate tool or `###STOP###`), `envs/base.py:96-118`.
- `r_actions`: final data hash == hash after replaying gold actions on fresh data (`:124-142`). `r_outputs`: each output string in some respond content (`:144-161`).
- Number and order of tool messages do not matter.
- Trap: `calculate_reward` overwrites `self.data` with gold-run data (`:133-136`). Loop must stop at first `done`.
- Format: one assistant message with N tool_calls, then one `{"role":"tool","tool_call_id":id}` per call. OpenAI rejects an unanswered id. That is why tau-bench cuts to `[:1]` at `:54`.

## 3. tau2 (`third_party/tau2-bench/src/tau2/orchestrator/orchestrator.py:313-329`)
- For loop over `environment.get_response`, one at a time.
- Error -> "Error: ..." ToolMessage `error=True` (`environment/environment.py:473-490`). List keeps going; `num_errors` up.
- Lengths asserted equal `:886`. One step_count per message `:899`. Ends at `max_errors` (`:747`), checked between messages only. No guard, no early break.

## 4. Tests
- `test_R5_second_call_check_sees_effect_of_first` (`tests/v5/test_guard_sc_review.py:101`): Guard level, LiveSource fake, pos 0 and 1 of one message. Call 1 allow (db "live"), data changed, call 2 block rule_failed. Passes (log.md:80).
- Pin `several_calls`, would change: `test_guard_sc_review.py:130 test_R5_episode_two_calls_in_one_message_blocked_several_calls`, `tests/v5/test_guard_d.py:157 test_gd_119`.
- Stay valid: `test_guard_sc_review.py:143`, `test_guard_d.py:138 gd_117`, `:148 gd_118`, `tests/v5/test_e2e_a.py:416 e2e_016`.
- No test covers episode.py.

## 5. Smallest change
- `episode.py run_episode`: drop `:75-76`. Per call k: action from `tool_calls[k]`; guard check vs executed + msg + earlier tool results; allowed -> env.step, tool msg to both lists, n_exec += 1, break on done; blocked -> feedback tool msg to `messages` only. Cap/override per call. Rework blocked path `:88-98`.
- `v5/guard.py EpisodeGuard.check`: add `pos`. Parse executed + [msg] + earlier tool msgs, pick step `index == len(executed)`, `pos == k`. Same (index, pos) as offline replay (state B7, `conversation.py:111-156`). Drop `several_calls`; update gd_119, R5:130.
- Adapter: EpisodeGuard result -> `action_allowed`/`usage`/`seconds`.
- Contracts: guard B24, state B5a ("msg holds at most one call").

## Open questions (answered in plan_multicall.md)
1. Calls after a blocked call: (a) not run, "not run" reply each; (b) check and run (tau2); (c) stop and re-prompt.
2. `max_num_steps`: calls or messages?
3. `cap`/`consecutive`: per call or per message?
4. Tool message for calls after a mid-list `done`?
5. `executed`: one N-call message, or split?
