# Decision: no v4 domain data on the v5 path

Category: Decisions. Related: [tagger decision](dec-tagger-effect.md), [live DB](sub-live-db.md), [stage 0](sub-stage0.md), [arm v5](sub-arm-v5.md), [problem: fake answers](prob-fake-answers.md).

- On 2026-12-18 (session 2), the user decided: no hand-made per-domain v4 file may be read anywhere on the v5 path. Example: `data/tool_table.json`. v4 defaults stay unchanged for v4 callers (source: `rule_building/decisions.md`, "User decisions 2026-12-18 (session 2)").
- The audit, 2026-12-18 at commit 27540c7: study `rule_building/study/0b_v4_deps.md` lists 19 dependencies (D1 to D19). Examples: the arm validated facts with v4's rule set (D1), `State` read the v4 kinds table (D2), `Tracker` read the v4 tool table (D3), block messages and block memory read v4 tables.
- The fix, built 2026-12-18 and in commit a3e01fb: every reader got an optional parameter that takes the value from O. `None` keeps the v4 table. Build logs 2-B1 (state), 2-B2 (block message and memory), 2-B3 (arm), 2-B5 (questions base file), `decisions.md`.
- The proof, 2026-12-18 (build log 2-B6, commit a3e01fb): `tests/test_v5_no_v4_deps.py` runs a made-up domain (`tests/fixtures/v5_nodeps`, a library) from Stage 0 through the arm with every v4 reader patched to raise, and any open of a file under `data/` or the tau-bench envs fails. It found no library bug. One allowed probe: `arms.py` offline loads the env package by name and falls back to an empty database.
- Left as v4-only reads, logged 2026-12-18 (build log 2-B6): the v4 defaults inside `state.py`, `block_memory.py`, `questions.py`, plus `runner/run.py` and `runner/common.py`, which know only retail and airline. A made-up domain cannot go through `cmd_run`. v5 domains run through `scripts/v5_e2e.py`.
- Why a made-up domain: airline and retail share names with the v4 files, so they cannot show the absence of the dependency.
