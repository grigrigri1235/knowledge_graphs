# Vote: opus3

## Method entries

| Entry | Vote | Reason |
|---|---|---|
| ToolGuard (G1) | KEEP | Closest rival: rules compiled to code, same benchmark, drops exactly the meaning rules we cover. |
| FORGE (G1) | KEEP | Strongest fully deterministic tau-bench guard. Its keyword matchers show the gap plainly. |
| Symbolic Guardrails (G1) | SHORTEN | Only entry that moves meaning facts to the agent's self-report and a CONFIRM protocol. Cut the results detail. |
| Cedar autoformalization (G1) | SHORTEN | Merge AWS AgentCore Policy into it as one "Cedar" entry. Same language, same limits. |
| Progent (G1) | SHORTEN | Injection guard over arguments only. Keep as a short note, move to G4. |
| AWS AgentCore Policy (G1) | SHORTEN | Merge into Cedar entry. Adds only "managed service, default deny, caller-set session id". |
| Microsoft Agent Governance Toolkit (G1) | APPENDIX | Read through a summary, code not read, no idea to take. Breadth of an ops product, not a method. |
| arXiv 2612.05202 (G1) | APPENDIX | Determinism not known, code withheld. Keep only its false-allow/false-deny metric idea. Give it a name, not an arXiv number. |
| Agent-C (G2) | KEEP | Clearest temporal-rule guard with a solver. Its self-called confirm tool shows the consent gap. |
| AgentSpec (G2) | SHORTEN | Known baseline, not on tau-bench. Keep trigger/enforcement shape and the finish-time hook. |
| ActGov (G2) | APPENDIX | Injection/security guard, not business policy. Its solver-over-rules idea duplicates NOMOS (Direction 2). |
| RLVM (G2) | SHORTEN | Teaches that hand gates over-block (40 of 42). Keep that and the per-gate audit table. |
| Soteria (G2) | SHORTEN | Full planner loop. Keep only the runtime trace monitor and the repair hint. |
| TIOL monitor (G2) | APPENDIX | Only abstracts read. Most facts "not known". |
| LedgerAgent (G3) | KEEP | Carries Direction 1. Only entry that binds consent to the exact change shown. |
| NOMOS (G3) | KEEP | Carries Direction 2. Build-time rule checks with numbers on dead rules. |
| LeanGuard (G3) | KEEP | Closest to ours on consent: one model call, bound to call and database revision, plus formal proof. |
| Solver-aided policy checking (G3) | SHORTEN | Same shape as TGR with Z3. Keep the "only if read as if" lesson; drop the rest. |
| Agent Behavioral Contracts (G3) | APPENDIX | Caller supplies the facts, detection on synthetic traces. Teaches nothing the others do not. |
| ShieldAgent (G3) | SHORTEN | Not deterministic (about 10 LLM calls per check). Keep a few lines because TGR builds on it. |
| CaMeL + FIDES (G4) | KEEP | Carries Direction 3. Only data-flow entry, and the one axis where we are weakest. |
| PolicyGuard (brief) | KEEP | Short contrast: one LLM verifier with the full dialogue. Shows the non-deterministic end. |
| PolicyGuide (brief) | KEEP | Already short. Shows a workflow-graph gate where per-call guards do little. |
| GuardAgent (brief) | CUT | Single-query tasks, does not fit, teaches nothing. |

## Ideas to take

Fixed KEEP: Direction 1 (LedgerAgent, bind consent to the shown change), Direction 2 (NOMOS / Solver-aided, check the rules at build time), Direction 3 (CaMeL/FIDES, provenance tags).

| Idea (source) | Vote | Reason |
|---|---|---|
| Generate fact code from schema with tests; label each rule code / meaning / history (ToolGuard) | KEEP | The label split is the core of our framing. |
| Static analysis for contradictions; back-translation audit (FORGE) | DROP | Duplicates Direction 2. |
| Report guard latency (FORGE) | KEEP | Our stated gap. Cheap to close. |
| Compute-tools for price and compensation (Symbolic) | DROP | Changes the tools, against our drop-in premise. |
| Record-only mode (Symbolic) | KEEP | Useful for a partner trial before blocking. |
| Enforceable-requirements list (Symbolic) | DROP | Duplicates ToolGuard rule labels. |
| Contradiction / empty-rule check (Cedar) | DROP | Duplicates Direction 2. |
| Derive fact schema from tool definitions (Cedar) | DROP | Duplicates ToolGuard idea. |
| Limit writes to ids the user named (Progent) | DROP | Duplicates Direction 3. |
| Adaptive-attack test (Progent) | DROP | Merge into the injection test idea. |
| False-allow / false-deny rates against ground truth (2612.05202) | KEEP | Clear metric the reader can ask for. |
| Log-order facts as Before predicates (Agent-C, Direction 4) | KEEP | Keep one Direction 4 instance here. |
| Point the agent to the one argument to change (Agent-C) | KEEP | Merge with Soteria repair hint into one idea. |
| Finish-time hook for promised but missing steps (AgentSpec) | KEEP | New check point no other entry gives. |
| Ask-user-to-confirm instead of block (AgentSpec) | DROP | Covered by Direction 1. |
| Solver over rule set for holes (ActGov) | DROP | Duplicates Direction 2. |
| Pending-obligation layer (ActGov, Direction 4) | DROP | Duplicates Agent-C Direction 4. |
| Read-before-write gate (RLVM, Direction 4) | DROP | Duplicates Agent-C Direction 4. |
| Per-gate audit table (RLVM) | KEEP | Concrete audit format for our rules. |
| Repair hint per rule (Soteria) | KEEP | Merge with Agent-C argument hint. |
| Provenance spec: argument seen in earlier output (Soteria, Direction 4) | DROP | Duplicates Direction 3. |
| Repair norms after a violation (TIOL) | DROP | Covered by the repair hint. |
| Single-use consent (NOMOS) | DROP | Fold into Direction 1 text; no separate idea. |
| Separate unknown-fact blocks from rule blocks; block-reason taxonomy (LeanGuard) | KEEP | Fits our "default no" design and helps audit. |
| Soft class for reply rules with fix-it re-prompt (ABC) | DROP | Entry goes to appendix; small gain. |
| Injection test on the small questions (CaMeL/FIDES) | KEEP | Gives a measured claim on our weakest axis. |

## Notes
- Wrong group: ActGov is an injection/authorization guard, move to G4 or appendix. Soteria is a planner loop; keep in G2 only by its trace monitor. Progent also belongs in G4.
- Internal-only: "Direction 1..4" and "(candidate)" labels mean nothing to Fujitsu. Replace with plain "Idea" text or define them once. "Our baseline" / TGR: confirm Fujitsu knows TGR by that name.
- Style: praise-like lines: FORGE "gain on airline is clear", RLVM "is a good format". Long joined sentences: G1 intro sentence 3, PolicyGuard and PolicyGuide closing sentences.
- Jargon not explained: pass^1, SMT, Dafny, Lean 4, contrary-to-duty, Z3 (explained in some places, not others).
- No numbers about our guard found. Agent-C "Our harm is an unexpected write against ground truth" describes our dev metric; drop it.
