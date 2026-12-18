# P2 Sonnet: votes

1. Fable's third class (code defaults): YES. Mechanical, logged, no model call. Defaults must be the safe value (on_unclear -> block).
2. Stub mechanism: Fable's. A stub that raises UseBlockingValue reuses the blocking path per rule, so polarity (block when condition FALSE) is handled in one place. Opus's `broken` flag needs fact_eval to learn a new "unknown". Same effect, more new surface.
3. Read/respond rules: AGREE with Fable, drop them. Stubbing blocks the agent from reading or answering at all, which can end the task. The tool kind comes from O, so it stays general. List each drop. I change my vote.
4. `incomplete` + refuse: does conflict with full automation if it needs a flag from a person. Make it automatic: Stage 2 runs, and the run report carries `incomplete: true` and the dropped chunks. Nothing waits for a person. Refuse only if the guard would have zero rules.

# Joint rule (under 150 words)
Wording faults: warn, keep. Mechanical faults: fixed default in code, log. A failed fact that a write-tool rule names: stub that raises UseBlockingValue, so the rule fails closed. A failed rule on a read tool or respond, or a broken rule (bad action, condition, binding): drop, list in summary. A whole-chunk drop sets `incomplete: true` in the summary and the run report. The run continues. Stage 2 stops only when no rules survive. No repair call.
