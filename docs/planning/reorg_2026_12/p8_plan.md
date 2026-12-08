# P8: finish the reorg (remove the v3 leftovers)

Status: **draft, waiting for approval**. Findings: `findings/K_v3_leftovers.md`.

## Result we expect
No v3 code left in `tracker/`. Offline rows (G1, all 5 backends), the message check (G1b) and the metrics (G2)
**stay identical**. The only changes are labels:
- G4: the facts-file sha in the dry-run logs (mapped with a sed, as in P5).
- The offline meta file (not gated) loses its v3 store entry.

## Steps (one agent, one commit each, light gate after each step, full gate at the end)
| # | Step | Output effect |
|---|---|---|
| 1 | **Fallback fix (required first).** `_doc_of` falls back to `questions_v3.json` when the hook has no doc (Probe, standin). Point it at `questions.json`. The K6/K7 inputs are identical in both files. | none |
| 2 | Drop `V3_STORE`, `DevOnlyStore` and ChainStore's v3 half. v3 keys are `.s1`, and every live question is `.s2`. | G1 none; meta loses an entry |
| 3 | Merge the v3 classes into `QuestionsV4`, `StatsV4`, `FakeBackendV4`, `RealBackendV4` (they inherit today). Drop the v3 render path and rebuild the K4/K10/K12 fixture. Then drop the `V4` from their names. | none; tests rewritten |
| 4 | Delete `facts_v3_*.json` and `questions_v3.json`. Switch the guard test fixtures (byte copies of the v3 facts) to the v4 facts. | none on gated outputs; test counts change |
| 5 | Drop `_v4` from `ask`, `offer_kind`, `offer_amount_ok`, `user_named_airport` (their v3 twins go in step 4). | G4 facts sha (sed) |
| 6 | Remove the 13 v3-only helpers in `message_view.py`, plus `_v3tls`, `_v3_judge_meter`, `_v3_inner` and stale docstrings. | none |

Kept: K6/K7 behaviour (Q25), with the registry name `ask_first_yes` and only the Python name changing. Also kept:
names of stored data (`V3_RUN_ROOT`, `V3_BASELINE`, `V3_VERSION`, `v3_part`, row keys, arm ids).

## Decisions (recommendation in bold)
1. K6/K7: **keep the registry name `ask_first_yes` and rename only the Python function** (no change), instead of moving to the v4 helper (re-asks, changes results).
2. Drop `_v4` from the other 4 helpers: **yes** (costs one G4 sed).
3. Accept that the ungated offline meta loses its v3 store entry: **yes**.
