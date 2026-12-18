# Subsystem: Stage 0 builder

Category: Subsystems. Related: [pipeline](method-pipeline-stages.md), [ontology](sub-ontology.md), [review gaps](prob-review-gaps.md).

- Path: committed in session 2 (repo code_projects, branch v5-extract: 27540c7, later changes a3e01fb to 8e2bd1a; per-file commit not checked): predicate_correctness/tracker/extract/stage0.py. Run as `python -m tracker.extract.stage0 --domain X`. Output: `predicate_correctness/data/v5/X/O0.json`.
- Purpose: build O layer 0 from tau-bench v1 DB JSON and tool schemas. No LLM. Domain name is the only input. `build(domain, tables, tool_infos, tagger)` is the pure builder.
- Heuristics logged 2026-12-18 (P2): one type per top-level data file; id field = the field equal to the record key; enums = string fields with 2 to 10 values seen at least 3 times; foreign keys by value overlap of at least 0.9; tool effect and target type by junction rule, then tool name, then description.
- Gaps logged: types known only from tool output (airports) are missing; lists of objects with ids stay as `[]` paths; a domain with no rows gets no foreign keys.
- Non-general input: read/write labels come from `data/tool_table.json` (`changes_db`). An LLM tagger is planned.
- F1a (2026-12-18): adds the generic `respond` tool and call_arg items for every arg of every action; `safe_name` maps camelCase to snake_case.

## Session 2 changes (2026-12-18)
- SUPERSEDES "Non-general input: read/write labels come from `data/tool_table.json`". At commit a3e01fb the builder reads no table. `build(domain, tables, infos, tagger=None, tags=None)`: a tags dict wins, else the LLM [tagger](sub-tagger.md), else every tool is write (logged). `tag_write_tools` stays only as a v4 opt-in. Reason: [no v4 domain data](dec-no-v4-domain-data.md).
- Commit c276ad6: effect comes from the tagger, checked by code ([decision](dec-tagger-effect.md)). Unknown effect leaves effect, target_type and target_arg None, logged and counted ("effect unknown: N of M write tools"). SUPERSEDES the junction-rule and name-based guess in "Heuristics logged 2026-12-18 (P2)" for effect and target. In 9365db7 fix F1b had added `CREATE_WORDS`; c276ad6 dropped it.
- Review fixes in 9365db7: a write tool with no type hint gets no target (no `types[0]` guess); skipped data files are logged; tool modules import by file path unless the package is the env folder. `package=` parameter added (a3e01fb).
- The "types known only from tool output" gap was not rechecked in session 2.
