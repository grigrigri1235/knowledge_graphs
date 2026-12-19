# guard notes (case reviewer)

LEAD-1: Builder must reach other modules through the module object at call time (`stage2.load`, `stage2.check`, `formula.parse_condition/atoms/eval_condition`, `window.windows`, `conversation.parse` as the `EpisodeGuard` default), never `from x import f` at import time, and never bind `conversation.parse` as a default argument. Reason: G1/G2 code is a skeleton here; tests patch these names. Blocks nothing if the builder follows it; else every guard test fails for a seam reason.

LEAD-2: Unknown-tool and guard_error blocks have no B10 text (no rule ids). Suggested: `BLOCKED by policy guardrail: unknown tool <tool>.` and `BLOCKED by policy guardrail: guard error.` Tests (GD-019, GD-068) only assert a non-empty str. No behavior effect: still a block.

LEAD-3: `CheckRecord.questions[].window_type` has no source in `QResult` (skeleton has `detail`, not `window_type`). Suggested: constant `"generic_v5"` (contract example). GD-057 asserts only `str`. Ask the main session to fix the contract or the QResult seam later.

LEAD-4: `Pending.args` "O arg name": the skeleton `ontology.Arg` has only `path`. Suggested: key = `Arg.path`; value = walk `Call.args` by `.` segments; a missing path leaves the key out. Must match what `fact_eval` reads from `ctx.pending.args`; G3 lead checks the fact_eval lane uses the same key. GD-079.

LEAD-5: `EpisodeGuard.check` with several steps in one msg returns one `record`/`decision`. Suggested: the first non-allow step's record; if all allow, the last step's record. B26 then commits one record per msg. GD-117.

LEAD-6: Zero-step record shape (GD-121). Suggested: a `CheckRecord` with `step=index`, `tool=""`, `action=None`, `decision="block"`, `reason="guard_error"`, `errors=["no_steps"]`, message non-empty.

LEAD-7: Which steps belong to `msg` when `len(executed) != index` (executed drops blocked calls and feedback). Suggested: steps parsed from the last list item (position `len(executed)`), and record `step = index` (the episode's message index). Tests use `len(executed) == index` so both readings agree (GD-132).

LEAD-8: Polarity end to end (real fact_eval + questions + backend) is not tested in guard: fact_eval needs G2 formula/helpers. The guard sees only the final bool; polarity is covered in the fact_eval/questions lanes. Suggest one e2e case after G2 merges.
