# Result: stand-in runs 1, 2 and 2b (airline, retail)

Category: Problems. Related: [fake answers](prob-fake-answers.md), [prompt drift](prob-prompt-checker-drift.md), [stand-in driver](sub-standin-driver.md), [formula decision](dec-formula-language.md).

A Sonnet 5.5 subagent played the extraction model (tagger and Stage 1) on the real airline and retail policies. No API cost. Run folders (uncommitted): `predicate_correctness/output/v5_standin/`, `v5_standin_run2/`, `v5_standin_run2b/`. Notes: `rule_building/study/5a` to `5d`. All numbers dated 2026-12-18.

## Run 1 (code at c276ad6)
- Tags (5a): 14 airline and 16 retail tools; 13 and 15 agree with v4's table. The one disagreement: `transfer_to_human_agents`, v4 not a write, stand-in write with unknown effect. Dangerous direction (write tagged read): 0.
- Build (5a): airline 28 rules, 36 facts, 18 stubs, all "Dict is not allowed". Retail 52 rules, 28 facts, 2 stubs (a helper dropped for the literal 1000000000000, cap 10**6). Every airline write action ended always-blocked.
- E2e (5b, 14 conversations, 173 actions): 15 blocks, 14 of them stubs only, 0 from a working rule. Agreement with v4: 159 of 173.
- Causes: [prompt gap](prob-prompt-checker-drift.md) and the helper cap, both then changed ([formula decision](dec-formula-language.md)).

## Run 2 (code at cbd4385)
- Build (5c): airline 30 rules, 27 facts, 0 stubs, 0 drops. Retail 60 rules, 30 facts, 9 stubs, one cause: `derived_from` versus `args['k']`. Stub rate 32.1% failed the 10% gate. Airline questions fell 11 to 5 mostly by merging; one real loss: no rule on transfer to a human agent.
- E2e (5d): 28 blocks (airline 2, retail 26); agreement 146 of 173. By source: 8 stubs only, 1 real rule on a real DB value, 19 real rules decided by a fake answer. See [fake answers](prob-fake-answers.md).
- One probable true catch: airline conversation 5/0 action 11, baggage count rule C3.r5, which v4 allowed (a guess: the DB was checked, v4's judge was not).

## Run 2b (working tree, 2026-12-18, pending)
- Folder `output/v5_standin_run2b/`. Its retail `summary.json` read on 2026-12-18 still lists 9 stubs of the `derived_from` kind. A recompile after the `derived_from` change (log D1) stops at STALE C6, because an earlier answer changed the O. It needs a fresh stand-in answer for C6. No result yet.

## Other numbers
- Suite after the formula work: 46 modules, 1245 tests, 0 failures (log formula-change check). Proof gates light: PASS, G1 rows equal to baseline.
