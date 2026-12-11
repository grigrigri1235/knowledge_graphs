# Council 3: reasons behind each ranking

Final order and points: see tally.md.

---

## rank_fable1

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

---

## rank_fable2

# Ranking by fable2

Rule used: value for our guard and paper per unit of effort, plus how convincing it is to the partner.

1. **Idea 3, Report latency (FORGE).** Our report says latency is not measured. It is a few hours of timing code. The partner will ask for it, and our few tiny calls should look good against the judge.
2. **Idea 7, Rule audit (Cedar paper, NOMOS).** We inherit 98 rules and never checked them. The rules are small (82 of 98 have one fact), so a one-time code check is cheap. It also gives the partner findings about their own rules.
3. **Idea 4, Record-only mode (Symbolic Guardrails).** It is a flag: log the verdict and do not block. It lets the partner trial the guard at no risk. It also gives us false-block counts for free.
4. **Idea 13, Commitment match (LedgerAgent).** It closes a real hole: today a yes counts for any call, not for the change the user saw. We already have the listing text and the DB replay. It needs no new model call. Effort is medium.
5. **Idea 2, Rule labels (ToolGuard).** We already split facts into 40 code and 26 question. Moving the label to rules is a small table. It shows in plain counts why a code-only guard is not enough.
6. **Idea 15, Injection test (CaMeL/FIDES).** It is one small experiment. It tests the claim that a checked quote makes our questions hard to steer. A pass is a strong line in the paper. A fail is worth knowing early.
7. **Idea 12, Name the breaking argument (Soteria).** We do this partly already. Finishing it is small work. It likely cuts repeat blocks, but the gain is not measured yet.
8. **Idea 1, Fact code from tool schema (ToolGuard).** It attacks our main porting weakness, the per-domain rewrite of fact code. The value is high. But the effort is large, and it covers only the call-argument and DB facts.
9. **Idea 9, Questions as plug-in classifier (Microsoft).** It is a good adoption story: engines like Microsoft's lack meaning facts, and we supply them. As a paper claim it is cheap. As working code it needs an adapter and tests, with no benchmark gain.
10. **Idea 11, Finish-time hook (AgentSpec).** It covers a class no before-write check can catch. But it needs a new "what was promised" question. Our harm measure counts unexpected writes, so the gain would not show in our numbers.
11. **Idea 8, Rule priority (Microsoft).** Most rules have one fact and all are block rules, so collisions are likely rare. Do the audit first. Add priority only if the audit finds clashes.
12. **Idea 10, Before predicates (Agent-C).** It is a tidy-up of about ten order facts. Behaviour does not change. It helps porting a little and the paper not at all.
13. **Idea 14, Provenance tags (CaMeL/FIDES).** It aims at a different threat, prompt injection. We already have a narrow form ("user typed the email themselves"). Tagging every write argument is medium effort with no rule that uses the tags yet.
14. **Idea 5, Fixed question to the user (Symbolic Guardrails).** It saves a call that already costs almost nothing. It changes what the user sees. The simulated user may not answer in the fixed form, so success could drop.
15. **Idea 6, Cedar engine + our questions (Cedar/AWS).** It replaces decision code that already works and matches the baseline truth table. The effort is the largest on the list. The result is the same verdicts on a different engine.

---

## rank_opus1

# Rank, opus1

1. **3 Report latency.** Our own gap list says latency is not measured. One timing run fills it, and partners ask about it first.
2. **7 Rule audit.** We inherit every TGR rule error unaudited. A one-time code pass over 98 small rules is cheap and can find real bugs to report.
3. **12 Name the breaking argument.** A small change to block messages. It should help the agent recover and cut repeat blocks.
4. **4 Record-only mode.** A flag that skips the block. It gives the partner a no-risk way to trial the guard on live traffic.
5. **15 Injection test.** A small experiment that tests whether the quote check holds under planted text. A pass or a fail is both worth reporting.
6. **2 Rule labels.** Labelling 98 rules once is cheap. The counts back our "meaning facts need a question" claim with numbers.
7. **13 Commitment match.** Targets the harm we measure: writes that differ from what the user agreed to. Medium effort, because effects must be recomputed.
8. **9 Questions as plug-in classifier.** Mostly framing work. It shows the partner our questions can reuse their existing engine.
9. **1 Fact code from tool schema.** Attacks the per-domain rewrite cost, a real weakness. But generation plus tests is a large build.
10. **11 Finish-time hook.** Catches a new failure class (promised but not done). It needs new facts and a new hook point, so medium effort for unclear gain.
11. **8 Rule priority.** Our verdict blocks if any rule fails, so collisions rarely need an order. Low value here.
12. **10 Before predicates.** A clean refactor of 9 to 10 log facts. It changes no results.
13. **5 Fixed question to the user.** It saves a call that already costs fractions of a cent. It also changes the conversation, which can hurt success.
14. **14 Provenance tags.** Large plumbing work for an injection threat model that is not our main claim.
15. **6 Cedar engine + our questions.** A big build that replaces code facts we already have. It adds little to cost or accuracy.

---

## rank_opus2

# Council 3 ranking: opus2

1. **3 Report latency**: Cheap to measure. It closes a gap we admit ("latency not measured"). Partners ask for it first.
2. **7 Rule audit**: Our rules are inherited and never checked. A one-time code check fixes a real weakness at a moderate cost.
3. **4 Record-only mode**: A small switch in the code. It gives the partner a no-risk way to trial the guard on live traffic.
4. **2 Rule labels**: Cheap to do. The counts show how much of the work code can do and where the LLM questions are still needed.
5. **15 Injection test**: A small experiment. It tests whether a quote-checked yes/no question resists planted text. Security reviewers will ask about this.
6. **12 Name the breaking argument**: A small change to the block message. It likely helps the agent fix the call on its next try and makes logs easier to read.
7. **9 Questions as plug-in classifier**: Mostly framing, so low effort. It positions our questions as a part that fits other engines, which suits the partner.
8. **1 Fact code from tool schema**: It goes after our main cost, the per-domain fact work. But it needs real engineering and the tests are hard to trust.
9. **11 Finish-time hook**: It catches a real failure type (steps promised but never done). The catch is that it needs new facts, and we check before each write, not at the end of the conversation.
10. **13 Commitment match**: It could cut harm. But it means storing what the user saw and recomputing effects, which is heavy work.
11. **10 Before predicates**: A tidy refactor of the tool-log facts. It adds little the partner can see.
12. **8 Rule priority**: Most rules (82/98) use one fact and collisions are rare, so there is little to gain.
13. **5 Fixed question to the user**: It changes the conversation and adds friction for the user. It saves only cheap calls, since ours already cost little.
14. **14 Provenance tags**: High effort to track sources through the tools. It is weakly tied to customer-service policy rules.
15. **6 Cedar engine + our questions**: A big rebuild of the decision code. Our rules already run as exact code, so the gain is small.

---

## rank_sonnet1

# Rank by sonnet1

1. Idea 3, Report latency. Our method says latency is "not measured". Cheap to fix, and a partner asks for it first.
2. Idea 7, Rule audit. Rules are inherited and never audited. One code pass answers the biggest trust gap.
3. Idea 2, Rule labels. Mostly counting. It backs our code-vs-meaning split with numbers.
4. Idea 4, Record-only mode. Small change. It gives the partner a safe way to trial the guard.
5. Idea 12, Name the breaking argument. Tiny change to block messages. It helps the agent fix the call.
6. Idea 9, Plug-in classifier. Mostly a positioning statement. It shows how we fit into other engines.
7. Idea 8, Rule priority. Small. It helps only if the audit finds collisions.
8. Idea 15, Injection test. A cheap test with a security story. Our guard may not be a target, so it is less central.
9. Idea 1, Fact code from schema. Useful, but it needs real work on 66 facts. Our code is hand-written and already replay-checked.
10. Idea 11, Finish-time hook. New mechanism. It helps only for promised-but-skipped steps.
11. Idea 5, Fixed question to the user. Saves little. Our questions are already cheap.
12. Idea 10, Before predicates. A restyle of facts we already have. Little new value.
13. Idea 6, Cedar engine plus our questions. Large build. It copies what we already do in code.
14. Idea 13, Commitment match. Large new design with a different threat model.
15. Idea 14, Provenance tags. Needs data-flow tracking we do not have. Highest effort, least fit.
