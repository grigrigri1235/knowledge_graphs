# Plan: outward lit review for Fujitsu

## Goal
A survey of deterministic governance methods for LLM agent tool calls, for Fujitsu. Written in CLAUDE.md style (point first, one idea per sentence, plain words). A compiled LaTeX PDF with diagrams and numbered citations. No numbers on our guard. Only "weak / strong" words.

Output folder: `docs/planning/lit_review/fujitsu/`.
Out of scope: brief Directions 6-9, our dev numbers, any paid run, any new search.

## Document shape
1. **Answer** (5 lines): what the field does, the gap, where our guard sits.
2. **Our guard** (half a page, 1 diagram): same rules as TGR, code sets most facts, tiny checked yes/no questions set the meaning facts.
3. **Methods**, in 4 groups by what they check:
   - G1 fixed rules on the call: ToolGuard, FORGE, Symbolic Guardrails, Cedar autoformalization, Progent, AWS AgentCore Policy, Microsoft Agent Governance Toolkit, arXiv 2612.05202.
   - G2 order and obligations: ActGov, Agent-C, AgentSpec, RLVM, Soteria, TIOL.
   - G3 consent, commitments and logic checks: LedgerAgent, NOMOS, LeanGuard, Solver-aided, ABC, ShieldAgent.
   - G4 data flow and injection: CaMeL, FIDES.
   - Brief mentions (non-deterministic, only if a big new idea): PolicyGuard, PolicyGuide, GuardAgent.
4. **Appendix**: methods the council moves out.

Each method entry has 4 parts:
1. How it works.
2. Weakness and trade-offs, each with how we know it (paper says / results show / our inference). More human work counts as a weakness.
3. How our guard handles that weakness, or where it is stronger than ours.
4. Idea to take (only if the council keeps it; brief Directions 1-3 always stay).

## Steps
| # | Step | Agents | Files (disjoint) |
|---|------|--------|------------------|
| 1 | Write the 4 group sections plus brief mentions, in parallel | 4 Sonnet 5.5 medium (G1..G4; G4 also writes the brief mentions) | `s_g1.tex` .. `s_g4.tex`, `refs_g1.bib` .. `refs_g4.bib` |
| 1b | Write "Answer" and "Our guard" plus 2 diagrams (our guard; map of the 4 groups) | 1 Opus 5.5 medium, parallel with 1 | `s_ours.tex`, `fig_*.tex` |
| 2 | Assemble `main.tex`, merge refs to numbered cites, compile | 1 Sonnet 5.5 low | `main.tex`, `main.pdf` |
| 3 | Council: each votes alone on every entry (keep / shorten / appendix / cut) and every extra idea (keep / drop). Majority (3 of 5) decides | 3 Opus 5.5 medium + 2 Fable 5.2 medium | `council/vote_*.md` |
| 4 | Tally votes, apply them, recompile | 1 Opus 5.5 medium | section files, `council/tally.md` |
| 5 | Review: facts against `guards/*.md` and the 3 scouting notes; style against CLAUDE.md; nothing internal leaks | 1 Opus 5.5 medium | `review_notes.md`, fixes |

Sources for writers: `guards/*.md`, `review.md`, the brief `s2_guard.tex` (Directions 1-5), and the scouting notes (to be copied into `fujitsu/sources/`).

## Rules for all writers
- No numbers about our guard. No dev results. No cost/value placements.
- Say where others are stronger than ours, in plain words.
- Each weakness carries its source type.
- No new web search. If a fact is missing, write "not known".

## Stop points
- After step 2: show you the draft PDF before the council.
- After step 5: show you the final PDF. No commit without asking.
