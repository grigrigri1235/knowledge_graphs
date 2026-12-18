# P1 Sonnet: dropped parts in Stage 1

## 1. Wording vs structural
Wording (warn, keep): `second` differs from and is shorter than `ask`; `ask` ends with "?"; key_args count or repeats (trim); sentence ids not in the chunk (provenance only); chunk_id mismatch (runner overwrites).

Mechanical (repair in code, no model call): name already in O (reuse it); rule id clash or "." in id (rename).

Structural: unknown or non-boolean name in a condition; condition syntax; action not a tool; expression errors, cycles, unsafe helper; bad parent or test item; exception links; wrong-tool binding; bad enums; empty `yes_forms`, `no`, `default`.

## 2. Structural failures
Dropping a rule fails open. The constraint vanishes, and today nobody sees it. That is the worst case for a guard.

Split by what failed:
- A fact failed (code, question, helper, subtype) and the rule is fine: keep the rule. Replace the fact with a constant that makes the condition true. The rule then blocks that action. A failed exception subtype becomes false, so the parent rule applies. This assumes a rule blocks when its condition is true. Check that in plan.md.
- The rule itself failed (bad condition, bad action): nothing to keep. Drop it and list it.

No repair pass. A second model call is a loop in disguise.

## 3. Recommendation
1. Wording checks go to `warnings.jsonl`. The rule stays.
2. Add the mechanical repairs.
3. In `prune`, when a fact fails, do not remove its rules. Stub the fact to its blocking constant. Mark each affected rule `degraded: true`.
4. A rule-level failure drops only that rule.
5. summary.json lists every dropped and every degraded rule with its source sentences. The smoke test fails if a dropped-rule count is above zero without being listed.
6. Success cost: degraded rules block good actions. Report the count per domain. Do not change behavior on it.

Not known: how often facts fail in real runs. Measure on the P11 runs.
