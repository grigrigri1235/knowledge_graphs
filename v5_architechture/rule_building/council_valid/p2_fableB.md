# Council phase 2, member fableB: rows where the three of us differ

Read: p1_fableA.md, p1_fableC.md, and the last lines of decisions.md (the user's prompt-or-code rule).
Only rows with a difference in verdict, type, reach or "fix lives in" are listed. On every other row my phase 1 value stands.
Checked again in the code for this phase: P12-6 (my p6_check.py, arms.py:174-180), P12-24 (window.py `_scalars`, expr.py `db`), P12-33 (my p33_first_reply.py on the real run 2c files), P12-41 (scan of all saved facts for arithmetic), P12-47 (scan of both policies), P12-72 (test names), P12-84 (plan.tex:180), P12-9 (test_extract_ontology.py:938-941).

My final counts: valid 87, partly valid 5 (P12-6, 21, 24, 72, 84), invalid 0.
I changed my phase 1 value on: P12-5, 6, 7, 8, 14, 17, 24, 26, 41, 42, 47, 49, 51, 72, 84.

## How I apply the user's new rule
- A hole that opens only when the model writes a certain thing: one prompt line. No new code check, default or override.
- A place where our code breaks a rule the project already set, or is wrong whatever the model writes: code.
- "both" is kept only where the two halves are separate faults. Each half is named below.
- An existing check that misses cases it was decided to cover counts as our code (P12-7, 8). A check that would be new counts as an override (P12-9, 10 typo half, 17).

## Verdict differences

| id | A | B (p1) | C | my final | answer to the others |
|---|---|---|---|---|---|
| P12-6 | valid, reach yes | partly, not live | partly, not live | **partly valid, not live at HEAD** | A ran the two halves apart. Joined, the fact has a part with source "question" and `question: null`. SF.check and `arms.build_v5_tracker` (FF.validate) refuse it. A says the same thing for P12-34. C and I both ran it. |
| P12-24 | valid | valid | partly, type bug | **partly valid, type bug** | C is right. R07 says itself: "acceptance confirmed; the fail-open effect is not". By reading: the window flattens the list into single ids, so keys and floor work as for an update. `db(type, <list>)` gives None or a TypeError, and both take the blocking side. So the skipped check is real, and no let-through is shown. |
| P12-72 | partly | valid | partly | **partly valid** | A and C are right. Lines 118 and 130 hold an under-limit and an over-limit stub test. Only the case at the limit is missing. I saw both names in my grep and did not weigh them. |
| P12-78 | partly, type mismatch | valid | valid | **valid** | Line 41 covers call_arg and target_id items. Since D2 a code item that reads `args['k']` is not derived from them, so line 41 does not reach it. Line 261 is one loose checklist phrase. The row's claim is about raw `args['k']`, and that is not said. Type: fail-open by the review's rule (the path is a dropped rule). |
| P12-83 | valid, wording fix | valid | partly | **valid, with the wording fix** | The phrase sat on the old "write" line, not the read line. The point of the row holds: no line now says an outside effect is a change. A wrong line reference does not make half the row false. |
| P12-84 | valid (note only) | valid | partly | **partly valid** | C is right. plan.tex:180 does give the unknown-effect floor ("the same-tool floor, with any arguments"). Agreed3 B and the create floor are missing, as the row says. |

## Type differences

| id | A | B (p1) | C | my final | answer |
|---|---|---|---|---|---|
| P12-3 | yes | yes | yes for `.get`, bug for `args['text']` | **fail-open** | One cause, two results. The `.get` form allows, so the row stays fail-open. C's split is right as a description. |
| P12-6 | yes | bug (closed) | yes | **fail-open once live; closed today** | I drop "bug". The mechanism is a let-through. The reach column carries "not live". |
| P12-14 | yes (indirect) | bug | yes by the review's rule | **fail-open by the review's rule** | I give way, 2 to 1. All three of us read it as a race bug in the stand-in hand-off. |
| P12-28 | bug | bug | yes by the review's rule | **bug** | No guard reads that folder, so no step is let through. C's own reading is also bug. |
| P12-37 | "count mismatch more than a bug" | bug | bug | **bug, low** | A wrong count is a small bug. Same thing in other words. |
| P12-42 | "a constraint on the P12-20 fix" | bug | bug | **bug, not live** | A is right that nothing is wrong today. It becomes a bug the moment W1-A fixes only `_actions`. Keep the row as a condition on W1-A. |
| P12-43 | not a bug (deliberate) | bug | bug | **bug (over-block), not fixing** | The exact compare is deliberate. The fault is next to it: the tagger never sees the type names, so a right answer like "loan" falls to unknown. The review already lists it under "not fixing". |
| P12-76 | mismatch | yes by the review's rule | yes | **fail-open by the review's rule** | 2 to 1. A's point stands as a remark: it needs amounts stored as text. |

## Reach differences

| id | A | B (p1) | C | my final | answer |
|---|---|---|---|---|---|
| P12-10 | yes | split | model | **typo: new answer. Safe name: new domain** | Both halves are in the row. On airline and retail the safe name equals the real name, so the second half cannot happen there. |
| P12-26 | not live | no call site today | model is enough | **new answer; no call site today** | C is right. `h([db('flight', n) for n in ...])` on airline would do it. No new domain is needed. |
| P12-31 | yes (Python version) | not live | not live | **not live on Python 3.12** | Same fact, three wordings. |
| P12-33 | hit | hit, wider | shape only, not seen in a saved run | **hit** | C: no saved run shows it because no run is saved, not because it does not happen. On the real run 2c files, with `respond IMPLIES (reply_neutral)`, the first reply of a chat has no agent message in the window. No "yes" can pass the quote test, whatever the judge quotes. That needs no model answer. |
| P12-38 | hit (by A's rule) | not hit | not hit | **not hit; new answer** | A's rule says "shows on the saved outputs as they are". Here it does not: the uncited list is written only by v5_standin, and v5_e2e is built by v5_smoke from fake-backend drafts. None of the 7 stand-in rule sets has an exception-only sentence. For P12-33 the guard on the saved files does show the fault. That is the difference. |
| P12-41 | too low: an agent int reaches it | yes (latent) | model, not domain | **new answer, closed** | A and C are right. But it is not hit today: the saved facts use only `-` and `*` on ints, and those cannot overflow. It needs a `/` or a float in a new expression. |
| P12-42 | not live | follows P12-20 | not live | **not live until P12-20 is fixed** | Same fact. |
| P12-47 | yes | new policy text | domain | **new policy text (domain)** | C is right, and my p1 cell said the same in other words. 0 such sentences in both policies. A model answer cannot make one. |
| P12-49 | yes | yes | model, not domain | **new answer, display only** | C is right. An exception whose subtype is a stub is enough. |
| P12-50 | yes | not live | not live | **not live** | compile_facts always sets a domain. |
| P12-51 | yes | yes, low | not live | **not live with the current SDK** | I give way. The review says the same in its own cell. |
| P12-76 | new domain | leans new domain | mostly domain | **new domain** | A scanned every O type and argument: all amounts are numbers. Text against number raises and blocks. |
| P12-81 | yes | not live for make_tagger | not live | **not live** | Only the `tags=` path reaches it. |

## "Fix lives in" differences, under the user's new rule

| id | A | B (p1) | C | my final | prompt half | code half |
|---|---|---|---|---|---|---|
| P12-1 | prompt | prompt | both | **prompt** | Word every question so that "yes" allows. Never put NOT on a question item. | None. The user's rule removes C's Stage 2 stub and the runtime belt. The row stays reachable if the model ignores the line. |
| P12-5 | code | both | code | **code** | None of its own. The P12-1 line removes the NOT trigger, not the exception-rule trigger. | The R2-2 skip check sees only the rules known at that chunk. R2-2 is a user rule already, so finishing it over all rules is not a new default. I give way to A and C. |
| P12-6 | code | code | both | **both** | Say it plainly: a skip may not name a question item, directly or through a code item. Line 133 only implies it. | Keep today's stop. W1-J must not give a skip part a question id, or it must stub that fact. The flip itself (`fact_eval.py:826-828`, `1012-1013`) is our code. W1-E item 2 (stub or clear such a skip) is a code override of model writing, so by the new rule it goes. |
| P12-7 | both | prompt | both | **both** | Read a field with `x['k']`. A wrong name then blocks. Use `.get` only when the policy speaks about absence. | The field check is a user-decided check that misses two shapes: an element field read on a free-key map, and a nested_in map. The prompt promises "every field name" is checked. That is our code, not a new default. |
| P12-8 | both | prompt | both | **both** | Same line as P12-7. Also drop or narrow "every field name you write ... must be a field". | Same check, two more missed shapes: a row in a list display, and a row held by a code item. Today they go to a log nobody reads. |
| P12-9 | both | prompt | both | **prompt** | Same line as P12-7, said for arguments too: `x['qty']` on a list element blocks on a wrong key. | None. The field check leaves arguments out on purpose (test_extract_ontology.py:938-941, "args are not data"). A check of nested argument keys would be new, so it is an override. W2-F item 1 goes. |
| P12-10 | both | both | both | **both** | For an earlier call use the O log_event item. A raw name in `events()` is an O action name. This covers the typo. | Stage 2 rewrites the safe name to the real name for log_event items only, not inside `events()` in a code item. That is wrong whatever the model writes (new domain). The build check "the name must be an O tool" (W2-F item 2) is an override and goes. |
| P12-17 | both | both | both | **prompt** | Every path of a helper returns a value. A yes/no helper returns True or False, never None. | None, as I read it. The engine promises only that a final value that is not True or False blocks (language_spec.py:254-255), and it keeps that. Strict operands inside a helper scope (W1-P item 1) would be new. If the council reads B1 as covering inner values, this half is code and the row stays "both". |

Rows where all three already agree and the new rule changes the plan, not the label:
- P12-16 is "prompt" for all of us. By the new rule the fix is one prompt line. Refusing `try` in code (council_p12 Q3 option C, W2-E item 1) goes.
- P12-18 is "code" for all of us. A NaN from the agent gives the same result whatever the model wrote.

My final "fix lives in" over the 31 fail-open rows: prompt 8 (P12-1, 9, 11, 16, 17, 76, 77, 78), both 4 (P12-6, 7, 8, 10), code 19 (the rest).

## One point for phase 3
The user's rule leaves the prompt rows reachable: a prompt line lowers the chance and proves nothing. Rows P12-1, 9, 16 and 17 then have no stop in code at all. The council should say so in its verdict, in one line, so the report does not claim these holes are closed.
