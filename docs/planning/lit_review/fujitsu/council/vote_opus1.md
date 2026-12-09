# Vote: opus1

## Method entries

| Entry | Vote | Reason |
|---|---|---|
| ToolGuard (G1) | KEEP | Closest build-from-policy rival. It shows plainly which rule kinds deterministic code drops. |
| FORGE (G1) | KEEP | Strongest deterministic rival on tau-bench. It is the main example of keyword matchers for consent. |
| Symbolic Guardrails (G1) | SHORTEN | It is the clearest case of meaning facts handed to the agent's self-report. Cut the CONFIRM detail and the long list of ideas. |
| Cedar autoformalization (G1) | SHORTEN | Merge AWS AgentCore Policy into it as one "Cedar" entry. Both use the same engine and the same authoring idea. |
| Progent (G1) | SHORTEN | It sees arguments only and targets injection. Two short paragraphs are enough. Could also sit in G4. |
| AWS AgentCore Policy (G1) | APPENDIX | Near-duplicate of Cedar autoformalization (merge there). It is a product with no results and no idea of its own. |
| Microsoft Agent Governance Toolkit (G1) | APPENDIX | Default allow, rule input not verified, code not read. It teaches nothing new about meaning facts. |
| arXiv 2612.05202 (G1) | APPENDIX | Whether it is deterministic is not known, and the code is withheld. Keep only its false-allow/false-deny metric. |
| Agent-C (G2) | KEEP | Formal temporal rules with a soundness result. Its consent-as-agent-tool-call is the key contrast with ours. |
| AgentSpec (G2) | SHORTEN | Widely cited, but has no service domain. Keep the trigger/check/enforce idea and the end-of-run hook. |
| ActGov (G2) | APPENDIX | It is an injection and authorization guard, not order/obligations. Its solver idea duplicates NOMOS (Direction 2). |
| RLVM (G2) | SHORTEN | Small hand-coded gates on tau2 airline. Keep it short as the minimal deterministic baseline and for its per-gate audit table. |
| Soteria (G2) | SHORTEN | It is a full verified-planning agent, not a guard. Keep it short and say so. Its finding that no spec reads a user message is useful. |
| Temporal I/O logic monitor (G2) | APPENDIX | Only abstracts were read, and most facts are not known. Its LLM-to-proposition design is close to ours, so give it one paragraph. |
| LedgerAgent (G3) | KEEP | Source of Direction 1. It ties consent to the exact change shown, with zero LLM calls. |
| NOMOS (G3) | KEEP | Source of Direction 2. It is deterministic at run time and checks rules at build time. |
| LeanGuard (G3) | KEEP | Closest hybrid to ours: one LLM call for consent, formal logic for the rest. Shows where proofs stop. |
| Solver-aided policy checking (G3) | SHORTEN | Same shape as our baseline, with Z3. Keep the "only if read as if" finding that feeds Direction 2. |
| Agent Behavioral Contracts (G3) | APPENDIX | An LLM judge sets every signal, so it is not deterministic in practice. Contracts are hand-written, and the score holds by construction. |
| ShieldAgent (G3) | SHORTEN | Needed because TGR builds on it. But an LLM sets each predicate every time. Move it to the LLM-judge section or the "Our guard" lineage. |
| CaMeL + FIDES (G4) | KEEP | Source of Direction 3. They are the only axis where others clearly beat us (injection). Turn the bullets into prose. |
| PolicyGuard (brief) | KEEP | The main non-deterministic rival. Its ablation shows dialogue matters for meaning facts. Keep it at three lines. |
| PolicyGuide (brief) | APPENDIX | Workshop paper, advisory gate, telecom focus. Not deterministic governance of the call. |
| GuardAgent (brief) | CUT | Single-query tasks. Not deterministic and no fit to service dialogue. |

## Ideas to take

Fixed KEEP (not voted): Direction 1 (LedgerAgent: tie the executed call to the change the user saw). Direction 2 (NOMOS / Solver-aided: static audit of the inherited rules). Direction 3 (CaMeL + FIDES: provenance tags on write arguments).

| Idea (source) | Vote | Reason |
|---|---|---|
| Generate fact code from tool schema with tests; label each rule code / meaning / history (ToolGuard) | KEEP | The label split sharpens our contribution. Absorb Cedar's "derive fact schema" and Symbolic's "enforceable list" into it. |
| Static analysis for contradictions; back-translation audit (FORGE) | DROP | Covered by Direction 2. |
| Report guard latency (FORGE) | KEEP | We list latency as not measured. It is a cheap fix to a stated limit. |
| Compute-tools for price and compensation (Symbolic) | DROP | It changes the tools, which contradicts our drop-in claim. |
| Record-only mode (Symbolic) | DROP | Deployment feature. It does not sharpen the paper. |
| Enforceable-requirements list to split code vs meaning facts (Symbolic) | DROP | Merge into the ToolGuard label idea. |
| Contradiction and empty-rule check (Cedar) | DROP | Covered by Direction 2. |
| Derive fact schema from tool definitions (Cedar) | DROP | Merge into the ToolGuard idea. |
| Limit writes to ids the user named; widen with approval (Progent) | DROP | It is a form of Direction 3 provenance. |
| Adaptive-attack test (Progent) | DROP | Merge into the injection test on the small questions. |
| False-allow / false-deny rates against ground-truth calls (arXiv 2612.05202) | KEEP | A clear per-call metric that a partner can read. Pair it with the RLVM per-gate table. |
| Before predicates over the tool log (Agent-C, D4) | DROP | Overlaps RLVM read-before-write. Keep one D4 idea, not four. |
| Point the agent to the one argument to change (Agent-C) | KEEP | Merge with the Soteria repair hint into a single "better block message" idea. |
| Finish-time hook for promised but undone steps (AgentSpec, D4) | KEEP | It fits the commitments theme. No guard in our set checks it before writes. |
| "Ask the user to confirm" action instead of block (AgentSpec) | DROP | It changes the conversation protocol, and it overlaps Direction 1. |
| Solver over rule set for conflicts and holes (ActGov) | DROP | Covered by Direction 2. |
| Pending-obligation layer (ActGov, D4) | DROP | Merge into the AgentSpec finish-time hook. |
| Read-before-write gate (RLVM, D4) | KEEP | Generic, cheap and pure code. It stands for D4 on its own. |
| Per-gate table of fires, false blocks, leave-one-out (RLVM) | KEEP | A good audit format for our inherited rules. Pair it with the false-allow/false-deny idea. |
| Short repair hint per rule (Soteria) | KEEP | Merge with Agent-C's one-argument hint and TIOL's repair norms. |
| Provenance spec: argument must appear in earlier output (Soteria, D4) | DROP | Covered by Direction 3. |
| Repair norms after a violation (TIOL) | DROP | Merge into the repair hint idea. |
| Single-use consent (NOMOS) | DROP | Part of Direction 1. Its false-block warning belongs inside D1's text. |
| Log unknown-fact blocks apart from rule blocks; block-reason taxonomy (LeanGuard) | KEEP | It shows how often the meaning questions cause blocks. That is our core claim. |
| Soft class for reply rules with a re-prompt (ABC) | DROP | Our scope is write calls. Entry goes to the appendix anyway. |
| Injection test on the small yes/no questions (CaMeL + FIDES) | KEEP | It turns our only clear weak axis into a measured claim. It is the strongest new idea. |

## Notes
- Wrong group: ActGov and Progent are injection/authorization guards, so they belong in G4 or the appendix. Soteria is a verified-planning agent, not a guard, so mark it as such or put it in the appendix. ShieldAgent belongs under LLM-judge guards or the TGR lineage, not G3.
- Spin: "Our rules need no human review / no hand validation" (LeanGuard, Soteria, ActGov "Ours") turns "not audited" into a strength. State it flat: "Our rules were not audited."
- Internal-only leaks: "our check: 404" (ShieldAgent), "sources were read through a summary and the code was not read" (MS toolkit), and "Our harm is an unexpected write against the benchmark's own ground truth" (Agent-C). That last one hints at our eval setup. Also "Source note: only the two NeurIPS abstracts were read" (TIOL): say "full text not available" instead.
- Style: G2 entries are dense single paragraphs and need line breaks like G1. CaMeL/FIDES uses bullets, against "few bullets". FORGE "gain is clear" is a mild intensifier. NOMOS "no pass like NOMOS's checks them. NOMOS is stronger here." is unclear.
- Length: merging Cedar+AWS and moving 7 entries to the appendix should bring the main body near 10 pages.
