# Decision: full automation

Category: Decisions. Related: [no fix loop](dec-no-fix-loop.md), [general method](pref-general-method.md).

- On 2026-12-17/18, the user settled "Full automation. No person in the pipeline" (`v5_architechture/rule_building/decisions.md`, "Settled").
- The policy splitter is generic: headings if present, else paragraphs. Code numbers sentences (S1, S2, ...). No per-dataset prep.
- The world description at the top of a policy is not cut by hand. The LLM may answer "no rule here".
- Same pipeline for airline and retail, no per-domain hand edits.
- On 2026-12-18, the P11a review noted the effect: v4 rules were hand-checked, v5 has no person to catch a clash such as a fact with both blocking values (`review/p11a_review.md`, finding 2).
- Known exceptions to full generality, logged 2026-12-18: read/write tool labels come from `data/tool_table.json`, and the env package path is a tau-bench constant. See [review gaps](prob-review-gaps.md).

- Update, 2026-12-18 (commit a3e01fb): the `data/tool_table.json` exception above is SUPERSEDED. Tool labels come from an LLM tagger and no v4 table is read ([no v4 data](dec-no-v4-domain-data.md), [tagger](sub-tagger.md)). The tau-bench env package path is now a `package=` parameter (default `tau_bench.envs`).
