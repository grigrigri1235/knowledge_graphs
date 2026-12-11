# Sentence and paragraph rhythm

Counts are from the body prose of the 7 section files (about 370 sentences, source markers removed, rough split).

## What the rhythm is

- Mean sentence length is 11 words, median 11.
- 32% of sentences have 8 words or fewer. Only 4% have 20 or more.
- Almost every sentence is subject-verb-object. Few have a subordinate clause.
- "So" opens 21 sentences. "But" opens 3. "The catch" opens 1. "Otherwise" opens 0.
- Paragraphs open with the point or a bold label: "**How it works.**", "**Weakness and trade-offs.**", "**Ours.**". The "Answer" opens with "Most published guards check an agent's tool call ...".
- The "Weakness" blocks are long runs of claim-plus-source-marker lines, one per sentence.

## (a) Preserve

1. Point first. "Facts that need the conversation's meaning are their weak spot."
2. One fact per sentence when the facts are separate items. "The matchers alone are about 2,700 lines of C++ per domain. The hours are not reported." Each can be checked on its own, and each carries its own source marker.
3. Numbered steps with "First, ... Second, ..." in Symbolic Guardrails and CaMeL. Short sentences work here because the order carries the logic.
4. A short sentence as a verdict after a long one. "The catch is that other guards are stronger on other axes: ..." and "This does nothing."-style endings.
6. "So" used correctly: "So a yes counts only for the change the user actually saw."

## (b) Hurt

The line: a short sentence works when it is one fact, or a step in a fixed order. It fails when its link to the neighbor (cause, contrast, consequence, example) is left out.

1. Dropped contrast. "The LLM writes the rules and the code. But a human may review both. That is extra manual work." The "But" is there, yet "That" points at an unclear thing, and the cost is not tied to the claim.
2. Dropped cause. "The generated code is unreliable. The share of passing tests ranges from about 0.3 to 0.8". The second sentence is the evidence for the first, but nothing says so.
3. Dropped scope. "The paper text says chat history is an input. So what its end-to-end run actually did is not known." The conflict with the line before ("The library rejects a rule that needs the dialogue") is never named.
4. Runs of 4 or more sentences of 9 words or fewer, with no connector. There are 6 such runs. Worst: the "How it works" block of ToolGuard and the "Ours" block of FORGE ("It makes no LLM call. It checks in under a millisecond. It has a formal guarantee model. It was tested on ... Its code is public.").
5. The "Ours" paragraphs list rival strengths as parallel one-liners. The reader cannot tell which strengths matter for the claim.
6. Template repeats. "This may not be practical for a company with many policies that change often" appears 5 times. "The major weakness is hand work fitted to one benchmark" appears 2 times. "The hours are not reported" appears 4 times. The repeats read as filler on the second look.

## Rules for an editor

1. Merge a claim with its evidence when the second sentence only supports the first. Use "because" or a colon.
   Before: "The generated code is unreliable. The share of passing tests ranges from about 0.3 to 0.8, depending on the generator model."
   After: "The generated code is unreliable: the share of passing tests ranges from about 0.3 to 0.8, depending on the generator model."
2. Put "But" where two sentences disagree.
   Before: "The paper text says chat history is an input. So what its end-to-end run actually did is not known."
   After: "The paper text says chat history is an input. But the released code has no conversation input, so what the end-to-end run did is not known."
3. Cap runs of short sentences at 3. At the fourth, join two with "and", "so" or "but", or fold one into a clause.
   Before (FORGE Ours): "It makes no LLM call. It checks in under a millisecond. It has a formal guarantee model."
   After: "It makes no LLM call, checks in under a millisecond, and has a formal guarantee model."
4. Keep one fact per sentence only if each carries its own source marker. If two share a marker, join them.
   Before: "The tests are also small. Only airline was run, on 50 tasks with two models."
   After: "The tests are also small: only airline was run, on 50 tasks with two models."
5. Replace a vague "That" or "This" with its noun when it starts a sentence.
   Before: "That is extra manual work."
   After: "Reviewing both by hand is extra manual work."
6. Say the template caveat once, in the section opener, and link to it. Drop the 5 repeats ("may not be practical ...") and keep only entry-specific limits.
   Before (Agent-C, AgentSpec, LedgerAgent): "This may not be practical for a company with many policies that change often."
   After (section opener): "In every entry below, rules are hand-written per domain and hours are not reported."
7. Order the "Ours" paragraph by importance. Start with the one strength that decides the comparison, then join the rest with "and" or "also".
   Before: "FORGE is stronger in several places. It makes no LLM call. ..."
   After: "FORGE is stronger on cost and guarantees: it makes no LLM call, checks in under a millisecond, and has a formal guarantee model."
8. Use "Otherwise" and "The catch is" for the real exceptions, not as decoration.
   Before: "Several guards do read consent. They use keywords, a fixed confirmation reply, or the agent's own report."
   After: "Several guards do read consent. The catch is how: they use keywords, a fixed confirmation reply, or the agent's own report."
