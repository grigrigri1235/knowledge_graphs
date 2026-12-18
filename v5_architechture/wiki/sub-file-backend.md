# Subsystem: stand-in file backend

Category: Subsystems. Related: [stand-in driver](sub-standin-driver.md), [stage 1](sub-stage1.md), [tagger](sub-tagger.md), [stand-in results](res-standin-runs.md).

- Path: commit a3e01fb, repo code_projects, branch v5-extract: `predicate_correctness/tracker/extract/backends.py`. Tests: `tests/test_extract_backends.py`. Study that asked for it: `rule_building/study/0c_standin_entry.md` (read at commit 27540c7).
- 0c finding, 2026-12-18: no existing backend can stop and wait. The fake backend silently returns a "no rule here" draft for a missing file. v4's "saved" and "standin" names are tracker answer backends and do not fit Stage 1. The schema is not checked locally on any path.
- Built 2026-12-18 (log 2-B4a, a3e01fb): `FileBackend` ("standin"). `complete(key, messages, schema=None)` writes `<key>.request.json` (system, user, schema, answer file, sha256) and returns `<key>.answer.json`, or raises `AnswerPending`. If the stored sha differs from the request rendered now, `StaleAnswer`.
- Changed in 9365db7 (review R2-8): an answer counts only if the request file exists with a sha equal to the one rendered now. Pre-written answers with no request are refused.
- Stage 1 on `AnswerPending` ends with status "pending at C<k>" (normal return). Partial files go to `O.partial.json` and `rules.partial.json`; `O.json` and `rules.json` appear only when the status is complete or incomplete (review R2-4, 9365db7).
- A stand-in answer carries quote "", so runtime_v5 skips the quote check when `hook.standin` is true (review R3-3, 9365db7). Real answers keep the check.
