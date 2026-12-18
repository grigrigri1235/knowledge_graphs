# Preference: general method, not tuned to tau-bench

Category: User preferences. Related: [full automation](dec-full-automation.md), [window rule](dec-window-rule.md), [review gaps](prob-review-gaps.md).

- On 2026-12-17/18, the user said general method first. Micro details (tool labels, arg to type links) come later (`decisions.md`, "O design").
- Also: "Do not overfit to the id case" for the window start. A question may need more context than one message.
- Domains: airline and retail through the same pipeline with no per-domain hand edits.
- The splitter has no per-dataset prep. Tests check that the Stage 1 prompt has no domain words (P7 log, 2026-12-18).
- Known non-general inputs, logged 2026-12-18: `data/tool_table.json` for read/write labels (to be replaced by an LLM tagger), `ENV_PACKAGE = "tau_bench.envs"`, `<domain>_wiki.txt` in `stage1.py`. Foreign-key finding works for relational data only.
- Lit-review finding that motivates this (`next_time.md`, read 2026-12-18): 11 of 15 guards use hand-written rules, with a median of 1.5 benchmarks and 0 held-out splits.

- Update, 2026-12-18 (commit a3e01fb): `data/tool_table.json` is no longer read on the v5 path; the env package is a parameter ([no v4 data](dec-no-v4-domain-data.md)). The stand-in runs and the formula council also followed this rule: no domain words in the prompt, the language section generated from the checker ([language spec](sub-language-spec.md)).
