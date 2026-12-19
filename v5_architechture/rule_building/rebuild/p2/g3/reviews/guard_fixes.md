# guard fixes for review 1

File: `predicate_correctness/v5/guard.py` (548 lines). Tests: 143/143 pass, 0 refused paid calls. L1 (two-call state order) not touched.

| fix | change | where |
|---|---|---|
| 1b | every circuit key must be in `rule_set["action_names"]`; `action_names` not a list of str is a problem | guard.py:274-282 |
| 1a | a rule left out of its action's existing circuit is a problem. **Partial**: a rule whose action has no circuit key still loads, because GD-015's fixture needs it (disputes.md GD-015) | guard.py:283-290 |
| 2 | `_is_id`: ASCII digits only (`"²"` → problem, not ValueError) | guard.py:40-42, 212, 258 |
| 2 | `"1"` vs `"01"`: same integer → problem | guard.py:217-222 |
| 3 | `stage2.check` non-list return → problem | guard.py:178-182 |
| 4 | `_PASS_THROUGH = (PaidCallRefused, KeyboardInterrupt, SystemExit)`; every other `BaseException` (also `fact_eval._Abort`, `GeneratorExit`) → block `guard_error` in `Guard.check`, `EpisodeGuard.check`; load collects it as a problem. SystemExit passes through: lead's call | guard.py:35-37, 169-171, 183-185, 232-234, 308-310, 319-321, 521-523 |
| 5 | removed "`dir` may be compiled/ itself" layout | guard.py:163 |
| 6a | `_walk` maps only, same as `state._at_path` | guard.py:112-121 |
| 6b | `sentences`: missing or None → `[]`; any other non-list (`""`, `0`, `{}`) → problem | guard.py:238-244 |

Open for lead: GD-015 fixture (then make 1a full); SystemExit ruling; new cases GD-151..154 from review 1.
