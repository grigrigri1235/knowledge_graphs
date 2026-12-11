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
