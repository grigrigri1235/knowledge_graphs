# Phase 1, Fable. Council p12, 2026-12-18.

Read: brief.md, review/p12_review.md section 2 and the cited rows, council_report/agreed.md, council_drops/agreed.md, reask_proposal.md section 5, decisions.md:136-142.
Not read: the code itself, the R notes in review/p12/.

## Q1. Questions where "no" allows: A, plus the runtime belt
- The quote check is the only proof a model answer gets. A "no" has nothing to quote.
- So an allowing "no" can never be checked. B closes two paths and leaves that one open.
- A costs nothing today (0 of 22 sites). The cost is over-blocking, the safe side.
- Two details. A question used with both signs (under XOR, or in two rules with opposite signs) is a stub too.
- A respond rule hit by this stub follows Q2(c): drop and list.
Confidence: high.
Change my mind: a policy where the reworded "yes" question cannot be written, or a real model that keeps writing NOT after the prompt line.

## Q2(c). Respond rule whose fact Stage 2 stubs: yes, drop and list
- council_drops/agreed.md already decided this for Stage 1. The reason does not depend on the stage.
- A stub on a respond rule blocks every reply. The agent can then do nothing, and the run tells us nothing.
- With Q13c the drop fails the run (exit 6), so the lost reply check is loud.
- Only respond rules. Read-tool and write-tool rules stay stubbed.
- Stage 2 must pass its drops to the same list the gate reads (P12-75: no runner passes `warnings=` today).
Confidence: high. I voted stub in council_drops. Two stages with two behaviours is worse than either choice.
Change my mind: nothing short of reopening the Stage 1 decision.

## Q3. Helper catching its own errors: C, refuse `try`
- A raised error already gives the blocking value. A catch can only keep that or move toward allow.
- A is a prompt line with no check. B allows a handler that only re-raises, so it buys nothing over C.
- 0 of 7 saved helpers use try, so nothing is lost today.
- A helper that needs a fallback can test first with `if` (for example a format check before parsing).
- Keep the exception names in SAFE_BUILTINS for `raise`. Flip the two tests.
Confidence: high.
Change my mind: a real helper that cannot be written without try, for example two date formats with no cheap pre-check.

## Q4. "No", then unclear call 2, on an allow question: block
- reask_proposal.md already says to block this case if it shows up. The review showed it is reachable.
- Call 2 exists to overturn a "no" with a quoted "yes". An unclear call 2 found nothing, so call 1 stands.
- Rule: after a "no" on call 1, any call 2 that is not a quoted "yes" gives "no". That covers unclear, a failed quote check and an error.
- on_unclear still applies when call 1 itself is unclear. So the v4 behaviour is kept there.
Confidence: high.
Change my mind: data showing this case fires often on allow questions and the blocks are wrong.

## Q5. Fixes that make saved answers stale: A, edit now
- The report claims nothing from stand-in numbers. It shows the architecture.
- The run folders are a record made at 179957e. A record does not need to recompile.
- Waiting holds fail-open fixes (P12-14, Q1, Q3) behind a document.
- Three conditions. The report names commit 179957e wherever it shows run output.
- Nobody recompiles the saved folders in place. Any recompile uses a scratchpad copy.
- Prompt text quoted in the report is checked against the prompt after the edits, or labelled "as run".
Confidence: high.
Change my mind: the report starts to cite a number that needs a recompile of a saved run.

## Not checked
- How Stage 2 finds the allowing answer of a question inside a nested condition.
- Whether retail K3 ever gets a wide window (the review also marks this not checked).
