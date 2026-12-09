# Council tally (step 4)

Voters in order: opus1, opus2, opus3, fable1, fable2.
Rule for entries: 3 of 5 decide. With no 3-vote majority, take the strongest option that at least 3 votes reach (order KEEP < SHORTEN < APPENDIX < CUT). That is the median vote.
Rule for ideas: DROP needs 3 DROP votes, else KEEP. Directions 1-3 stay.

## Entries

| Entry | Votes (o1 o2 o3 f1 f2) | Decision |
|---|---|---|
| ToolGuard | K K K K K | KEEP |
| FORGE | K K K K K | KEEP |
| Symbolic Guardrails | S S S K S | SHORTEN |
| Cedar autoformalization | S S S S K | SHORTEN (absorbs AWS) |
| Progent | S S S S S | SHORTEN (moves to G4) |
| AWS AgentCore Policy | A A S S S | SHORTEN, merged into Cedar |
| Microsoft Agent Governance Toolkit | A A A A A | APPENDIX |
| arXiv 2612.05202 | A A A A A | APPENDIX |
| Agent-C | K K K K K | KEEP |
| AgentSpec | S S S S S | SHORTEN |
| ActGov | A S A S A | APPENDIX |
| RLVM | S S S K S | SHORTEN |
| Soteria | S S S S S | SHORTEN (adds "full agent loop, not a drop-in guard") |
| Temporal I/O logic monitor (TIOL) | A A A A A | APPENDIX |
| LedgerAgent | K K K K K | KEEP |
| NOMOS | K K K K K | KEEP |
| LeanGuard | K K K K K | KEEP |
| Solver-aided policy checking | S S S S S | SHORTEN |
| Agent Behavioral Contracts | A A A A A | APPENDIX |
| ShieldAgent | S S S C S | SHORTEN, folded into "Our guard" |
| CaMeL + FIDES | K K K K K | KEEP (bullets to prose) |
| PolicyGuard | K A K S K | KEEP |
| PolicyGuide | A A K A S | APPENDIX |
| GuardAgent | C C C C C | CUT |

## Ideas

Fixed KEEP: Direction 1 (LedgerAgent; NOMOS single-use consent sits inside it), Direction 2 (NOMOS; Solver-aided "only if" read as "if"), Direction 3 (CaMeL + FIDES provenance tags).

| Idea (source) | Votes (o1 o2 o3 f1 f2) | Decision |
|---|---|---|
| Fact code from tool schema with tests; label rules code / meaning / history (ToolGuard) | K K K K K | KEEP |
| Static analysis for contradictions; back-translation audit (FORGE) | D D D D/K D | DROP |
| Report guard latency (FORGE) | K K K K K | KEEP |
| Compute-tools for price and compensation (Symbolic) | D D D D D | DROP |
| Record-only mode (Symbolic) | D K K K K | KEEP |
| Enforceable-requirements list (Symbolic) | D D D D D | DROP |
| Contradiction and empty-rule check (Cedar) | D D D D D | DROP |
| Derive fact schema from tool definitions (Cedar) | D D D D D | DROP |
| Limit writes to ids the user named (Progent) | D D D D D | DROP |
| Adaptive-attack test (Progent) | D D D D D | DROP |
| False-allow / false-deny rates (arXiv 2612.05202) | K K K K D | KEEP (in appendix entry) |
| Log-order facts as Before predicates (Agent-C) | D D K K K | KEEP |
| Point the agent to the one argument to change (Agent-C) | K K K D D | KEEP, merged into the repair hint |
| Finish-time hook (AgentSpec) | K K K K K | KEEP |
| Ask the user to confirm instead of block (AgentSpec) | D D D D D | DROP |
| Solver over the rule set for holes (ActGov) | D D D D D | DROP |
| Pending-obligation layer (ActGov) | D D D D D | DROP |
| Read-before-write gate (RLVM) | K D D D D | DROP |
| Per-gate table of fires, false blocks, leave-one-out (RLVM) | K K K K K | KEEP |
| Repair hint per rule (Soteria) | K K K K K | KEEP |
| Provenance spec: argument seen in earlier output (Soteria) | D D D D D | DROP |
| Repair norms after a violation (TIOL) | D D D D D | DROP |
| Single-use consent (NOMOS) | D K D fixed fixed | KEEP, inside Direction 1 text (all 5 place it there) |
| Log unknown-fact blocks apart; block-reason taxonomy (LeanGuard) | K K K K K | KEEP |
| Soft class for reply rules (ABC) | D D D D D | DROP |
| Injection test on the small yes/no questions (CaMeL + FIDES) | K K K K K | KEEP |

## Merges and regroups applied

- AWS AgentCore Policy merged into Cedar as one "Cedar-based guards" entry (5 of 5).
- Progent moved from G1 to G4 (o1, o2, o3, f1, f2).
- ActGov goes to the appendix, so its G2/G4 placement is moot (3 APPENDIX votes; all 5 say it is an injection guard).
- ShieldAgent folded into "Our guard" as a short lineage paragraph (o1, o2, f1). The duplicate bibitem is merged into g0:shieldagent.
- Agent-C argument pointer merged into the Soteria repair hint (5 of 5).
- Soteria stays in G2 with a line saying it is a full agent loop (o1, o2, f1, f2).
- Not applied (under 3 voters): RLVM read-before-write as the Agent-C example (f1, f2); LeanGuard taxonomy into the per-gate table (o2); back-translation under Direction 2 (f1, f2); ShieldAgent into Solver-aided (f2).

## Notes applied (3+ voters or task order)

- "Direction N" and "(candidate)" tags replaced by plain wording; "Direction 4" tags removed.
- Process leaks removed: "our check: 404", "read through a summary", "code was not read", "token counts were not read", "a search of the paper found nothing more", "our arithmetic", "Source note".
- Spin removed: unaudited rules no longer sold as a strength (FORGE, LeanGuard, Soteria, ActGov).
- Agent-C "Our harm is an unexpected write..." removed (o1, o3, f2).
- Praise removed: FORGE "is clear", RLVM "a good format".
- Jargon explained once: pass^1, Z3, SMT, Dafny, Lean 4.
- CaMeL/FIDES bullets turned into prose. Long joined sentences split (PolicyGuard, G1 intro, G2/G3 paragraphs).
- fig_map.tex updated to the new groups.
