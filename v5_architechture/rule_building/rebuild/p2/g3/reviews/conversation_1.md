# conversation review 1

Commit: `fa650bd` (`predicate_correctness/v5/conversation.py`, 159 lines).
Tests: `tests/v5/test_conversation_*.py` 122 passed, $0 guard refused 0.
Reviewer: Opus. No code written.

## Verdict: FIX

Three small fixes. None changes a tested behavior. All 122 tests should still pass after them.

## Clause check

| clause | status | where |
|---|---|---|
| B1, B2 is_done | ok. `startswith(("Error","Unknown action"))`, no strip, non-str True | 155-159 |
| B3 Call.done | ok | 149 |
| B4, B15 shape errors | ok. Non-dict message, bad role, non-list tool_calls, missing or non-str `function.name` raise | 92-112 |
| B5 one Call and Step per entry, (index,pos) order | ok | 108-151 |
| B6 reply step, `{"text": ""}` on no text; `tool_calls=[]` is a reply | ok | 143-146 |
| B7 + LEAD-3 args | ok. `""` → `{}`; invalid / non-object → None + reason; dict as is; other → "arguments not a JSON string" | 65-78 |
| B8 id match, unknown id error, two tool msgs → first | ok for unique ids (see fix 1) | 129-134 |
| LEAD-1 tool msg before its call | ok. `by_id` grows in order, so it raises | 130 |
| B9 null id → next unmatched null tool msg | ok. FIFO over null-id calls; only null/missing `tool_call_id` msgs feed it | 119-128 |
| B10, B11 talk | ok. Empty string skipped; text of call messages is talk | 100-104 |
| B12 talk_before | ok. `i<=0` gives [] | 52-54 |
| B13 + LEAD-2 executed_before | ok. Uses only `(index,pos)`; failed calls kept; output after i still counts | 56-59 |
| B14 content type | ok. tool content exempt (CV-090, CV-102 rulings); None → "" for text | 97-99, 145 |
| B16, B17, B18 | ok. No module state; input not written | — |
| B19 text + calls → no reply step | ok | 143-151 |
| $0, stdlib only, no coupling | ok. Imports `json`, `dataclasses` only | 4-5 |

## Fix list

1. `conversation.py:122, 133-134`: duplicate call ids lose an output. Two calls share id `c1` (each followed by its own `T(c1, ...)`). `by_id.setdefault` keeps only the first call. The second tool message is then skipped, so the second call has `executed=False`. It drops out of `executed_before`. `state` would rebuild the DB without that call's write. That can flip an allow/block. Contract B8 only says "a call whose id has two tool messages takes the first"; it does not say two calls may share an id. Fix: keep a per-id FIFO of unmatched calls. A tool message goes to the oldest unmatched call with its id. If every call with that id already has an output, ignore the message (keeps CV-046). Lead: log as a LEAD ruling and add a case (idea CV-112 below). Real data: not seen (ids look unique), not checked across all partner runs.

2. `conversation.py:119-122`: a call `id` that is neither str nor None (e.g. int `5`) is kept as `call_id=5`, but goes into neither `by_id` nor `null_pending`. A later `T(5, ...)` then raises "matches no call" though the ids are equal. `Call.call_id` is typed `str | None`. Fix: raise `ConversationError` for a non-str, non-None call `id`, same as the tool side (B15 spirit: bad call entry). Builder note already treats non-str `tool_call_id` this way, so this makes both sides match.

3. `conversation.py:72-75`: `json.loads` on deeply nested JSON raises `RecursionError`, not `ValueError`. It escapes `parse` as a non-`ConversationError`. B7 says bad arguments give `args=None` with a reason and the call is still listed. Fix: catch `RecursionError` too and return `(None, "invalid JSON: too deeply nested")`.

## Notes (no fix needed, lead may log)

- N1 `conversation.py:66-67, 47`: with LEAD-3 a dict `arguments` is returned as the same object. `Call.args` and `Step.args` alias the input. `conv.messages` is also the caller's list. `parse` itself writes nothing, so B17 holds. But a consumer that edits `args` edits the input. Suggest `copy.deepcopy` of a dict `arguments`, or a contract note "treat as read-only". Low risk.
- N2: `Conversation` has no `__eq__`. B17 "equal results" is met only through `steps` and `talk_before` (CV-097 tests that). Fine unless a consumer compares whole conversations.
- N3: empty `function.name` `""` is accepted. B15 says "without function.name"; an empty string is present. Matches the builder note. Guard will map `""` to no O action. OK.
- N4: a tool message with a str `tool_call_id` that matches nothing raises (B8) even when a null-id call is waiting. So B9's "next unmatched tool message" means "next tool message with null/missing `tool_call_id`". Builder note says the same. Suggest the lead log it.

## Missing case ideas

- CV-112: two calls with the same id `c1` in messages 1 and 3, each followed by `T(c1, "o1")` / `T(c1, "o2")` → first gets `"o1"`, second gets `"o2"`, both executed (after fix 1 ruling).
- CV-113: call with int `id` → `ConversationError` (after fix 2 ruling).
- CV-114: `arguments` = `"[" * 100000` → no exception; `args=None`, `args_error` set, call listed.
- CV-115: tool message with no `tool_call_id` key and no null-id call pending, but an id'd call unmatched → `ConversationError` (current behavior, N4).
- CV-116: `Call.args` from a dict `arguments`; editing it does not change the input (only if N1 is taken).
