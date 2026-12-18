# P1 — Opus: what to search for (revised for generality)

Everything below is built from the tool schema and the trajectory data. Nothing is hand-written per domain.

## Offline, once per write tool (the extraction LLM reads the schema)
- **Argument roles.** Each argument gets one label:
  - *target*: which object the call acts on.
  - *delta*: what the call changes or creates.
  - *background*: context the call needs but does not change.
- **Predicate anchor.** Each predicate gets one of two anchors: *latest* or *earliest* (see step 6).
- **Fallback.** If the labels are missing or wrong, the runtime falls back to step 2 (rarity), which needs no labels.

## Runtime (code only)
1. **Leaves.** Flatten the pending call's args into leaf values. Each list item and nested field is one leaf. Booleans and empty values are dropped.
2. **Weights.** Delta leaves weigh most. Each weight is then scaled by rarity: a value seen in many earlier messages and tool outputs counts little. So common values like "economy", "yes" or a default currency fade away by themselves. This also covers tools with no labels.
3. **Aliases from tool outputs.** Tool outputs are cut from the window, but code can still read them. For each leaf, find the JSON object in any tool output that contains the leaf. Its short sibling values become aliases. An opaque id then matches if all of its aliases appear (for example, item 1234 gets "blue" and "M"). This works on any JSON tool output.
4. **Normalize by type.** The type comes from the schema type, format or pattern, or is guessed from the value's shape:
   - numbers: strip currency marks and separators, and 50.0 becomes 50
   - dates and times: parse to one canonical form with a generic date parser
   - strings: casefold, trim spaces and punctuation
   - long opaque strings: also match a distinctive fragment of ≥4 chars, only if it is unique in the conversation

   None of this is per domain.
5. **Score and floor.** Score = matched weight / total weight. The search floor is the last executed write with the same *target* value, so one approval covers one execution.
6. **Carrier.** A carrier must score ≥ θ, match at least one delta leaf, and have a user message at or after it. Agent and user messages both count. If the carrier is a user message, start one agent message earlier.
   - *latest* anchor (consent-type predicates): the latest carrier.
   - *earliest* anchor (reason- or provenance-type predicates): the earliest carrier after the floor, plus one more user turn back.
7. **No match.** Use the last 2 user turns. The LLM then likely says "no", so the call is blocked and the agent asks again. That is safe.

## Sub-questions in short
1. **Which args:** delta leaves, weighted by rarity, with target labels used for the floor.
2. **How much:** a weighted share ≥ θ, plus at least one delta leaf. θ is one global setting tuned on held-out runs, not per domain. 0.5 is only a starting guess.
3. **How to match:** normal forms by type, plus aliases from tool outputs. Free paraphrase with no data behind it stays a gap. It fails safe, toward the fallback.
4. **User as carrier:** yes, padded back by one agent message.
5. **Per-predicate:** one search engine. Only the anchor differs, and the extraction LLM picks it offline.
6. **Failure modes:**
   - A missed match makes the window too small, so the call is blocked. Safe.
   - **Unsafe:** a partial match on an older offer when the latest offer was paraphrased. The window then starts too early and may hold an old "yes". The latest-wins rule and the delta-leaf rule reduce this.
   - **Unsafe:** wrong role labels can break the floor, for example if no target is labeled.

## Main uncertainty
Not known: how often agents restate the delta in words that neither aliases nor normal forms catch. Also not known: whether one θ works across domains. Both need tests on more than one test bed (τ-bench plus at least one non-booking tool domain).
