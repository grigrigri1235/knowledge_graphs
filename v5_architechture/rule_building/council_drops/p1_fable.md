# P1 Fable: failed draft parts

## Q1. Three classes, not two

| Class | Checks | Action |
|---|---|---|
| Warn, keep | `second` shorter / differs from ask; `ask` ends in "?"; empty definition text; bad sentence ids (V2) | log, keep (strip bad ids) |
| Code default, keep | bad `on_unclear` -> block; bad `speaker` -> either; skip / skip_value mismatch -> skip null; bad, repeated, too many or mixed-tool `key_args` -> `[]`; `no_rule_reason` next to rules -> null; "name already in O" -> drop the added copy, references use the O item | fixed in code, logged. Not a loop. |
| Structural | bad or clashing names, value_type, expressions, unsafe helper, subtype test, cycles, empty yes_forms / no / default, unknown or non-boolean condition name, unparseable condition, unknown action, exception link, argument binding | see Q2 |

The "shorter" check sits in two places: `ontology.py:772` and `stage2_facts.py:353`. Relax both. Otherwise the failure only moves to Stage 2.

## Q2. Fail closed per name, writes only

Dropping is wrong for a normal rule. It removes a block and nothing at run time shows it. A summary list protects nothing, because no person reads it.

- Failed item or subtype that a rule names: replace it with a stub boolean item that always raises `UseBlockingValue(kind="unbuilt")`. The rule stays. The rule table already holds the blocking value per rule, so polarity is handled. `x or y` still passes through `y`.
- Unknown condition name: same stub. Unparseable condition: the condition becomes one stub.
- Exception rules: drop, as now. Exceptions fold in as `parent OR (...)`, so a drop already fails closed.
- Unknown action: drop. Nothing to bind to.
- Read tools and `respond`: drop the rule, do not stub. A stub there can stop the agent from reading or answering at all. O's tool kind decides this, so it stays general.

Success cost: a stubbed write rule may block that action on every call. This is visible in the block counters. A lost rule is not visible anywhere.

No second model call. It breaks "one paid call per chunk" and the no-loop decision.

## Chunk drops, the bigger hole

A whole-chunk drop loses rules that no list can name. Make it fail the run: summary status `incomplete`, and Stage 2 refuses unless `--allow-incomplete`.

## Q3. To code

1. `prune`: three classes above. Stubs replace the cascade for write rules.
2. Summary: `stubbed_rules`, `dropped_rules` (id, action, sentences), `warnings`.
3. Status `incomplete` on any chunk drop.

Not checked: how often structural failures happen. The real backend was never called.
