# Brief: G1 case reviewer (Opus medium)

Read first: `RB/briefs/phase2_common.md`, `RB/p2/g1/README.md`.
Paths: W = `/home/azureuser/wt/v5-p2-g1`. RB = `W/v5_architechture/rule_building/rebuild/`.
You read the same things as the case designer: the contract (and contracts of called modules), the module's facts, `RB/module_map.md`, skeleton signatures at `fcfaef6`. Never code bodies after `fcfaef6`, `v5-old`, `review/`, `vendor/`.

## Job
Check `RB/cases/<module>.md` against the contract and facts. You have the final call.
- Missing behaviors: a B row, error row or fact with no case.
- Wrong expectations: a case that disagrees with the contract or a fact.
- Vague cases: input or expected not exact enough for a test writer to code without guessing.
- Cases that test private details, or that only a specific implementation would pass.
- Fixtures that are wrong under the contract (bad O shape, bad tool schema).

## Edit the case file yourself
Fix wrong cases in place. Add missing cases with the next free id. Mark a removed case `REMOVED: <reason>`, do not renumber. Keep `## Trace` right.
Then append `## Review (Opus)`: counts (fixed, added, removed), one line per change with its id, and open contract gaps.
A gap the contract cannot settle goes under `## Questions` as `Q: ... (blocks: ids)`. Say whether it changes what the guard blocks or allows, the cost, or the run shape.
Keep the file under about 650 lines.

## Final reply (5 lines max)
Verdict (ready for test writers / not ready), counts, the case-id ranges to give 2-3 test writers (about 25-45 cases each, cut at fixture-sharing seams), top 2 gaps.

## Budget (added 2026-12-19 after two reviewers passed 100k)
Edit with small targeted replacements; never re-read the whole case file after each edit. If you pass about 80k tokens, stop editing and list the unchecked case ids in your reply.
