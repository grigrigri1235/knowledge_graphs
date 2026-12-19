# Plan, Session C part 4 (agents read this)
Source of truth: `ar_rulings_part4.md` (R1-R6). Evidence: `standin_results.md` §1, §5.
Rules: no paid API. No hand edit of compiled output. No airline words in prompt text. Builders never edit the T1-T3 test files.

## Three fixes
| fix | mechanism | ruling |
|---|---|---|
| 1 cancel within 24h | New built-in `hours_since(x)`, one arg, hours from stored time to `today`. Bad input or `today` None: `bad_operand`. `date()` unchanged. Prompt line: a time window is code, `hours_since(x) <= N`. | R1 |
| 2 transfer rule | 2a: exception with `exception_subtype: null` allowed only for a record-free action (no `refers_to` arg). Stage 2 folds `(parent) OR (exception)`. 2b: K2 scope lesson and `key_args` lesson in prompt. 2c: record-free pending write gets a wide window (`wide_chat`). | R2, R3, R4 |
| 3 agent-quoted window | New `window.widen(ws, quote_from)`: for `agent`, add all agent messages after the floor, newest first, cap `WIDE_CHARS = 12000`. Log `wide_agent`. | R4 |

One prompt bump: `s1-3` to `s1-4`. Pin phrases: `hours_since(x) <= N`, `names no record`, `no tool of O can carry out`, `only arguments are free text`, `shown_all('type')`.

## Test files (blind, $0, written first)
- T1 `predicate_correctness/tests/v5/test_p4_fix1_cancel_24h.py` (F1-1..7)
- T2 `predicate_correctness/tests/v5/test_p4_fix2_transfer_branch.py` (F2-1..9)
- T3 `predicate_correctness/tests/v5/test_p4_fix3_agent_window.py` (F3-1..7)

## Work rows and order
| row | does | owns |
|---|---|---|
| T1-T3 | blind tests | the three test files |
| A | `hours_since` | `v5/formula/*`, `ontology/names.py`, `formula.md`, `ontology.md` |
| B | subtype-free exception | `v5/draft.py`, `stage2/rules.py`, `draft_checks/__init__.py`, their contracts |
| C | window + widen | `v5/window.py`, `questions.py`, `window.md`, `questions.md`, `guard.md` |
| D | prompt text + version bump | `stage1/prompt.py`, `specs/question_style.md`, `stage1.md` |
| E | stand-in rebuild and replay | output dirs only |

Order: 1. T1, T2, T3 in parallel, done before any builder. 2. A, B, C, D in parallel (disjoint files). 3. Full suite with `scripts/new_failures.sh`; one agent edits `known_failures.txt`. 4. E after the suite is clean. 5. Report (.tex to PDF).
Stand-in rerun: if the builder misses a part, reword the prompt, at most 2 rounds, then report.

## Parked major item M1
Tool output in the judge's window. Pick: **defer**. It reverses design F6.40 / window B3 and adds tokens to every paid question call. No false block needs it after the three fixes. Can be added later with no rework. Waits for the user. The user said "just go", so work went ahead on all minor rulings (N1 record-free exception, N2 12,000-char cap).
