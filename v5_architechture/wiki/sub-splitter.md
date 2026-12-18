# Subsystem: policy splitter

Category: Subsystems. Related: [chunked O](dec-chunked-growing-o.md), [Stage 1](sub-stage1.md).

- Path: committed in session 2 (repo code_projects, branch v5-extract: 27540c7, later changes a3e01fb to 8e2bd1a; per-file commit not checked): predicate_correctness/tracker/extract/splitter.py. Tests: `test_extract_splitter.py`.
- Purpose: generic text to chunks plus numbered sentences S1, S2, ...
- Rule logged 2026-12-18 (P3): markdown `#` headings win; else heading-like lines (short, capitalised, no end punctuation, body follows); else blank-line paragraphs. Heading text is the chunk title, not a sentence. Each bullet is its own sentence. The abbreviation list is generic.
