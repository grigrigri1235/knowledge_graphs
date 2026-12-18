# Problem: the gates catch over-blocking, not lost or never-written rules

Category: Problems. Related: [stand-in results](res-standin-runs.md), [drop policy](dec-drop-policy.md), [formula decision](dec-formula-language.md), [stand-in driver](sub-standin-driver.md), [review gaps](prob-review-gaps.md).

Sources: `rule_building/decisions.md` (build logs D1, D2, G4), `study/5c_standin_run2_build.md`, `study/5d_standin_run2_e2e.md`, `study/5e_standin_run2c_e2e.md`. Dated 2026-12-18. Code in commit 8e2bd1a (repo code_projects, branch v5-extract); G4 is working tree, 2026-12-18.

## The point
A missing rule lets the action through. The checks built so far look for rules that block too much: the stub-rate gate, the e2e block counts. A rule that is dropped, or never written, produces no block and no signal. So these losses are silent.

## Cases seen
1. Run 2b, retail (D1 regression). 9 rules were dropped by the rule check after `derived_from` changed. The summary showed fewer rules, with no gate failing. Fail open, caused by code, not by the model. Fixed by D2, see [formula decision](dec-formula-language.md).
2. Airline run 2: no rule on `transfer_to_human_agents`. Run 1 had it (question `request_outside_agent_scope`, policy S8). Run 2 merged questions and lost it. v4 blocked airline 5/0 #12, v5 allowed. The cause is the stand-in's drafting, not a bug (5c). Retail has the rule (C1.r20).
3. Uncited sentences. A sentence that no kept rule cites is a possible gap, or a sentence with no rule in it (run 1 S25 is a price statement). Until G4, nobody listed them.
4. O gap: retail variants have no `product` field. The stubs `modify_items_same_product` and `exchange_items_same_product` could not be written as code. Not checked here whether the O or the tool output must supply it. Logged as an O gap, not a rule fault.

## What G4 does
`summary.json` now lists `dropped_rules` and `uncited_sentences` per chunk ([stand-in driver](sub-standin-driver.md)). Run 2c: both domains have no dropped rules.
Not built: a gate that fails the run on a dropped rule. The coordinator proposed it and the user has not decided. As of 2026-12-18 a dropped rule is reported, not blocked.

## Open for next session (user, 2026-12-18)
1. Should a dropped rule fail the stand-in run. Coordinator: yes.
2. A narrow fail-open review of the code after 9365db7, before any paid run. Coordinator: yes.
3. Report on stand-in results now, or after the paid run.

- Source note (coordinator, 2026-12-18): the claim "O has no product field on retail variants" comes from the run-2b stand-in's own report (it could not write same-product checks S36/S37, S46/S47). Not verified against O0.json.
