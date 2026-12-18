# Phase 2, Fable (meeting)
1. Agreed by all three: the tagger gives the effect in the same call, code only checks it, `CREATE_WORDS` goes, every doubt is "unknown", unknown gets the same-tool any-row floor. FU11's fix is right.
2. Agreed by all three: the floor is the safety part. Create floor >= update floor. So only "update" needs proof. Re-read in window.py (lines 242-264): the mention search runs only on messages after the floor.
3. Disagree: tagger vs code. Opus and I say the code's shape guess has no vote on the effect. Sonnet's rule 4 (tagger update + junction shape says create -> unknown) is wrong. That is exactly `modify_order_payment`. The review case would become unknown, and every target-row rule on it would block on every call.
4. So "disagreement" means one thing only: the tagger said update and the named argument fails the code check (missing, a list, no `refers_to`). It never means "the junction guess differs". Sonnet, please drop rule 4.
5. Push back on Sonnet rule 2 (several id args -> pick by `types_in_text`). That is the name match that broke in R1-5. The tagger names the argument. No name, no update.
6. Push back, mild, on Opus "no arg named, exactly one id arg -> update". A missing field is a bad answer. F1a treats bad answers as fail closed. Naming one argument costs the tagger nothing. I vote unknown there. I will not block the council on it.
7. I change my mind on unknown keys. I said "non-owner id args". Opus is right: no owner skip. The owner flag comes from the junction guess, which we no longer trust for an unknown tool. So keys = every non-list argument with `refers_to`. None found -> the no-mention window, still after the floor.
8. More keys are not a safety risk. They can start the retry window earlier, but never before the floor (point 2). Sonnet's "union of both key sets" is the same set as Opus's. Agreed.
9. Unknown gets no `__target` item. Target-row facts take the blocking value (G3 FU6). Stage 1 prompt line as Opus wrote it. Agreed.
10. The open hole: tagger says update, the named argument is a real id, but it is the parent, not the tool's own row (add a child to X). Code cannot see this. A tool has no "own row type" without the shape guess or a name match.
11. I reject Sonnet's fix for it (unknown when the tool name does not name the junction type). It is a name match, English-shaped, and it reads the junction guess again.
12. My proposal: handle it in the prompt, not in code. Definition, generic: "update = the record whose id is in the named argument is itself changed or removed. A call that adds a new record under a parent is create, even if the parent id is an argument."
13. The risk that stays is narrow. The floor still resets on a second call with the same parent. A stale "yes" can only leak across two different parents. The judge still sees this call's key args (agreed3 D). Same class as a wrong read tag, which GATE A accepted.
14. Tagger says create: accept with no check (all agree). Owner skip stays for create only when the junction is found. Otherwise no skip.
15. Agreed with Sonnet and Opus: count unknowns in the Stage 0 report. Before merge, diff Stage 0 output on both test domains with the stand-in tags. Not run by anyone yet.

Final vote Q1: (b') = (d) without a code vote. Tagger gives read / update / create / unclear plus the target argument. Effect is update only if the named argument exists, is not a list, and has `refers_to`. Create is accepted as is. Everything else is unknown. No verb list, no shape guess, no name match.
Final vote Q2: unknown = floor at the last ok call of the same tool on any row, keys = every non-list id argument with no owner skip, no `__target` item, target-row facts block, logged and counted. FU11's fix is right.
