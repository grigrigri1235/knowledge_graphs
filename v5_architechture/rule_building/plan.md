As of 2026-12-18 (session 2) the current method is in plan.tex/plan.pdf rev 2; this file is the plan approved on 2026-12-18 (session 1) and is kept as history.

# Plan: v5 "ground first" rule extraction

Status: APPROVED 2026-12-18 (user), with the question-lessons parts L1-L3 added. Decisions behind it: `decisions.md`, `council_window/agreed2.md`.
No paid calls and no runs in this plan. Smoke tests at the end are $0 (fake LLM answers).

## The method in one picture
```
policy text ─┐
             ├─> Stage 1 (LLM, per chunk) ─> draft ─> Stage 2 (code) ─> rule_set + facts + questions ─> Stage 3: guard arm tracker_v5
DB + tools ──> Stage 0 (code) ─> O ──┘  (O grows: subtypes, derived items, non-code items)
```

## What changes vs v4
| Part | v4 | v5 |
|---|---|---|
| Rules + facts | TGR writes rules, invents facts, agents sort them later | Stage 0 builds O first; Stage 1 writes rules over O, adds to O only when needed |
| Question windows | hand-written pickers per question | one general rule: id match (agreed2.md) |
| DB reads | private DB copy, replayed | live DB at check time |
| Guard engine, question backend, `action IMPLIES condition` | v4 | unchanged |

So v4 must be rerun later with the live DB for a fair comparison.

## O (the type tree)
- Nodes = types from the DB kinds (user, reservation, order, ...), with their fields.
- Edges: "subtype of" (gold member < user; test is code or, rarely, a question) and "derived from" (fare difference <- fares).
- Layer 0 items, built by code: DB fields; the pending write call's arguments; target id per write tool from schema foreign keys; tool log events ("X was looked up").
- Items Stage 1 may add:
  - code item: an expression over O (policy constants are literals);
  - non-code item: a yes/no question + optional code skip. Window comes from the general rule, not per item.
  - subtype: parent + test.
- Exceptions: a looser subtype rule names its parent rule. Code rewrites the parent to `action IMPLIES parent_cond OR (subtype_test AND exception_cond)`. No link = parent stays (safe).
- Unused added items stay in O.

## Window rule for non-code questions (run time, code only)
1. Floor: last executed write on the same target id (creates: last executed call of the same tool).
2. Search the last 8 user/agent messages after the floor; tool calls/outputs removed.
3. Keys: target id (updates/cancels) or the new row's other foreign keys (creates; owner id skipped). Exact whole-token match; ids < 4 chars or dictionary words ignored.
4. Start = latest mention with a user reply after it, padded one message back. Window runs to now.
5. Judge says "no" and an earlier mention exists in the span: ask once more from the earliest mention. Still "no": block.
6. No mention: last agent message + last 2 user turns.
7. The question carries the call's full arguments; it asks for approval not withdrawn later.

## Work parts (small, parallel where marked)
Code goes in `predicate_correctness/tracker/extract/` (new) plus the arm wiring. Outputs in `predicate_correctness/data/v5/{domain}/`. Each part has its own unit tests, $0.

| # | Part | Depends on | Parallel group | Agent |
|---|---|---|---|---|
| P1 | O schema: JSON format for the type tree (types, fields, edges, item kinds, added items). One small doc + dataclasses + validator. | none | first, alone | Opus medium |
| P2 | Stage 0 builder: read τ-bench v1 DB JSON + tool schemas generically -> O layer 0 (types, fields, enums, foreign keys, write tools + target arg, log item templates). Domain name is the only input. | P1 | A | Sonnet medium |
| P3 | Policy splitter: generic text -> chunks (headings, else paragraphs) + numbered sentences S1.. | none | A | Sonnet medium |
| P4 | Window rule module (above), pure function: (messages, tool log, pending call, target map) -> window. Made-up chat tests incl. side question, two writes, create, no mention. | P1 | A | Sonnet medium |
| P5 | Live DB reads: guard reads the live DB at check time instead of the replay copy, behind the new arm only (v4 arm untouched). | none | A | Sonnet medium |
| P6 | Draft format (Stage 1 output): rules with cited sentences, added O items (code expr / question + skip), subtypes, exception links. Doc + validator. | P1 | B | Opus medium |
| L1 | Question-writing lessons from v4 docs (report, v3 failure, fix rounds) -> `lessons/q_lessons_docs.md` | none | A | Sonnet high |
| L2 | Question-writing lessons from v4 code/data (questions.json, few-shots, re-ask wording, case checks, git history of K3/K4/K13 rewrites) -> `lessons/q_lessons_code.md` | none | A | Sonnet high |
| L3 | Merge L1+L2 into `lessons/question_style.md`: general rules only, each with evidence; this file goes into the Stage 1 prompt | L1, L2 | B | Opus medium |
| F1a | Fix-up O + Stage 0: all tools + `respond(text)` as actions; safe names; non_code fields quote_from/key_args/second (second required); helper item kind (LLM-written pure Python + docstring) with static safety check and registration for expressions; update O_format.md | P6 | B2 | Opus medium |
| F1b | Fix-up draft + window: any action allowed; helpers in drafts; window rule for read tools and respond; update draft_format.md | F1a | B3 | Sonnet medium |
| P7 | Stage 1 prompt + runner: per chunk, send O-so-far + chunk; prefer O items, think if derivable, else add; question-writing rules from `lessons/question_style.md` in the prompt. Runner with a fake LLM backend; real backend wired but not called. | P3, P6, L3, F1b | C | Opus medium |
| P8 | Stage 2 compiler: draft -> rule_set.json, facts file, questions file, rule table; exception rewrite; bookkeeping fields by code; run v4 validators. Test on a hand-made fake draft. | P6, P2 | C | Sonnet medium |
| P9 | Stage 3 arm `tracker_v5`: register arm, settable rule-table/facts/questions paths, question windows from P4, DB from P5. v4 arms unchanged. | P4, P5, P8 | D | Sonnet medium |
| P10 | Smoke tests ($0): full pipeline on airline + retail with fake Stage 1 answers; files pass checks; guard loads arm; run on 3-5 logged conversations with the fake question backend. `proof_gates.sh light` still green for v4. | all | E | Sonnet medium |
| P11 | Review: Opus reads the diff against this plan and `decisions.md`. | P10 | E | Opus medium |

Order: P1 -> {P2, P3, P4, P5} -> {P6} -> {P7, P8} -> P9 -> P10 -> P11. L1, L2 start at once; L3 must finish before P7. (P6 can start right after P1, in parallel with group A.)

## Micro decisions left to the builders (log each in `decisions.md`)
- Exact JSON field names. Expression language: reuse v4's restricted `expr` language.
- How Stage 0 finds foreign keys in JSON data (field name `*_id` matching a kind's id field, or value overlap).
- What "unclear" means per question (v4 had block/allow per question): default block, Stage 1 may set allow.
- Extraction model: chosen when the first paid run is approved.

## Not in this plan
- Any paid call (Stage 1 real run costs cents; ask first).
- Task-success runs and the v4 rerun with the live DB.
- Measuring the fallback rate of the window rule on logged conversations (free; worth doing early, ask).

## Risks
- Agents may rarely say ids aloud -> fallback fires often -> more blocks. Not measured.
- One-shot questions may be too strict (v3's failure). Mitigation: v4 lessons in the prompt.
- Stage 0 foreign-key finding works for relational data only.
- New rules: the "same rules as TGR" comparison is lost.
