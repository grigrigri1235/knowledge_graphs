# Brief: design lead, step 1b part 1 (module map)

Read `briefs/common.md` first and follow it. Paths below are relative to `RB/rebuild/` unless they start with `RB/`.

## Inputs
- `facts/sec_3.md`, `sec_4.md`, `sec_5.md`, `sec_6.md`, `sec_7.md`, `sec_misc.md` (all of them, whole).
- `v4_inventory_a.md`, `v4_inventory_b.md` (v4 interfaces; only you and the council read these).
- `~/.claude/skills/codebase-design/SKILL.md` and `~/.claude/skills/improve-codebase-architecture/SKILL.md`, as design criteria only. No HTML report.
- Format reference for gaps only: `git show v5-old:v5_architechture/rule_building/specs/v4_formats.md`. It is not spec. It was dropped from the sources on 2026-12-19. Any contract line you base on it is tagged `[ref v4_formats]`.
- tau2-bench data formats (DB file, tool schemas) live in `/home/azureuser/code_projects/third_party/tau2-bench/`. You may read its data files and schema definitions to settle G3.1-type gaps. Do not read v5/v4 code.
- Never read: code bodies at `v5-old`, `RB/review/`.

## Output 1: `module_map.md`
1. Package layout. Code goes under `predicate_correctness/` (tests at `predicate_correctness/tests/v5/`). Pick the package name and say why. `pyproject.toml` still names the deleted `tracker` package; state the change.
2. Modules, each with: purpose (2 lines), the fact ids it owns (every F id must be owned by exactly one module), its files, its public interface in one line, which modules it depends on. Deep modules: small interface, much behavior behind it.
3. v4 pieces the spec needs: for each, the inventory entry, the new module that holds it, port size.
4. These two modules must exist (user decisions): a $0 guard (network block, judge stub, refusal of every paid call; this is the paid gate) and a run-time answer backend that reads answers from files (so a stand-in model can answer in phase 3).
5. A lane order for phase 2: paid gate first, then Stage 0 to Stage 2, then guard, then end-to-end.

## Output 2: `gaps_resolved.md`
Every G, C and X id from the facts files gets one line:
- `resolved: <how>` with the source (another fact, the inventory, `[ref v4_formats]`, tau2 data), or
- `user: <question>; recommend <answer>, because <reason>`.
Send to the user only real behavior choices the spec does not settle and the sheet's contradiction block. Not naming, not internal layout: you decide those. Aim for under 25 user items. Group them by topic.

## Output 3: `drafter_briefs.md`
One section per module, for a Sonnet contract drafter: the fact ids, the gap resolutions that apply, the interface sketch, and the format to write (functions with typed signatures, inputs and outputs, file formats, errors, exit codes, and a `covers:` list of fact ids).

Reply in 5 lines: module count, user-item count, the top 3 risks.

## Must-know (lead, 2026-12-19)
- `v4_inventory_a.md` section 6: unset API keys do NOT stop paid calls. `vendor/tgr` builds an OpenAI client from Azure Managed Identity, which works on this VM with no key. The $0 guard contract must block client construction, `litellm.completion`, sockets and the IMDS token endpoint, and assert the vendor TGR flags that avoid its own LLM calls (`flags.a`, `actionable_feedback`).
- `v4_inventory_b.md` item: the online runner needs paid agent and user-sim calls. Recommendation to weigh: port the offline replay path and only the guard-host seam of the runner.
