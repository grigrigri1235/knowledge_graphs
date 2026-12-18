# Council brief: how Stage 0 tells a "create" tool from an "update" tool (2026-12-18)

## Context (pointers, read as needed; do not copy)
- Method and decisions: v5_architechture/rule_building/decisions.md (newest lines win). Read "User decisions 2026-12-18 (session 2)", the GATE A line, and build logs 2-B4, F1a, F1b, G3.
- What the read/write tag and the effect are used for: v5_architechture/rule_building/study/0a_tag_uses.md.
- The finding: v5_architechture/rule_building/review/p11b_R1.md, sections R1-5 and R1-8.
- Code (commit 9365db7): predicate_correctness/tracker/extract/stage0.py (`build_tool`, `CREATE_WORDS`, `creates_row`), tracker/extract/tagger.py and prompts/tagger.md (the LLM tagger), tracker/extract/window.py (how effect and target pick the window), council_window/agreed3.md (window floor rules).
- User constraints: the method must be general (no benchmark or domain tuning, no hand-made per-domain data). Full automation, no person in the pipeline. No fix loop. Fail closed. The user said: "all that matters is what the policy says for the rule, and what the documentation says the tool does".

## The problem
Stage 0 builds O from the DB and the tool schemas. An LLM tagger already reads each tool's name, description and argument schema and says read or write (unclear = write).
For a write tool, Stage 0 also sets its effect: "update" (changes an existing row; target = the id argument of that row) or "create" (adds a row; keys = the new row's foreign keys).
The guard's approval window uses this (window.py):
- update: floor = last successful call of the same tool on the same target id; window keys = that id.
- create: floor = last executed call of the same tool; keys = the new row's other foreign keys.
Today code guesses the effect from data shape (junction types, foreign keys). The review found a wrong guess: `modify_order_payment(order_id, payment_method_id)` became "create payment" instead of "update order".
Fix F1b added an English create-verb list (`CREATE_WORDS`) on the tool's name and first description word. It works on the two test domains but is brittle and English-only.
Also (follow-up FU11): a write tool with no type hint now gets effect None. It gets the no-mention window with no floor, so two back-to-back calls of that tool inside the last 2 user turns could share one approval.

## Questions
Q1. How should Stage 0 decide create vs update, generally? Options to weigh (add your own):
  (a) keep the code guess plus the verb list;
  (b) the LLM tagger also answers read / update / create in the same call; code still finds the target argument by foreign key; unclear -> the code's guess;
  (c) code only, from argument shape (e.g. an argument that names an existing row of the tool's own type means update), no verb list;
  (d) a mix, with a rule for when the LLM and the code disagree.
Q2. What should happen when the effect is unknown (no answer, disagreement, no type hint)? Which choice fails closed for the approval window? Is FU11's fix (floor = last successful call of the same tool, as for creates) right?
For each: what can go wrong (fail open vs over-block), cost, and generality.

## Output
Phase 1: write your answer alone to p1_<you>.md in this folder (fable, opus or sonnet). At most 40 lines. Start with your answer to Q1 and Q2 in one line each, then reasons.
Phase 2: read all three p1 files, then write p2_<you>.md: at most 20 lines: where you agree, where you change your mind and why, your final vote on Q1 and Q2.
Read-only: edit nothing but your own file. No paid call, no network.
