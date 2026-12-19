# Council verdict: is each p12 finding valid? (2026-12-18, session 3)

Members: fableA (chair), fableB, fableC. Phase files: p1_*.md, p2_*.md in this folder. Code: predicate_correctness at HEAD 179957e, read-only. No paid call was made.
Input: review/p12_review.md section 1, 92 rows.

## Result in short
- **Valid 88, partly valid 4 (P12-6, P12-21, P12-72, P12-84), invalid 0.** No finding is thrown out. All three members found zero invalid rows, each alone.
- **Types:** fail-open 29, bug 27, weak-test 21, mismatch 15. Two rows move from fail-open to bug: P12-24 and P12-28.
- **Hit today:** one row, P12-33 (over-block), as a compiled shape. No saved run shows it, because no real judge has run. P12-38 is not hit. No fail-open row is hit.
- **Fix lives in**, over the 29 fail-open rows: prompt 7 (P12-1, 9, 11, 16, 76, 77, 78), both 5 (P12-6, 7, 8, 10, 17), code 17.
- **Votes:** 87 rows 3-0. Five rows 2-1: P12-8 and P12-17 (fix), P12-14 (type), P12-24 and P12-78 (verdict label). The three label splits (P12-14, 24, 78) change no fix. The two fix splits decide whether W1-O item 2 (P12-8) and W1-P item 1 (P12-17) are built. The majority keeps both.

Words used:
- **Verdict.** valid = the mechanism is in the code as the row says. partly valid = the core holds, but one part of the row's scenario is wrong or cannot run at HEAD.
- **Type.** The review's own rule: a path that lets a step through is fail-open, even if a model must first write an item.
- **Reach.** hit = the faulty code runs on the saved outputs as they are. model = possible on airline or retail with a new model answer. domain = needs a new domain or a new policy text. not live = no path that runs today reaches it.
- **Fix lives in.** The coordinator's reading of the user's rule. "code" = code we wrote (pipeline, checks, engine, runtime) that is wrong whatever the model writes. This includes a check of ours that wrongly passes a model mistake. "prompt" = a hole that opens only because of what the model writes. "both" = two separate faults, each half named. Ruled out: a new code default or override that changes the model's output or the answer to cover for it.
- For the 63 rows that are not fail-open the column says where the fix is: code, test, doc, prompt, or none. The chair filled these from the review's fix plan. They were not voted.

## 1. The table

| id | verdict | type | reach | fix lives in | vote | note |
|---|---|---|---|---|---|---|
| P12-1 | valid | fail-open | model | prompt: word every question so that "yes" allows; never put NOT on a question item | 3-0 | 0 of 22 sites today. Stays reachable (list 3). |
| P12-2 | valid | fail-open | model | code: an empty answer is "not answered yet"; the run fails on a lost chunk | 3-0 |  |
| P12-3 | valid | fail-open | model | code: the reply reaches the facts under `text` | 3-0 | The `.get` form allows. The `args['text']` form blocks every reply. One cause. |
| P12-4 | valid | fail-open | model | code: prune keeps a stub whose fault outlives it | 3-0 |  |
| P12-5 | valid | fail-open | model, narrow | code: the bad-skip rule (R2-2) must see all rules, not one chunk's | 3-0 | The P12-1 prompt line also makes the NOT-use rare. |
| P12-6 | partly valid | fail-open once live; closed today | not live at HEAD | both. Prompt: a skip may not name a question item, directly or through a code item. Code: a soft question part under NOT takes the wrong side; place of the fix open | 3-0 | SF.check and the arm's load check refuse the fact today (same stop as P12-32). W1-J item 1 would open it. |
| P12-7 | valid | fail-open | model | both. Prompt: read a field with `x['k']`; use `.get` only when the policy speaks about absence. Code: the field check passes a field name used as a data key | 3-0 |  |
| P12-8 | valid | fail-open | model | both. Prompt: the same `x['k']` line, and correct "every field name is checked". Code: the field check passes a row in a list display and a row held by a code item | 2-1 | Minority (C): prompt only, the check skips these shapes by design. A moved to "both" under the coordinator's reading. |
| P12-9 | valid | fail-open | model (airline has lists of objects) | prompt: the `x['k']` line, said for argument elements too | 3-0 | No existing check covers argument elements. Stays reachable (list 3). |
| P12-10 | valid | fail-open | typo: model. Safe name: domain | both. Prompt: use the O log_event item; a raw name in `events()` must be an O action name. Code: rewrite a safe tool name to the real name inside `events()` | 3-0 | The typo half has no code stop (list 3). |
| P12-11 | valid | fail-open | model | prompt (tagger.md line 13): ask for the kind of row the call changes | 3-0 | After the fix the existing compare at stage0.py:384 can catch a parent id, but not an answer wrong in both fields (list 3). |
| P12-12 | valid | fail-open | model | code: two rows that differ in target give unclear | 3-0 |  |
| P12-13 | valid | fail-open | model, low (stand-in path) | code: a repeated JSON key is refused | 3-0 |  |
| P12-14 | valid | fail-open | model (stand-in work flow) | code: tie the answer to its request | 2-1 | Type minority (C): bug, a stale answer can go either way. |
| P12-15 | valid | fail-open | model. Retail K3 is not hit | code: after a "no" on call 1, an unclear call 2 gives "no" | 3-0 |  |
| P12-16 | valid | fail-open | model | prompt: do not catch errors in a helper; a raised error already blocks | 3-0 | Stays reachable (list 3). |
| P12-17 | valid | fail-open | model | both. Prompt: every path of a helper returns True or False. Code: the engine keeps its "not True or False gives the blocking value" promise only for the final value | 2-1 | Minority (B): prompt only. B's own condition for "both" (B1 is an existing promise) is met by the coordinator's reading. |
| P12-18 | valid | fail-open | model, low | code: a number that is not finite is refused | 3-0 |  |
| P12-19 | valid | fail-open | model, narrow | code: the blocking-value check must see an exception subtype's test item | 3-0 |  |
| P12-20 | valid | fail-open | domain (camelCase tool names) | code: map the real call name to the rule atom before the rule lookup | 3-0 |  |
| P12-21 | partly valid | fail-open | domain, reserved-word form only | code: reserve every real tool name before giving out safe names | 3-0 | The getMemberInfo case is stopped by Stage 2 ("two tools share an original name"). date / date_tool stands. |
| P12-22 | valid | fail-open | domain | code: an update needs its target arg in `required`; window floor for a missing target | 3-0 | All 11 update targets are required on airline and retail. |
| P12-23 | valid | fail-open | domain | code: a non-text tool output counts as done for the floor | 3-0 |  |
| P12-24 | valid | bug | domain | code: read a nullable anyOf list as a list | 2-1 | Verdict minority (B): partly valid. Type bug is 3-0: no let-through is shown. |
| P12-25 | valid | fail-open | not live (bad data only) | code: an unknown quote_speaker fails the quote | 3-0 |  |
| P12-26 | valid | fail-open | model, low. No call site today | code: a None inside a list argument blocks the helper | 3-0 |  |
| P12-27 | valid | fail-open | domain (policy text) | code: splitter list-item rule | 3-0 |  |
| P12-28 | valid | bug | not live | code: FakeBackend raises on a path that is not a folder | 3-0 | No guard reads this output, so nothing is let through. |
| P12-29 | valid | bug | model | code | 3-0 |  |
| P12-30 | valid | bug | model | code | 3-0 |  |
| P12-31 | valid | bug | not live on Python 3.12 | code | 3-0 |  |
| P12-32 | valid | bug | model | code | 3-0 | Land together with P12-6 and P12-34 (list 4). |
| P12-33 | valid | bug (over-block) | hit, as a compiled shape | code: the pending reply counts as an agent message for the quote | 3-0 | Retail 2c K2, v5_e2e airline K1, v5_e2e retail K1. On a first reply no "yes" can pass. No real judge has run, so no saved run shows it. |
| P12-34 | valid | bug | not live | code | 3-0 | Goes live with W1-J item 1 (list 4). |
| P12-35 | valid | bug | model | code | 3-0 |  |
| P12-36 | valid | bug | model | code | 3-0 |  |
| P12-37 | valid | bug | model, low | code | 3-0 |  |
| P12-38 | valid | bug | model. Not hit | code | 3-0 | Only v5_standin computes the list. Run 2c has 0 exception rules. v5_e2e has no stand-in summary. |
| P12-39 | valid | bug | domain | code | 3-0 |  |
| P12-40 | valid | bug | model | code | 3-0 |  |
| P12-41 | valid | bug | model, very unlikely, closed | code | 3-0 |  |
| P12-42 | valid | bug | not live until P12-20 is fixed | code: same ticket as P12-20 | 3-0 | A condition on W1-A (list 4). |
| P12-43 | valid | bug (over-block) | model | none: not fixing | 3-0 | The exact compare is deliberate. |
| P12-44 | valid | bug | domain | code | 3-0 |  |
| P12-45 | valid | bug | not live (manual `--o0`) | code | 3-0 |  |
| P12-46 | valid | bug | not live | code | 3-0 |  |
| P12-47 | valid | bug | domain (policy text) | code | 3-0 | 0 such places in the two policies. |
| P12-48 | valid | bug | domain (209+ items) | code | 3-0 |  |
| P12-49 | valid | bug | model, shown only | none: not fixing | 3-0 |  |
| P12-50 | valid | bug | not live | code | 3-0 |  |
| P12-51 | valid | bug | not live with the current SDK | code | 3-0 |  |
| P12-52 | valid | bug | model, low | code | 3-0 |  |
| P12-53 | valid | bug | model | code | 3-0 |  |
| P12-54 | valid | weak-test | n/a | test | 3-0 |  |
| P12-55 | valid | weak-test | n/a | code: count the field-check skips in summary.json | 3-0 |  |
| P12-56 | valid | weak-test | n/a | test | 3-0 |  |
| P12-57 | valid | weak-test | n/a | test | 3-0 |  |
| P12-58 | valid | weak-test | n/a | test | 3-0 |  |
| P12-59 | valid | weak-test | n/a | test | 3-0 |  |
| P12-60 | valid | weak-test | n/a | test | 3-0 |  |
| P12-61 | valid | weak-test | n/a | test | 3-0 |  |
| P12-62 | valid | weak-test | n/a | test | 3-0 |  |
| P12-63 | valid | weak-test | n/a | test | 3-0 |  |
| P12-64 | valid | weak-test | n/a | test | 3-0 |  |
| P12-65 | valid | weak-test | n/a | test | 3-0 |  |
| P12-66 | valid | weak-test | n/a | test | 3-0 |  |
| P12-67 | valid | weak-test | n/a | test | 3-0 |  |
| P12-68 | valid | weak-test | n/a | test | 3-0 |  |
| P12-69 | valid | weak-test | n/a | test | 3-0 |  |
| P12-70 | valid | weak-test | n/a | test | 3-0 |  |
| P12-71 | valid | weak-test | n/a | test | 3-0 |  |
| P12-72 | partly valid | weak-test | n/a | test | 3-0 | Stub-limit tests exist (test_v5_standin.py:118, :130). Only the case at the limit is missing. |
| P12-73 | valid | weak-test | n/a | test | 3-0 |  |
| P12-74 | valid | weak-test | n/a | test | 3-0 |  |
| P12-75 | valid | mismatch | model | code: runners pass `warnings=`; Stage 2 stubs join the stub rate | 3-0 |  |
| P12-76 | valid | fail-open (review's rule) | domain | prompt: `<` on two texts compares letters; a bool counts in `sum` | 3-0 | Every amount on airline and retail is a number. Stays reachable in a new domain (list 3). |
| P12-77 | valid | fail-open | model (airline) | prompt: `date()` gives midnight and `today` has a clock time | 3-0 | Stays reachable (list 3). |
| P12-78 | valid | fail-open (review's rule) | model | prompt: an item that reads `args['k']` serves only actions with argument k | 2-1 | Verdict minority (A): partly valid, stage1.md:261 says it loosely. The dropped-rule gate shows the drop. |
| P12-79 | valid | mismatch | n/a | doc: docstrings | 3-0 |  |
| P12-80 | valid | mismatch | model | code: apply stubs before an args-read rule drop | 3-0 |  |
| P12-81 | valid | mismatch | not live (`tags=` path only) | code | 3-0 |  |
| P12-82 | valid | mismatch | model | code | 3-0 |  |
| P12-83 | valid | mismatch | model, low | prompt (tagger.md): a call that sends, notifies or pays outside the system is not a read | 3-0 | Wording fix: the phrase was on the old "write" line. |
| P12-84 | partly valid | mismatch | n/a | doc: plan.tex | 3-0 | plan.tex:180 has the unknown-effect floor. Agreed3 B and the create floor are missing. |
| P12-85 | valid | mismatch | n/a | code: the `missing` text of each fact | 3-0 |  |
| P12-86 | valid | mismatch | n/a | doc: docstring | 3-0 |  |
| P12-87 | valid | mismatch | domain (policy text) | none: not fixing | 3-0 |  |
| P12-88 | valid | mismatch | not live | none: accepted | 3-0 |  |
| P12-89 | valid | mismatch | domain | code | 3-0 |  |
| P12-90 | valid | mismatch | model | code: keep the Stage 0 log | 3-0 |  |
| P12-91 | valid | mismatch | model | prompt: stale lines of the language section | 3-0 |  |
| P12-92 | valid | mismatch | n/a | doc: docstring | 3-0 |  |

## 2. The five 2-1 rows

| id | on what | majority | minority, in one line |
|---|---|---|---|
| P12-8 | fix lives in | both (A, B) | C: prompt only. The field check lists these shapes as skipped by design, so the hole is the prompt's false promise. |
| P12-17 | fix lives in | both (A, C) | B: prompt only, unless B1 counts as an existing promise. The coordinator's reading counts it, so B's condition is met. |
| P12-14 | type | fail-open (A, B) | C: bug. A stale answer can change the rules either way. |
| P12-24 | verdict | valid (A, C) | B: partly valid, since the row's fail-open effect is not shown. All three type it bug. |
| P12-78 | verdict | valid (B, C) | A: partly valid. stage1.md:261 says "each rule's arguments belong to its own action", so "never says" is too strong. |

P12-8: fableA voted "prompt" in phase 2 and moved to "both" in phase 3, because the coordinator's reading names the build field check as our code. Without that move the row is 2-1 "prompt".
P12-83: 3-0 valid, after a move. In phase 2 fableA and fableC crossed: A went to partly valid, C went to valid. In phase 3 fableA goes back to valid, its phase 1 value. The row needs one wording fix: the phrase "in this system or outside it" was on the old "write" line, not the read line.
P12-14: the same kind of crossing. In phase 2 fableB gave way to "fail-open", and fableC moved to "bug". The fix is the same either way.
P12-8 against P12-9: the prompt promises that field names read from db records are checked, loops included. So a miss there is our check failing its promise (both). It never promised that for argument elements (prompt).

## 3. Rows that stay reachable after the prompt fix, with no code stop

This follows from the user's decision. A prompt line lowers the chance. It does not close the hole. Nothing in code stops these if the model ignores the line. The report must not say they are closed.

| id | what can still happen | why there is no code stop |
|---|---|---|
| P12-1 | The model writes a rule with NOT on a question item, or a code item `not q`. Then an empty window, a refusal before the floor, or an unquoted "no" lets the step through. | The Stage 2 stub and the runtime belt are removed (list 5). |
| P12-11, in part | The tagger misreads a tool and gives a wrong target arg and a matching wrong type. | The compare at stage0.py:384 catches a right type with a wrong arg. It cannot catch an answer that is wrong in both fields. |
| P12-9 | The model reads an argument element with `.get` and a wrong key. The item is always False. | No check covers argument elements, and a new one is ruled out. |
| P12-10, typo half | The model writes a wrong tool name in `events()`. The list is always empty. | A build check on the name would be new (list 5). The safe-name half is fixed in code. |
| P12-16 | The model writes a helper that catches its own error and returns a default. | Refusing `try` in code is removed (list 5). |
| P12-76 | The model compares two texts with `<`, or sums bools. | Prompt claim corrected only. Needs a domain that stores numbers as text. |
| P12-77 | The model writes `date(x) == today`. It is always False. | Prompt claim corrected only. |

Not in this list, and why:
- P12-78: the hole is a dropped rule. The dropped-rule gate (council_report, exit 6) fails the run, so a person sees it.
- P12-6, 7, 8, 17: each has a code half.

## 4. Ordering constraints for the fix plan

1. **W1-J item 1 lands together with the P12-6 fix and W1-K item 3.** W1-J item 1 gives a question id to a code part with one ask site (P12-32). Today the missing id is the only thing that stops P12-6 (a question skip under NOT) and P12-34 (stand-in under `not`). All three members say this. Until the P12-6 fix exists, W1-J must keep refusing a skip part with source "question". That refusal is the minimum all three members share. W1-J item 1 also lets a code item `not q` load, which is the P12-1 shape with no stop. So the P12-1 prompt line must cover NOT inside a code item, and it lands no later than W1-J.
2. **W1-A fixes P12-20 and P12-42 in one ticket.** A fix at `_actions` only makes `rule_decided` skip every question fact. The atom is computed once and passed on.
3. **W0-A (paid-call gate) lands before any ticket that runs the guard.** Until then every guard test stubs the judge.
4. **All prompt lines go in one batch per prompt.** Stage 1 language section (W2-J): P12-1, 6, 7, 8, 9, 10, 16, 17, 76, 77, 78, 91. Tagger prompt (W2-G): P12-11, 83. Each edit makes the saved stand-in answers STALE. The batches and the recompile rule are those of council_p12/agreed.md, Q5 (lines 8, 16-18). This council changes only the content of the lines.
5. **W1-O item 1 and the P12-8 half keep the acceptance line** "run 2c O.json gives no new problem". fableB found 8 field-check skips on the run 2c O files, all of the kind "a record is passed to a helper". Those must stay skips, not problems.
6. **W1-P (P12-17 code half) and W1-D touch v4 files.** Proof gates run after them, as the plan says.
7. **W2-D (dropped-rule gate) lands with or before W2-J.** P12-78 relies on the gate to show the drop.
8. **W2-A (window floors) no longer waits for Q1, but it has a side effect.** For a "no allows" question (P12-1) a new floor can cut a refusal out of the window. W2-A's docstring line "over-blocks only" holds only when "yes" allows. Say so in the docstring.

## 5. Planned code items that the user's rule removes

Named by the user's decision:
1. **W2-B item 1** (Stage 2 stubs a question site whose allowing answer is not "yes") and **W2-B item 2** (the runtime belt on an empty window). Both become the P12-1 prompt line. W2-B item 3 stays: it is the retry flow (P12-15), our code.
2. **W2-E item 1** (`ast.Try` in BAD_NODES). It becomes the P12-16 prompt line. The two tests that allow `try` do not flip. W2-E items 2 and 3 stay (NaN, line limit).

Hold until the user confirms (not named by the user; do not build and do not delete yet):
3. **W2-F item 1, the new check only** (typing argument elements from the tool's argument paths, P12-9). All three labelled P12-9 "prompt" in phase 2, before the coordinator's reading was given. The ArgsPerRule test cases in the same item stay: they test the D2 check that exists.
4. **W2-F item 2** (a literal tool name in `events()` must be an O tool; a non-literal name is a problem). All three put the typo half under "prompt" in phase 2. W3-A item 3 (safe name to real name) stays.

Not agreed:
5. **W1-E item 2** ("a skip that reaches a question item is a bad skip: stub or clear", P12-6). fableB says it goes: it overrides what the model wrote. fableA left it open. fableC did not rule on the ticket. If it goes, the code half of P12-6 has no ticket. The three members agree on the fault (a soft question part under NOT takes the wrong side) and on the minimum (W1-J keeps refusing a question-source skip part). They do not agree on where the fix goes: fact_eval is a v4 file, and Stage 2 could build one part instead. The coordinator must pick one and write the ticket.

Stays, though a member questioned it:
- **W1-O item 2** (field check on a row in a list display or held by a code item, P12-8): stays, 2-1.
- **W1-P item 1** (True or False required under `not`, `and`, `or`, any/all and `if`, P12-17): stays, 2-1.
- **W3-A items 1-2** (a cleared skip is rechecked against all rules, P12-5): stays, 3-0. It finishes the user's own R2-2 rule.

For the user to confirm: items 3 to 5. Each is a build check that turns a model mistake into an always-block stub. Under the coordinator's reading a new check of this kind may be allowed or may count as an override. The user's words name only items 1 and 2.

## 6. Corrections to the review text

- "Hit today: 2 rows" becomes 1 row (P12-33). "P12-15 might be hit (retail K3)": it is not. K3 serves only transfer_to_human_agents, which has no id argument, so there is no wide window and no second call after a "no".
- "Counts: fail-open 31" becomes 29.
- P12-9 "not checked": airline has lists of objects in its arguments (passengers, flights, payment_methods), so it is reachable there.
- P12-21: only the reserved-word form (`date` and `date_tool`) reaches the guard.
- P12-72: say "no test at the stub-rate limit".
- P12-84: the unknown-effect floor is in plan.tex:180.
- P12-33: add v5_e2e retail K1, and the first-reply case.
