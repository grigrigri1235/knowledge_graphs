# Re-baseline note (2026-12-07)

> Paths in this file are as of 2026-10 (before the 2026-12 reorg: `base/`, `v3/`, `v4/`, `from_shieldagent/`). Old to new: `docs/planning/reorg_2026_12/findings/H_move_map.md`, `I_rename_map.md`.


Owner's decision: "I don't want to deal with freezing; we build from here and redo stuff."
The restructured tree (base/, v3/, v4/) on this VM is the new baseline. Pins broken by the restructure were
re-pinned to current content. No tracker, guard or scoring logic was changed.
Proof table, hunk by hunk: `refreeze_evidence.md` (same folder).
The last commit whose files match the original freezes is **9b87983**.

## Headline pins: old -> new

| pin | old | new |
|---|---|---|
| v3 guard sha (`test_v4_guard.py` V3_GUARD_SHA256, V3_PINNED) | 3afdc3a5c0ab... | 9c79d9b8d237... |
| eval v2 manifest (`v3/state_tracker/frozen.py` MANIFEST_SHA256, done in e148e32) | 5c85c90ca5f2... | dd54d0a699f0... |
| v4 freeze manifest `output/eval_v4/v4_freeze.json` | 9b2733dbf9b3... | 4644286b6bf5... (was 7cc891b3854b... before the follow-up fixes) |
| v3 runner (`test_v4_run_online.py`, V3_PINNED) | 0daab01d99c4... | 27a22cc4a481... |
| v3 soft stop (`test_v4_run_online.py`, V3_PINNED) | f83a04b44c56... | 233e69814b74... |

Old v4 manifests are kept as `v4_freeze.json.superseded_20261207T140234Z` and `..._20261207T141942Z`
(gitignored, local only).
The v4 freeze now lists 206 files (was 204): the same files in the new layout, plus the new `v3/guard/__init__.py` and
`v4/guard/__init__.py`, which the split created (`base/guard/__init__.py` is a rename, not new). `output/eval_v4/freeze_list.txt` was mapped to the new paths.
Pre-registration: `preregistration_v4.md` differed from its frozen bytes by one line (099fdb7 changed the path
root from `/home/azureuser/code_projects/` to the old PC home path). That line is reverted; the file is
byte-identical to the original again, so the freeze pins it at the original **59b2dc20...**, not 027db5cb....

## Pins that did NOT move

- `preregistration_v4.md`: back at 59b2dc20... (see above).
- `output/eval_v3/online_tasks.json` 5f7b9b71... and `b3_tasks.json` 0394a99a... (pre-registered). Their
  `written_by` text in `run_online_v3.py` / `run_online_v4.py` is back to the old `guard/run_online_v3.py ...`
  form, so both files rebuild byte-identical.
- `output/eval_v3/v3_freeze.md` (06eed629..., kept as history, not edited),
  rule tables, `facts_v3_*.json`, `questions_v3.json`.

## Re-pinned (27 v3 files in V3_PINNED)

Every v3 file that still exists: the move, import lines, sys.path depth and path text changed, nothing else.
The old sha and its record stay in each pin's provenance text. Details: `refreeze_evidence.md`, last section.

## Dropped expectations

- 34 V3_PINNED entries for files deleted in f0f7a24 (checked: deleted, not moved). These are 19 v3 tests,
  3 audits, 9 scoring scripts and the 3 `*.pre_b3` backups.
- `v3/tests/test_v3_b3.py` in B3_BUILD_OTHER, the `.pre_b3` freeze-copy check, and its 2 planted tests.

## Non-mechanical changes (all in tests, none in tracker/guard/scoring logic)

- `v3/tests/test_no_gold_import.py`: e3c2dbb also bans `base/v3/v4.scoring` (stricter); 210e2e8 removed 3 asserts
  about deleted files; this round added narrow allowlists keyed by file: `v4/scoring/v4_` text in
  run_online_v4.py and soft_stop_v4.py, one history note in `base/state_tracker/README.md`, and `["silver", "gold"]`
  in `helpers_v4.py`. Self-tests show real cases are still caught.
- `v4/tests/test_v4_v3_untouched.py`: rewritten as above. It still fails if any pinned v3 file changes.
- In the v4 freeze: `test_v4_no_gold_import.py` (logic changed for the new layout, e3c2dbb) and `test_v4_report.py`
  (test_real_v3_reports removed, 210e2e8).

## File-time check (kept, narrowed)

`test_v4_v3_untouched.py` still checks that nothing under the gitignored `output/eval_v3/` and `output/eval_v2/`
is newer than 2026-10-23 21:55 UTC (their file times survived the move). Exempt, by name: the rebuilt
`output/eval_v3/manifest_eval_v2_data.sha256` and its `.pre_reorg` copy (content still pinned by MANIFEST_SHA256).
Git-tracked code is not time-checked (checkout resets file times); its content hashes are the check.

## Other changes and known gaps

- `docs/reports/tracker_v4_report.md`: the Appendix G row for the deleted `final_presentation.md` is removed (doc only).
- `v4/scoring/v4_report.py`: the default `--v3-report` / `--v3-full-report` paths point at reports deleted in e3c2dbb.
  Pass them explicitly (e.g. from a 9b87983 archive copy) to rerun. Not fixed.
- Leak-guard allowlists (accepted limits): the text check is keyed by file, so in `run_online_v4.py` and
  `soft_stop_v4.py` any string starting `v4/scoring/v4_` passes, even one naming a gold file. In `helpers_v4.py`,
  `["silver", "gold"]` passes the static check, so a contrived alias to "gold" would too. The runtime bad-open
  check still catches real opens, and v4's own `test_v4_no_gold_import` already allows `v4/scoring/v4_`.
