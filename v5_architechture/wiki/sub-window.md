# Subsystem: window picker

Category: Subsystems. Related: [window rule](dec-window-rule.md), [fallback problem](prob-window-fallback.md), [runtime v5](sub-runtime-v5.md).

- Path: committed in session 2 (repo code_projects, branch v5-extract: 27540c7, later changes a3e01fb to 8e2bd1a; per-file commit not checked): predicate_correctness/tracker/extract/window.py. Entry: `pick_window(messages, events, pending_call, o, span=8) -> WindowResult(primary, retry, fallback_used, keys, floor_index)`.
- Purpose: pure function that picks the chat span a question reads. Code only, no model.
- Logged 2026-12-18 (P4, F1): common-token filter without network (under 4 characters, or a letters-only non-caps word shape, or a disk word list); only mentions with a user message after them count; padding never crosses the floor; matching is case-insensitive whole token. Reads and respond have their own key rules.
- Gap logged: updates whose target arg is a list use all ids as keys. Creates with no foreign keys always fall back.
- Measuring script (untracked, 2026-12-18): `predicate_correctness/scripts/measure_window_rates.py`.

- Update 2026-12-18: the floor is the last SUCCESSFUL call of the SAME TOOL on the same id. A failed call never sets it. A user message naming the id starts a window by itself (`decisions.md`, "Build log fixes"; council `agreed3.md`). This supersedes the P4 "any write" floor logged above.

## Session 2 changes (2026-12-18)
- Commit c276ad6 (log H2): a write tool whose effect is unknown gets floor = last ok call of the same tool, any arguments; keys = every non-list argument with `refers_to`, owner arguments included; no target item ([decision](dec-tagger-effect.md)). This SUPERSEDES the FU6 note that an untyped write gets only the no-mention fallback window with no floor.
- Commit 9365db7 (R1-10): floor id comparison strips a leading "#" and casefolds, like the mention regex.
