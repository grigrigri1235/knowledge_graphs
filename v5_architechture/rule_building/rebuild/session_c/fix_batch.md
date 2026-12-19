# Session C fix batch (lead-owned tracker, 2026-12-19)

Agents read their row. Only the lead edits this file.
RB = `v5_architechture/rule_building/rebuild/`. Reviews: `RB/session_c/reviews/<id>.md`. Rulings for this batch: `RB/session_c/ar_rulings_c2.md`.
Test file per row: `predicate_correctness/tests/v5/test_<name>_sc_review.py`.
Scope: every BLOCKER and SHOULD in the listed reviews. NITs are skipped. Items marked "wait" are left out until the ruling lands.

| row | code files (builder may edit) | findings | test file name | builder | notes |
|---|---|---|---|---|---|
| FX-PG | `paid_gate.py` | F5, F6 (F6-1 is SHOULD) | `paid_gate` (exists, PG-101..113) | Opus | 2 tests pass already (F5-4, F5-5): check why |
| FX-FM | `formula/*`, `ontology/names.py` (RESERVED only) | F1, F2, F3, O6-1 (= F3-1) | `formula` | Opus | lead: F3-1 catch RecursionError → FormulaSyntaxError. F1-1 = F2-2: add min max abs round exists to RESERVED. F2-3: use Python `sum` (T44 names Python as reference). |
| FX-DC | `draft_checks/*` | O7, O8 | `draft_checks` | Sonnet | |
| FX-RP | `replay.py` | O15, F4-1 | `replay` | Sonnet | F4-1: replay passes the build out dir to Guard.load (contract), not `compiled/` |
| FX-S1 | `stage1/*`, `splitter.py` | O5 | `stage1` | Sonnet | O5-1 fix in `stage1/prompt.py` only (user rule: prompt fixes stay in the prompt) |
| FX-ON | `ontology/__init__.py` | O3, O4 (O4-1 wait R1) | `ontology` | Sonnet | lead: O4-3 add unique real-name check, fail closed |
| FX-S0 | `envload.py`, `backends.py`, `tagger.py`, `stage0.py` | O1, O2 | `stage0` | Sonnet | |
| FX-S2 | `stage2/*` | O9, O10 (O10-1/2 wait R2) | `stage2` | Sonnet | |
| FX-ST | `state.py`, `questions.py` | O13 (O13-1 wait R3) | `state` | Sonnet | |
| FX-FE | `fact_eval.py` | O14 (wait R4) | `fact_eval` | Sonnet | |
| FX-E2E | seam: find it (likely `fact_eval.py`, `guard.py`, `stage2/*`) | e2e fails: E2E-016, 023, 027, 028, 029, 032 (unbound_name on call-arg code facts), 030 (key_args by Arg.path) | tests exist: `tests/v5/test_e2e_*.py` | Opus | reads diagnosing-bugs skill first. Runs before FX-GD. |
| FX-GD | `guard.py` | F4 (F4-2 wait R1), Q4 per-call check (wait R5) | `guard` | Opus | after FX-E2E lands |
| FX-HL | `helpers.py` | O11 (review pending) | `helpers` | Sonnet | |
| FX-CW | `conversation.py`, `window.py` | O12 (review pending) | `conversation` | Sonnet | |

## Rulings owed (R1-R5, one Opus ruler → `ar_rulings_c2.md`)
- R1: F4-2 + O4-1, a call named `respond`. Lead lean: keep ontology B39, narrow B16 exemption to the generic respond tool.
- R2: O10-1, O10-2: stage2 B19 vs fact_eval B21 (subtype parent reads a question; question source with null id).
- R3: O13-1: `shown()` for types whose id field stage0 added (bare-record outputs).
- R4: O14-1: who carries nested `allowed_unclear` / `question` to the guard log.
- R5: Q4 user answer (C, 2026-12-19): guard checks each call right before it runs, against the live DB after earlier calls of the same message. Contract amendment for guard and state.

## Status (lead updates)
| row | tests | build | lead grep |
|---|---|---|---|
| FX-RP | e88b08e, 4 fail | 743ba54 pass | clean |
| FX-DC | b8d8491, 15 fail | running | |
| FX-FM | 50711ac, 29 fail + 2 controls | running | |
| FX-DC | b8d8491, 15 fail | 803fe03 pass | see log |
| FX-S1 | 1de8f58, 6 fail | pass (2 commits) | clean |
| FX-CW | 1 fail | 3526fde pass | clean |
| FX-S0 | 05037ef, 8 fail | running | |
| FX-S2 | 42085d9 + 44e88ea | a3d7f59 pass 15/15 | clean |
| FX-HL | 6 fail + 2 guards | pass 8/8 (3 commits) | clean |
| FX-S0 | 05037ef, 8 fail | 38f66a6 pass | clean |
| FX-FM | 50711ac | 647e154 pass 31/31 | clean |
| FX-ON | 11 fail + 3 guards | 51efed9 pass | clean |
| FX-ST | de53b1a + 5011603 | 9006f30 pass 13/13 | clean |
| FX-GD | 6938072 + gd_119 | 080250e pass 9/9 | clean |
| FX-E2E | e2e A/BC | f5dea36: 6/7 pass, 016 disputed | clean |
| FX-PG | PG-101..113 | efcf007: 15/16, pg_106 disputed | clean |
| FX-FE | c596fa8 + df031b7 | 3b82584: 13/14, O14 test disputed | clean |
| FX-E2E-015 | E2E-015 (order dependence) | bc56db8 pass (replay.py: gate_start default) | clean |
| FX-GD part 2 | a26a303, be0ab61, 545b962 | f3fd904 pass (guard logs FactResult.inner R4, tools fallback removed) | clean |
