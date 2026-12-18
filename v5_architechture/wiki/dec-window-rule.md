# Decision: the window rule for non-code questions

Category: Decisions. Related: [council record for the window](council-window.md), [retry flow](dec-retry-flow.md), [window fallback problem](prob-window-fallback.md), [key args only](dec-key-args-only.md), [sub: window](sub-window.md).

The window is the span of chat a yes/no question reads. Code picks it at run time. Each version is kept below with its date and status.

## Version 1: value matching (SUPERSEDED)
- Council result, 2026-12-17/18 (`v5_architechture/rule_building/council_window/agreed.md`): an LLM tags each write-tool argument target, content or plumbing. Code matches the content values in the last 8 messages. Split 2 to 1 on how much must match.
- SUPERSEDED by version 2 the same session.

## Version 2: id-only start (the start-point part later changed)
- Council result 2 (`council_window/agreed2.md`) dropped value matching. Schema foreign keys give the target id. Keys are the target id (updates, cancels) or the new row's other foreign keys (creates). Exact whole-token match. Ids under 4 characters or dictionary words count as not said. Cap: last 8 user/agent messages after the floor, tool calls and outputs removed.
- Vote on the start point: Opus and Sonnet chose EARLIEST mention, Fable chose LATEST with a user reply after it plus one retry from the earliest if the judge says "no". The count was 2 to 1 for earliest.
- On 2026-12-17/18, the user chose Fable's mixed call. The earliest-mention start in agreed2 is SUPERSEDED by the user decision. Start = latest id mention with a user reply after it, padded one message back. On "no" with an earlier mention, ask once more from the earliest. See [retry flow](dec-retry-flow.md).

## Version 3: floor (council 3)
- `council_window/agreed3.md` (round 4, two phases), unanimous unless noted:
  - Floor = last SUCCESSFUL executed call of the SAME TOOL on the same target id (creates: same tool).
  - Only a successful call sets the floor. A measured case: a failed write on M05KNL moved the floor.
  - A user message that mentions the id is a start by itself. Only agent mentions need a later user reply.
  - The question asks "did the user approve THIS change (key args below)".
  - Point C, list executed writes in the question: Opus and Sonnet yes, Fable no. The user chose NO for now. Add it only if planted tests show the judge accepting a broad yes.
- Fable's weak spot: a domain with one generic update tool falls back to today's behaviour (safe, annoying).

## Later additions (decisions.md, F1 lines, 2026-12-18)
- Reads: keys are every `refers_to` arg of the read call. Floor = last executed write holding one of those ids. Reads never set a floor.
- Respond: keys are known-type ids found whole-token in the reply text. Floor as for reads. No key means the fallback window.
- Fallback (no mention): last agent message plus last 2 user turns. Likely "no", so block, and the agent restates and asks again.

## Drift to check
- Council 3 says the floor is the same tool. The P4 build log (2026-12-18) says "last ok write call (any write tool) whose own target arg equals the pending target id". Which one the code does was not checked. See [source conflicts](prob-source-conflicts.md).
- plan.md (2026-12-18) rule 1 reads "last executed write on the same target id", which matches council 2, not council 3.

## Update 2026-12-18 (floor resolved, built)
- Council 3 floor is final: last SUCCESSFUL call of the SAME TOOL on the same id (`council_window/agreed3.md`). A failed call never sets it. A user message that names the id starts a window by itself.
- Built in the working tree, uncommitted: `predicate_correctness/tracker/extract/window.py` (`decisions.md`, "Build log fixes").
- SUPERSEDED: the P4 "any write tool" floor, and plan.md rule 1 ("last executed write on the same target id"). The "Drift to check" section above is closed.
