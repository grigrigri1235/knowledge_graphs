# P2 Fable: votes and joint rule

## Votes

1. **Field faults get a code default: yes.** Opus calls them structural, so one bad `on_unclear` would stub the fact and block the action. A default (`block`, `either`, skip null, `key_args` `[]`, reuse the O name) keeps the fact working and invents no policy.
2. **Stub mechanism: Opus's `broken` flag.** The flag is data in O, so Stage 2 and reports can see it, and no fake expression or reserved helper name is needed. Under the hood the evaluator raises `UseBlockingValue(kind="broken")` for it, which is the path that already exists. Not checked: that this path gives the right value when the broken name sits inside another item's expression.
3. **Read and respond rules: I change my vote. Stub them too.** Splitting by tool kind is our choice, not the rule writer's. The user said rules may cover any tool. A stub only blocks where that one fact decides. Not known: what the agent does when `respond` is blocked every time. Check this in the smoke test.
4. **Refusing does conflict. I withdraw it.** With no person, nobody passes `--allow-incomplete`, so the pipeline just stops. Keep the mark, drop the refusal. A chunk drop cannot fail closed, because the lost actions are not known.

## Joint rule

| Failure | Action |
|---|---|
| Wording (`second`, "?", empty definition, sentence ids) | warn, keep. Relax `ontology.py:772` and `stage2_facts.py:353`. |
| Field fault | fixed code default, logged |
| Broken item or subtype named by a rule | keep the name in O with `broken: true`. It always takes its blocking value. Any tool kind. |
| Broken rule (action, condition, binding) | drop, list |
| Broken exception rule | drop. The parent stays, so this fails closed. |
| Whole chunk | drop. Status `incomplete`. Its sentences get disposition `lost`. The run goes on. |

No second model call. summary.json lists stubbed facts, dropped rules and lost sentences.
