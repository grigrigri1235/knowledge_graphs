# Vote: fable2

Page math: the draft is 13 pages, the target is about 10. These votes move 5 entries to the appendix, cut 1, and shorten or merge 9. That frees about 3 pages.

## Method entries

| entry | vote | reason |
|---|---|---|
| ToolGuard (G1) | KEEP | Closest drop-in guard. Its code skips the dialogue rules, which is the clearest proof of the gap. |
| FORGE (G1) | KEEP | Strongest tau-bench rival. Only entry that shows keyword matching for meaning facts and where it fails. |
| Symbolic Guardrails (G1) | SHORTEN | Teaches two things only: the fixed CONFIRM reply and the agent's self-report flag. Trim the evaluation detail. |
| Cedar autoformalization (G1) | KEEP | Only entry on LLM-written rules checked by formal tooling. Absorb AWS AgentCore here. |
| Progent (G1) | SHORTEN | Deterministic, but an injection guard that sees arguments only. Cut to a short paragraph and move to G4. |
| AWS AgentCore Policy (G1) | SHORTEN | Same Cedar engine as the Cedar entry, and its idea is "none". Merge into Cedar as 3 sentences on the managed product. |
| Microsoft Agent Governance Toolkit (G1) | APPENDIX | Code was not read, rule input not verified, idea is "none". One appendix line as a product pointer. |
| arXiv 2612.05202 (G1) | APPENDIX | The draft says its determinism is not known and the code is withheld. It cannot anchor a deterministic survey. |
| Agent-C (G2) | KEEP | Reference method for order rules with a solver. Shows consent as an agent-called tool, a self-report. |
| AgentSpec (G2) | SHORTEN | Well-known baseline with the only finish-time hook. No customer-service test, so half the length is enough. |
| ActGov (G2) | APPENDIX | Injection guard that needs attack traces, no code. Its solver idea repeats Direction 2. If kept, it belongs in G4. |
| RLVM (G2) | SHORTEN | Four hand gates in one domain. Keep the false-block finding and the per-gate table, drop the rest. |
| Soteria (G2) | SHORTEN | A full agent loop, not a guard. Keep two facts: no spec reads a user message, and blocks carry a repair hint. |
| Temporal I/O logic monitor (G2) | APPENDIX | Only two abstracts were read. Most fields say "not known". |
| LedgerAgent (G3) | KEEP | Source of Direction 1. Only method that ties a yes to the exact change shown. |
| NOMOS (G3) | KEEP | Source of Direction 2. Only method with build-time rule checks and a measured count of dead rules. |
| LeanGuard (G3) | KEEP | Nearest design to ours: one LLM call for consent, proof for the rest. Strongest guarantees in the survey. |
| Solver-aided policy checking (G3) | SHORTEN | An LLM sets every fact, so it is weakly deterministic. Merge with ShieldAgent as one entry. The Direction 2 text stays. |
| Agent Behavioral Contracts (G3) | APPENDIX | Facts are assumed given, an LLM judge ran every check, and the paper says detect, not prevent. |
| ShieldAgent (G3) | SHORTEN | Baseline ancestor, already named in "Our guard". Merge into the Solver-aided entry: "LLM sets every fact, logic decides". |
| CaMeL and FIDES (G4) | KEEP | Already merged. Only entry on data-flow labels, and the home of Direction 3. Trim the bullet list to five items. |
| PolicyGuard (LLM-judge mention) | KEEP | Already three lines. The reader needs one non-deterministic contrast, and this is the closest one. |
| PolicyGuide (LLM-judge mention) | SHORTEN | Two lines are enough: workflow graph, advisory gate. |
| GuardAgent (LLM-judge mention) | CUT | No new idea and it does not fit multi-turn dialogue. The draft says so itself. |

## Ideas to take

Fixed KEEP, not voted:

| idea | status |
|---|---|
| LedgerAgent: store what the user was shown, match the executed call to it (Direction 1) | fixed KEEP |
| NOMOS: single-use consent, measure false blocks (Direction 1) | fixed KEEP |
| NOMOS: code checks for dead, clashing or over-wide rules (Direction 2) | fixed KEEP |
| Solver-aided: flag "only if" read as "if" (Direction 2) | fixed KEEP |
| CaMeL/FIDES: provenance tags on write arguments (Direction 3) | fixed KEEP |

Voted. "Direction 4" is not fixed, so those are voted too.

| idea | vote | reason |
|---|---|---|
| ToolGuard: generate fact code from the tool schema with tests; label each rule code, meaning or history | KEEP | Answers our own stated limit: each new domain needs new fact code. |
| FORGE: static analysis of rules, audit by back-translation | DROP | Duplicate of Direction 2. Add back-translation as one sentence there. |
| FORGE: report guard latency | KEEP | Our limits say latency is not measured. Cheap to fix. |
| Symbolic: compute-tools for price and compensation | DROP | It changes the tools, which we say we keep unchanged. Direction 1 already recomputes consequences. |
| Symbolic: record-only mode | KEEP | Cheap, and an industry partner needs it for a safe rollout. |
| Symbolic: list of enforceable requirements to split facts | DROP | Duplicate of the ToolGuard rule labels. |
| Cedar: contradiction and empty-rule check | DROP | Duplicate of Direction 2. |
| Cedar: derive the fact schema from tool definitions | DROP | Duplicate of the ToolGuard idea. |
| Progent: limit writes to ids the user named | DROP | A use of Direction 3. Give it as an example there. |
| Progent: adaptive-attack test | DROP | Duplicate of the G4 injection test. |
| arXiv 2612.05202: report false-allow and false-deny rates | DROP | Covered by the RLVM per-gate table, which also counts false blocks. |
| Agent-C: log-order facts as Before predicates (Direction 4) | KEEP | The one general form of the order ideas. Keep this, drop the other three. |
| Agent-C: point the agent to the single argument to change | DROP | Merge into the Soteria repair hint. |
| AgentSpec: finish-time hook for promised but undone steps (Direction 4) | KEEP | Distinct from order rules. No before-write check can catch a missing action. |
| AgentSpec: "ask the user to confirm" in place of a block | DROP | Our block message already tells the agent what to fix. Little is new. |
| ActGov: solver search for holes in the rule set | DROP | Duplicate of Direction 2. |
| ActGov: pending-obligation layer (Direction 4) | DROP | Duplicate of the Agent-C Before predicates. |
| RLVM: "record was read before write" gate (Direction 4) | DROP | One instance of the Agent-C Before predicates. Use it as the example there. |
| RLVM: per-gate table of fires, false blocks, leave-one-out | KEEP | The one reporting format to keep. It audits rules one by one. |
| Soteria: repair hint per rule | KEEP | The one repair idea to keep. Cheap text next to each rule. |
| Soteria: provenance spec, argument must appear in an earlier tool output (Direction 4) | DROP | Duplicate of Direction 3. |
| TIOL: repair norms after a violation | DROP | Source is abstracts only. Overlaps the repair hint. |
| LeanGuard: log unknown-fact blocks apart from rule blocks, with a reason taxonomy | KEEP | Specific to our design, where an unclear answer blocks. One sentence. |
| ABC: soft class for reply rules | DROP | Entry goes to the appendix. Our guard barely covers replies. |
| CaMeL/FIDES: injection test on the small questions | KEEP | The only idea that gives a measured claim on the axis where others beat us. |

## Notes

- Wrong group: ActGov and Progent are injection guards and fit G4, not G1/G2. Soteria is an agent loop; it can stay in G2 if shortened. Update fig_map.tex after the moves.
- Internal leaks: "Direction 1-4" and "(candidate)" are never explained to the reader; rename or define once. Remove process remarks: "our check: 404", "read through a summary and the code was not read", "token counts were not read", "a search of the paper found nothing more", "our arithmetic".
- Numbers about our guard: none found. But "Ours" paragraphs clash with the Limits: "need no hand validation" is sold as a strength while Limits says nobody audited the rules. The hand-off to a human (RLVM entry) and "our harm is an unexpected write" (Agent-C entry) appear nowhere in "Our guard".
- Style: G2 and G3 are dense paragraphs with many joined sentences; G1 and G4 are one sentence per line. Praise slips: "a good format" (RLVM), "is clear" (FORGE). Idea tags sit in different places per group.
- The answer says no deterministic guard reads meaning facts. LeanGuard and NOMOS read consent in some form, so say "beyond consent" or name them as the exceptions.
