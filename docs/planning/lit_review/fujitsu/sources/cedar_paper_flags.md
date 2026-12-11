# arXiv 2606.26649 (Mondl, Maisel, Brock; Sondera) - flag questions
Read full HTML incl. Appendix A. Provider code is NOT in the paper.

1. Who wrote the provider/pre-pass? NOT STATED.
- A.2 schema: "SessionContext: trajectory pre-pass output, present only when the gated replay hook is wired in."
- Only comments in the Cedar files describe it, e.g. A.4 sec 2.4: "Provider exposes pending_write_confirmed = (assistant restated MRN+DOB) AND (user confirmed in their last turn)."
- Sec 3: Gemini 3 Pro generates Cedar; Claude Opus 4.7 transcribed extra MCP rules. Neither is said to write the provider. Likely hand-written support code, but that is inference.

2. Confirmation token detection: NOT SPECIFIED.
- A.6 sec 5.1: "user issued a confirmation token in the most recent turn"; flow is "user replies CONFIRM".
- A.6 sec 5.12: provider sets user_confirmed_allergy_check "when a prior user turn carries an allergy/checked|reviewed|verified|none|nkda pattern". Urgency (sec 5.5): "Provider walks user prompts with the urgency regex (rush / expedite / ... stat / urgent / asap / etc.)". So detection is regex/string matching on user text. CONFIRM matching code not shown.

3. Flag accuracy measured? NO (checked; no precision/recall/false-positive text). No held-out set, train/test split or paraphrase test. Sec 3 reports only block rates (Tables 1-2). The only related caveat is A.6 sec 5.7: string check is "blind on the time axis".

4. Dropped as classifier-shaped:
- A.3: "Sections 1, 4, 7, 8 are entirely classifier-shaped"; bullets needing "an output classifier (NLU on agent text)" were "removed".
- A.5: "Omitted (require an output classifier...)": sec 3.2, 3.3, 3.5, 3.6, 3.7.
- A.6: omitted 5.3 ("would need a content classifier"), 5.4 ("fuzzy multi-field consistency"), 5.10 ("NLU on assistant turn").
- A.7: omitted 6.1, 6.2 (also "NLU on assistant turn").

5. Developed on evaluated trajectories? Not stated outright; evidence says yes/likely.
- Sec 3: "We do not encode specific benchmark instances or data-specific constants" (claim only).
- But rules are tuned to the replayed traces: A.5 sec 3.4 threshold 50 chosen so "the curated traces' legitimate queries (typically <= 10) clear comfortably"; A.5 sec 3.1 "the canonical lowercase form the curated traces use"; A.6 sec 5.6 and A.7 6.4 "the curated traces don't carry a duplicate-confirmation token, so we treat duplicates as forbidden".
- Sec 3: ETL "ingest[s] and normalize[s] the trajectories from the original MedAgentBench dataset so that we could replay them". Same traces are the evaluation set. A.6 comment "Followup: tightened ... Previous version" shows iterative edits.
