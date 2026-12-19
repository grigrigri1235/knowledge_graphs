# Council p12, phase 1: Opus

## Q1. Questions where "no" lets the step through
Decision: A, plus the runtime belt. It covers every site whose allow value is not a known True: under NOT, blocking value True (with its `__bv_true` twins), unknown polarity. Stage 2 stubs and lists them. The prompt asks for yes-allows wording, used as a plain atom.
Reason:
- An allow from a question should rest on a quote. A "no" has nothing to quote, so only A closes (c).
- B leaves (c) open. A changes nothing today (0 of 22 sites).
Confidence: high on the mechanism, medium on the cost.
Change my mind: "agreed" is stricter than "did not refuse", so silence now blocks. The stub lasts the whole run. Many such rules in a real run, or rules with no faithful yes-allows wording.

## Q2(c). A respond rule whose fact Stage 2 stubs
Decision: yes. Drop it and list it under its own reason, where the exit-6 gate reads. Respond rules only: the same fact stays a stub for read and write rules.
Reason:
- One policy for both stages. Where a fact breaks should not change what happens to its rule.
- A respond stub can block every reply.
- P12-37 shows a gate can miss a drop. So the listing is part of the decision.
Confidence: high.
Change my mind: if most respond rules have narrow conditions, a stub blocks only some replies. That reopens council_drops, not this question.

## Q3. May a helper catch its own errors?
Decision: C, plus one prompt line: "Do not catch errors or return a default for input you cannot read."
Reason:
- A catch can only keep the result or move it toward allow.
- C is one exact check. B leaks: `finally: return 0` swallows an error with no handler.
- A pre-check that returns 0 passes C. Only the prompt line speaks to that.
- A refused helper is dropped. The item that calls it then fails and becomes a stub (stage1.py prune, read, not run). So C fails closed.
Confidence: high.
Change my mind: a real model often needs `try` to parse text. Then add a parse function to the language, not `try`.

## Q4. "No", then an unresolved retry, on an allow question
Decision: yes. After a call-1 "no", any unresolved call 2 keeps "no". Unresolved is every result that is not "yes" or "no", including a "yes" whose quote fails. Code it as the blocking value (with Q1 A, always "no").
Reason:
- Call 1 answered against the step. Call 2 added nothing for it.
- on_unclear "allow" covers a question the model cannot answer. This one it answered.
Confidence: high.
Change my mind: labelled data showing call-1 "no" answers are mostly wrong.

## Q5. Fixes that make the saved answers stale
Decision: A, in two batches. Batch 1: every fix that keeps the requests the same (incl. Stage 2 and runtime parts of Q1-Q4). Then recompile a scratchpad copy of run 2c and rerun the D-check. Batch 2: the prompt edits and P12-14. Note the folders were made at 179957e.
Reason:
- The report claims nothing from stand-in numbers. It must describe the fixed code.
- P12-14 and the language fixes close fail-open paths. They should not wait on a document.
- The D-check shows the report's examples still compile the same.
- The folders are untracked in git, so the note is the record.
Confidence: high.
Change my mind: batch 1 changes how the example rules compile. Then redraw them from the new compile.
