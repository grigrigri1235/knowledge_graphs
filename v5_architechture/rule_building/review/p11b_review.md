# p11b review (wave 4, 2026-12-18): index and triage
Code state reviewed: commit a3e01fb. Reviewers (Opus medium, read-only): R1 `p11b_R1.md` (stage0, tagger, ontology, splitter, window, draft), R2 `p11b_R2.md` (stage1, prompt, backends, helpers, stage2), R3 `p11b_R3.md` (runtime_v5, live_db, state, arms, tracker, block message/memory, answers, expr hooks).
Counts: R1 11, R2 12, R3 12. Fail-open: R1-2, R1-3, R1-4, R1-10, R2-1, R2-2, R2-3, R2-4 (by use), R3-1.
R2-1 and R3-1 are the same root cause (if_nonexistent never set).

## Triage (coordinator, 2026-12-18)
| Fix brief | Findings | Files |
|---|---|---|
| F1a | R1-1, R1-2, R1-3, R1-11 | tracker/extract/tagger.py, prompts/tagger.md |
| F1b | R1-5, R1-6, R1-8, R1-9 | tracker/extract/stage0.py |
| F2 | R1-4, R1-10 | tracker/extract/splitter.py, window.py |
| F3a | R2-4, R2-8, R2-10, R2-11, R2-12 | tracker/extract/stage1.py, backends.py, prompts/stage1.md, scripts/v5_smoke.py |
| F3b | R2-2 (user decision), R2-3, R1-7 | tracker/extract/draft.py |
| F4 | R2-1 + R3-1, R2-5, R2-6, R2-7 | tracker/extract/stage2_facts.py (stage2_rules.py if needed) |
| F5 | R3-2, R3-3 | tracker/extract/runtime_v5.py |
| F6a | R3-4, R3-5, R3-12 | tracker/runner/answers.py |
| F6b | R3-6, R3-7, R3-8, R3-10 | tracker/guard/arms.py, guard/tracker.py, state/live_db.py |
Not fixed, logged: R2-9 (helper run time; p11a F4 decided no run-time guard, reasons in decisions.md), R3-9 (τ-bench tool name in message text, low), R3-11 (failed-call text convention; decided as D17 assumption, fails closed).

## Follow-ups found during the fix round (coordinator, 2026-12-18)
- FU1: runner/run.py must pass the v5 doc to make_answers_hook(doc=) (R3-12 wiring); arms.build_v5_tracker must check hook.v5_doc (R3-5). From F6a report.
- FU2: make bad skips hard to write: prompt rules for skip, and allowed names in the strict schema (user, R2-2).
- FU3: stage1.prune change, if F3b reports one.
- FU4: confirm hook.standin can never be true on the live path (F5 skips the quote check when it is).
- FU5 (pipeline, user): F1b added an English create-verb list (CREATE_WORDS) to tell create from update when a junction type is present. Brittle. Option: the tagger LLM says read / update / create; code keeps the foreign-key target finding.
- FU6: ontology.py O.validate rejects a write tool with no effect/target_type, which F1b's R1-8 fix now produces. Allow it, and check that window and stage2_facts treat a missing target as fail closed.
- FU7: tests/test_v5_no_v4_deps.py:318 expects state_source "rebuilt"; after F6b (R3-8) it must expect "empty_db". Optional: block_memory.write_tools_from reads kind or writes; use writes only (R3-10).
- FU3 (from F3b): stage1.run must call `notes += D.strip_runner_keys(obj)` right after chunk_id is stripped (~line 583), before prune. Not inside prune.
- FU8 (from F4): scripts/v5_smoke.py (and any runner path) must call SF.refresh_questions(facts, qs) after SF.fill_from_rule_table and before SF.check, unless it goes through write_files.
- FU9 (from F4): tracker/guard/tracker.py:417 must map the real call name to the rule atom through rule_set["tool_originals"] before aspm.circuit([tool]); else camelCase tools compile but never match.
- FU11 (from G3): an untyped write (no effect) gets the no-mention window with no floor. Two back-to-back calls of the same untyped tool inside the last 2 user turns could share one approval. Fix: floor = last successful call of the same tool (as for creates).
- FU12 (from wave 4 checker): arms accepts answers=None offline; ctx.answers() then raises MissingInput (fact_eval.py:677-679). Add a test that this ends in the blocking value through the arm (no test covers answers=None).
- FU13 (pre-wave-5 checker): e2e per-conversation blocks sum to 11, the logged total says 13. Not traced. Check in the wave-5 eval.
- FU13 resolved (E2, 2026-12-18): 11 is the right block count for the 6 smoke-rule conversations; 13 was a stale number in the wave-2 summary of study/1_e2e_result.md, copied into decisions.md.
