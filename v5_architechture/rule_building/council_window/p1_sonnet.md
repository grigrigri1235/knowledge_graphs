# Sonnet, phase 1 (revised for generality)

## Audit of the first draft
- Leaf flattening: general. Any tool call is JSON. Kept.
- Normal forms (money, dates, times): tuned to booking-style domains. Replaced by normalizers chosen from the arg's JSON-schema type/format (integer, number, string, date, date-time, enum, array). Unknown type: casefold exact match. Adding a domain adds no code.
- Score 0.6: a magic number tuned on how τ-bench chats look. Removed.
- "must" subset picked per rule: too tied to booking ideas. Replaced by a per-tool tagging, done once offline.
- back=k: arbitrary. Replaced by a fixed rule.

## Rule (runs in code)
Offline, once per tool, from the tool schema plus its description (no traces needed): an LLM tags each arg path as `content` (a value a person would need to read or say to agree to the action: amounts, names, items, times, targets) or `plumbing` (internal handles the person never sees: payment handle, session token, ids copied from tool output). Default if untagged: `content`.

At run time:
1. Flatten the pending call's args to leaves. A = leaves tagged `content`. If A is empty, use all leaves.
2. Normalize each leaf by its schema type. Numbers compare as numbers. Dates and times are parsed by a generic parser and tested in several surface forms. Strings: casefold, strip punctuation. Arrays: each item is its own leaf.
3. A message is a carrier if every leaf in A occurs in it. All, not a share. A changed value then breaks the match, which is what keeps stale approvals out.
4. Scan back from now over user and agent messages. Take the latest carrier. An agent carrier must have a later user message. A user carrier is always allowed (the user said the details, the agent acted).
5. Window = carrier to now, plus the one user message just before the carrier (reasons and goals are usually said just before a proposal). This is fixed for all predicates.
6. No carrier: the last agent message and the last 2 user turns.

## Which parts are not automatic
- The content/plumbing tag is an LLM guess per tool. It is cheap, checkable by a human in one pass, and used for all rules of that tool.
- Predicates need no per-rule search config. The rule extractor only writes the question.

## Failure modes
- Paraphrase ("your 5pm flight", "the blue one"): no carrier, fallback fires, the check may say "no", guard blocks, agent re-asks. Safe, annoying.
- Over-tagging `plumbing` as `content`: nothing matches, constant fallback. Safe, annoying.
- Under-tagging (a key value tagged `plumbing`): a carrier can match on partial details, so an old approval for a different value is credited. Unsafe. Mitigation: the yes/no question includes the exact pending args, so the judge sees the mismatch.
- Drift (agent proposes A, user says yes, agent calls B): B's leaves are not all in the proposal. No carrier. Block.
- A long list arg: all items must appear in one message. Strict, so more fallbacks.

## Main uncertainty
How often real agents in other domains (code, ops, finance, calendar) state the argument values verbatim before acting. If often paraphrased, the fallback dominates and the search adds little. Measure the carrier-found rate on traces from a second domain before trusting it. Not tested.
