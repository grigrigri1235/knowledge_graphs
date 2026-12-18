# Subsystem: stand-in driver

Category: Subsystems. Related: [file backend](sub-file-backend.md), [tagger](sub-tagger.md), [stand-in results](res-standin-runs.md), [pipeline stages](method-pipeline-stages.md).

- Path: commit cbd4385, repo code_projects, branch v5-extract: `predicate_correctness/scripts/v5_standin.py`. Tests: `tests/test_v5_standin.py`. First built in c276ad6 (log W5-prep).
- Purpose, 2026-12-18: run Stage 0 (tagger, FileBackend in `DIR/tagger`), Stage 1 (FileBackend in `DIR/stage1`) and Stage 2 (into `DIR/compiled`) in the order of `v5_smoke.py`, then write `DIR/summary.json` and `DIR/O0.json`.
- A missing answer prints `PENDING <abs request file>` and exits 3. A stale answer prints `STALE ...` on stderr and exits 4. A validator problem exits 1. Rerun is idempotent. A Sonnet 5.5 subagent plays the extraction model: it reads the request file and writes the answer file. This is "by instruction only": the subagent has full tools.
- Added 2026-12-18 (log B4, commit cbd4385): `stub_rate` (stubbed items over added items and subtypes, percent) and `rules_reaching_stub` in summary and output. Exit 5 and the line `STUB RATE x% above limit y%` when above `--max-stub-rate` (default 10). Compiled files are still written, `failed` is true in summary.
- Stage 1 status "incomplete" (lost sentences) still compiles and is reported, not hidden.
- Companion, measurement only: `measure/compare_tags.py` reads v4's tool table to compare tags. No pipeline code imports it.
- Standing rule: the real gpt-5.3-codex run is not part of this and needs a separate OK ([approval preference](pref-approval-paid-runs.md)).
