# Decision: policy in chunks, O grows across chunks

Category: Decisions. Related: [O type tree](method-o-type-tree.md), [sub: splitter](sub-splitter.md), [sub: stage1](sub-stage1.md).

- On 2026-12-17/18, the user settled: the policy is fed in chunks, one section per call. O grows across chunks. Reason given: it scales (`v5_architechture/rule_building/decisions.md`, "Settled").
- Rule ids are local in a draft. `apply_draft` makes them `<chunk_id>.<id>`. The runner sets `chunk_id`, not the LLM (P6 log).
- An exception may name a rule from an earlier chunk. Cross-chunk parents are checked against accepted rules only (P7 and P11a notes).
- Definition-only chunks may add items and subtypes with no rules, if `no_rule_reason` is given.
- Size, 2026-12-18 (P7 log): the airline chunk 1 prompt was about 7.6k tokens (chars / 4).
