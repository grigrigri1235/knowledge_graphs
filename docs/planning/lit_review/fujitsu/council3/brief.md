# Council round 3: rank the ideas to take (vote alone)

Context: /home/azureuser/code_projects/docs/planning/lit_review/fujitsu/main.tex and its s_*.tex files (a review for an industry partner, Fujitsu). Our guard: ../00_our_method.md (a cheap policy guard for customer-service agents; code facts plus tiny yes/no LLM questions with a checked quote; rules inherited from a baseline, not audited).

Rank ALL 15 ideas below from best (1) to worst (15). "Best" = most value for our guard and paper per unit of effort, and most convincing to the partner. No ties.

1. Fact code from tool schema (ToolGuard): generate the fact code from the tool schema, with tests.
2. Rule labels (ToolGuard): label each rule as a code, meaning or history rule, and report counts.
3. Report latency (FORGE): measure and report the guard's latency per check.
4. Record-only mode (Symbolic Guardrails): log would-be violations without blocking, so a partner can trial the guard.
5. Fixed question to the user (Symbolic Guardrails): ask the user a fixed question when we can, to save an LLM call.
6. Cedar engine + our questions (Cedar/AWS): a Cedar-like engine for exact fields, our questions for rules it cannot translate.
7. Rule audit (Cedar paper, NOMOS): check our inherited rules once with code for clashes, dead rules, and "only if" read as "if".
8. Rule priority (Microsoft): give each rule a priority so collisions have a clear order.
9. Questions as plug-in classifier (Microsoft): offer our checked yes/no questions as a plug-in classifier for engines like Microsoft's.
10. Before predicates (Agent-C): write tool-log order facts as one general Before form.
11. Finish-time hook (AgentSpec): catch steps promised but never done.
12. Name the breaking argument (Soteria): in every block message.
13. Commitment match (LedgerAgent): store what the user was shown; run the call only if it and its recomputed effects match.
14. Provenance tags (CaMeL/FIDES): tag each write argument by source.
15. Injection test (CaMeL/FIDES): plant text in a tool output and see if a yes/no question flips.

Output: write council3/rank_<your_name>.md with a numbered list 1..15 (idea number and short name) and one short reason per idea. Edit no other file. Return the ranked list of idea numbers only, e.g. "13,7,9,...".
