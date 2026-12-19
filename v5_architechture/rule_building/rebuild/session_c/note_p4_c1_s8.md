# C1 S8 drop: s1-3 vs s1-4

Method: diffed request.system/user/schema of the two C1 stage1 requests.

## Diff result
- `user` (chunk text + O + tool list): byte-identical (43859 chars both). S8 present once in both:
  "[S8] You should transfer the user to a human agent if and only if the request cannot be handled within the scope of your actions."
- `schema`: identical (4584).
- `system`: only s1-3 -> s1-4 changes (17565 -> 19395 chars).
- Answers: s1-3 r1-r5, r5=transfer_to_human_agents; s1-4 r1-r4, no_rule_reason null, S8 unmentioned.

## Added lines in s1-4 that bear on S8 (none names transfer/S8)
1. "A sentence that says an action is needed or allowed in some case, when an earlier rule already limits that action, is an exception of that rule (its global id), not a new rule. A new rule would only narrow."
2. "For an action that names no record ... `respond` counts), set `exception_subtype` to null. Stage 2 then writes `(parent) OR (exception condition)`."
3. Scope line (end of item 9): "for a question about whether a request is outside what the agent can do, a request that no tool of O can carry out is outside scope ... Name the tools; do not paraphrase them."
4. Item 9: free-text-only actions list that arg in `key_args`.
5. Item 8 span text: no-record calls use recent user/agent messages.
Others (hours_since, shown_all) are unrelated.
No s1-3 line about "rules are constraints", "no tool" or record-free actions was removed; the diff has only additions plus the version bump.

## Verdict
Likely prompt-caused, not proven. Request/chunk/O/tools are identical, so only the system diff can matter.
- Line 1 is the best candidate. S8 allows an action (transfer) in a case, and transfer_to_human_agents is limited by earlier rules, so the model may have read S8 as an exception. But no exception was emitted, so S8 was dropped, not attached.
- Line 2 and 3 tell the model that record-free actions and scope questions need special handling. This may have made the transfer rule look hard, so it was skipped. Weaker.
- Variance can't be ruled out: n=1 per prompt, and the drop is silent (no_rule_reason null).
Check (not run, no paid API): rerun s1-4 on C1 a few times. If S8 drops often, add a line 1 carve-out: "a sentence about an action no earlier rule limits (e.g. transfer) is a new rule". Also consider a check that every S-sentence appears in rules or no_rule_reason.
