# VM migration plan (after sync e3c2dbb)

> Paths in this file are as of 2026-10 (before the 2026-12 reorg: `base/`, `v3/`, `v4/`, `from_shieldagent/`). Old to new: `docs/planning/reorg_2026_12/findings/H_move_map.md`, `I_rename_map.md`.


Written 2026-12-07. Nothing below runs before approval.

## 1. Where we are

Done already:

- Pulled `e3c2dbb` ("sync"). `main` is level with `origin/main`.
- Old uncommitted VM edits (58 files) are in `git stash@{0}`. Not popped: a dry run gave 37 conflicts.
- LaTeX (TeX Live 2023, `latexmk`) and `poppler-utils` installed with apt. Paper builds: 9 pages, no errors.
- `environment.yml`: apt block added as comments (only uncommitted change).

Scout findings (full detail in the session scratchpad: `scout_paths.md`, `scout_azure.md`, `scout_run.md`,
`scout_stash_paper.md`):

| Area | State |
|---|---|
| Model calls | Fine. All go to Azure AI Foundry, managed identity. Code untouched by the sync. |
| Compile and imports | Fine. 224 `.py` files compile; `base.*`, `v3.*`, `v4.*` imports resolve. |
| Outside dependencies | All on this VM: `~/ShieldAgent`, `~/venvs/tau-bench`, `~/opt/tau-bench-59a200c`, tau2 checkout, run data. |
| Paper | No machine paths. Figure scripts and number checks pass, 0 mismatches. |
| Tests | 17 of 23 modules pass (754 tests collected). |
| Old paths | 44 files, 65 hits of `/home/grigrigri1235`. |

Why the 6 test modules fail:

| # | Cause | Fails on the PC too? |
|---|---|---|
| C1 | Old-machine paths in about 10 scripts (test runner `cd`, interpreter in `v4_after_run.sh`) | No |
| C2 | Integrity records list the pre-restructure layout: v3 frozen hashes in `tgr_tracker_v3.py`, `v4_freeze.json` (106 missing files), eval_v2 manifest, `b3_tasks.json` `written_by` | Yes |
| C3 | Tests expect files the cleanup deleted: `v3/tests/test_v3_frozen.py`, `test_v3_b3.py`, `base.fork.run_branch`, `docs/reports/tracker_v3_*report.md` | Yes |

C2 blocks live v4 runs: the freeze check refuses.

## 2. Decisions needed

| # | Question | Recommendation |
|---|---|---|
| D1 | 11 historical docs (`preregistration_v4.md`, `overview.md`, 9 reading notes) keep old paths? | Yes, leave untouched. Rewriting falsifies history. |
| D2 | Re-freeze the integrity records (C2)? | Yes, as its own phase after the path swap, since the swap changes hashes of frozen files anyway. One re-freeze, not two. |
| D3 | Tests that expect deleted files (C3): drop the stale expectations, or restore the files? | Drop the expectations. The cleanup was deliberate. |
| D4 | Keep the "never mention Azure in the paper" rule (`check_numbers.py:308`)? | Keep. Paper stays provider-neutral; repo docs say Azure. |
| D5 | "Flex" pricing in cost estimates (`next_time.md:31,82`, `brainstorm.md:255`) | Mark as "not checked against Azure prices". Do not invent numbers. |
| D6 | Checkouts differ from the commits the docs pin (ShieldAgent `558ec39` vs `1bacdb0`; tau2 `fc0055d` vs `cc1df47`) | Out of scope. Report only. The `from_shieldagent` checksums pass. |
| D7 | Commit and push when done? One commit or one per phase? | One commit per phase, push after the last gate. |
| D8 | Drop the stash at the end? | Yes, after the final gate passes. |

## 3. Rules for every agent

- Opus 5.5, medium effort. Target under 100k tokens each.
- Touch only the files listed for the part. Parts in a phase share no files.
- No paid model call. No network.
- Never edit: the 11 historical docs, `predicate_correctness/output/`, `handbook/`.
- Report in under 200 words: files changed, checks run, anything odd.

Swap rules, in this order:

```
s#/home/grigrigri1235/knowledge_graphs#/home/azureuser/code_projects#g
s#/home/grigrigri1235/#/home/azureuser/#g
```

## 4. Phases

### Phase 0: safety (main session, 1 minute)

- 0.1 Create branch `backup/pre-vm-migration` at `e3c2dbb`.
- 0.2 Delete the untracked pycache-only folders `predicate_correctness/{guard,scoring,scripts,state_tracker,tests}`.
  First confirm each holds only `__pycache__`.

### Phase A: migration (3 agents in parallel)

**A1. Code paths.** 31 files: 17 where the path runs, 14 where it is in comments.

- Apply the swap rules.
- `v4/scoring/v4_interim.sh` `DEF_PY` and the assert at `v4/tests/test_v4_run_online.py:1821` change together.
- `v4/scoring/v4_after_run.sh:33`: point at an interpreter that exists (`~/venvs/tau-bench`).
- `base/tests/check_copies.py:119`: the `src.replace('/home/grigrigri1235/', '~/')` line.
- Check: `bash -n` on each `.sh`, compile each `.py`, each new path exists.

**A2. Living docs and Azure wording.**

- Swap rules on `docs/reports/tracker_v4_report.md` and `docs/planning/tracker_v4/code_change_map.md`.
- Report lines 1027 and 1073: `~/knowledge_graphs` → `~/code_projects`.
- `environment.yml`: add back one line: paid runs use Azure managed identity on this VM.
- `docs/planning/paper/brainstorm.md`: add decision-log row 16, "Provider = Azure AI Foundry, managed identity, on
  the VM; overrides row 7". Fix lines 255 and 260.
- `next_time.md:31,69,78-79,82` and `codebase_structure.md:57-58`: run data and venv are on this VM; Flex numbers
  per D5.
- `codebase_structure.md`: add `third_party/`, `.venv_tau3`, `docs/reports/figures/`; fix the test command.

**A3. Stale test expectations (C3).** Only if D3 = drop.

- `test_no_gold_import` and `test_v4_report`: remove expectations of the deleted files.
- Do not weaken any other check. List each removed expectation in the report.

**Gate A (main session).**

- `git grep /home/grigrigri1235` hits only the 11 historical docs.
- Tests: all C1 and C3 failures gone. Only C2 (integrity) failures remain.
- Paper number check still 0 mismatches.
- Commit "Migrate paths and docs to the Azure VM".

### Phase B: re-freeze (1 agent, after Gate A, only if D2 = yes)

Order matters; each step feeds the next.

- B1 v3 frozen hashes in `tgr_tracker_v3.py`: first prove content is unchanged apart from the move and path swap
  (`git diff -M 9b87983 HEAD` per file). Then update the hashes.
- B2 eval_v2 manifest: update paths.
- B3 `b3_tasks.json`: rebuild; confirm the task list is identical and only `written_by` differs.
- B4 `v4_freeze.json`: regenerate with the freeze tool; `v4_freeze --check` passes.
- The agent reports every file whose content changed beyond move and path swap. Any such file stops the phase.

**Gate B.** 23 of 23 test modules pass. Commit "Re-freeze after restructure and VM migration".

### Phase C: independent check (1 agent, fresh context)

- Review the full diff `e3c2dbb..HEAD` against this plan. Flag any edit outside the listed files.
- Run all tests through the fixed `v4/scripts/v4_run_tests_parallel.sh`.
- Run the free dry checks (`v4_dry_all.sh`, `v4_identity_check.sh`). No paid step.
- Rebuild the paper into a temp folder; page count 9.

**Final gate.** Push (D7). Drop the stash (D8).

## 5. Risks

| Risk | Guard |
|---|---|
| Re-freeze hides a real content change | B1 proves each file is move + path swap only, before any hash is touched |
| Swap rule hits a historical file | Agents get explicit file lists; Gate A checks the 11 docs are byte-identical |
| A test is "fixed" by weakening it | A3 lists every removed expectation; Phase C reviews them |
| Managed identity token not confirmed live | Not tested by the scouts (metadata call was denied). First paid step will show it; out of scope here |

## 6. Cost

5 agents, about 400k tokens total. $0 in model-API runs for the project.
