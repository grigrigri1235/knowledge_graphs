# Vote: opus1

| Entry | Vote | Reason |
|---|---|---|
| RLVM (s_g2) | APPENDIX (3 lines) | Four hand gates on 50 airline tasks. Agent-C and AgentSpec already teach hand-coded pre-call gates. Keep only the per-gate table idea (fires, false blocks, ablation). |
| Soteria (s_g2) | SHORTEN (1/3 page) | Deterministic monitor, public code, three benchmarks, so Fujitsu would miss it. Cut the weakness list to 3 lines. Keep the repair-hint idea. |
| LedgerAgent (s_g3) | KEEP (trim to 1/2 page) | Carries commitment match. Zero LLM calls in the check, and the closest design to ours. Drop the "agent design, not drop-in" repeat lines. |
| NOMOS (s_g3) | SHORTEN (1/2 page) | Carries rule audit and is cited in the Answer. Cut the licence detail and the single-use-consent paragraph. Fold in Solver-aided's "only if read as if" check as one more audit item. |
| LeanGuard (s_g3) | SHORTEN (1/3 page) | Cited in the Answer. Strongest formal guarantee with public code. Consent tied to the exact call backs up commitment match. Drop its weak idea (log unknown-fact blocks) or cut it to one line. |
| Solver-aided (s_g3) | APPENDIX (2 lines) | An LLM sets every fact, so it is barely deterministic. One domain, tuned on the test tasks. Its one idea moves into NOMOS. |
| CaMeL + FIDES (s_g4) | SHORTEN (1/2 page) | Carries provenance tags. Cut the utility and token numbers to one line, and cut the "Ours" paragraph to 3 lines. Keep both ideas, the injection test as 2 lines. |
| Progent (s_g4) | APPENDIX (3 lines) | Injection guard that sees only arguments. Teaches nothing CaMeL/FIDES do not, for this reader. |
| LLM-judge guards / PolicyGuard (s_g4) | APPENDIX (3 lines) | Not deterministic. It is only a contrast case. Keep one line: an LLM verdict needs little rule writing but has no per-fact audit. |
| Microsoft AGT (app) | KEEP | Open-source industry toolkit. Fujitsu would expect to see it. Already short. |
| arXiv 2612.05202 (app) | SHORTEN (2 lines) | Determinism unknown and code withheld. Keep the false-allow/false-deny rate idea. |
| ActGov (app) | CUT | Injection guard, no code, transfers poorly. Overlaps NOMOS (LLM proposes, solver checks) and Progent. |
| TIOL (app) | CUT | Only two abstracts. Most facts are not known. |
| ABC (app) | CUT | Detects, does not prevent. An LLM judge supplies the facts. Its score holds by construction. |
| PolicyGuide (app) | SHORTEN (2 lines) | Close tau-bench neighbour, but its gate is advisory. One line on what it does and one on the gap. |

## Notes
1. Fixed ideas stay in the main body: commitment match (LedgerAgent, backed by LeanGuard), rule audit (NOMOS), provenance tags (CaMeL/FIDES).
2. LeanGuard and NOMOS stay in the main body, so the Answer needs no change.
3. Rough savings: about 1,700 words out of about 3,300 in scope. That should bring the document near 10 pages.
4. s_g3 intro: after Solver-aided moves out, rewrite it as "three methods" and drop the hybrid sentence or point it at LeanGuard only.
5. s_g4 then holds only CaMeL/FIDES. Consider merging it into s_g3 as a final subsection to save a section header.
