# conversation notes (case reviewer)

LEAD-1: Tool message that comes before the assistant message holding its id (`[T("c1","x"), AC("c1",...)]`). Contract B8 matches by id with no order rule. Suggested ruling: `ConversationError`, because an output cannot precede its call and B9 already uses "after its assistant message". Blocks CV-109. No guard effect on real data (never seen).

LEAD-2: `executed_before(step)` with a Step not taken from `conv.steps`. Suggested ruling: use only `step.index` and `step.pos` (B13 orders by `(index, pos)`); no error. Not tested.

LEAD-3: `function.arguments` missing, null, or not a str (e.g. already a dict). Spec silent (B7 assumes a JSON string). Suggested ruling: `args=None`, `args_error` = "arguments not a JSON string", call still listed (same as B7 invalid JSON). Not tested until ruled.

## Lead rulings (2026-12-19)
- LEAD-1: ConversationError, as suggested. CV-109 is unblocked.
- LEAD-2: as suggested (use only `step.index` and `step.pos`, no error). No test.
- LEAD-3: changed. `function.arguments` that is already a dict is used as `args` as is (no `args_error`). Missing, null or any other non-str type: `args=None`, `args_error="arguments not a JSON string"`, call still listed. Test writers add cases CV-110 (dict) and CV-111 (null) to slice C.
