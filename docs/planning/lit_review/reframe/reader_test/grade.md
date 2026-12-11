# Grade: reader test of "Ideas to take"

S = Sonnet, H = Haiku. "Fact N" = today_claims.md item.

Global issue: the list gives no catches. It says the entry gives them, but most entries do not. So readers wrote "none" or used costs of the source system (LedgerAgent's 4,000 lines, AgentSpec's recall). Fix: end each bullet with one "Catch:" sentence from the key.

| # | Idea | Verdict | Missing or misleading | Key wrong? |
|---|------|---------|-----------------------|------------|
| 1 | Latency | PASS | Catch missing | Yes, fact 4 |
| 2 | Rule audit | REVISE | Says "code", cites a solver; method guessed | Unclear, fact 5 |
| 3 | Record-only | PASS | Harm during trial only guessed | Yes, fact 6 |
| 4 | Labels | PASS | Mixed-kind rules not covered | No |
| 5 | Name argument | PASS | none | Yes, fact 7 |
| 6 | Injection test | REVISE | "Flip" undefined; path of tool text to the question unsaid | No |
| 7 | Plug-in | PASS | Catch only in Section 3 | No |
| 8 | Commitment | REVISE | User-facing step unsaid; LedgerAgent costs read as ours | Partly, fact 9 |
| 9 | Generate code | PASS | H guessed tests are hand-written | Yes, fact 10 |
| 10 | Finish hook | REVISE | Report or block unsaid; promise detection unsaid | Yes, fact 11 |
| 11 | Priority | REVISE | Today's clash behavior and who sets priorities unsaid | Not checked |
| 12 | Before | PASS | "Right before" and ID match guessed | No |
| 13 | Fixed question | PASS | Non-YES reply handling guessed | Yes, fact 3 |
| 14 | Provenance | REVISE | Tag failure, tag setting, "not full defense" missing | No |
| 15 | Cedar | REVISE | "Our own code" clashes with "same rules as TGR"; gain unsaid | Yes, fact 2 |

## Fixes

1. "Today we do not report latency, though logs hold seconds per check." Catch: may look slow next to no-LLM guards.
2. "Code or a solver would check them once." Catch: finds these three faults only, not wrong meaning. Today: "we have not checked inherited rules for clashes, dead rules or only-if errors."
3. "Today our guard blocks a rule-breaking write, except under two escapes (cap override, transfer)." Catch: while on, it prevents nothing.
4. Catch: changes no decision. Say what a two-kind rule gets.
5. "Today a block message names the missing detail and a fix, but not always the argument."
6. "The question reads selected messages, which can include tool output. A flip is no turning to yes; we report the flip rate. It measures the risk, not removes it."
7. Catch: each fact needs its own question; not compared with a plain LLM classifier.
8. "The agent shows the change in a fixed message the user answers; code checks the match. Today the question checks the reply against the proposal text, not recomputed effects."
9. "Today agents and scripts write code facts per domain." Add: the LLM writes the tests too.
10. "Today we check before writes, some lookups and some replies, never at the end." Add: an LLM question finds the promise; the end check only reports.
11. State today's clash behavior (check TGR code). Catch: someone must set priorities.
12. "A is any earlier call, same IDs." Catch: tool log only, not what the user said.
13. "Today a meaning fact needs an LLM question unless code settles it first." Add: other replies fall back to the question.
14. "Code sets tags by matching values to messages; a rule can block on a tag." Catch: not a full injection defense.
15. "Today all rules run in TGR's decision code, unchanged." Add the gain. Catch: every meaning fact must first become a flag.
