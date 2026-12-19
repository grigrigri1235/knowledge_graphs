# Session C plan (2026-12-19)

Source: `next_time.md` "After phase 2", `next_time_g1/g2/g3.md`, `RB/briefs/phase2_common.md`. RB = `v5_architechture/rule_building/rebuild/`.
State at `a15856a` (per G3 handoff): full suite 4441 pass, 4 fail (BLD_22/58/59/121). `09789a7` (paid_gate fixes) is in `v5-extract`.
All Session C files go to `RB/session_c/`. Agent reports at most 100 words. Lead hands off at 120k context.

## Step 0. Four failing build tests
- C0.1 Sonnet medium, test-writer role (reads `RB/contracts/build.md`, the 4 tests, pytest output; no code bodies). Per test: setup bug (env_root, canned answers) → fix test on a tests branch; test right → dispute in `RB/session_c/disputes.md`.
- C0.2 (only if a test is right) Sonnet builder fixes `build.py`. Lead grep: no `tests/` in the builder commit.
- Done: full suite green.

## Step 1. Merge per-group files and rule ARs (one batch, parallel)
- C1.1 Sonnet low: trace. `p2/g1/trace_rows.md` + `## Trace` sections of `RB/cases/*.md` → `RB/trace.md`. Lists facts with no case.
- C1.2 Sonnet low: disputes. `p2/g*/disputes.md` → new `RB/disputes.md` (all ruled; table only).
- C1.3 Opus medium: rule G1 ARs (splitter-1, ontology-1..4, stage0-2, stage1-1/2, draft-1/2).
- C1.4 Opus medium: rule G2 CONTRACT-FIX list (`ar_rulings.md`), AR-G2-1, formula B45 `bad_record`, formula LOW item; G3 A1, A7, B5 `gate_refused` wording, replay `step` wording, `Arg.path` vs `name`, module_map drift.
- Rulers write `RB/session_c/ar_rulings_g1.md`, `_g23.md`: each item = ruling, contract edit, code/test change, user-batch yes/no.
- C1.5 Sonnet low: apply contract edits → `RB/amendments.md`, `RB/contracts/`.
- C1.6 per code change: Sonnet test writer (blind) then Sonnet builder.
- User batch: G3 Q4 (two calls in one message: does call 2 see call 1's DB effect?) passes the rule. Any ruler item marked yes joins it. One numbered batch, each with a recommendation.

## Step 2. End-to-end lane (Stage 0 to guard)
- C2.1 Sonnet medium case designer → `RB/cases/e2e.md`. Three groups: made-up domain, airline canned draft, retail canned draft. Plus guard polarity cases with real fact_eval, questions and formula (block and allow both seen).
- C2.2 Opus medium case reviewer. Final call.
- C2.3 Sonnet test writers, 3 slices (made-up, airline, retail + polarity) → `tests/v5/test_e2e_*.py`. Fakes only at LLM backends.
- C2.4 Failing tests: Sonnet builder (code wrong by default). Disputes: one Opus arbiter, batched.

## Step 3. Phase 3 (parallel with step 2 where files do not overlap)
Spec-gap review: reads the spec (`report_full.pdf`), contract, facts, code slice. Blocker gap → case + blind test + fix. One review per slice, no re-review.
| id | slice | reviewer |
|---|---|---|
| F1-F3 | formula: check+language_spec, evaluate, condition | Fable high |
| F4 | guard.py | Fable high |
| F5 | paid_gate fixes (`09789a7` diff) | Fable high |
| F6 | rest of paid_gate.py | Fable high |
| O1-O2 | Stage 0: envload+backends+tagger; stage0 | Opus medium |
| O3-O4 | ontology (two halves) | Opus medium |
| O5 | Stage 1: splitter + stage1 | Opus medium |
| O6-O8 | draft; draft_checks (two halves) | Opus medium |
| O9-O11 | Stage 2: stage2 (two halves); helpers + build | Opus medium |
| O12-O14 | runtime: conversation+window; state+questions; fact_eval | Opus medium |
| O15 | replay | Opus medium |
Batches of about 7. About 21 reviewers.

Stand-in run (after reviews are fixed):
- C3.1 Sonnet medium recon: how build and replay get LLM answers; pick about 10 airline conversations from `predicate_correctness/data/partner_runs`; write `RB/session_c/standin_runbook.md`.
- C3.2 Sonnet medium agents play gpt-5.3-codex (tagger and Stage 1 answers). One build of the airline rules.
- C3.3 Haiku agents play gpt-6-luna (run-time questions), many in parallel, about 1 per conversation.
- C3.4 replay; output in new folder `predicate_correctness/output/v5_rebuild_standin/`. No paid API call.

## Step 4. Report
- C4.1 Sonnet writes `RB/session_c/report.tex` → PDF: tables and a pipeline figure.
- C4.2 Opus reviews tex and rendered pages (PNG). One fix round.
- Lead checks the rendered pages.

## Housekeeping
- Remove the six phase-2 worktrees after a check for uncommitted work (frees disk; 8.4G free now).
- Wiki page `rebuild-session-c.md`; `next_time.md` update; local commits with named paths.

## Cost guess
About 45 agents, about 3-4M tokens. Biggest parts: 21 reviewers, stand-in answer agents.
