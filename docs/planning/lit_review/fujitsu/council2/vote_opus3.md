# Vote: opus3

| Entry | Vote | Reason |
|---|---|---|
| RLVM (s_g2) | APPENDIX (3 lines) | Four hand gates on one 50-task benchmark. Deterministic, but teaches nothing Agent-C/AgentSpec don't. Keep only the per-gate fire/false-block table idea. |
| Soteria (s_g2) | SHORTEN (1/3 page) | Only entry with plan verification, a deterministic monitor, repair hints and public code on tau2. Fujitsu would miss it. Drop the cost and CI lines. |
| LedgerAgent (s_g3) | SHORTEN (1/2 page) | Carries commitment match. Zero-LLM check. Cut the repeated "not practical" line and the cue-word detail to one sentence. |
| NOMOS (s_g3) | SHORTEN (1/2 page) | Carries rule audit. Cited in Answer. Keep the build-time checks and the "8 of 14 airline rules inoperable" number. Drop licence detail and single-use/LedgerAgent cross-link. |
| LeanGuard (s_g3) | SHORTEN (1/3 page) | Cited in Answer (LLM consent outside the checked part). Formal guarantee is the one point a reader expects. Drop the Lean compile time, tau2-vs-tau note, and the block-taxonomy idea. |
| Solver-aided (s_g3) | APPENDIX (2 lines) | Same shape as our baseline with Z3. One domain, tuned on the test set. Fold its "only if read as if" idea into the NOMOS rule-audit idea. |
| CaMeL + FIDES (s_g4) | SHORTEN (1/2 page) | Carries provenance tags. Weakness block is the longest in the doc. Keep: threat mismatch, no multi-turn, one utility-drop number each. Keep the injection-test idea as 2 lines. |
| Progent (s_g4) | APPENDIX (2 lines) | Injection guard over arguments only. Teaches nothing CaMeL/FIDES and AgentSpec don't. |
| LLM-judge guards / PolicyGuard (s_g4) | APPENDIX (3 lines) | Not deterministic, so off the reader's question. Keep as one contrast entry in the appendix. Answer's "one broad LLM call" still has a home there. |
| Microsoft AGT (appx) | KEEP | Industry tool Fujitsu will know. Already 4 lines. |
| General policy layer 2612.05202 (appx) | SHORTEN (2 lines) | Determinism not known. Keep only the false-allow/false-deny rate idea. |
| ActGov (appx) | CUT | Injection guard, no code, overlaps Progent and NOMOS. |
| TIOL (appx) | CUT | Two workshop abstracts. Nothing to discuss. |
| ABC (appx) | CUT | Detects, does not prevent. Facts come from an LLM judge. Perfect score holds by construction. |
| PolicyGuide (appx) | CUT | Gate is advisory and a repeated write passes. Not a deterministic gate. |

## Notes
1. Estimate: in-scope text goes from about 7 pages to about 2.7. That lands the doc near 9.5 pages.
2. Fixed constraints hold: commitment match = LedgerAgent, rule audit = NOMOS, provenance tags = CaMeL/FIDES. LeanGuard and NOMOS stay in the main body, so the Answer needs no change.
3. If Solver-aided moves, rewrite the s_g3 intro ("these four methods", "LeanGuard and Solver-aided are hybrids").
4. If Progent and PolicyGuard move, s_g4 becomes one entry. Consider merging it into s_g3 as a final subsection.
5. Repeated boilerplate ("may not be practical for a company with many policies...", "hours not reported") appears in nearly every entry. Say it once in the section intro and drop it per entry.
