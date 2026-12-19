# verify_contracts

Read-only check of edits_CB, edits_CR, edits_FMT at HEAD of v5-extract-p5. RB = v5_architechture/rule_building/rebuild, PC = predicate_correctness.

## 1. Done checks (all run in full)
All string, count and row-id checks pass, except 2 wrong expectations in the checks (the files are fine):
| list | check | result |
|---|---|---|
| CB group A | envload.md ids diff "none" | shows `> B11a` (text "Build B11a checks it first" cites it). Expectation wrong, not the file. |
| CB group B | draft_checks.md ids diff "only `> B42a`" | also `> B43b` (cited, row exists in draft.md). Expectation wrong. |
Counts met: stage2 B rows 59, "All question-part rules" x3, formula fences 8 / rows 128, fact_eval rows 35, questions `###` 10, ontology 17 / stage0 7 / tagger 6 headings, row counts 70/48/30, guard 13, paid_gate 5, replay 6, O_format and draft_format hits.
Real fails: 0.

## 2. Doubled text
None found. Checked duplicate long lines and duplicate row ids in all 17 edited contracts plus O_format.md and draft_format.md. stage2.md: B31a, B33a, B53a, B54a occur once each; one `### Question parts`. Only repeats are JSON sample lines (stage2.md:204,208,213; draft_format.md skip example) and stage1 B9 (a row plus a cross reference at :178). All fine.

## 3. Code spot-checks (HEAD)
| behavior | spec | code | result |
|---|---|---|---|
| build B1/B11a order | build.md:76,87 | build.py:281-284 env check before `_clear`; install at :372 | match |
| allow_value | formula.md B17a; fact_eval.md:161 | evaluate.py:505,514 (int/float/str); fact_eval.py:280 | match |
| W1 12,000 cap, agent only, both windows | window.md:49,162 | window.py:17,227-250 | match |
| W2 record-free write | window.md B50w | window.py:302-304 | match |
| has_id overlapping | window.md B17a | window.py:88-98 | match |
| both_polarity warning | stage2.md B29 | stage2/__init__.py:194-195 | match |
| paid_gate hardening (linecache, forkserver, normpath, pycache prefix) | paid_gate.md B11b | paid_gate.py:639-651, 930-940, 173, 628 | match |
| replay `--answers` default | replay.md B19a | replay.py:348-350 | match |
| guard B24a catch | guard.md B24a: "every `Exception` except `PaidCallRefused`" | guard.py:553 `except BaseException` (:38 lets through PaidCallRefused, KeyboardInterrupt, SystemExit) | MISMATCH (already noted open in edits_CR G3; unfixed) |
| guard B24 split | guard.md B24, B24a-d | guard.py:36, 536 cite B24/B24a only | ok |

## 4. B-id cross refs after splits
- conversation.md:62 "guard B24" cites the reply-step rule. That rule is now guard B24c. STALE.
- state.md:48 "executed holds only calls that ran (D5, guard B24)". That rule is now B24d. STALE.
- guard.md internal refs (B24a, B24d, B27) resolve. No dangling `<file> B<n>` ref found for guard, paid_gate, replay, window, questions, fact_eval, formula, helpers, stage2, build.
- amendments.md:56,63,73 say "guard B24" (history log, before the split). Left as history; not checked further.

## Totals
- done-check fails: 0 (2 bad expectations)
- doubles: 0
- code mismatches: 1 (guard B24a vs guard.py:553)
- stale cross refs: 2 (conversation.md:62, state.md:48)
