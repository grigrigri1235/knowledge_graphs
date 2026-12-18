# Subsystem: v5 run-time (window, question flow, logging)

Category: Subsystems. Related: [retry flow](dec-retry-flow.md), [key args](dec-key-args-only.md), [window](sub-window.md).

- Path: working tree, uncommitted, 2026-12-18: predicate_correctness/tracker/extract/runtime_v5.py. Tests: `test_extract_runtime_v5.py` (17, fake backend).
- Purpose: `bind_v5(o, questions_doc, facts_doc)` installs one scope with O's helpers, `v5_window` and a v5 `ask_first_yes`. Renders the call text, checks the quote against the speaker, runs the merged retry, applies `on_unclear`, logs one event per question.
- Gaps logged 2026-12-18: allow polarity inside a bigger expression; an empty window skips `on_unclear` and is not logged (review findings 10, 11).
