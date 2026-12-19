# Recon: live loop and net test

## 1. Live tool loop
- Earlier guard loop: predicate_correctness/vendor/tgr/repro_online/episode.py (copy of tau_bench ToolCallingAgent.solve + guard).
- It does NOT run several calls per message. Line 75-76: `msg["tool_calls"] = msg["tool_calls"][:1]` drops all but call 1. Guard check at :77 sees only calls[0] (guards.py:15-18 make_step uses calls[0]). Executed/appended at :108-113 as one tool message.
- So no check between call 1 and call 2 exists; calls 2+ are discarded, not run.
- Need to change: remove the [:1] truncation; loop over each call: guard.check(that call) -> env.step -> append tool message (same tool_call_id) -> next call. make_step must take a call index. Blocked call gets feedback as its tool message. Every tool_call_id needs a tool reply.
- tau2-bench (third_party/tau2-bench/src/tau2/orchestrator/orchestrator.py:313-330, `_execute_tool_calls`) does loop one at a time (`for tool_call in tool_calls: environment.get_response`), so a check can be inserted at :324-325.

## 2. Network call in tests
- Test: tests/v5/test_replay_c.py:288 `test_rp_096_paid_call_refused`.
- Why: it sets `env.guard.raises = paid_gate.PaidCallRefused("socket")` (:289) on purpose. No real network. The conftest "v5 $0 guard" counts that refusal as `socket=1`.
- Fix (one line): none needed; to silence, have the conftest count only gate-originated refusals, or use `PaidCallRefused("fake")` in :289.
- Side note: suite has other failures (not checked here): e.g. test_pg_101/102 paid-gate tests, an e2e cancel_pending_order block (valid_cancel_reason unbound_name), ERROR in tests/v5/test_draft_checks_sc_review.py.
