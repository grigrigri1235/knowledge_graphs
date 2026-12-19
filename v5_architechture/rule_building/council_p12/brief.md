# Council brief: five design questions from the p12 review (2026-12-18, session 3)

Members: Fable, Sonnet, Opus. Phase 1: each decides alone. Phase 2: each reads the others' phase-1 files and revises. Phase 3: one decision per question.
The user delegated minor design questions to this council. Decide; do not ask the user.

The questions are written out, with examples and options, in review/p12_review.md section 2 ("Who decides", lines 119-177). Paths here are relative to v5_architechture/rule_building/.
Decide these:
- Q1. Questions where "no" lets the step through (P12-1). Options A, B, C there.
- Q2(c) only. A respond rule whose fact Stage 2 stubs: drop and list it, as Stage 1 does? Q2(a) and (b) are already decided in council_report/agreed.md (any drop, lost sentence or incomplete status fails the run; purposeful respond drops count).
- Q3. May a model-written helper catch its own errors (P12-16)? Options A, B, C there.
- Q4. "No", then an unclear retry, on a question set to allow when unclear (P12-15).
- Q5. Fixes that make the saved stand-in answers stale. Options A, B there.

Context, read only what you need:
- council_drops/agreed.md (failed-part policy), decisions.md (newest line wins; review #10/#11 and the session-2 and session-3 parts from line 242), the reviewer notes in review/p12/ that the questions cite, and reask_proposal.md if you need the retry flow (find it with grep).
- report/notes.md: the report shows the architecture and claims nothing from stand-in numbers.

Phase 1 output: council_p12/p1_<member>.md (member = fable, sonnet or opus). Per question: your decision, the reason in at most 5 lines, your confidence, and what would change your mind. Under 600 words. Plain words, one idea per sentence.
Read-only otherwise. No git command that changes state. Do not touch predicate_correctness/output/ or vendor/. Run no code that can reach a model.
