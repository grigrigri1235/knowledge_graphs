# Session C log

- 2026-12-19: user approved plan.md. Removed 6 phase-2 worktrees (all merged, clean).
- 2026-12-19: wall note. Session C test writers work in the main checkout (no skeleton worktree). The wall is by instruction: they read contracts, facts, tests and pytest output only, never code bodies under predicate_correctness/v5/.
- 2026-12-19: batch 1 launched: C0.1 (BLD tests), C1.1 trace, C1.2 disputes, C1.3 G1 AR rulings, C1.4 G2+G3 AR rulings.
- 2026-12-19: C1.2 done. RB/disputes.md: 21 rows, all "test wrong". Open: D-G2-X3 not applied (smoke fixture dir missing; likely the C0.1 BLD tests). D-G2-1, D-G2-2 contract fixes owed → add to C1.5 apply list. 12 rows have no commit found ("not verified").
- 2026-12-19: C0.1 done. BLD_22/58/59 already pass. BLD_121 fixed test side (smoke fixture tags.json + C1.json). Full suite 4445 pass, 4 skip, 0 fail. No dispute. This also settles D-G2-X3.
- 2026-12-19: C1.1 done. trace.md: 543/564 F rows have cases; 49 G facts added; 95 of 689 facts have no case (list in trace.md 'Facts with no case'). Phase 3 reviewers get this list for their slice.
- 2026-12-19: C1.3 done: 13 G1 items: ADOPT 8, MODIFIED 4, REJECT 1; no code needed; tests SPL-48, SPL-130..132, T2..T8. C1.4 done: ADOPT 18, MODIFIED 6; code: formula/check.py bad_record for non-text subtype; 7 blind tests. User batch: Q4 only (ruler recommends B).
- 2026-12-19: C2.1 done: RB/cases/e2e.md 51 cases (A17 B8 C7 D19). Agent used 135k tokens (over 100k; retro candidate: too many contracts read). C2.2 Opus case review launched. Batch 2 running: C1.5 contracts, C1.6a/b tests, F4 guard, F5 paid_gate diff, F6 paid_gate rest, Q4 PDF.
- 2026-12-19: C1.6a done: 13 G1 ruling tests in tests/v5/test_*_sc_ar.py (splitter, ontology, stage0, draft, tagger), all pass (regression only). Cases appended to RB/cases/*.md.
- 2026-12-19: C1.5 done: 59 contract/module_map edits, 36 rows in RB/amendments.md 'Session C'. Stale lines fixed (O.save, arg names, source_for).
- 2026-12-19: C1.6b done: 16 G2/G3 ruling tests; 14 pass, 2 fail as expected (formula non-text subtype name → bad_record). Gap: guard Pending.args side of arg-path not covered (left to F4/e2e).
- 2026-12-19: formula bad_record fix committed ab1924e. Suite 4474 pass, 4 skip. Note: conftest refused one network call (socket=1) somewhere in the suite; find the test later.
- 2026-12-19: O1 (envload/backends/tagger) GAPS: 0 blocker, 2 should (O1-1 non-text request_hash → exit 3 not 2; O1-2 fake backends no type check). Fix batch later.
- 2026-12-19: O3 (ontology 1-450) GAPS: 0 blocker, 4 should (test expr non-text; unknown test keys; bad foreign_keys/nested_in hides other problems; broken:false round-trip B8).
- 2026-12-19: F4 (guard) GAPS: 2 blocker, 2 should. F4-1 Guard.load expects <dir>/compiled/ but replay passes compiled/ itself → every real replay exits 2 (probe confirmed; guard.py:162-165, replay.py:331,343). F4-2 call named respond → reply pseudo-tool allow/no_rule, not unknown_tool (follows ontology B39 by the letter; needs ruling).
- 2026-12-19: O4 (ontology 451-end, names) GAPS: 0 blocker, 4 should (respond B16 exemption too wide, links F4-2; ok:1 read differently by fact_eval/state; tool real names not checked unique — lead decides: add check, fail closed; provenance error text). names.py clean.
- 2026-12-19: O2 (stage0) GAPS: 0 blocker, 2 should (O2-1 objects inside lists skip map rules B17/B19, path spelling l[].k; O2-2 record-level field keys with '.' not checked, state reads null silently; contract gap B16).
- 2026-12-19: C2.2 done (Opus 125k, over limit): e2e.md reviewed, 51 cases; seams ruled (v1 layout; source_for(inputs,o,*,live_env); staff binding via fk; simplified drafts ok). Lead decides E2E-030 key_args: keyed by Arg.path per G3 ruling.
