# Vote: fable2

| entry | vote | reason |
|---|---|---|
| RLVM (g2) | APPENDIX (2-3 lines) | Four hand-written gates fitted to one 50-task benchmark, no code. Keep the per-gate table idea. |
| Soteria (g2) | SHORTEN (1/4 page) | Deterministic monitor with public code, but Agent-C already teaches solver checks over the trace. Keep the repair-hint idea. |
| LedgerAgent (g3) | SHORTEN (1/3 page) | Only entry whose core is commitment match with zero LLM calls. Keep one cue-word sentence, since fig_map cites "user-turn cues". |
| NOMOS (g3) | SHORTEN (1/3 page) | Carries rule audit, and the Answer cites it. Keep the "8 of 14 rules inoperable" number. |
| LeanGuard (g3) | SHORTEN (1/3 page) | The Answer cites it. Clearest case of "LLM sets consent, proof covers the rest". |
| Solver-aided (g3) | APPENDIX (2 lines) | An LLM sets every fact, so it is not deterministic. Move the "only if read as if" audit into the NOMOS idea. |
| CaMeL + FIDES (g4) | SHORTEN (1/3 page) | Carries provenance tags, and Fujitsu would miss the names. But 0.9 page is too much for a different threat. |
| Progent (g4) | APPENDIX (2-3 lines) | Deterministic and public, but it sees only arguments, targets injection, and has no idea to take. |
| LLM-judge guards / PolicyGuard (g4) | CUT | Not deterministic. The TGR baseline in "Our guard" already shows the LLM-judge contrast. |
| Microsoft AGT (app) | KEEP (3 lines, as is) | An industry reader will ask about the industry toolkit. Already short. |
| Policy layer 2612.05202 (app) | CUT | Not known if its checks are code or model calls. Code is withheld. |
| ActGov (app) | CUT | Injection guard with an LLM step at run time and no code. NOMOS covers rule-set checks. |
| TIOL (app) | CUT | Two workshop abstracts. Most details are not known. |
| ABC (app) | CUT | Detects, does not prevent. In live runs an LLM judge supplied the facts. |
| PolicyGuide (app) | CUT | The gate is advisory and uses 7 to 12 verifier calls per task. |

## Notes
1. Page count, measured on main.pdf: the scope runs from mid page 7 to the top of page 13, about 5.6 pages. These votes leave about 2 pages. With 6 fewer references the total lands near 10. If it lands above, tighten Soteria to APPENDIX next. Reaching 9 needs cuts in the part already read.
2. The Answer needs no change. LeanGuard and NOMOS stay in the main body. All three fixed ideas stay: commitment match (LedgerAgent), rule audit (NOMOS), provenance tags (CaMeL + FIDES).
3. The sentence "This may not be practical for a company with many policies that change often" repeats in almost every entry. Say it once in each section intro and delete the rest. This saves about 8 lines and much of the tiring feel.
4. Fix the intros after the moves: G3 becomes three methods, G4 becomes CaMeL and FIDES only. Update fig_map: drop RLVM from G2, Solver-aided from G3, Progent from G4.
5. The appendix then holds RLVM, Solver-aided, Progent and AGT. Each has one reason it is there and at most one idea line.
