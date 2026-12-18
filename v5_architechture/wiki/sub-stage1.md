# Subsystem: Stage 1 prompt and runner

Category: Subsystems. Related: [drop policy](dec-drop-policy.md), [question style](sub-question-style.md), [approval for paid runs](pref-approval-paid-runs.md).

- Paths: committed in session 2 (repo code_projects, branch v5-extract: 27540c7, later changes a3e01fb to 8e2bd1a; per-file commit not checked): predicate_correctness/tracker/extract/stage1.py and `predicate_correctness/tracker/extract/prompts/stage1.md`.
- Purpose: per chunk, send O-so-far and the chunk; the model prefers existing O items and adds items only when needed. The runner prunes failed parts, applies the draft and writes `data/v5/<domain>/stage1/` (prompt, raw, draft, drops.jsonl, O.json, rules.json, summary.json).
- Logged 2026-12-18 (P7): fake backend with canned answers (default is a "no rule here" draft); real backend wired but never called; default model name `gpt-5.3-codex`.

## Session 2 changes (2026-12-18)
- Commit a3e01fb: a `schema=` argument on `complete`, backend `standin` ([file backend](sub-file-backend.md)), status "pending at Ck". Commit 9365db7: run status writes `O.json` only for complete or incomplete; lessons text in the prompt no longer has bracket pointers; the prompt says the judge sees only the action name and key args.
- 9365db7: `strip_runner_keys` removes `broken` and `broken_reason` from model answers. A bad skip whose `skip_value` equals the blocking value becomes a stub (user decision R2-2, "it shouldnt happen at all"), plus a "Skip rules" prompt section. Pipeline matter, decided by the user.
- Commit cbd4385: the code-item and helper sections of `stage1.md` are generated from the checker ([language spec](sub-language-spec.md)). SUPERSEDES the hand-written language text. Reason: [prompt drift](prob-prompt-checker-drift.md).
- The real backend is still not called. Stand-in runs: [results](res-standin-runs.md).
