# Subsystem: Stage 1 prompt and runner

Category: Subsystems. Related: [drop policy](dec-drop-policy.md), [question style](sub-question-style.md), [approval for paid runs](pref-approval-paid-runs.md).

- Paths: working tree, uncommitted, 2026-12-18: predicate_correctness/tracker/extract/stage1.py and `predicate_correctness/tracker/extract/prompts/stage1.md`.
- Purpose: per chunk, send O-so-far and the chunk; the model prefers existing O items and adds items only when needed. The runner prunes failed parts, applies the draft and writes `data/v5/<domain>/stage1/` (prompt, raw, draft, drops.jsonl, O.json, rules.json, summary.json).
- Logged 2026-12-18 (P7): fake backend with canned answers (default is a "no rule here" draft); real backend wired but never called; default model name `gpt-5.3-codex`.
