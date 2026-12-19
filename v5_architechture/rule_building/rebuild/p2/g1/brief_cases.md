# Brief: G1 case designer (Sonnet medium)

Read first: `RB/briefs/phase2_common.md` (the walls), then `RB/p2/g1/README.md`, then `~/.claude/skills/tdd/SKILL.md` (what a good test is).
Paths: W = `/home/azureuser/wt/v5-p2-g1`. RB = `W/v5_architechture/rule_building/rebuild/`.

## You read only
- `RB/contracts/<module>.md` (your module). You may also read the contracts of modules it calls.
- Your module's facts: ids in `RB/module_map.md` §3 and in the contract's `covers:` line. Facts are in `RB/facts/sec_*.md`. Grep for the ids.
- Skeleton signatures: `git -C W show fcfaef6:predicate_correctness/v5/<file>`.
- Never: code bodies under `predicate_correctness/v5/` after `fcfaef6`, `v5-old`, `review/`, `vendor/`, `third_party/`, other `RB/cases/` files.

## You write only `RB/cases/<module>.md`
Shape:
1. `# Cases: <module>` and a 3-line header: contract path, fact ids covered, public names used.
2. `## Fixtures`: small, exact, named inputs that many cases share (a tiny O as a dict, a policy text, a tool schema). Exact literal data, so test writers copy it, not invent it.
3. `## Cases`: one table. Columns: `id | behavior (contract B id) | input | expected output or error | fact id`.
   - Id form: `<MOD>-<n>`, for example `ONT-12`. Number in contract order.
   - Input and expected are concrete: exact values, exact error class, exact problem code or message part the contract fixes. No "works correctly".
   - Only the public interface the contract names. No private names, no internal call counts unless the contract fixes them.
   - Cover every B row, every error row, every edge the contract or a fact names (empty, one item, unicode, order). One behavior per case.
   - Where the module calls another group's module (formula, helpers, paid_gate), use its real public interface as its contract says. If a fake seam exists in the contract (a callable, a backend, a dataclass), use the fake.
4. `## Trace`: one line per fact id: `F3.12 -> ONT-4, ONT-5`. Every owned fact id appears. A fact with nothing testable gets `F.. -> none: <reason>`.
5. `## Questions`: contract gaps you found (contract unclear, two lines disagree). One line each, with the B ids.

Size: aim for 250-500 lines. If the contract needs more, stop at 600 and list what is left under `## Not yet covered`.

## Final reply (5 lines max)
Path, number of cases, number of facts traced, the top 3 gaps or doubts.
