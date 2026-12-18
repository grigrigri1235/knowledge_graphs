# Subsystem: Stage 0 builder

Category: Subsystems. Related: [pipeline](method-pipeline-stages.md), [ontology](sub-ontology.md), [review gaps](prob-review-gaps.md).

- Path: working tree, uncommitted, 2026-12-18: predicate_correctness/tracker/extract/stage0.py. Run as `python -m tracker.extract.stage0 --domain X`. Output: `predicate_correctness/data/v5/X/O0.json`.
- Purpose: build O layer 0 from tau-bench v1 DB JSON and tool schemas. No LLM. Domain name is the only input. `build(domain, tables, tool_infos, tagger)` is the pure builder.
- Heuristics logged 2026-12-18 (P2): one type per top-level data file; id field = the field equal to the record key; enums = string fields with 2 to 10 values seen at least 3 times; foreign keys by value overlap of at least 0.9; tool effect and target type by junction rule, then tool name, then description.
- Gaps logged: types known only from tool output (airports) are missing; lists of objects with ids stay as `[]` paths; a domain with no rows gets no foreign keys.
- Non-general input: read/write labels come from `data/tool_table.json` (`changes_db`). An LLM tagger is planned.
- F1a (2026-12-18): adds the generic `respond` tool and call_arg items for every arg of every action; `safe_name` maps camelCase to snake_case.
