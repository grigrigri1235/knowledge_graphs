# Brief: contract drafter, step 1b part 2 (Sonnet)

Read `briefs/common.md` first and follow it. Paths are relative to `RB/rebuild/`.

## Inputs
- `module_map.md`: your module rows in sections 2, 3 and 4. The one-line interfaces of the modules you depend on are your seams. Do not change another module's interface. If you need a change, list it under "Seam requests".
- Your fact ids (map section 3). Read them in `facts/sec_*.md`. Read every fact you own.
- `gaps_resolved.md`: every line that names one of your fact ids, gap ids of your section, or your module. Section A user items (U1-U10, X.1-X.12) are not decided yet. Write the recommended answer into the contract and tag the line `[pending U<n>]`.
- Only if your brief names them: sections of `v4_inventory_a.md` / `v4_inventory_b.md` (interfaces only), and `git show v5-old:v5_architechture/rule_building/specs/v4_formats.md` as a format reference. Tag any line you base on it `[ref v4_formats]`.
- Never read: code (working tree or `v5-old` `.py` files), `RB/review/`.

## Output: `contracts/<module>.md`, one file per module you own
Sections, in this order:
1. `# <module>`: purpose in 2 lines. Files under `predicate_correctness/v5/`.
2. `## Interface`: every public function and class with typed Python signatures. One-line docstring each. Keep it small. A deep module hides much behind few calls.
3. `## Behavior`: numbered `B<n>` lines. Each line is one testable rule: input → output or error. Each ends with `(F…)` or `(G…/C…/U…)` ids it comes from.
4. `## Files`: every file read or written, with exact JSON keys, types, order, and an example.
5. `## Errors and exit codes`: exception classes, when they are raised, exit codes.
6. `## Not in scope`: behavior this module leaves to others, with the module name.
7. `## Seam requests`: interface changes you need from other modules (or "none").
8. `covers:` one line, every fact id you own. Every owned id must appear in some `B` line or be listed as "context only" with a reason.

Rules: the spec is the source. Documented limits are behavior to keep. A model-caused hole is a Stage 1 prompt fact, never a code default. No code bodies. Tables over prose. About 150-400 lines per module.

Reply in 5 lines: files written, B-line count, uncovered ids, seam requests, top doubt.
