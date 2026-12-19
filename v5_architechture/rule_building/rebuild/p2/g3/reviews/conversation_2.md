# conversation review 2

Commit: `666557a` (diff of `predicate_correctness/v5/conversation.py` only, +10 -5).
Tests: `tests/v5/test_conversation_*.py` 127 passed, $0 guard refused 0.
Reviewer: Opus. No code written.

## Verdict: ACCEPT

| review-1 item | status |
|---|---|
| Fix 1: duplicate ids | done. `by_id` maps each id to a list of calls in order. A tool message goes to the first call with that id that has no output yet. When all have one, the message is ignored, so CV-046 still holds. |
| Fix 2: non-str call id | done. Raises `ConversationError` before the call is stored. The old `elif isinstance(cid, str)` is now always true there. It is harmless. |
| Fix 3: deep JSON | done. `RecursionError` gives `(None, "invalid JSON: too deeply nested")`. It is caught before `ValueError`. |
| N1: dict args alias | done. `copy.deepcopy` of a dict `arguments`. |

## Notes (no fix needed)

- `copy.deepcopy` on a very deeply nested dict could raise `RecursionError` too. Such a dict would have to be built in Python, not loaded from JSON. Not seen in real data. Leave it.
- The ids are still checked per call only. A call id that only matches a later call's tool message is handled by the order rule (LEAD-1).
