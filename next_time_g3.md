# Next time, G3 (phase 2: paid gate + guard + runtime). Written 2026-12-19 by the G3 lead.

Read first: `v5_architechture/rule_building/rebuild/briefs/phase2_common.md`, then `RB/p2/g3/lane_brief.md` (RB = `v5_architechture/rule_building/rebuild/`).
Then `RB/p2/g3/log.md` (every lead decision, dated), `RB/p2/g3/amendment_requests.md`, `RB/p2/g3/user_questions.md`, `RB/p2/g3/disputes.md`, `RB/p2/g3/reviews/`.

## Worktrees
| path | branch | who works there |
|---|---|---|
| `/home/azureuser/wt/v5-p2-g3` | `v5-p2-g3` | builders, code reviewers, lead commits |
| `/home/azureuser/wt/v5-p2-g3-tests` | `v5-p2-g3-tests` | case designers, case reviewers, test writers (code = skeleton `fcfaef6`) |
Both are sparse checkouts (no `predicate_correctness/output/`, no `handbook/`). Read `output/` from the main tree only.
The lead merges `v5-p2-g3-tests` into `v5-p2-g3` (never the other way).
Lead rulings for the case/test side: tests worktree `RB/p2/g3/notes/lead_rulings.md` and `notes/<module>.md`.

## State per lane (at handoff, after commit 89e663a + state slice D merge)
Full suite: 1189 pass, 4 fail (FE-049, RP-050, RP-070, RP-071, all disputed), 4 skip. state slice D added 9 more (139/139 state).
| module | tests | build commits | review |
|---|---|---|---|
| conversation | 127 pass | `fa650bd`, `666557a` | ACCEPT (`reviews/conversation_2.md`) |
| questions | 193 pass | `4db4772`, `bf5c5cf` | review 1 FIX applied; re-review NOT run |
| window | 169 pass | `8e7c726`, `9c97174`, `9d8b6cb` | review 1 FIX applied; re-review NOT run |
| state | 139 pass | `2e8d267`, `af7657c` | review 1 FIX 1-3 applied (fix 4 deferred); re-review NOT run |
| paid_gate | 100 pass | `6273831`; conftest switch `991c075` | Fable review was running at handoff: check `reviews/paid_gate_1.md`; re-run if missing |
| fact_eval | 208/209 | `8c2e5c3` | FE-049 disputed; Fable arbiter was running: check `disputes.md` for `Ruling (arbiter):`; first code review NOT run |
| guard | 143 pass | `06d2d07` | Fable high review NOT run |
| replay | 107/110 | `89e663a` | RP-050/070/071 disputed (step = Step.index vs position); arbiter NOT run; code review NOT run |

## Cost rules (planning session, user OK, 2026-12-19)
Hand off at 120k lead context. Subagent reports at most 100 words; details go in RB/p2/g3 files. One module or file per agent, under 80k. Sonnet low for builders and writers unless hard. Opus low for reviews of diffs under 200 lines. Fable high only for paid_gate and guard, never xhigh. Launch in batches and wait for the whole batch.

## What is left (in order)
1. Collect what the running agents left on disk: `git -C /home/azureuser/wt/v5-p2-g3 status --short` and the same for the tests worktree. Check each file is not empty (the disk filled once and blanked files). Commit with named paths.
2. Per module: tests green → code review (Opus; Fable high for paid_gate and guard) → fixes → re-review until ACCEPT.
   - Next batch (one message): Fable high guard review; Fable high arbiter for RP-050/070/071; Opus low re-reviews of questions, window, state (diffs since their review-1 commits); Opus medium first review of fact_eval and replay. Then one batch of fixes.
3. Disputes: FE-049 (arbiter ruling in `disputes.md`). Only the tests side may change a test, on the arbiter's word.
4. Commit check after each builder commit: `git diff --name-only HEAD~1 HEAD | grep '^predicate_correctness/tests/'` (compare commit to commit; the working tree has other agents' edits).
5. Full suite: `cd predicate_correctness && ~/.venvs/v5/bin/python -m pytest -q --basetemp=$(mktemp -d)`.
6. Done for G3 (phase2_common section 6): all G3 tests pass, every review ACCEPT, no open dispute. Then merge `v5-p2-g3` into `v5-extract` with named paths (never `git add -A`), from the main tree `/home/azureuser/code_projects`.
7. Then update this file and add a wiki history page `v5_architechture/wiki/rebuild-p2-g3.md` plus its index line.

## Open items for Session C (not G3's to rule)
- Amendments G3-A1..A7 in `amendment_requests.md`. A3-A6 were adopted provisionally so lanes could move; tests are written against them.
- User questions Q1-Q3 in `user_questions.md` (window unknown-tool floor, replay fake policy, ```json fence).
- Skeleton `ontology.Arg` has no `name`; G3 keys pending/event args by `Arg.path` (state falls back from `.name`). stage2 must compile `Bind.arg` as the same path.
- `module_map.md`: drops `o` from `state.source_for`; lists `assert_tgr_safe`, which the contract lacks.
- Guard end-to-end polarity (real fact_eval + questions + backend) is not tested in G3; needs G2's formula. One e2e case after G2 merges.
- replay RP-082..084 patch `v5.backends.FakeBackend/FileBackend`; nothing in G3 tests runs G1/G2 code.

## Lessons (2026-12-19)
- Builders that write from the contract before tests land often pass all tests at once (conversation, questions, window). Start builders together with the test writers.
- The disk filled (6 worktrees of 1.4 GB plus caches). A blanked file was found later (state.py at 0 bytes). Check `df -h /` before big fan-outs.
- Tests must never leave real `_llmcache` paths in pytest's shared tmp: the gate then refuses pytest's own cleanup in every group's runs. Use `--basetemp=$(mktemp -d)`.
- One builder ran `git stash` in the shared worktree. The lane brief now forbids stash/checkout/reset/restore.
- Agents could not see `lead_rulings.md` until it was committed and merged; commit rulings before you point agents at them.
- FE-049 ruled (arbiter): the test is wrong. A tests-worktree writer fixes only that test, as `disputes.md` says. The builder changes nothing.
