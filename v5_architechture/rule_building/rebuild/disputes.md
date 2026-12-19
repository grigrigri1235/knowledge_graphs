# Disputes (shared)

Merged 2026-12-19, Session C

Details are in each group file (`p2/gN/disputes.md`). Ruling "test wrong" means the code stays.
"applied in": a commit if one was found in `git log`; "not verified" means the commit was not found.

| id | group | module | test(s) | ruling | applied in | source file |
|---|---|---|---|---|---|---|
| D-splitter-1 | G1 | splitter | test_SPL_52 | test wrong | not verified | p2/g1/disputes.md |
| D-ontology-1 | G1 | ontology | test_ONT_190 | test wrong | not verified | p2/g1/disputes.md |
| D-S1-1 | G1 | stage1 | S1-62/63/64 exception ctors | test wrong | a804c61 | p2/g1/disputes.md |
| D-draft_checks-1 | G1 | draft_checks | test_FT_42 | test wrong | 0cd423a | p2/g1/disputes.md |
| D-draft_checks-2 | G1 | draft_checks | test_CK_7 | test wrong | 0cd423a | p2/g1/disputes.md |
| D-G2-1 | G2 | build | test_BLD_36 | test wrong (+ contract fix) | not verified | p2/g2/disputes.md |
| D-G2-2 | G2 | build | fake `O.save` (g2_build_fakes) | test wrong (+ contract fix) | not verified | p2/g2/disputes.md |
| D-G2-3 | G2 | build | BLD_100/101/109 | test wrong | not verified | p2/g2/disputes.md |
| D-G2-F1 | G2 | formula | test_formula_424 | test wrong | not verified | p2/g2/disputes.md |
| STG2-facts | G2 | stage2 | STG2_3/4/5/30/47 | test wrong | not verified | p2/g2/disputes.md |
| STG2-146 | G2 | stage2 | test_STG2_146 | test wrong | not verified | p2/g2/disputes.md |
| STG2-208 | G2 | stage2 | test_STG2_208 | test wrong | not verified | p2/g2/disputes.md |
| D-HELPERS-73 | G2 | helpers | test_HELPERS_73 | test wrong | not verified | p2/g2/disputes.md |
| D-FORMULA-429a | G2 | formula | 429a | test wrong | dropped in G2 (lead) | p2/g2/disputes.md |
| D-G2-X1 | G2 | build | BLD_22/58/59/121 env root | test wrong | 7e88edf | p2/g2/disputes.md |
| D-G2-X2 | G2 | build | BLD_59 answer shape | test wrong | 7e88edf | p2/g2/disputes.md |
| D-G2-X3 | G2 | build | BLD_121 smoke fixture | test wrong (setup) | NOT applied | p2/g2/disputes.md |
| FE-049 | G3 | fact_eval | test_fe_049 | test wrong | not verified | p2/g3/disputes.md |
| RP-050/070/071 | G3 | replay | test_rp_050/070/071 | test wrong | dcfcd6a | p2/g3/disputes.md |
| RP-097/101 | G3 | replay | test_rp_097/101 | test wrong | 98f07d0 | p2/g3/disputes.md |
| GD-015 | G3 | guard | test_gd_015 | test wrong (+ builder flag, 5333ba4) | 98f07d0 | p2/g3/disputes.md |

Counts: G1 5, G2 12, G3 4 (21 rows grouped as listed; RP-050/070/071 and RP-097/101 are one row each).
Rulings: test wrong 21, code wrong 0, spec unclear 0.

## Open

- D-G2-X3: ruled, not applied. Needs new fixture dir `tests/fixtures/v5_smoke/airline/` (tags.json for 14 tools plus chunk drafts). Lead to assign.
- Contract fixes owed to Session C merge: D-G2-1 (build CLI `--tags` row), D-G2-2 (build "Calls used" / Files `O.json`).
- "not verified" rows: no commit found by message in `git log`; check the tests carry the ruled change.
