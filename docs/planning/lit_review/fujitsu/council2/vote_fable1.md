# Vote: fable1

Budget check. The scope runs from the bottom of page 7 to the middle of page 13, about 6 pages. To reach 10 pages it must fall to about 2.2 pages. So nothing gets a plain KEEP at full length.

| Entry | Vote | Reason |
|---|---|---|
| RLVM | APPENDIX (2 lines) | Four hand-written gates on one benchmark, no method for a new domain. Symbolic Guardrails already teaches "code checks what code can see". Keep one line for the per-gate table idea. |
| Soteria | SHORTEN (1/5 page) | Really deterministic, public code, three benchmarks. It is the only entry that verifies a plan before the run. Keep: how it works in 4 sentences, "no spec reads a user message", the repair-hint idea. Drop cost and confidence-interval detail. |
| LedgerAgent | SHORTEN (1/3 page) | Carries commitment match. Zero LLM calls in the check. Keep the commitment mechanism, "the agent decides approval", and the idea. Drop cue words, line counts, token notes. |
| NOMOS | SHORTEN (1/3 page) | Carries rule audit, and the Answer cites it. Keep the four build-time checks, the "8 of 14 rules inoperable" number, single-use consent and its false blocks. Drop licence and compiler detail. |
| LeanGuard | SHORTEN (1/3 page) | Closest rival on consent, cited in the Answer and in Our guard. Keep: LLM sets consent outside the proved part, approval tied to exact call and database revision, the theorem's scope, the block-reason idea. Drop compile times and the stricter-rules detail. |
| Solver-aided | APPENDIX (3 lines) | An LLM sets every fact, so it is not deterministic governance. It has the same shape as our baseline. Move its "only if read as if" audit line into the NOMOS idea paragraph. |
| CaMeL + FIDES | SHORTEN (1/3 page) | Different threat, but the only home of provenance tags. Keep CaMeL as the lead. Cut FIDES to two sentences. Keep the trust-model mismatch and one utility number each. Cut the injection-test idea to one sentence. |
| Progent | APPENDIX (2 lines) | Argument-only allow/deny overlaps the Cedar entry. It has no idea to take. Injection is not this reader's question. |
| LLM-judge guards (PolicyGuard) | APPENDIX (2 lines) | Not deterministic by its own description. Drop the section heading. Keep one line as the contrast case, next to Solver-aided. |
| Microsoft AGT | KEEP (as is, 5 lines) | A shipping industry product. Fujitsu likely knows it and would miss it. |
| Policy layer (2612.05202) | CUT | Whether it is deterministic is not known. Code is withheld. The false-allow/false-deny idea fits in one line elsewhere if wanted. |
| ActGov | CUT | Injection guard, LLM extracts features at run time, no code. CaMeL already covers injection. |
| TIOL | CUT | Two workshop abstracts. Most details are not known. |
| ABC | CUT | Detects, does not prevent. Its facts came from an LLM judge. |
| PolicyGuide | CUT | The gate is advisory and a repeated write passes. So it does not govern. |

## Notes
1. Page sum after the votes: Soteria 0.2, LedgerAgent, NOMOS, LeanGuard and CaMeL 0.33 each, section intros 0.1, appendix (RLVM, Solver-aided, Progent, PolicyGuard, AGT) 0.45. Total about 2.1 pages, down from about 6. The document lands near 10 pages. The bibliography also loses five items.
2. Fixed ideas all stay in the main body: commitment match in LedgerAgent (and LeanGuard), rule audit in NOMOS, provenance tags in CaMeL. LeanGuard and NOMOS stay in place, so the Answer's cites need no change. "One broad LLM call" is still backed by TGR in Our guard.
3. Biggest cut inside kept entries: the sentence "This may not be practical for a company with many policies that change often" repeats in almost every entry. Say it once in each section intro. Also merge "Ours" into two sentences per entry.
4. Knock-on edits: the group 3 intro says "these four methods" and names Solver-aided. The group 4 intro names Progent. Figure fig_map lists RLVM, Solver-aided and Progent. The appendix intro should say "not clearly deterministic, or a narrower case of a main entry".
5. With RLVM gone, group 2 has three entries and group 4 has one. Group 4 could become a single section "Provenance and injection" of 1/3 page.
