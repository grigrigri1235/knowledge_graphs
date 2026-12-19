# Next time G2 (Stage 2 + formula): start here (2026-12-19, lead handoff at ~150k context)

Read first: `v5_architechture/rule_building/rebuild/briefs/phase2_common.md`, then `RB/p2/g2/brief.md` (paths, seam rules), then the tail of `RB/p2/g2/log.md`. RB = `v5_architechture/rule_building/rebuild/`.
Cost rules from the planning session (user OK, 2026-12-19): hand off at 120k lead context; subagent reports at most 100 words, details in `RB/p2/g2/` files; one module or file slice per agent, agent context under 80k; Sonnet low for builders/writers unless hard; Opus low on diffs under 200 lines; Fable high only for formula; launch in batches and wait for the batch.

## State (branch `v5-p2-g2` at the commit with this file; tests branch `v5-p2-g2-tests`)
- Worktrees: `/home/azureuser/wt/v5-p2-g2` (group), `/home/azureuser/wt/v5-p2-g2-tests` (tests, skeleton code). Both are sparse (no `predicate_correctness/output/`, `handbook/`) because the disk filled.
- Tests: `cd predicate_correctness && ~/.venvs/v5/bin/python -m pytest tests/v5 -q $(ls tests/v5/test_*xgroup*.py | sed 's/^/--ignore=/')` gives 1495 pass, 1 skip, 0 fail. The 7 XG tests (`test_*_xgroup*.py`) need G1/G3 code; they run in Session C.
| module | tests | code review | open |
|---|---|---|---|
| helpers | 355/355 | review 1 FIX (4) → fixed; review 2 was running → `RB/p2/g2/review_helpers_2.md` | accept if review 2 says ACCEPT |
| build | 139/139 | review 1 FIX (7) → fixed; review 2 was running → `RB/p2/g2/review_build_2.md` | same |
| stage2 | 233/233 | review 1 (Opus) was running → `RB/p2/g2/review_stage2_1.md` | fix round if FIX |
| formula | 752/752 | review 1 (Fable) FIX, 5 items → `RB/p2/g2/review_formula_1.md` | item 5 ruled no-change (log.md); items 1-4 need tests, then Opus builder |
- Rulings: `RB/p2/g2/ar_rulings.md` (17 items, 0 for the user), `RB/p2/g2/disputes.md` (all ruled TEST-WRONG and applied), `RB/p2/g2/amendment_requests.md` (AR-G2-H1 lead reading; 7 CONTRACT-FIX items for Session C).

## When this session stopped, 3 agents were still running (their output lands in files)
1. DONE: formula review-1 tests FORMULA-425..435 (15 tests, `test_formula_review1.py`) committed and merged into `v5-p2-g2`. They fail until step 2.
2. DONE: helpers review 2 = ACCEPT (16 escape probes clean). build review 2 = FIX, 1 item (`review_build_2.md`): since 8280212 a crash in split/Stage 1, or a Stage 1 stop with no `partial`, leaves no `O.json` (B9, B12). Fix: keep the latest O on the run, save once at the end when the out dir was cleared (BLD-14 stays one save). Add a blind test first.
3. DONE: stage2 review 1 = FIX, 10 fixes + 2 `check` additions in `review_stage2_1.md`. Main: stubs rebuilt each fixpoint round (stub vanishes with its respond rule); kind keys read only from `extra` (fail-open if G1 uses attributes, AR-G2-1); B18 only on atoms and `check` skips B54(a) type/nested-key checks. Next: blind tests for these, then Sonnet builder, then Opus re-review.

## Update 2026-12-19 (after G1 merge)
- G1 merged (b3c7f6b). 6 G2 tests fixed against real G1 (372161e, per `p2/g1/seam_g2.md`). Suite on v5-extract: 3247 pass, 1 skip, 10 fail. All 10 wait on G3 `paid_gate.install`: 6 `test_backends_c` (G1) and BLD-22, 58, 59, 121. Those 4 BLD tests also need `env_root` and canned-answer fixtures (test side, Session C).

## Update 2026-12-19 (final)
- G2 DONE for phase 2: all four modules merged into v5-extract. Non-XG suite 1570 pass, 1 skip. Reviews: helpers ACCEPT; formula, stage2 and build fixed per review, no re-review (planning-session cut).
- Left for Session C: 7 XG tests; formula LOW item (`review_formula_2.md`: non-text subtype name raises in `Scope.from_o`, fails closed); CONTRACT-FIX list in `ar_rulings.md` plus `bad_record` code missing from formula B45; `trace_rows.md` not filled (use the `## Trace` sections of `RB/cases/*.md`).

## Update 2026-12-19 (later)
- formula + helpers merged into v5-extract at 39c5c34. G1 told.
- On hold until the user resumes groups: stage2 fix round (tests `test_stage2_review1.py`, 56 failing), build fix (tests `test_build_review2.py`, 5 failing), formula LOW item (`review_formula_2.md`). Next: one Sonnet builder per module, then a re-review (Opus low for stage2 and build, Fable high for formula), then merge stage2 + build with named paths.

## Steps left (older list)
1. (done) formula review-1 tests merged.
2. Opus medium builder fixes formula items 1-4 until `tests/v5/test_formula_*.py` pass. Fable high re-review of the formula diff.
3. If stage2 review 1 says FIX: blind test writer for untested items first (Sonnet low), then Sonnet builder, then Opus low re-review. Same for any FIX in review 2 of helpers/build.
4. After each builder commit: `git diff --name-only HEAD~1 | grep '^predicate_correctness/tests/'` must print nothing.
5. Write `RB/p2/g2/trace_rows.md` (fact id → case ids) from the `## Trace` sections of the 4 case files (Sonnet low).
6. Done check (phase2_common §6): all non-XG G2 tests pass, every review ACCEPT, no open dispute.
7. Merge into `v5-extract` from the main checkout `/home/azureuser/code_projects`: `git merge --no-ff v5-p2-g2`. If G1/G3 merged first, resolve only in files G2 owns. Never `git add -A`. Run the full suite after the merge; XG tests may then start to pass.
8. Update this file with the final state.

## Lessons (for the next phase-2 lead and Session C)
- Make worktrees sparse from the start: 6 full worktrees (1.4G each, 1.2G is tracked `output/`) filled the disk to 100% and killed agents.
- A fakes writer must read the contracts of the modules it fakes, not only the case list. The build fakes drifted from the G1 contracts (`O.save`, float `rules_reaching_stub`, `--tags` bypassing the tagger). Tests passed against matching code, and only the code review caught it (D-G2-1..3).
- Code review found real fail-open holes that 1500 blind tests missed: helper attribute store rewrote `math` for the whole process; NaN inside list operands; `events` positional plus `tool=`. Keep the review step, and add blind tests for every finding before the fix.
- Case reviewers on 200-400 case lists ran 125k tokens. Split review by slice.
- A submodule named `check.py` shadowed `stage2.check()`; renamed `checker.py`.
- Session C items: XG tests (7), CONTRACT-FIX list in `ar_rulings.md`, AR-G2-1 (where `params`/`python` live on `ontology.Item`), build `--tags` passes raw dict table to `tagger.get_tags`.
