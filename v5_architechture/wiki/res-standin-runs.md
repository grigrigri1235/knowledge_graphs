# Result: stand-in runs 1, 2, 2b and 2c (airline, retail)

Category: Problems. Related: [silent rule loss](prob-silent-rule-loss.md), [fake answers](prob-fake-answers.md), [prompt drift](prob-prompt-checker-drift.md), [stand-in driver](sub-standin-driver.md), [formula decision](dec-formula-language.md).

A Sonnet 5.5 subagent played the extraction model (tagger and Stage 1) on the real airline and retail policies. No API cost. Run folders (untracked in git, 2026-12-18): `predicate_correctness/output/v5_standin/`, `v5_standin_run2/`, `v5_standin_run2b/`, `v5_standin_run2c/`. Notes: `rule_building/study/5a` to `5e`. Run 1 is code at c276ad6, run 2 at cbd4385, runs 2b and 2c at 8e2bd1a or the working tree. All numbers dated 2026-12-18.

## Run 1 (code at c276ad6)
- Tags (5a): 14 airline and 16 retail tools; 13 and 15 agree with v4's table. The one disagreement: `transfer_to_human_agents`, v4 not a write, stand-in write with unknown effect. Dangerous direction (write tagged read): 0.
- Build (5a): airline 28 rules, 36 facts, 18 stubs, all "Dict is not allowed". Retail 52 rules, 28 facts, 2 stubs (a helper dropped for the literal 1000000000000, cap 10**6). Every airline write action ended always-blocked.
- E2e (5b, 14 conversations, 173 actions): 15 blocks, 14 of them stubs only, 0 from a working rule. Agreement with v4: 159 of 173.
- Causes: [prompt gap](prob-prompt-checker-drift.md) and the helper cap, both then changed ([formula decision](dec-formula-language.md)).

## Run 2 (code at cbd4385)
- Build (5c): airline 30 rules, 27 facts, 0 stubs, 0 drops. Retail 60 rules, 30 facts, 9 stubs, one cause: `derived_from` versus `args['k']`. Stub rate 32.1% failed the 10% gate. Airline questions fell 11 to 5 mostly by merging; one real loss: no rule on transfer to a human agent.
- E2e (5d): 28 blocks (airline 2, retail 26); agreement 146 of 173. By source: 8 stubs only, 1 real rule on a real DB value, 19 real rules decided by a fake answer. See [fake answers](prob-fake-answers.md).
- One probable true catch: airline conversation 5/0 action 11, baggage count rule C3.r5, which v4 allowed (a guess: the DB was checked, v4's judge was not).

## Run 2b (working tree, 2026-12-18): the D1 regression
- Folder `output/v5_standin_run2b/`. Log D1 made `derived_from` computed by code, and included call-argument items of every tool with the same argument name. The rule check then dropped 9 retail rules ("uses <othertool>__<arg> ... but the action is ..."). A dropped rule lets the action through, so this failed open. See [silent rule loss](prob-silent-rule-loss.md).
- The recompile of retail then stopped at STALE C6, because an earlier answer changed the O. This SUPERSEDES "pending" in the earlier version of this section: run 2b is a failed build, not an open result.
- Fix D2 (build log D2, [formula decision](dec-formula-language.md)): `args['k']` is checked against the rule's own action, not mapped to every tool.

## Run 2c (working tree, 2026-12-18; code after D2, notes `study/5e_standin_run2c_e2e.md`)
- Folder `output/v5_standin_run2c/`. Airline is a copy of run 2 recompiled; retail is a copy of run 2 recompiled without new answers.
- Build: airline 30 rules, 27 facts, 5 questions, 3 helpers, 0 drops, 0 stubs. Retail 60 rules, 30 facts, 12 questions, 0 drops, 0 stubs. The 9 run 2 stubs are gone.
- E2e (14 conversations, 173 actions): 20 blocks (airline 2, retail 18), agreement with v4 150 of 173 (87%). Run 1 had 159 (92%), run 2 had 146 (84%).
- Blocks by source: 0 from stubs, 19 from a real rule decided by a fake answer, 1 real rule on DB facts only. See [fake answers](prob-fake-answers.md).
- v4-only blocks (3): airline 5/0 #12 transfer (no rule for the tool), and two retail v4 reminder rules that v5 now allows once the stubs are gone.
- Real catch, C3.r5 (checked by hand, 2026-12-18): airline 5/0 #11, reservation FQ8APE. The user is gold, the cabin in the DB is still basic economy, 1 passenger. Policy S24 gives gold 2 free bags per basic economy passenger. The call sets 3 bags and 0 non-free, but the right count is 1 non-free ($50). Helper `free_bags_per_passenger('gold','basic_economy')` returns 2 and matches S22 to S24 in all nine cells. The agent assumed an upgrade to economy had worked. The DB did not show it. v4 allowed the call; why is not checked.
- Caveat: the block rests on the stored state. If the cabin change had taken effect, 0 would be right. The dataset's ground-truth final DB was not checked.
- The earlier line in run 2 "a guess: the DB was checked, v4's judge was not" is now backed by this check for the rule and the facts, not for v4's reason.
- Suite and gates (D-check): 46 modules, 1253 tests, 0 failures; proof gates light PASS, G1 rows equal to baseline; smoke fixtures airline 5/7/3/1/0, retail 6/7/2/0/0; e2e compile smoke 11 blocks, all 5 criteria PASS.
- No paid runs this session (user, end of session 2).

## Other numbers
- Suite after the formula work (cbd4385 era): 46 modules, 1245 tests, 0 failures (log formula-change check). Proof gates light: PASS, G1 rows equal to baseline.
