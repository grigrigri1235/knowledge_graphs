# Brief: council, step 1d (Fable xhigh + Opus xhigh)

Read `briefs/common.md` first and follow it. Paths are relative to `RB/rebuild/`.
The council is Fable and Opus only. Each slice has one Fable and one Opus reviewer working apart. Fable wins a disagreement.
You read and judge. You do not rewrite contracts. Sonnet editors apply the agreed fixes.

## Your slice
Your prompt names one slice. Read its contracts whole. For every other module read only its `## Interface` in `contracts/<m>.md`.

| slice | contracts | main facts |
|---|---|---|
| A1 build start + safety | paid_gate, backends, envload, ontology, tagger, stage0, splitter, build | facts/sec_3.md, sec_7.md (build gates, exit codes), sec_misc.md |
| A2 Stage 1-2 | formula, helpers, draft, draft_checks, stage1, stage2 | facts/sec_4.md, sec_5.md, sec_7.md (stubs, drops, limits) |
| B run time | conversation, state, window, questions, fact_eval, guard, replay | facts/sec_6.md, sec_7.md (run-time faults) |

Also read:
- `traps.md`: rows whose contract files are in your slice, plus every `not covered` row. Spot-check 3 `covered` rows in your slice by opening the cited B lines.
- `module_map.md`, `seam_decisions.md` (for intent), `gaps_resolved.md` section A (user items, not yet answered), `amendments.md`.
- `v4_inventory_a.md` / `v4_inventory_b.md`: only sections a contract in your slice cites.
- Deep-module criteria: `~/.claude/skills/codebase-design/SKILL.md` (and `DEEPENING.md` beside it if needed).
- The spec itself (`RB/report/full/sec_*.tex`, `RB/report/design_sheet.md`) only to settle a doubt about a fact.
Never read: code (working tree or `v5-old` `.py`), `RB/review/` (traps.md already carries what you need).
Budget: about 100k tokens. Read each file once.

## What to look for
1. Fact misread or missing: a B line that contradicts its fact, or an owned fact with no testable B line.
2. Fail open: any path where a fault, a missing value or an unknown lets a step through, unless a fact documents that limit. Documented limits are specified behavior; do not "fix" them.
3. Model hole fixed by a code default. That is not allowed; it belongs in the Stage 1 prompt.
4. Uncovered or wrongly covered traps.
5. Seams: an interface in your slice that does not match what its callers or callees state.
6. Testability: a B line a blind test writer cannot turn into one test through the public interface (vague, internal-only, no observable output).
7. Shallow modules: interface as big as the behavior; leaks of internals. Note, don't redesign, unless it causes 1-6.
8. Paid-call risk: any path that could build a client or reach the network.

## Output: `council/<slice>_<model>.md` (for example `council/A1_fable.md`)
A table, most severe first: `| id | severity (blocker/major/minor) | contract:B line | problem | fix (one line, concrete) | source (fact/trap id) |`.
Ids `<slice>-<model initial><n>`, for example `A1-F3`.
Then `## User items`: real behavior choices the spec does not settle that you think the user must decide, each with a recommendation. Keep it short; most things you decide.
Reply in 3 lines: counts by severity, the worst blocker.
