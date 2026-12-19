# Council phase 2, member fableA: rows where the three of us differ

Read: p1_fableB.md, p1_fableC.md. Code at HEAD 179957e, read-only. No paid call, no vendor `_step`.
New check this phase: /tmp/claude-1000/s/033045483522/scratchpad/valid/fableA/p6_load.py. Also read plan.tex:169-181, stage2_facts.py:532, and grepped the two policies.
Rows not listed here: we agree on verdict, type, reach and "fix lives in". Wording differences in reach ("yes (model)" against "yes") are not listed.

My final counts: valid 86, partly valid 6 (P12-6, 21, 72, 78, 83, 84), invalid 0.
I changed a phase 1 value (verdict, type, reach or fix) on 20 rows. The biggest: P12-6 (I was wrong, B and C are right) and P12-38 (not hit).
Hit today, final: P12-33 only, and only as a compiled shape. No fail-open row is hit.

Rules I now use, so the three tables can be merged:
- **Type:** the review's own rule. A path that lets a step through is fail-open, even if a model must first write an item. I drop my own "mismatch" reading for P12-76 and P12-78.
- **Hit:** the faulty code runs on the saved answers or compiled outputs as they are, in a workflow that exists. A formula applied by hand to a folder that the faulty script never reads does not count.
- **Fix lives in**, after the user's decision of 2026-12-18 (decisions.md, last line): a hole that opens through what the model writes gets a prompt line only. No code default, stub or override for it. A hole in our own code gets a code fix. For a "both" row I name each half.
- **My reading of that decision, not the user's words:** repairing a check or rule that exists and gives a wrong result is "code". Adding a new check or stub on what the model wrote is a code default, so that hole is "prompt". The decision itself names only two code parts: the council_p12 Q1 stub with the runtime belt, and the Q3 refusal of `try`. Where a value below rests on my reading, the council or the user should confirm it.

## 1. Verdict, type and reach

| id | differs on | my final value | answer to the others | checked again |
|---|---|---|---|---|
| P12-6 | verdict, type, reach | **partly valid. Fail-open as a mechanism (C's type). Reach: not live at HEAD** | B and C are right, I missed it. The skip part gets source "question" and `question: null`. SF.check says "part 'a': a question part must name its question". The arm runs FF.validate at load and raises (arms.py:174-180). So the domain is refused: closed. To B: I keep "fail-open" over "bug", because W1-J item 1 names the question on such parts, and then the flip is live. W1-J must not land without the P12-6 fix. | run (p6_load.py) + read |
| P12-24 | verdict, type | **valid. Type: bug** | C is right on the type. No let-through is shown: a list target makes `db()` give None, which blocks, and `_target_values` flattens the list, so more floors, not fewer. To C on the verdict: the row's own claim (the update passes the "not a list" check) holds, so by my rule the verdict stays valid. I accept "partly valid" if the council prefers it. The fix is the same. | read (window.py:178-181, 262-275) |
| P12-72 | verdict | **partly valid** | To B: stub-limit tests exist, test_v5_standin.py:118 (under the limit) and :130 (over, exit 5). Only the case at the limit is missing. C found the same. | read |
| P12-78 | verdict, type | **partly valid. Type: fail-open (review's rule)** | I give up "mismatch": a dropped rule leaves the action unchecked. I keep "partly": stage1.md:261 says "each rule's arguments belong to its own action", so "never says" is wrong. C's own reason names that line. The fix is the same prompt line either way. | read |
| P12-83 | verdict | **partly valid** | C is right. I wrote the same fact (the phrase was on the old "write" line) and still said valid. By my own rule a wrong named detail is "partly". | read (diff) |
| P12-84 | verdict | **partly valid** | C is right. plan.tex:180 has the unknown-effect floor in the box. Agreed3 B and the create floor are missing. I had not read plan.tex in phase 1. | read (plan.tex:169-181) |
| P12-3 | type (C splits it) | **fail-open for the `.get` half, over-block for the `args['text']` half** | I agree with C. One cause (the key is `content`, O says `text`), two effects. One code fix covers both. | - |
| P12-14 | type | **fail-open (review's rule), also a race bug** | To B: by the review's rule it stays fail-open, since an answer made for another request can lose a restriction. C says the same. The fix does not depend on the label. | - |
| P12-28 | type | **bug** | Same as B. To C: even by the review's rule this is not fail-open. No guard reads the FakeBackend output, so no step is let through. | - |
| P12-37 | type | **bug (minor)** | I drop "weak". B and C are right that a wrong count is a bug. | - |
| P12-42 | type | **bug, not live until P12-20 is fixed** | I drop "weak". It is a real fault in `rule_decided` for a mapped name. It only matters as a constraint on W1-A. | - |
| P12-43 | type | **bug by label, no fix** | I accept the label. The exact compare is deliberate and only over-blocks. Section 4 "Not fixing" stands. | - |
| P12-76 | type, reach | **fail-open (review's rule). Reach: new domain** | I give up "mismatch". On reach, B "leans new domain" and C "mostly domain": I scanned types and tool args, and no amount, price or count is text on airline or retail. Only zip, last_four and flight_number are digit texts. | scan in phase 1 |
| P12-10 | reach | **split, as B says** | A typo needs only a new model answer. The safe-name half needs a tool whose safe name differs from its real name: new domain. | - |
| P12-26 | reach | **model, low** | C is right. The path is live: a helper call with a list argument such as `[db('flight', n) for ...]`. Only the site is missing today. "Not a live path" was too strong. | - |
| P12-31 | reach | **not live on Python 3.12** | Same as B and C. | - |
| P12-33 | reach | **hit as a compiled shape. The block is in no saved run** | B and C describe the same facts. B adds: on the first reply of a chat no "yes" can pass at all. I agree. One label for the table: "hit (shape), not yet seen". | - |
| P12-38 | reach | **not hit. Reach: model** | I give up "hit". B and C are right. Only scripts/v5_standin.py computes the uncited list (grep in phase 1), and v5_e2e has no stand-in summary, so the faulty line never ran on that folder. Run 2c has 0 exception rules. Which script built v5_e2e I did not check. | - |
| P12-41 | reach | **model, very unlikely, closed** | Same as C. To B: a huge int argument from the agent is enough, so it is not only latent. | - |
| P12-47 | reach | **new domain (policy text)** | C is right. A model answer cannot make the text. grep finds no "no." / "max." / "min." before a capital or digit in the two policies. | grep |
| P12-49 | reach | **model, display only** | Same as C. | - |
| P12-50 | reach | **not live** | B and C are right. `domain = domain or o.domain` (stage2_facts.py:532), so facts_doc always has a domain. | read |
| P12-51 | reach | **not live with the current SDK** | Same as C. To B: "low" and "not live" say the same here. | - |
| P12-81 | reach | **not live for the model path** | Same as B and C. Only the `tags=` dict path strips and lower-cases. | - |

## 2. Fix lives in

Final counts over the 31 review fail-open rows: prompt 8 (P12-1, 8, 9, 11, 16, 76, 77, 78), both 4 (P12-6, 7, 10, 17), code 19. Rows where all three agree are not listed. P12-10 and P12-17 are listed only to name the halves.

| id | A / B / C in phase 1 | my final value | which half is which, and answer to the others |
|---|---|---|---|
| P12-1 | prompt / prompt / both | **prompt** | Prompt: word every question so that "yes" allows; no rule uses NOT on a question item. To C: the Stage 2 stub and the runtime belt are code defaults on what the model wrote. The user's decision removes them (it names council_p12 Q1). |
| P12-5 | code / both / code | **code** | Code: the bad-skip rule (R2-2) exists by a user decision, and our code applies it only to the rules known at that chunk. Making it see all rules repairs an existing rule. To B: your prompt half is the P12-1 line. It makes the NOT-use rare, and needs no second line. |
| P12-6 | code / code / both | **both** | Prompt: say plainly that a skip may not name a question item (line 133 only asks). Code: fact_eval gives a soft question part the blocking value and ignores the NOT in the combine (fact_eval.py:826-828, 1012). That is our pipeline, wrong whatever the model wrote. Where the fix goes is open: fact_eval is a v4 file, and the R15 note also offers a Stage 2 one-part form. |
| P12-7 | both / prompt / both | **both** | Prompt: read a field with `x['k']`; a wrong name then raises and blocks. Code: `access()` takes a literal field name on a keyed map for a data key and reports nothing, on a shape the check says it covers (ontology.py:693-702). To B: that half is a bug in our check, not a new override. |
| P12-8 | both / prompt / both | **prompt** | I move to B. Prompt: the same `x['k']` line, and remove the false claim "every field name is checked". These shapes are documented as unchecked (the `field_problems` docstring, ontology.py:785-788). By my reading above. Widening the check to stub them is a new code default. The skip count belongs to P12-55. |
| P12-9 | both / prompt / both | **prompt** | I move to B. Prompt: `x['k']` on argument elements, so a wrong key raises and blocks. No code check exists here to repair. Typing args elements (W2-F item 1) would be a new check on model writing. By my reading above. |
| P12-10 | both / both / both | **both** | Prompt: use the O log_event item, not a raw tool name in `events()`. Code: rewrite a safe tool name to the real name inside `events()` (W3-A item 3). Safe names are ours, so that half is ours. A build check on a typo is not part of the code half. |
| P12-17 | both / both / both | **both** | Prompt: every path of a helper returns True or False. Code: the engine promises that a value that is not True or False gives the blocking value. It keeps that only for the final value, not under `not`, `and`, `or`, any/all or an `if` filter (fact_eval.py:794). |

## 3. For the coordinator: fix-plan items the user's decision touches

These tickets put a code check or stub on what the model wrote. I only flag them. The council brief is about validity. Items 1 and 2 are named in the decision. Items 3 and 4 follow only from my reading above; the decision does not name W1-E, W1-O or W2-F, so do not cut them on my word.
1. W2-B items 1-2 (P12-1): Stage 2 stub and runtime belt. The decision names these: prompt lines only.
2. W2-E item 1 (P12-16): `ast.Try` in BAD_NODES. The decision names this too.
3. W1-E item 2 (P12-6): "a skip that reaches a question is a bad skip, stub or clear". By my reading this is a new rule on model writing, unlike P12-5, which makes the existing R2-2 rule see all rules. The line between the two is thin. Open for phase 3.
4. W1-O item 2 (P12-8) and W2-F items 1-2 (P12-9, P12-10 typo): new build checks on model writing. W1-O item 1 (P12-7) repairs an existing check and stays.
5. W1-J item 1 turns P12-6 and P12-34 live. Land it only with the P12-6 evaluator fix and W1-K item 3.
