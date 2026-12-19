# G3 amendment_requests

## G3-A1 questions: set-answer result (2026-12-19)
Source: tests worktree `RB/p2/g3/notes/questions.md` AMENDMENT 1 (case reviewer). B17 says outcome `set_answer`, which is not a `QOutcome` value; `answer` undefined. Suggested: set `block` → `unclear_block`, set `allow` → `unclear_allow`, answer None, detail `set answer`, branch `set_answer`, calls (), quote None. Also: fact_eval B19 (1) reads `ctx.set_answers` itself, so the two contracts must say which module applies set answers.
Blocks: outcome/answer asserts of QS-045, QS-046, QS-051 (tests leave them out until ruled).

## G3-A2 questions: ```json fence (2026-12-19)
Source: same notes, AMENDMENT 2. B27 tolerates one bare ``` fence only. A ```json fence reads as invalid, so the answer ends unclear and may block. Suggested: also accept a `json` info string on the opening fence. Guard effect: yes (fewer unclear blocks). Blocks: no case now.

## G3-A3 replay: how main gets O (provisionally adopted 2026-12-19)
Tests worktree `notes/replay.md` A1. Proposed `v5.ontology.load(<compiled>/O.json)` in `main`. No guard effect. Tests written against it.
## G3-A4 replay: `domain=` kwarg on `load_saved` (provisional)
`notes/replay.md` A2. No guard effect.
## G3-A5 replay: `--policy allow|block` via a `set_answers` kwarg on `replay()` (provisional, reading (a))
`notes/replay.md` A3. Changes fake-run results only. Also in `user_questions.md` Q2.
## G3-A6 window: floor from a call whose name is not in O (provisional)
Tests worktree `notes/window.md` A1. Every arg counts as type-referring for such a call. Guard effect: more floors, so fewer earlier "yes" answers are seen. Supported by F6.39. Also in `user_questions.md` Q1.
## G3-A7 window: `MAX_KEY_ARGS` in B65 unused (blocks nothing)
## Notes for Session C
- G3-A1 also: fact_eval case review reads set answers itself (`block` → blocking value); keep questions and fact_eval in step.
- Skeleton `ontology.Arg` has no `name`; guard B31 says "O arg name". G3 uses `Arg.path` (guard LEAD-4, state builder).
- `module_map.md` drops `o` from `source_for` and lists `assert_tgr_safe`, which the contract lacks.
- replay contract: `gate_refused` should say `Gate.count()`.
