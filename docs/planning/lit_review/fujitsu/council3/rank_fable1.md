# Ranking by fable1

Best = most value for our guard and paper per unit of effort, and most convincing to the partner.

1. **3. Report latency (FORGE).** Our report says latency is not measured. It is a timer around each check, and a partner asks for this number first.
2. **7. Rule audit (Cedar paper, NOMOS).** We inherit 98 rules and never checked them. 82 of them have one fact, so a full code check is cheap. NOMOS found 8 of 14 airline rules broken, so the risk is real.
3. **4. Record-only mode (Symbolic Guardrails).** It is a flag that logs instead of blocks. It lets the partner trial the guard with no risk to live conversations.
4. **2. Rule labels (ToolGuard).** We already know the 40 code / 26 question split per fact. Lifting it to rules is a small table, and it shows in counts how much needs the conversation.
5. **13. Commitment match (LedgerAgent).** It needs no model call. It targets our known weak spot: the listing text match that misses paraphrases. Medium effort, since the listing must be stored and effects recomputed.
6. **15. Injection test (CaMeL/FIDES).** One small experiment. Our questions read 1-2 code-picked messages and need a checked quote, so the result is likely good. Either way it is a result a partner asks about.
7. **12. Name the breaking argument (Soteria).** We do this partly already. Finishing it is small work and may cut repeat blocks. The gain is modest.
8. **9. Questions as plug-in classifier (Microsoft).** It gives the partner a way to adopt our questions without our whole guard. The cost is an interface plus a demo, and there is no benchmark number from it.
9. **1. Fact code from tool schema (ToolGuard).** It attacks our largest cost, the per-domain rewrite of code facts. But it is a large build, and only the call-argument facts come from the schema easily.
10. **11. Finish-time hook (AgentSpec).** It covers a class no before-write check can see. But our harm measure counts unexpected writes, not missing ones, so it adds work with no number to show.
11. **8. Rule priority (Microsoft).** We have no evidence yet that our rules collide. The audit (idea 7) should come first and tell us if this is needed.
12. **14. Provenance tags (CaMeL/FIDES).** Useful only against injected text. τ-bench has none, and it needs tracking of every argument source. The injection test (idea 15) should show first if there is a problem.
13. **10. Before predicates (Agent-C).** It is a tidy rewrite of about 10 tool-log facts. Behaviour does not change, so there is nothing new to report.
14. **5. Fixed question to the user (Symbolic Guardrails).** It saves a call that already costs about $0.0005 per conversation. It also adds a turn for the user and changes the benchmark conversation.
15. **6. Cedar engine + our questions (Cedar/AWS).** Our code facts already do the exact-field work. A new engine is the largest build on the list for the smallest change in results.
