# P1 opus: what to do when a drafted part fails a check

## 1. Wording vs structural (validate_draft + O.validate on merge)
Warn and keep (the guard's logic does not read these):
- `second` shorter than / differs from question, `second` empty (fall back to the question alone).
- `ask` not ending in "?".
- `definitions` with empty texts (drop just the empty ones).
- V2 sentence ids outside the chunk (provenance only; keep the ids that are in the chunk).
- Item docstring empty, `quote_from` bad (use the default), `default` empty.
- `no_rule_reason` next to rules (already handled).

Structural, the part cannot run:
- Names: bad case, already in O, tool name, used twice.
- value_type, speaker, on_unclear, skip/skip_value pairing, key_args (count, repeats, kind, one tool).
- `yes_forms` / `no` empty. The answer parser needs them.
- Subtype test, parent, cycles, derived_from, expr parse, helper safety check.
- Rule: id, action not a tool, condition parse, atom unknown or not boolean, exception links, binding to the wrong tool.

## 2. Drop vs fail closed
Dropping a rule is fail open. That is the worst failure, because nobody sees it at run time.
The guard already has a fail-closed path: a fact it cannot compute takes its blocking value (missing_field).
So a broken ITEM can reuse that path. Keep the item's name in O as a stub marked `broken`. The evaluator returns "unknown" for it. Every rule that names it still stands, and that fact blocks.
This needs no condition edit, so it keeps the P7 decision "a condition is never edited". It is general: no domain choice.
The cost is success: the rule's action is blocked whenever that fact decides. That is visible (failed tasks), while fail open is not.
A broken RULE (bad action, bad condition, wrong binding) is different. We cannot tell what it restricts. So drop it, and list it loudly.
One auto-repair call: no. It is a fix loop of length one, and it adds a second model's choices.

## 3. Recommendation
1. In `prune`, split problems into `warn` (list above) and `drop`. Warnings go to warnings.jsonl. The part is kept.
2. A dropped item or subtype that a surviving rule names becomes a stub: `broken: true`, with the reason. fact_eval returns unknown for it, so the blocking value applies. Log kind `stubbed`.
3. A rule drops only for its own structural problems.
4. summary.json gets `dropped_rules` (id, action, sentence text) and `stubbed_facts` (name, rules that use it).
