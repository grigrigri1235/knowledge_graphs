# Vote: opus2

## Method entries

| Entry | Vote | Reason |
|---|---|---|
| ToolGuard (G1) | KEEP | Nearest tau-bench neighbour. It compiles policy to code and skips the dialogue rules, which shows the gap plainly. |
| FORGE (G1) | KEEP | Strongest deterministic rival on full tau-bench. Its keyword consent matchers are the clearest case of the meaning-fact gap. |
| Symbolic Guardrails (G1) | SHORTEN | Unique lesson: meaning facts handed to the agent as a self-report. The rest can be a few lines. |
| Cedar autoformalization (G1) | SHORTEN | Merge AWS AgentCore Policy into it. Both are Cedar rules authored by an LLM and checked by tooling. |
| Progent (G1) | SHORTEN | Deterministic, but it targets injection, not business policy. Its idea overlaps Direction 3. |
| AWS AgentCore Policy (G1) | APPENDIX | Near-duplicate of the Cedar entry, merge there. Docs only, no results, no idea to take. |
| Microsoft Agent Governance Toolkit (G1) | APPENDIX | Read only through a summary. Rule input not verified. No idea to take. |
| arXiv 2612.05202 (G1) | APPENDIX | Determinism not known and code withheld, so it may not fit "deterministic governance". Keep the false-allow/false-deny idea. |
| Agent-C (G2) | KEEP | Clean temporal-logic plus solver guard on tau-bench. Consent as a self-called tool is a distinct way to dodge the gap. |
| AgentSpec (G2) | SHORTEN | Often cited and deterministic. No customer-service test. Its one new lesson is the finish-time hook. |
| ActGov (G2) | SHORTEN | Injection guard with formal rule checking. Move out of G2 (see notes). Its solver idea duplicates Direction 2. |
| RLVM (G2) | SHORTEN | Four hand gates in one domain, close to FORGE in spirit. Keep the per-gate audit table lesson. |
| Soteria (G2) | SHORTEN | Full planning agent, not a drop-in guard. Keep the monitor and repair-hint parts only. |
| Temporal I/O logic monitor (G2) | APPENDIX | Only abstracts read. Most facts "not known". Not shown to block before a call. |
| LedgerAgent (G3) | KEEP | Source of Direction 1. Only method that ties a yes to the exact change shown. |
| NOMOS (G3) | KEEP | Source of Direction 2. Zero LLM at run time plus build-time rule checks. |
| LeanGuard (G3) | KEEP | Closest rival on consent: proof-backed allow, with consent from one opaque model call. Shows where formal guarantees stop. |
| Solver-aided policy checking (G3) | SHORTEN | Same shape as the baseline with Z3. Keep the "only if read as if" lesson for Direction 2. |
| Agent Behavioral Contracts (G3) | APPENDIX | The caller supplies all facts and the score holds by construction. Teaches little beyond AgentSpec. |
| ShieldAgent (G3) | SHORTEN | Not deterministic per check, but it is the root of the baseline. Two or three lines suffice; it could move into "Our guard". |
| CaMeL + FIDES (G4) | KEEP | Source of Direction 3. The only data-flow approach. They are where others beat us on injection. |
| PolicyGuard (judge) | APPENDIX | Not deterministic. A useful contrast in one line. |
| PolicyGuide (judge) | APPENDIX | Not deterministic, and its gate is advisory. |
| GuardAgent (judge) | CUT | Not deterministic, and it does not fit multi-turn service. Teaches nothing new. |

## Ideas to take

Fixed KEEP: Direction 1 (LedgerAgent: match the executed call to what the user was shown). Direction 2 (NOMOS and Solver-aided: code checks over the inherited rules). Direction 3 (CaMeL and FIDES: provenance tags on write arguments).

| Idea (source) | Vote | Reason |
|---|---|---|
| Generate fact code from the tool schema with tests. Label each rule as code, meaning or history (ToolGuard) | KEEP | The labeling makes the gap concrete. Merge the Cedar "fact schema from tool definitions" and Symbolic "enforceable list" ideas here. |
| Static analysis for contradictions; back-translation audit (FORGE) | DROP | Duplicates Direction 2. |
| Report guard latency (FORGE) | KEEP | Cheap. It closes a gap our Limits section names. |
| Compute-tools for price and compensation (Symbolic) | DROP | It changes the tools, which goes against our drop-in design. |
| Record-only mode, log without blocking (Symbolic) | KEEP | Cheap. Useful for a partner trial before turning on blocks. |
| Which requirements are enforceable (Symbolic) | DROP | Merged into the ToolGuard labeling idea. |
| Contradiction and empty-rule check (Cedar) | DROP | Duplicates Direction 2. |
| Derive fact schema from tool definitions (Cedar) | DROP | Merged into the ToolGuard idea. |
| Limit writes to ids the user named (Progent) | DROP | Duplicates Direction 3. |
| Adaptive-attack test (Progent) | DROP | Covered by the injection test on the small questions. |
| False-allow and false-deny rates against ground truth (arXiv 2612.05202) | KEEP | A plain metric the partner can read. We do not report it now. |
| Log-order facts as Before predicates (Agent-C) | DROP | Our code already sets log facts. Small gain. |
| Point the agent to the single argument to change (Agent-C) | KEEP | Merge with Soteria repair hints into one "better block message" idea. |
| Finish-time hook for promised steps never done (AgentSpec) | KEEP | A new check point that no Direction covers. Merge the ActGov pending-obligation idea here. |
| Ask the user to confirm instead of blocking (AgentSpec) | DROP | It changes the conversation protocol. Direction 1 covers consent. |
| Solver over the rule set for holes (ActGov) | DROP | Duplicates Direction 2. |
| Pending-obligation layer (ActGov) | DROP | Merged into the finish-time hook. |
| Read-before-write gate (RLVM) | DROP | Our log facts already cover it, likely. Near-duplicate of the Agent-C idea. |
| Per-gate table of fires, false blocks and leave-one-out (RLVM) | KEEP | A concrete audit format for our rules. Merge the LeanGuard block-reason idea here. |
| Repair hint per rule (Soteria) | KEEP | Merged with the Agent-C argument hint. |
| Provenance spec: argument value seen in an earlier output (Soteria) | DROP | Duplicates Direction 3. |
| Repair norms after a violation (TIOL) | DROP | Overlaps the repair hint. The source is abstract-only. |
| Single-use consent (NOMOS) | KEEP | Keep inside Direction 1, with the false-block caveat. |
| Log unknown-fact blocks apart; block-reason taxonomy (LeanGuard) | KEEP | Merged into the per-gate audit table. |
| Soft class for reply rules with a re-prompt (ABC) | DROP | Overlaps the repair hint. Reply rules are minor for us. |
| Injection test on the small yes/no questions (CaMeL/FIDES) | KEEP | It gives a measured claim on the one axis where others beat us. |

## Notes
- Wrong group: ActGov is an injection guard and fits G4. Progent fits there too. Soteria is a planning agent; keep it in G2 short, or tag it "agent design" next to LedgerAgent.
- Internal leak: G2 tags ideas "(Direction 4)", but the document defines only Directions 1-3. Drop those tags. In RLVM "Ours", "repeated blocks can hand off to a human" is a claim about our guard that the "Our guard" section does not make. Check it or drop it.
- Style: FORGE "Its reported success gain on airline is clear" is praise. Say the numbers flat. "pass\textasciicircum1" is not explained. ShieldAgent "(our check: 404)" is informal.
- Joined sentences: the PolicyGuide paragraph ("It gains most on telecom, where ..., and the paper is ...") and the G4 utility bullet need splitting. G4 uses bullets while other groups use prose; pick one.
- No numbers about our guard were found.
