# Amendments log (contracts and formats)

Only the lead edits this file. Every change to contracts after freeze goes here with its reason. Pre-freeze format deviations are logged here too.

## Pre-freeze (2026-12-19, session A)
- A1 (seam decision S9): `specs/O_format.md` :59/:182 forbid a write tool with null effect fields. The contracts allow the unknown-effect form: `effect`, `target_type`, `target_arg`, `target_source` all null; partly null is a problem. Reason: spec fact F3.58 wins over the format doc (plan "Sources, in order of precedence").
- A2 (seam decision S10): `specs/O_format.md` forbids `skip_value` when `skip` is null. The contracts allow it and read it as "cleared skip". No `cleared_skip_value` key. Reason: F4.151 says the value stays on the item.
- A3 (A2-X58): F4.153 (rewrite O tool name to real name inside `events()`) is not done. Events carry `tool` (O name) and `real` (state B23). `events(tool=)` matches the O name. Same outcome, no rewrite. [1e:9]

## Post-freeze (contracts v1 frozen 2026-12-19, end of session A)
- (none yet)
