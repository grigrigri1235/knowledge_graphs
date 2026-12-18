# Phase 1, Fable
Q1: (d). The tagger says read / update / create / unclear and names the target argument in the same call. Code only checks that pick. "update" needs both to agree. Anything else is "unknown", never the code's guess. Drop `CREATE_WORDS`.
Q2: Unknown = effect None, which O already allows (G3 FU6). The window gives it the create floor (last successful call of the same tool). So FU11's fix is right and fails closed.

## The fact that decides both (read in window.py at 9365db7)
- The create floor takes every ok call of the same tool. The update floor takes only those on the same target id. So the create floor is never earlier than the update floor.
- Keys only pick the start inside the span after the floor. They cannot reach back past it. So the floor is the safety part. Keys are precision.
- So the two errors are not equal. A real update called create or unknown: over-block only. A real create called update, or an update with the wrong target argument: a possible fail open (an old "yes" stays in the window).
- So "update" is the only label that needs proof. Every doubt goes to the create floor.

## Q1: the rule
1. Tagger prompt, same call, two new fields: `effect` and `target_arg`. "update" = the call changes or removes a record that already exists, and one argument holds that record's id. Name that argument. "create" = it makes a new record whose id is not an argument. Both, neither, or an effect outside stored records (send, transfer, think) = "unclear".
2. Code check: effect = update only if the tagger said "update", the named argument exists, is not a list, and has `refers_to` (it holds the id of a type found in the DB). Then target_arg = that argument and target_type = its `refers_to`.
3. Tagger says "create": effect = create. Code keeps finding the new row's type and the owner as now (junction, foreign keys). That part is not safety relevant.
4. Everything else (unclear, missing row, two rows that differ, bad argument name, no `refers_to`): unknown. Log it.
- This is the user's rule: the documentation says what the tool does. Code does not guess meaning from data shape. It only checks that the named argument is an id.
- It fixes R1-5 without a name match. The tagger picks `order_id` over `payment_method_id` from the description. Today the code picks by "type named in the tool name", which is what broke.
- Why not (a): the verb list is English-only and hand-made. That breaks the "general" constraint.
- Why not (b) as written: "unclear -> the code's guess" is the R1-5 path again. The tie-break must be the Q2 rule, not a guess.
- Why not (c): two id arguments give no way to tell the target from a reference. Shape cannot tell "create child of X" from "update X".

## Q2: unknown
- Floor = last successful call of the same tool. Keys = every non-owner argument with `refers_to` (often none, so the no-mention fallback window). No `__target` item.
- FU11's hole is real: today no floor, so two back-to-back calls can share one "yes". The fix closes it. A failed call still sets no floor (agreed3 A).
- Rules that need the target row of an unknown tool: the binder raises `_Unbound` and the fact takes its blocking value (G3 FU6, test exists). That is fail closed, but it blocks that rule on every call. It is the main cost of a wrong "unknown".
- Unknown will be routine (think, transfer, send). Cost there is small: the floor only matters when a rule asks an approval question for that tool.

## What can go wrong
| case | direction | note |
|---|---|---|
| update tagged create/unknown | over-block | one "yes, do both" for two rows no longer covers the second call; target-row rules always block |
| create tagged update, argument passes the check | fail open, narrow | needs an LLM error and an id argument that differs between calls; the question still asks about THIS call's key args (agreed3 D) |
| update with the wrong target argument | fail open, narrow | same as above; keys also miss the real id, so more fallback windows |
| tagger down or no answer | over-block | all writes unknown; build still passes, loud log |

## Cost and generality
- No extra LLM call. Two more fields in one build-time answer. Stand-in answer files must be made again.
- Code: prompt and parser in tagger.py, `build_tool` gets shorter (the `given`/`named`/verb branch goes), one floor branch in window.py. ontology.py: likely no change (not checked line by line).
- General: no word list, no language assumption, no per-domain data. It needs only tool docs plus `refers_to`, which Stage 0 has for every tool.
- Not checked: how often the two test domains land in "unknown" under this rule. Measure with the stand-in before merge. Expect airline and retail effects unchanged.
