# Phase 2, Sonnet
Agree: all three put the label with the tagger (same call), drop CREATE_WORDS as a decider, and send every doubt to the create-style floor. The floor argument (create floor is never earlier than update floor) is shared. So Q2 is settled.

1. Tagger vs code disagree. I change my mind. In p1 I said "disagreement = unknown" and used the junction guess as a veto on "update". Fable and Opus are right: that veto makes `modify_order_payment` (the R1-5 case) land in unknown, so the fix is lost. The code's shape guess is the thing that broke. It gets no vote, not even a veto.
2. "Unclear -> code's guess" (brief option b): all of us reject it. Unclear/missing/malformed = unknown. CREATE_WORDS may stay only as a log line, never a decider (Opus would delete it; I do not mind either way).
3. Update needs proof, create does not. Update only if the tagger says update, names an arg that exists, is not a list, and has `refers_to`. Then target_type = that `refers_to`. If the tagger says update but names no arg: use the single non-list id arg if there is exactly one, else unknown (Opus).
4. Tagger says update but the named arg is not the tool's own row (e.g. add_item(order_id): parent id). Code cannot see this. I keep it as a known narrow hole, not a veto. Cut it in the prompt: update = the call changes a record that exists before it. A call that adds a new record is create, even if it takes a parent id. Both, or neither = unclear. Then measure on the stand-in; the judge still sees this call's key args (agreed3 D).
5. Unknown keys: Opus's "all id args, no owner skip" over Fable's "non-owner only". Skipping the owner needs the type, which unknown lacks. More keys cannot reach before the floor. Disagree with my p1 "union plus fallback"; one rule is simpler.
6. Unknown target items: none. No `__target` item. Rules that need the target row of an unknown tool take the blocking value (G3 FU6). Fable and Opus agree.
7. FU11 is right and applies to every unknown cause, not only "no type hint". Log and count unknowns in the Stage 0 report. No fix loop.
8. Not checked: how many airline/retail tools go unknown under this rule. Diff Stage 0 output with stand-in tags before merge.

Final vote Q1: tagger decides (read/update/create/unclear + target arg, same call); code only validates the arg via `refers_to`; no code vote; anything else = unknown.
Final vote Q2: unknown = effect None, floor = last ok call of the same tool, keys = all id args, no `__target` item. FU11 right.
