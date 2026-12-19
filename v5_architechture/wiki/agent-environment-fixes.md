# Agent environment fixes (Session C part 3)

Category: History. Related: [rebuild-session-c](rebuild-session-c.md), [pref-delegation](pref-delegation.md).
Source: `RB/session_c/retro_part3.md` (written 2026-12-19), `RB/session_c/log.md`.

## Findings (2026-12-19)
- Two part-2 agents (FX-ON, FX-CW) missed pytest. It exists only in `~/.venvs/v5`. They read only a `grep -A` slice of the brief and skipped the run line in its header. One stubbed pytest by hand.
- FX-PG (opus) hit 123k tokens, about 23k chasing an order-dependent test with no known-failures baseline.
- Ruler 1 (opus) hit 108k on five rulings.
- Agents cannot see their own token count (not checked, likely), so a budget in a brief does nothing. Row size sets it.

## Fixes (2026-12-19)
| id | fix | commit |
|---|---|---|
| C1 | Brief gets a bold pytest line; run line repeated per role | `e115716` |
| C2 | `new_failures.sh` plus `known_failures.txt`: Done rule is "no new failures vs baseline" | `e115716` |
| C3 | PreToolUse hook blocks pytest outside `~/.venvs/v5` and prints the right command | `8d043ea` |
| C4 | Sizing convention: rulers get 2-3 rulings; rows over about 60k expected work split in halves | convention in `log.md`, no code |

Not applied as of 2026-12-19: persistent spec text copy with a section index (retro rank 5).

## Part 4 retro (2026-12-19)
- On 2026-12-19 a test writer (T1) never opened the contract it was pointed at and took a ruling's expected value as a return value. Fix at `v5-extract@e3e94b8` ("Session C part 4 retro"): `brief_fix.md` now makes test writers quote the contract row of each public function they call; `contracts/formula.md` header states evaluate returns bool or blocks. Source: `rule_building/rebuild/session_c/retro_part4.md`.
- On 2026-12-19 a stand-in build exited 2 with no reason (out dir had files but no `build.log`). Runbook §2 now says how to start a fresh dir; code fix to print the reason is round 2 (P4-R2).
- The `retro` skill is not installed under `~/.claude/skills/` (checked 2026-12-19). Retros run by hand from transcripts.

- 2026-12-19: retro_part5 fixes at `grigrigri1235/knowledge_graphs@18fe15d`: `block_view.py` and rule map script for analysts, plus brief lines (`window_type` in checks.jsonl, rule_set.json shape). Source: `rule_building/rebuild/session_c/retro_part5.md`.

## Part 6 retro (2026-12-19)
Source: `rule_building/rebuild/session_c/retro_part6.md` (`v5-extract-p5@9998c4a`).
- 2026-12-19: `block_view --vs` and new analysis brief lines, `v5-extract-p5@47d822e`.
- 2026-12-19: `build.py` exits 2 before clearing `compiled/` when `TAU_BENCH_DIR` is unset, `v5-extract-p5@69e288d`. A conftest autouse fixture sets `TAU_BENCH_DIR` for tests.

## Part 9 retro (2026-12-19)
Source: `rule_building/rebuild/session_c/retro_part9.md` (`v5-extract-p5@16461e1`).
- 2026-12-19: `PC/scripts/contract_drift.sh` and `SA/drift_base.txt` (= `c8041cd`) give a wave 6 drift check. Run at `v5-extract-p5@79d0029`: exit 0.
- 2026-12-19: concretizer brief rules, `v5-extract-p5@54b0850`: one per file group, cap of 25 check calls, write as you go, stop at 80k tokens.
- 2026-12-19: implementer brief rules, same commit: use Edit over `sed -i`; run `git diff --stat` after any sed.
- 2026-12-19: lead rule: commit by path, never `-a` or `-A` in a shared worktree. Cause: lead `git commit -a` made `c5b113e`, which took a fixer's unfinished edits. A hook (U1) is not set up; waits on the user.
