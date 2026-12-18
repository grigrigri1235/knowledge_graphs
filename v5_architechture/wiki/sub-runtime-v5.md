# Subsystem: v5 run-time (window, question flow, logging)

Category: Subsystems. Related: [retry flow](dec-retry-flow.md), [key args](dec-key-args-only.md), [window](sub-window.md).

- Path: committed in session 2 (repo code_projects, branch v5-extract: 27540c7, later changes a3e01fb to 8e2bd1a; per-file commit not checked): predicate_correctness/tracker/extract/runtime_v5.py. Tests: `test_extract_runtime_v5.py` (17 on first build, 2026-12-18; 45 reported in log B1, same day; fake backend).
- Purpose: `bind_v5(o, questions_doc, facts_doc)` installs one scope with O's helpers, `v5_window` and a v5 `ask_first_yes`. Renders the call text, checks the quote against the speaker, runs the merged retry, applies `on_unclear`, logs one event per question.
- Gaps logged 2026-12-18: allow polarity inside a bigger expression; an empty window skips `on_unclear` and is not logged (review findings 10, 11).

## Session 2 changes (2026-12-18)
- Commit a3e01fb (log 2-B5): SUPERSEDES the gaps line. Allow polarity is now stored per question as `allow: {fact: value}` by `compile_facts`; a conflicting or unknown site gets no entry and blocks; no stored value means block. An empty window logs `{"v5":"ask","branch":"empty_window"}` and answers no without a call. Findings 10 and 11 closed.
- Commit 9365db7 (R3-2, R3-3): one helper scope per O, reached through a ContextVar per bind; the quote check is skipped when `hook.standin` is true. Errors still give the blocking value.
- Question base file: `tracker/extract/questions_base.json`; v4's `questions.json` is not read on this path.
