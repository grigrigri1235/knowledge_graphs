# v5 rule extraction: decisions (grilling, 2026-12-17/18)

Idea: "ground first". Only rule extraction changes. Everything else is tracker v4.

## Flow (user's version)
1. Code builds O from pure facts (no LLM).
2. LLM writes rules from the policy, using O items as much as it can.
3. Every predicate in the rules that is not in O is added to O as a non-code predicate.
No fix loop.

## Settled
- Output: new rules (not TGR's 98).
- No runs now. Smoke tests at the very end ($0: builds both domains, passes v4 checks, guard loads arm, runs on a few logged conversations with fake question backend). Task success measured later.
- Full automation. No person in the pipeline.
- Questions: one shot, prompt carries v4's lessons on writing questions.
- Policy fed in chunks (one section per call). O grows across chunks. Reason: scales.
- Splitter is generic: headings if present, else paragraphs; code numbers sentences (S1, S2...). No per-dataset prep.
- World description at the top of the policy is not cut by hand. LLM may answer "no rule here".
- Rule form: TGR's `action IMPLIES condition`.
- Unused O items stay in O.
- Stage 2 (code): turn the draft into v4's 3 files (rule set, facts file, questions file) and check them. Bookkeeping fields (blocking_value, rules, policy, rule table) are filled by code, not the LLM.
- Stage 3: new guard arm `tracker_v5`. Rule-table path made settable.
- Domains: airline + retail, same pipeline, no per-domain hand edits.
- Paths: design notes in `v5_architechture/`; code in `predicate_correctness/tracker/extract/`; outputs in `data/v5/{domain}/` (`data/rules/` is frozen by a hash manifest).
- Order: build stages 2-3 first against a small hand-made O and a fake draft. Stages 0-1 after the deep pass on O.

## O design (round 4-5)
- O is a type tree. Nodes = types (from DB kinds). Two edge types: "subtype of" (VIP customer < customer; rules flow down) and "derived from" (fare difference <- old fare, new fare).
- A subtype = type + a test. Test is usually code, sometimes semantic (non-code).
- LLM uses O as much as it can. New items it adds are sorted: code (expression over O) or non-code.
- Policy constants (max 5 passengers, 24h) are literals in expressions, not O items.
- Arg values that come from the DB are already in O. Whether a user-given value plays the right role (partner id vs own id) is non-code. Code only finds where the value appeared. Do not overfit to the id case: a question may need more context than the one message holding the value.
- Message window: start at the suspected spot, widen backwards if needed. Details later.
- Drop v4's private DB copy (replay). Guard reads the live DB at check time. Reasons: not our area, messier comparison, a source of error, not part of the main contribution. This changes v4 too: rerun v4 later for a fair comparison.
- Tool read/write labels and arg->type links: micro detail, decide later. General method first.

## Open (deep pass, next)
- What goes in O. DB fields are obvious. Tool args: which tools, which args, how do we know agent-chosen args are good? Tool log, message structure. User calls O a "predicates tree".
- What a non-code predicate must carry (code part + question? question only? message window?).
- Extraction model: later.
- Research notes: `research_O.md` (sub-agent).

## Round 6-7
- Exceptions: simple version. An exception rule names the parent rule it excepts when the LLM writes it. Code rewrites the parent to `action IMPLIES parent_cond OR (subtype_test AND exception_cond)`. Safe default: no link -> parent rule stays -> guard blocks. No tighten/loosen label, no candidate list, no extra pass. Exception-before-rule order: user judges the fear unjustified; not handled.
- Non-code predicates: optional code skip is agreed. Message window design: open, sent to Fable (low effort). User worry: many LLM calls when approval comes after a side conversation; start-spot idea may not be general.
- Window widening on "unclear": agreed in principle.
- Question window start: see `council_window/agreed.md` (council result). One split left: all content details vs 0.7 weighted.
- FINAL window rule: `council_window/agreed2.md` (id-only; USER CHOSE Fable: latest + one retry from earliest on "no" mention in last 8 after floor). Value matching dropped.
- O step 0: target ids from schema foreign keys (relational schemas; good enough for now).
