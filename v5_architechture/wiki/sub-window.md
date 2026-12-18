# Subsystem: window picker

Category: Subsystems. Related: [window rule](dec-window-rule.md), [fallback problem](prob-window-fallback.md), [runtime v5](sub-runtime-v5.md).

- Path: working tree, uncommitted, 2026-12-18: predicate_correctness/tracker/extract/window.py. Entry: `pick_window(messages, events, pending_call, o, span=8) -> WindowResult(primary, retry, fallback_used, keys, floor_index)`.
- Purpose: pure function that picks the chat span a question reads. Code only, no model.
- Logged 2026-12-18 (P4, F1): common-token filter without network (under 4 characters, or a letters-only non-caps word shape, or a disk word list); only mentions with a user message after them count; padding never crosses the floor; matching is case-insensitive whole token. Reads and respond have their own key rules.
- Gap logged: updates whose target arg is a list use all ids as keys. Creates with no foreign keys always fall back.
- Measuring script (untracked, 2026-12-18): `predicate_correctness/scripts/measure_window_rates.py`.

- Update 2026-12-18: the floor is the last SUCCESSFUL call of the SAME TOOL on the same id. A failed call never sets it. A user message naming the id starts a window by itself (`decisions.md`, "Build log fixes"; council `agreed3.md`). This supersedes the P4 "any write" floor logged above.
