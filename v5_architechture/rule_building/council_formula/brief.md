# Council brief: the language of layer 2 (predicate definitions) (2026-12-18)
Members: Fable A, Fable B, Opus. Three phases (see "Phases").

## Two layers (as the coordinator explained it to the user)
- Layer 1, rules: `action IMPLIES condition`, checked before each action. The atoms are predicates, elements of O.
- Layer 2, predicate definitions. O has four kinds: DB fields (built by code), code items (a one-line definition written by the Stage 1 model in v4's restricted expression language, reused by v5), question items (yes/no to the judge model), helpers (pure Python functions written by the Stage 1 model; code items may call them).

## What happened (wave 5 stand-in run, 2026-12-18)
- A Sonnet stand-in played the Stage 1 model on the real airline and retail policies. Sources: study/5a_standin_build.md (build), study/5b_standin_e2e.md (guard run).
- Airline: 18 code items failed with "Dict is not allowed". The stand-in wrote Python habits such as `(db('user', id) or {}).get('membership')`, `.get(k, {})` and a dict table. Failed items become always-block stubs (council_drops/agreed.md). So every airline write action always blocks.
- Retail: a helper used the literal 1000000000000 and was dropped by the helper safety check (helpers.py, cap 10**6, added in session 1 as p11a F4). Two code items calling it became stubs.
- The Stage 1 prompt (predicate_correctness/tracker/extract/prompts/stage1.md) never says that code-item definitions are not Python, never bans `{}`, never says a missing record is already handled (the fact then takes its blocking value via if_nonexistent), and never states the literal cap.
- In the guard run, every v5 block came from these stubs; no real rule blocked on its own.

## What the user said
- On the number cap: "ridiculous", delete it. DECIDED by the user; implementation is under way (no literal cap, no range() bound cap, ** allowed). Not up for debate here, but you may note risks.
- "Why not make layer 2 like layer 1 but with arithmetics? {} can be thought of as 'not', like doesn't exist."
- Coordinator's reply to the user: layer 2 already is logic, comparisons and arithmetic over O items; the stand-in added Python habits; `or {}` meant "if it doesn't exist", which the engine already handles; possible gap: no explicit `exists(...)` for a policy like "if the user has no saved payment method, then ...". Not checked whether the language has one.
- Coordinator's proposed plan: prompt states what a definition may contain (no Python habits; missing records handled; exists(...) for explicit checks); add exists(...) if missing; delete the number cap; a test that keeps the prompt and the checker in step; rerun the stand-in.

## Questions
Q1. What should the layer-2 definition language be? Keep v4's expression language and fix the prompt; or reshape it (for example: the same logic as layer 1 over O items plus arithmetic, comparisons and an explicit exists/missing); or let code items be full pure Python like helpers; or something else.
Q2. How should "does not exist" be expressed and evaluated, and which way fails closed?
Q3. How do we stop the prompt and the checker drifting apart again (single source, generated prompt section, a test)?
Constraints: general method (no domain tuning), full automation, no fix loop, fail closed, v4 behaviour unchanged for v4.

## Phases
- Phase 1 (now, alone): read this brief and the sources, glance at the code (tracker/facts/expr.py, tracker/facts/fact_eval.py, tracker/extract/helpers.py, prompts/stage1.md). Write p1_<you>.md (fable_a, fable_b or opus), at most 40 lines: one-line answers to Q1-Q3, then reasons.
- Phase 2 (after the rundown is written): read formula/rundown.tex (one-page rundown of the current language, checked by Opus). Write p2_<you>.md, at most 20 lines: what the rundown changes in your view.
- Phase 3 (the meeting): read all p1 and p2 files. Write p3_<you>.md, at most 20 lines: agreements, disagreements, your final recommendation on Q1-Q3.
Read-only: edit nothing but your own files. No paid call, no network.
