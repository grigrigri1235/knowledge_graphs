# Next time: start here (end of v5 session 4, 2026-12-19)

Older versions: `git log -- next_time.md`.

## What v5 is
v5 turns a written policy (airline, retail) into rules that a guard checks before each agent step. Code builds an object map from the database and tool schemas. An LLM tags tools and writes rules, one policy chunk at a time. Code compiles the rules.
We only build code. No real-model runs. Every test and run is $0.

## State
- Branch `v5-extract`. The plan commit is the latest.
- Session 4 made one decision: **rebuild v5 from the spec**. The user approved the plan.
  - Agent copy: `v5_architechture/rule_building/rebuild_plan.md`. Read it whole. It is the instruction set.
  - User copy: `rebuild_plan.pdf` (5 pages).
- The current code is to be deleted in step 0 (v4 and v5 both). The 92 p12 findings are now a list of traps, not a fix list.
- Session-3 docs are still uncommitted. Step 0 commits them.
- W0-A (paid gate, branch `w0a-paid-gate`) is not merged. It is pushed in step 0 and rebuilt in phase 2.

## Next: Session A of the plan (step 0 + phase 1, contracts)
The user starts it by typing:

```
/chief-of-staff Run Session A of v5_architechture/rule_building/rebuild_plan.md: step 0 (save, tag v5-old, push, delete) then phase 1 (spec readers + v4 inventory -> module map and contracts -> traps + Fable/Opus council -> one user question batch -> freeze, skeleton, $0 conftest). Follow the plan's model rules and walls. End with the handoff steps.
```

Then Session B (phase 2, 2-3 sessions) and Session C (phase 3). Each one gets its first message from the `next_time.md` that the session before it writes.

## The user's rules
- Use many subagents in parallel. Easy or short tasks go to Sonnet 5.5 at low effort. Hard tasks go to Opus 5.5. Subtle tasks go to Fable. Details are in the plan.
- The council is Fable xhigh + Opus 5.5 xhigh. Fable wins ties.
- Design questions go to the user, batched, numbered, each with a recommendation. The user does not review the contracts.
- A hole caused by what the model writes is fixed in the Stage 1 prompt only.
- Anything the user reads: `.tex` to PDF. Check the rendered pages first.
- Chat is short and plain.
- Commits are local, with named paths. Never `git add -A`. Push only in step 0 (the user approved that), otherwise ask.
- Never write to `predicate_correctness/output/` except a new run folder. Committing the folder is fine.

## Key paths
Under `v5_architechture/rule_building/` unless noted.

| Path | What |
|---|---|
| `rebuild_plan.md` | The plan. Start here. |
| `report/report_full.tex`, `report/full/sec_*.tex` | The spec. |
| `report/design_sheet.md` | Spec facts with status tags. |
| `specs/*_format.md` | File formats. |
| `review/p12_review.md` | 92 traps (design agents only, never test agents). |
| `decisions.md` | Decision log. Grep "session 4". |
| `../wiki/pref-*.md` | User preferences. |
