# Council phase 2, member fableC: the rows where we differ

Read: p1_fableA.md, p1_fableB.md, and the last lines of decisions.md (the user's prompt-or-code rule).
Only rows where A, B and C differ on verdict, type, reach or "fix lives in". All other rows: I keep my phase 1 value.
Checked again in code for this phase: P12-6 (my p6_check.py output), P12-33 (new run of the real window code on a first reply), P12-84 (plan.tex:180), P12-24 (window code read), prompt line 133 for P12-6.

The user's rule, as I apply it: a hole that opens only because of what the model writes gets a prompt line and no code default. A hole in our own code gets a code fix. "Our own code" includes a check or promise the project already made and the code does not keep.

Result: verdicts valid 88, partly valid 4 (P12-6, P12-21, P12-72, P12-84), invalid 0. I changed two verdicts (P12-24, P12-83: partly valid to valid).
Fix lives in, over the 31 fail-open rows: prompt 8 (P12-1, 8, 9, 11, 16, 76, 77, 78), both 4 (P12-6, 7, 10, 17), code 19.
Type changes I now hold: P12-14, P12-24, P12-28 are bug, not fail-open.

## Verdict differences

| id | A | B | C phase 1 | C final | answer to the others |
|---|---|---|---|---|---|
| P12-6 | valid, reach yes | partly valid, not live | partly valid, not live | **partly valid, not live at HEAD** | A's snippet stops at validate_draft and prune. One step later the fact fails: SF.check gives "part 'a': a question part must name its question" (my p6_check.py), and `arms.py:174-180` raises on the same problem. A says this very thing for neg.py cases 1-2 in its P12-1 row. The same stop applies here. |
| P12-24 | valid | valid | partly valid | **valid** (I move) | The row claims only that the list check is skipped, and that holds. My doubt was about the type, and that belongs in the type column. |
| P12-72 | partly valid | valid | partly valid | **partly valid** | B checked the lost-chunk and exit-1 gaps by grep. The row also says "no stub-limit test". `test_forced_stub_over_limit_exits_5_and_keeps_files` (test_v5_standin.py:130) is one. Only the case at the limit is missing. |
| P12-78 | partly valid | valid | valid | **valid** | A is right that "never says" is strong: line 261 names the idea in the last checklist. But line 41 covers call_arg and target_id items only, and a raw `args['k']` in a reused code item is not derived from one. The row's exact claim holds. A wording note is enough. |
| P12-83 | valid | valid | partly valid | **valid** (I move) | All three of us saw the same slip: the phrase was on the old "write" line. The core holds. Keep the wording fix in the reason. |
| P12-84 | valid (note only) | valid (read lines 171, 174) | partly valid | **partly valid** | Neither of you read past item 4. plan.tex:180, the box under the list, says: "A write with unknown effect uses the same-tool floor, with any arguments." So "the unknown-effect floor is left out" is wrong. Agreed3 B and the create floor are missing, as the row says. |

## Type differences

| id | A | B | C phase 1 | C final | answer to the others |
|---|---|---|---|---|---|
| P12-6 | yes | no: bug, closed at HEAD | yes | **fail-open, but only after P12-32 is fixed** | B is right that nothing gets through at HEAD. I keep the fail-open label for the fix plan, because the planned P12-32 fix (name the question on the part) is what opens it. |
| P12-14 | yes (bug fits as well) | no: bug | yes by the review's rule | **bug** (I move) | No path here names a step that gets through. The result of a stale answer can go either way. |
| P12-24 | yes | yes | no: bug | **bug** | Nobody showed a step that gets through. With a list as target, `db()` gets a list and returns None, so target-row facts block. The window then acts like any update on another id, which is the agreed design. What is broken is the council's "not a list" check. |
| P12-28 | no: bug | no: bug | yes by the review's rule | **bug** (I move) | Three of us read it the same way. No guard reads this output. |
| P12-37 | weak: a count mismatch | yes | yes | **bug** (a wrong count) | The review's other count rows (P12-38, 48, 49) are typed bug too. Keep one label for all of them. |
| P12-42 | weak: a constraint on the P12-20 fix | yes | yes | **bug, not live** | A's point is the reach, not the type. All three say it only shows after P12-20 is fixed. |
| P12-43 | no: a deliberate exact compare | yes | yes | **bug (over-block)**, "mismatch" is also fine | The compare is deliberate. What is not deliberate is that the tagger prompt never shows the type names it must hit. Either label leads to the same fix. |
| P12-76 | no: mismatch | yes by the review's rule | yes | **fail-open by the review's rule** | The label does not change the fix: it is a prompt line either way. |
| P12-78 | no: mismatch | yes by the review's rule | yes | **fail-open by the review's rule** | Same as P12-76. A dropped rule leaves the action unchecked, and that is the review's own test. |

## Reach differences

| id | A | B | C phase 1 | C final | answer to the others |
|---|---|---|---|---|---|
| P12-10 | yes | split: typo is model, safe-name half is domain | yes (model) | **split, as B** | B is right. On airline and retail every safe name equals the real name. |
| P12-26 | not a live path | no call site today | model is enough | **model** | "No call site today" is true of every fail-open row. A new Stage 1 answer can write `h([db('flight', n) for ...])` on airline. That is the brief's "new model answer". Checked: with blocking value False the helper ran on `[None]` and the part gave True. |
| P12-33 | hit | hit, and wider | half right | **hit** (I move), in the review's meaning | B's first-reply case holds. I ran the real window code on a chat with one user message and a pending reply: the window is `['user: ...']`, roles `['user']`. With quote_speaker "agent" no "yes" can pass, and a "no" blocks too. So retail run 2c blocks the first reply on any live judge. No saved run shows it, because no real judge has run. |
| P12-38 | hit | not hit | not hit | **not hit; model** | A's own hit rule asks for "no new answer from the extraction model". The only driver with this formula is v5_standin. Its saved answers (run 2c) have 0 exception rules. v5_e2e is built by v5_smoke, which writes no uncited list. To see S42 listed, someone must make a new stand-in answer set with an exception. P12-33 differs: the next planned step on the saved files shows it. |
| P12-41 | too low: an agent's huge int too | yes | model, not domain | **model or a huge argument, not domain** | Same as A. |
| P12-47 | yes (reachable) | yes (new policy text) | domain | **domain** | The policy text is input, not a model answer. My grep of both policies for an abbreviation followed by a new sentence: 0 places. |
| P12-49 | yes | yes | model | **model**, display only | The review says "latent". An exception whose subtype is a stub needs only a model answer. Low stakes. |
| P12-50, P12-51 | yes | P12-50 not live, P12-51 yes | not live | **not live** | `compile_facts` always sets a domain (stage2_facts.py:532), and the current SDK always sets a status. Low stakes. |
| P12-76 | domain | leans domain | half: mostly domain | **domain** (I move) | Two arguments both sent as text is too far a reach. Every amount in both O files is a number. |
| P12-25, 31, 34, 45, 46, 81, 88 | mixed labels | not live | not live | **not live** | No real difference. A writes "yes" on some because the review's "latent" covers it. |
| P12-22 | all 11 required: checked | checked | not checked by me | **yes (domain)** | Your two schema checks close my "not checked" note. |

## "Fix lives in" differences

| id | A | B | C phase 1 | C final | answer to the others |
|---|---|---|---|---|---|
| P12-1 | prompt | prompt (code belt optional) | both | **prompt** (I move) | The hole needs the model to put NOT on a question item. My code half was the Stage 2 stub, which the user's new rule drops. Prompt line: word every question so that "yes" allows, and never put NOT on a question item. |
| P12-5 | code | both | code | **code** | B's prompt half is the P12-1 line. It lowers the chance here too, so no second line is needed. The fault itself is ours: the user's rule "stub when skip_value is the blocking value" is applied to one chunk's rules only. |
| P12-6 | code | code | both | **both** | Prompt half: line 133 says "use skip only for a fact that code can decide". It does not say "a skip may not name a question item". Add that sentence. Code half: the P12-32 fix must not let a question-source skip part load as its own negated part (keep refusing it, or build one part). That is our code, not a default for the model. |
| P12-7 | both | prompt | both | **both** | Prompt half: read a field with `x['k']`, so a wrong name blocks; use `.get` only when the policy speaks about absence. Code half: the field check returns no problem and no skip for a field name used as a data key (`flight['dates'].get('status')`, `product['variants'].get('available')`). The user decided that field names are checked at build. This check gives a wrong pass, so it is our code. |
| P12-8 | both | prompt | both | **prompt** (I move) | B is right here. The check knows it skips these shapes and lists them: that is its design. The hole is the prompt's promise that every field name is checked. Fix the sentence and add the `x['k']` line. Making skips visible is P12-55, a separate code row. |
| P12-9 | both | prompt | both | **prompt** (I move) | Arguments are left out of the field check on purpose (the test says "args are not data"). So no existing check is broken. The `x['k']` line covers it: a wrong key on an argument raises and blocks. |
| P12-10 | both | both | both | **both** | Prompt half: for an earlier call use the O log_event item; a raw name must be an action name of O. Code half: Stage 2 maps a safe name to the real name for log_event items only, not inside code items. On a camelCase domain a correct model answer fails, so that half is our code. |
| P12-17 | both | both | both | **both** | Prompt half: every path of a helper returns True or False. Code half: the engine promises "a result that is not True or False gives the blocking value" (B1) and keeps it only for a bare call. Under the user's rule the code half is allowed only if the user counts B1 as an existing promise. If not, this row is prompt only. |
| P12-14, P12-24, P12-28 | code | code | code | **code** | No difference. Listed because the type changed. |

## Points I take from the others

- B, council point 3: the first-reply case of P12-33. It moved my reach to "hit".
- A, P12-1 note: neg.py cases 1, 2 and 8 use a hand-built `not ask_first_yes` part that SF.check refuses today. P12-1 stands on case 7 (blocking value True, plain site). I agree.
- B, "missed" list: the 8 field-check skips on the run 2c O files are all of the kind "a record is passed to a helper". I did not scan for these. It strengthens P12-55.
- A and B both tie P12-32 to P12-6 and P12-34, as I did. Three of three: order the P12-32 fix after, or together with, the P12-6 fix.

## Still open for phase 3

1. P12-17: is the code half an existing promise (B1) or a new default? This decides "both" or "prompt".
2. P12-7: A and I say both, B says prompt. The question is whether a wrong pass in the build check counts as our code. I say yes.
3. The type label of P12-76 and P12-78 (fail-open or mismatch). It changes the fail-open count, not the fix. With my types the count is 28 (P12-14, P12-24 and P12-28 become bug). With A's it is 26.
