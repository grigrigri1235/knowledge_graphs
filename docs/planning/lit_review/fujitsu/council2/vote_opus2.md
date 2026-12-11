# Vote: opus2

| entry | vote | reason |
|---|---|---|
| RLVM (s_g2) | APPENDIX (3 lines) | Code gates before writes, same as Agent-C/AgentSpec but cruder. Four hand gates on 50 airline tasks. Keep one line for the per-gate false-block table idea (40 of 42 baggage fires were false). |
| Soteria (s_g2) | SHORTEN (1/3 page) | Deterministic, public code, three benchmarks. Its new lesson is plan checking (Dafny/Z3) plus a repair hint on block. Cut the spec-audit detail to one line. |
| s_g3 intro | SHORTEN (2 lines) | Drop the hybrid/no-LLM sorting sentence. Each entry says it. |
| LedgerAgent | SHORTEN (1/2 page) | Carries commitment match. Keep mechanism and idea. Merge the cost/turn/hand-rule lines into two sentences. |
| NOMOS | SHORTEN (1/2 page) | Carries rule audit and reads consent from user turns. Keep "8 of 14 airline rules inoperable". Drop the licence/artifact detail to one clause. |
| LeanGuard | SHORTEN (1/2 page) | Strongest formal guarantee plus consent tied to exact call. Answer and s_ours cite it. Cut the toolchain, benign-success and per-benchmark lines. |
| Solver-aided | APPENDIX (2-3 lines) | An LLM sets every fact, so it is our baseline with Z3. Not really deterministic and one domain. Move its "only if read as if" audit idea into the NOMOS idea. |
| s_g4 intro | SHORTEN (2 lines) | Keep "different threat, we take mechanisms not rules". |
| CaMeL + FIDES | SHORTEN (1/2 page) | Carries provenance tags, and the injection test on the yes/no questions is a real idea. Drop most utility/token numbers. Keep one figure per paper. |
| Progent | APPENDIX (2 lines) | Argument-only rules against injection. Cannot see database or user. Teaches nothing CaMeL/Agent-C do not. |
| LLM-judge guards / PolicyGuard | APPENDIX (3 lines) | Not deterministic by its own definition. Useful only as the contrast class. One appendix paragraph is enough. |
| AGT (Microsoft) | KEEP (appendix, as is) | Industry toolkit Fujitsu will know and may ask about. Already short. |
| Lee 2612.05202 | CUT | Determinism not known, code withheld. Move the false-allow/false-deny idea to the per-gate table idea if wanted. |
| ActGov | CUT | Injection guard, poor transfer, no code. Adds nothing beyond NOMOS/Progent. |
| TIOL | CUT | Two abstracts only. Most facts not known. |
| ABC | CUT | Detects, does not prevent. An LLM supplies the facts. Perfect score holds by construction. |
| PolicyGuide | CUT | Advisory gate that lets a repeat write pass. Uses verifier LLM calls. Not deterministic governance. |

## Notes
1. Page math: s_g2 tail about 2 pages to 0.5, s_g3 about 3.5 to 1.75, s_g4 about 2.5 to 0.75, appendix about 1.5 to 0.75. Saves about 5 pages. Rough estimate, not measured on the PDF.
2. Constraints met: commitment match = LedgerAgent (and LeanGuard), rule audit = NOMOS, provenance tags = CaMeL/FIDES. LeanGuard and NOMOS stay in the body, so the Answer needs no change.
3. Biggest repeat across entries: "This may not be practical for a company with many policies that change often". It appears in almost every entry. Say it once in the intro of each section, then drop it per entry.
4. The "Ours" paragraphs restate our guard each time. Cut each to two lines: what they beat us on, what we beat them on.
5. Appendix: if RLVM, Solver-aided, Progent and PolicyGuard move there, keep each to 2-3 lines with one idea line.
