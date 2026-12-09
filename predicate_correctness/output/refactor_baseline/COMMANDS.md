# P0.1 baseline commands (VM, 2026-12-07, branch refactor/v4-deepening @ 971008a)
All from `/home/azureuser/code_projects/predicate_correctness`, env `PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1`,
python `~/venvs/tau-bench/bin/python -B`. 0 LLM calls, no network. Helper scripts live in this folder (untracked).
Outputs of this baseline: `g1_*`, `g1b_*`, `g2_*`, `g4_*`, `tests/`, `G1_HASHES.txt`.

## G3 tests (23 modules, 722 tests, 0 skips, ~90 s at 4 parallel)
`output/refactor_baseline/run_tests_4.sh <outdir>`  = v4/scripts/v4_run_tests_parallel.sh with `-P 4`, logs in <outdir>
(the repo script is hard-wired to `-P 8` and writes to output/logs/). Modules: v4/tests/test_v4_*.py, v3/tests/test_v3_*.py,
plus v3/tests/test_no_gold_import.py. Per module: `python -B -m unittest -v <module>`. Gate: every `summary.txt` line `exit 0`,
sum of "Ran N" = 722 (falls only for deleted tests), no "skipped=" in any log.

## G1 offline dev check (5 backends, ~50-90 s each at --workers 4)
`python -B -m v4.scoring.v4_offline_eval --backend standin --workers 4 --out-dir D`
`... --backend saved ...` | `... --backend count --policy yes ...` | `... --backend fake --policy yes ...` | `... --backend fake --policy unclear ...`
Wrapper: `output/refactor_baseline/g1.sh standin RUN` / `g1.sh saved RUN` / `g1.sh count yes RUN` / `g1.sh fake yes RUN` / `g1.sh fake unclear RUN`
(out dir `output/refactor_baseline/g1_<backend>[_<policy>]_<RUN>/`). Compare `offline_*_rows.jsonl`.
NOTE raw `rows_sha256` is stable for standin and saved only. For count/fake the asks[].cached flag races between shard
processes. Gate on `python -B norm_rows_hash.py rows.jsonl` (see G1_HASHES.txt): drops asks[].cached, and (until P1.1 removes the
freeze) v3.v4.frozen + v3.v4.manifest_sha256.
`saved` and `count` read `output/eval_v4/questions_answers_v4.jsonl` (+ read-only v3 store): that file must stay byte-identical (sha256 a945fecaf...).

## G1b message check
`python -B output/refactor_baseline/g1b_wrapper.py <outdir> --all`  (wrapper sets M.OUT_MD / M.OUT_JSON to <outdir>; the CLI itself
has no out-dir and would overwrite output/eval_v4/message_check_v4.md). Wrapper: `output/refactor_baseline/g1b.sh RUN` (~90 s).
Compare `v4_message_check_details.json` ignoring the `"when"` and `"seconds"` lines (identical otherwise); the .md differs only in the timestamp
and in "wrote ..." paths. Without --all the output equals the Oct 24 file except paths and file hashes.

## G2 online metrics + recompute + report
`output/refactor_baseline/g2.sh RUN` (~4 min) -> `g2_<RUN>/`. For each step in B1v4(run 101513Z) B2v4 B3v4 Hv4:
`python -B -m v4.scoring.v4_online_metrics run --run-dir output/eval_v4/<S>/<run> [--baseline output/eval_v3/B2/B2_20261023T155537Z_c842d895 | .../B3/B3_20261023T190740Z_9bf882c0] --out g2/<S>_metrics.json --out-md g2/<S>_metrics.md`
`python -B -m v4.tests.audit_v4_online_recompute --run-dir <run> --out g2/<S>_recompute.json`
`python -B -m v4.scoring.v4_online_metrics compare-points --metrics ... --recompute ... --out g2/<S>_points.json`
`python -B -m v4.scoring.v4_report --metrics B2 --metrics B3 --metrics H --recompute B2v4=.. --recompute B3v4=.. --recompute Hv4=.. --out-dir g2/report --overwrite`
Gate: `cmp` all *.json (identical, no timestamps in them); report .md differs only in the "Made <time> UTC" line and the input paths.
(--out must be under output/, report --out-dir under the repo; real docs/reports/ is never touched.)

## G4 dry runs
`G4_DIR=output/refactor_baseline/g4_RUN output/refactor_baseline/g4_dry_all.sh` = v4/scripts/v4_dry_all.sh with only PRE (log dir) moved to $G4_DIR.
Sandbox out root is always output/eval_v4/dryrun/dry_all_<stamp> (empty, rmdir'd after); no live run dir is written.
Normalise before diff: `sed -E 's/[0-9]{8}T[0-9]{6}Z/STAMP/g'`. Expected summary: B1v4 4, B2v4 594 (4 shards), B3v4 188, Hv4 594, PASS.
