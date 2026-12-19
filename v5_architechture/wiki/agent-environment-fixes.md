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
