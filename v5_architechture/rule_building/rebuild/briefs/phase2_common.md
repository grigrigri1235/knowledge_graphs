# Phase 2 common brief (every phase-2 lead and subagent reads this)

Root: `/home/azureuser/code_projects`. RB = `v5_architechture/rule_building/rebuild/`.
Also read `RB/briefs/common.md` and the plan sections "Roles and walls" and "Model rules". This brief adds rules on top. Where they differ, this brief wins.
Write plain English: one idea per sentence, no filler.

## 1. Blind tests (the main rule)
The old code had many bugs because the agent who wrote the code also wrote the tests. So the two sides never meet.
- Case designers, case reviewers and test writers read only:
  - the module's contract `RB/contracts/<module>.md`,
  - its facts in `RB/facts/`,
  - `RB/module_map.md`,
  - the skeleton signatures at the freeze commit `fcfaef6`.
- They never read code bodies under `predicate_correctness/v5/` after `fcfaef6`. They never read `v5-old`, `review/` or `vendor/`.
- Test writers work in their own worktree, made from the group branch at the skeleton commit. Branch: `v5-p2-gN-tests`. They commit tests there.
- The group lead merges `v5-p2-gN-tests` into the group branch `v5-p2-gN`.
- Builders never work in the tests worktree. Builders never edit anything under `tests/`.
- After each builder commit, the lead runs `git diff --name-only HEAD~1 | grep '^predicate_correctness/tests/'`. If it prints anything, the commit is reverted.
- If a test and the code disagree, the code is wrong by default.

## 2. Disputes
- A builder who thinks a test is wrong writes it in the group's `disputes.md` and moves to the next case. It never edits the test.
- An arbiter (Fable, high effort) rules. It reads the spec, the contract and the disputed test. It never reads code.
- If the spec is unclear, the item goes into the group's `user_questions.md`. The main session batches it to the user.
- User batch rule: only questions that change what the guard blocks or allows, the cost, or the run shape. The lead decides everything else and lists it in `log.md`.

## 3. Roles per lane (Sonnet writes; Opus and Fable judge)
| role | model | job |
|---|---|---|
| case designer | Sonnet medium | writes `RB/cases/<module>.md`: case id, input, expected output or error, source fact id |
| case reviewer | Opus medium | checks cases against contract and facts: missing behaviors, wrong expectations. Final call. |
| test writers | Sonnet medium or low | each takes a slice of the case list, writes `tests/v5/test_<module>_*.py` |
| builder | Sonnet medium (low if short) | writes code until the tests pass |
| code reviewer | Opus medium | reads contract, facts, diff, test results. Writes no code. Accepts or returns a fix list. |

- Case designers: behavior goes through the public interface only. Read `~/.claude/skills/tdd/SKILL.md` for what a good test is.
- Test writers: every test must fail against the skeleton with `NotImplementedError`, not with an import error.
- Subtle modules `paid_gate`, `formula`, `guard`: Opus medium builder, and a Fable high code reviewer.
- A builder may read `v5-old` code as a reference only (`git show v5-old:<path>`). It never imports or runs it.
- Sonnet may say "I don't agree". They debate. The reviewer makes the final call.
- Every subagent stays under 100k tokens and well under 10 minutes. Cut slices to about 300-600 lines. The lead's context stays under 200k.

## 4. $0
- Run pytest only as `~/.venvs/v5/bin/python -m pytest`, so the conftest guard is active.
- No agent imports or runs `vendor/`, `third_party/` or `v5-old` code outside pytest.
- G3 lands `paid_gate` first.

## 5. Per-group files (no merge conflicts between the 3 worktrees)
Each group writes only to `RB/p2/gN/`:
- `log.md`
- `disputes.md`
- `user_questions.md`
- `amendment_requests.md`
- `trace_rows.md` (fact id → case ids)

Groups never edit the shared `RB/trace.md`, `RB/amendments.md`, `RB/contracts/` or `RB/disputes.md`. The final session merges the per-group files into the shared ones.
A needed contract change goes into `amendment_requests.md`. The item it blocks stops until the main session rules on it.

## 6. Done for a group
- All of the group's tests in `tests/v5/` pass.
- Every code review has accepted.
- No dispute is open.

Then merge the group branch into `v5-extract` with named paths (never `git add -A`), and write `next_time_gN.md`.
