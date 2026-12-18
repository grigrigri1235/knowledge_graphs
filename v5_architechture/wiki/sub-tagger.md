# Subsystem: tool tagger

Category: Subsystems. Related: [decision](dec-tagger-effect.md), [stage 0](sub-stage0.md), [file backend](sub-file-backend.md), [no v4 data](dec-no-v4-domain-data.md).

- Path: commit c276ad6, repo code_projects, branch v5-extract: `predicate_correctness/tracker/extract/tagger.py` and `prompts/tagger.md`. Tests: `tests/test_extract_tagger.py`. First built in a3e01fb (log 2-B4); changed in c276ad6 (log H1).
- 2026-12-18 in a3e01fb: one backend call per domain, key `tag_<domain>`, schema passed. Tag per tool: read or write. Missing, unclear, invalid means write. A whole failed answer means all write.
- 2026-12-18 in 9365db7 (review fixes F1a): API errors and pending or stale answers propagate and abort the Stage 0 build; only parse errors fall back to all-write. A tool with two rows of different tags is write. Only the exact string "read" gives read. SUPERSEDES the 2-B4 line that a whole failed answer is always all-write.
- 2026-12-18 in c276ad6 (H1): the answer now holds read, update, create or unclear, plus `target_arg` and `target_type` (`tag_effects`). `tag_tools` still returns a bool per tool. The prompt has the generic line "adding a record under a parent is create".
- `stage0.build(domain, tables, infos, tagger=None, tags=None)`: tags dict first, then the tagger, else every tool write (logged). No table read on any path.
