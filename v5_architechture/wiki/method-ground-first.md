# Method: ground first

Category: Method. Related: [O type tree](method-o-type-tree.md), [pipeline stages](method-pipeline-stages.md), [new rules, not TGR's](dec-new-rules.md), [no fix loop](dec-no-fix-loop.md).

## History
- On 2026-12-15, a brainstorm wrote down a first workflow (`v5_architechture/rule_building/workflow.md`). Code builds code facts. One LLM pass writes rules. A second step sorted each non-code fact with one LLM call.
- On 2026-12-17/18, a grilling session replaced that flow (`v5_architechture/rule_building/decisions.md`, "Flow (user's version)"). The user's version has three steps and nothing else:
  1. Code builds O from pure facts. No LLM.
  2. An LLM writes rules from the policy and uses O items as much as it can.
  3. Every predicate in the rules that is not in O is added to O as a non-code predicate.
- The old per-fact sorting call (workflow.md step 3) is SUPERSEDED. The 2026-12-18 plan has no such call. Items the LLM adds are sorted by kind (code or non-code) inside Stage 1.
- On 2026-12-17/18, the log set the scope: only rule extraction changes. Everything else stays tracker v4 (guard engine, question backend, `action IMPLIES condition` rules).
- On 2026-12-18, the user approved the plan (`v5_architechture/rule_building/plan.md`, status line).

## Why "ground first"
Rules are written over things the code can already read (O). The LLM adds to O only when the policy needs something O lacks.

## What the plan changed against v4 (plan.md, 2026-12-18)
- v4: TGR wrote rules and invented facts. Agents sorted facts later. v5: O is built first, rules are written over O.
- v4: hand-written window pickers per question. v5: one general id-match rule. See [window rule](dec-window-rule.md).
- v4: private DB copy, replayed. v5: [live DB](dec-live-db.md).
- A fair comparison needs a v4 rerun with the live DB. Not done as of 2026-12-18.
