# Style lens: how claims are made

## What the style is
Every factual sentence is a short flat claim with a source digit after it. The digit is a marker, not a hedge: `\src{1}` paper states, `2` results show, `3` docs state, `4` released code shows, `5` our inference. The footer on every page explains them.

Examples:
- "The matchers alone are about 2,700 lines of C++ per domain\src{4}."
- "The gain in task success is not significant\src{2}."
- "The user must answer in a fixed format, which real customers do not do\src{5}."

Gaps are named flat: "The hours are not reported." "No public code is known." "Its latency is not measured." "So what its end-to-end run actually did is not known."

Weaknesses are stated about the others and about ourselves in the same tone. The "Limits" paragraph says "No person audited them. So our guard inherits every error in TGR's rules." Each entry's "Ours" block concedes: "FORGE is stronger in several places."

Numbers are given bare, with a plain gloss: "pass^1 (the share of tasks solved on one try) rose from 74.7% to 81.5%".

## (a) Preserve
1. The source digit. It is the honest core. Digit 5 is the only place inference is allowed, and it is always visible.
2. Named gaps ("not reported", "not measured", "not known"). They show what was checked.
3. Concessions to rivals ("stronger on determinism", "zero LLM calls").
4. Own limits with no softening.
5. Bare numbers with a one-clause gloss.
6. Hedges only where the evidence is weak: "may not carry over\src{5}", "likely tuned".

## (b) What hurts
1. Template claims. "The major weakness is hand work fitted to one benchmark." appears for FORGE and Symbolic Guardrails with near-identical follow-ups. "This may not be practical for a company with many policies that change often\src{5}" appears in 3.2, 3.3 and the opening of section 5 (said once for a whole section, then again as a per-method line). Repetition makes the digit 5 read as a reflex, not a judgment. The reader cannot tell which instance was thought through.
2. Digit saturation. Section 3 has about 63 markers in 2,150 words. Some sit on every sentence of a run ("...\src{1}. ...\src{1}. ...\src{1}."). When everything is marked, nothing stands out. One marker per paragraph-claim works when a run shares a source.
3. Evidence and inference sit as separate, unlinked sentences. "The evaluation uses one benchmark...\src{1}. So the results may not carry over\src{5}." The "So" is good. But elsewhere the inference is dropped bare ("This is a big bottleneck.") with no marker and no reason. That is unmarked opinion in a document that otherwise marks everything.
4. Strong words with no number: "major weakness", "big bottleneck", "unreliable". They break the flat-tone rule. "The generated code is unreliable" is followed by the number that earns it, which is the right order. "This is a big bottleneck" has none.
5. Numbers without a comparison. "about 100 such checks", "about 2,300 lines" give size, not meaning. The reader needs "versus what" or "so what".
6. Gaps stated but not weighed. "The hours are not reported." is true. It does not say whether that blocks the conclusion.
7. Some claims blend digits across a sentence: "It adds user turns and tokens, so it is an agent design\src{2,5}". The reader cannot see which half is fact and which is inference.

## The line between honest and template
Honest: the claim is specific to the source, the number is given, the marker matches the evidence, and the "So" shows the step. Example: "The library rejects a rule that needs the dialogue, and the paper repo marks such rules as skipped\src{3,4}. The paper text says chat history is an input. So what its end-to-end run actually did is not known."

Template: the same sentence frame is reused across entries, with the same inference tag, whether or not it fits.

## Rules for an editor
1. Keep the five digits and the footer. Do not add hedge words on top of a digit. Digit 5 already says "inference".
2. Say a repeated caveat once. Put "hand-written rules may not scale to a company with many changing policies\src{5}" in section 3 intro. In entries, say only what is specific: "Before: 'This may not be practical for a company with many policies that change often\src{5}.' After: 'Hand work of this size (about 2,300 lines for one domain\src{4}) is the part least likely to scale\src{5}.'"
3. Vary the weakness lead. Before: "The major weakness is hand work fitted to one benchmark." After: "FORGE needs people to write both the rules and the keyword matchers for each domain\src{1}."
4. Mark once per run. Before: "One author wrote all the checks by hand\src{1}. For airline the rewritten tool code is about 2,300 lines\src{4}. The hours are not reported\src{1}." After: "One author wrote all the checks by hand, about 2,300 lines for airline, and the hours are not reported\src{1,4}."
5. Every inference gets a marker and a "because". Before: "This is a big bottleneck." After: "So adding a domain means weeks of work, likely\src{5}, since hours are not reported." Or drop it.
6. Replace strong adjectives with the fact that earns them. Before: "The major weakness is the conversation." After: "Dialogue facts are set by word lists, such as 'rush' or 'asap' for urgency\src{1}, and their accuracy is never measured\src{1}."
7. Give each number a comparison. Before: "The airline tool holds about 100 such checks\src{4}." After: "The airline tool holds about 100 such checks\src{4}, all written by hand."
8. Join evidence to inference with "So" or "The catch is", on the same line. Do not leave inference as a separate marker-only sentence.
9. After a named gap, say what it blocks. Before: "The hours are not reported." After: "The hours are not reported, so the cost of adding a domain is not known."
10. Never merge digits unless both halves are visible: split "\src{2,5}" into fact then "So" then inference.
