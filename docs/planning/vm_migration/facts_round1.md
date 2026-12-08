# facts_round1 (read-only fact finding, 2026-12-07)

> Paths in this file are as of 2026-10 (before the 2026-12 reorg: `base/`, `v3/`, `v4/`, `from_shieldagent/`). Old to new: `docs/planning/reorg_2026_12/findings/H_move_map.md`, `I_rename_map.md`.


Repo /home/azureuser/code_projects, HEAD 210e2e8 + uncommitted edits (v3/guard/tgr_tracker_v3.py FROZEN_SHA256 re-pins,
v3/state_tracker/frozen.py MANIFEST_SHA256 dd54d0a6...). Old trees extracted with `git archive` to
scratchpad/old9b (9b87983) and scratchpad/oldefa (efa0f84 = the commit that added v4). Scripts: scratchpad/f2diag.py,
f2old.py, f2map.py, f4rebuild.py. PC = predicate_correctness/.

## F1. Leak guard v3/tests/test_no_gold_import.py

Current run (working tree): 13 tests, 2 FAIL
- test_no_gold_path_parts: {'v4/state_tracker/helpers_v4.py': ['gold']}
- test_no_gold_paths_in_text: base/state_tracker/README.md, v4/guard/run_online_v4.py, v4/guard/soft_stop_v4.py -> ['scoring/']

Old test path at 9b87983: PC/tests/test_no_gold_import.py.
- old SCAN_DIRS = ("state_tracker", "guard", "fork")  (old line 36)
- new SCAN_DIRS = ("base/state_tracker","v3/state_tracker","v4/state_tracker","base/guard","v3/guard","v4/guard","base/fork")
- GOLD_PATTERNS identical old vs new (diff empty); both contain "scoring/".
- Old SCAN_DIRS already covered state_tracker/v4/ and guard/*_v4.py (state_tracker and guard walked recursively).

Did it pass at 9b87983? NO. Ran the old test in scratchpad/old9b: 5 failures, incl. the SAME two:
- test_no_gold_path_parts: {'state_tracker/v4/helpers_v4.py': ['gold']}
- test_no_gold_paths_in_text: {'guard/run_online_v4.py': ['scoring/'], 'guard/soft_stop_v4.py': ['scoring/']}
- (+3 others from files absent in the archive/deleted by f0f7a24: test_every_v3_file_is_scanned wants
  tests/test_v3_frozen.py, runtime wants fork.run_branch and tests.test_v3_frozen.)
Also at efa0f84 (v4 first committed): 3 failures, the same two plus a runtime FileNotFound (data not in archive).
So these two failures exist since v4 was committed; never passed in git history.

Flagged lines old vs new:
- helpers_v4.py:315 identical both: `for group in (MV.eligible_for_compensation(ctx, res, ["silver", "gold"]), res):`
- soft_stop_v4.py:7,47,94,182,186,207,398,840,896: old "scoring/v4_online_interim.py" etc -> new "v4/scoring/v4_..."
  (both contain "scoring/").
- run_online_v4.py: ~30 lines (14,46,50,53,100,105,106,194,204-205,251,253 WATCHER_SCRIPT,...): old "scoring/v4_*" -> new "v4/scoring/v4_*".
- README: NEW hit only. Old line 282: "folder `predicate_correctness/scoring`. This folder never imports it" (no slash);
  new base/state_tracker/README.md:282: "folders `predicate_correctness/v3/scoring`, `v4/scoring` (before the 2026-11
  reorg: `scoring/`)" -> the literal "`scoring/`" is the hit. Introduced by the reorg (e3c2dbb).

Allowlist in the v3 test? Only one narrow allowance: allow_v3_scoring (V3_SCORING_TEXT="v3/scoring/v3_" stripped
before matching; v3.scoring.v3_* imports allowed) and ONLY for V3_EXTRA_GLOBS files outside SCAN_DIRS
(is_v3_extra). No per-file / per-line allowlist; gold_constants() flags every exact "gold" string constant, no context.

v4/tests/test_v4_no_gold_import.py (passes, 13 tests OK) handles the same cases:
- STRICT_DIRS = ("base/guard","v3/guard","v4/guard","v4/state_tracker") -> base/state_tracker/README.md is NOT scanned.
- ALLOWED_SCORING_TEXT = ("v3/scoring/v3_","v4/scoring/v4_") stripped from text for EVERY scanned file (docstring
  lines 17-19: "is not a hit anywhere (v4/guard/run_online_v4.py names v4/scoring/v4_freeze.py)").
- gold_constants() only flags "gold" in a path context (_is_path_context: slash in value, arg of a path call,
  + or / operand, assignment/dict key/keyword naming a path). A list element passed to
  MV.eligible_for_compensation is data -> not flagged (docstring lines 20-24: "v4's fact helpers ... use 'gold' as
  data (membership level ...)").

Note: v3/tests/test_no_gold_import.py is itself pinned in test_v4_v3_untouched V3_PINNED (b2193336...); current sha
98fcbb4c... (reorg-modified, mtime today 13:21).

## F2. v4/tests/test_v4_v3_untouched (working tree: 19 tests, 5 FAIL + 2 ERROR)

Inputs:
- FREEZE_MD = output/eval_v3/v3_freeze.md (gitignored via .gitignore:11 `predicate_correctness/output/eval_v3/`),
  mtime 2026-10-23 15:33:34, sha 06eed629... == FREEZE_MD_SHA256 (test_freeze_md_itself passes).
  It is a 19-row `| file | sha256 |` table in OLD layout paths: state_tracker/v3/* (12), guard/{tgr_tracker,direct_facts,
  run_online,soft_stop}_v3.py, scoring/v3_online_{metrics,interim}.py, output/eval_v3/online_tasks.json.
  Status docs: docs/planning/tracker_v4/code_change_map.md:26 "v3 is frozen (output/eval_v3/v3_freeze.md, 19 files)";
  preregistration_v4.md:65,332 cite it for the v3 guard shas. The cited record docs/planning/tracker_v3/overview.md
  no longer exists (docs/planning/ has only paper, rules_determinism, tracker_v4, vm_migration). Not marked
  "historical" anywhere found.
- V3_PINNED: 69 entries {new-layout path: (sha at v4 start, provenance)}; hashes = the old-layout bytes (verified:
  26 of them match the 9b87983 files byte-for-byte under old paths).
- V4_START = 2026-10-23 21:55:00 UTC (hard-coded; "user approved the v4 plan", progress.md). mtime check compares
  os.path.getmtime of every file in output/eval_v3, output/eval_v2 and UNCHANGED_GLOBS (minus 3 scratch dirs) against it.
- B3_BUILD_OTHER: v3/tests/test_v3_b3.py e9bcec2c..., output/eval_v3/b3_tasks.json 0394a99a...

Failures and exact causes:
1. test_table_has_19_files (FAIL): len==19 OK, but `set(B3_PATCHED) <= set(table)` False: B3_PATCHED keys are new
   paths (v3/guard/run_online_v3.py ...), table keys are old (guard/run_online_v3.py ...).
2. test_pins_agree_with_the_records (ERROR KeyError 'state_tracker/v3/__init__.py'): table old path looked up in V3_PINNED.
3. test_every_freeze_file_matches (FAIL): all 18 code rows "missing" (old paths). With an old->new path map
   (state_tracker/v3/->v3/state_tracker/, guard/->v3/guard/, scoring/->v3/scoring/; simulated in f2map.py) still 18
   problems: 15 sha mismatches (reorg rewrote imports/docstrings; tgr_tracker_v3/frozen also re-pinned today) + 3
   *.pre_b3 copies missing. Only the 3 json rows + online_tasks.json match.
4. test_b3_build_files (ERROR FileNotFound): v3/tests/test_v3_b3.py does not exist. Deleted in f0f7a24 ("Clean up the
   repo"). Original bytes still exist: `git show efa0f84:predicate_correctness/tests/test_v3_b3.py` and
   output/eval_v3/b3_prep/patched/tests/test_v3_b3.py, both sha e9bcec2c... == pin.
5. test_every_pinned_file_matches (FAIL): 61 of 69 bad: 34 missing (33 deleted in f0f7a24 incl. 3 .pre_b3, 20 v3 tests,
   3 audits, 8 scoring scripts) and 27 changed (reorg e3c2dbb, path move 099fdb7 for 5 scoring files, today's edits).
   Matching: 8 (the 4 output/eval_v3 json + v3_freeze.md + facts_v3_*.json + questions_v3.json).
6. test_no_v3_or_v2_file_newer_than_v4_start (FAIL): 31 files with mtime > V4_START (of 1315 checked):
   22 at 2026-12-07 11:56:05 (checkout on this VM); 8 touched today 13:20-13:29 (5 v3 scoring files at 13:20,
   test_no_gold_import.py 13:21, tgr_tracker_v3.py and frozen.py 13:29; git status shows only the last two as modified,
   so the other 6 were rewritten with HEAD content); plus output/eval_v3/manifest_eval_v2_data.sha256 13:29:44 (rebuilt today).
7. test_globs_cover_the_v3_code (FAIL): v3/guard/run_online_v3.py.pre_b3 and v3/tests/test_v3_questions.py absent
   (deleted f0f7a24). Bytes still exist: pre_b3 = git efa0f84 guard/run_online_v3.py.pre_b3 = output/eval_v3/b3_prep/orig/
   guard/run_online_v3.py (45ee28bd..., == pin); test_v3_questions.py at efa0f84 (6a89a44e..., == pin).

At 9b87983 this test also failed: f0f7a24 (before 9b87983) had already deleted the pinned v3 tests/.pre_b3 files, and
099fdb7 had changed 5 scoring files (v3_audit, v3_labels, v3_online_interim, v3_online_metrics, v3_p6_agreement).

Smallest change per failure, and effect on protection:
- 1,2: map old->new path prefixes when reading v3_freeze.md (3 prefixes). Verified by simulation: 2 then passes, 1 passes.
  Does not weaken (same table, same shas, only path translation).
- 3, 5: cannot pass with current bytes. Options: (a) restore old bytes (impossible for reorg'd code: imports changed),
  (b) re-pin to post-reorg bytes with new provenance + drop deleted files. (b) weakens: the test would then guard
  "reorg bytes", not the v3 freeze; the link to v3_freeze.md / overview.md records is lost (overview.md is gone).
  A weaker but honest variant: keep old pins as history and add a second "post-reorg" pin table.
- 4: restore test_v3_b3.py (exact bytes available, sha matches) -> but as v3/tests/test_v3_b3.py it is in
  V3_EXTRA_GLOBS of test_no_gold_import, whose runtime check imports it; it imports old-layout modules -> likely new
  import errors there. Alternative: drop it from B3_BUILD_OTHER (weakens: B3 build record incomplete) or point the
  check at output/eval_v3/b3_prep/patched/tests/test_v3_b3.py (keeps the sha check, no import problem).
- 6: mtime is meaningless after a git checkout. Options: drop the mtime test, or move V4_START (both weaken: the
  "nothing written after v4 start" check disappears; sha pins remain the real guard). `touch -d` would fake it.
- 7: restore the 2 files (exact bytes exist) or remove them from the expected list (weakens slightly: only a coverage
  self-check).

## F3. v4/tests/test_v4_guard.py::TestV3Untouched::test_v3_guard_sha

- Pin: test_v4_guard.py:50 `V3_GUARD_SHA256 = "3afdc3a5c0ab33d63bce874a6b171672f0f47718994bc719c2377ef3b434f377"   # output/eval_v3/v3_freeze.md`
  (hard-coded constant; comment says source is v3_freeze.md row guard/tgr_tracker_v3.py; same value in V3_PINNED and
  in v4_freeze.json line 1008 for predicate_correctness/guard/tgr_tracker_v3.py).
- Test (lines 719-721) hashes PC/v3/guard/tgr_tracker_v3.py.
- shas: 9b87983 guard/tgr_tracker_v3.py = 3afdc3a5 (PASSED then); HEAD v3/guard/tgr_tracker_v3.py = d631e71d (reorg:
  ~46 changed line pairs: docstring paths, sys.path depth, __package__="v3.guard", `from base.guard ...`,
  `from v3.state_tracker ...`, FROZEN_SHA256 keys); working tree = 9c79d9b8 (adds today's 12-line FROZEN_SHA256 re-pins).
- Fails because the reorg changed the file's bytes; restoring the 3afdc pin is impossible without old-layout imports.

## F4. written_by

Strings (all f-strings):
| file | 9b87983 | now |
|---|---|---|
| run_online_v3.py build_tasks_doc | 259: `guard/run_online_v3.py tasks-file ({VERSION})` | 260: `v3/guard/run_online_v3.py tasks-file ({VERSION})` |
| run_online_v3.py build_b3_tasks_doc | 341: `guard/run_online_v3.py b3-tasks-file ({B3_BUILD})` | 342: `v3/guard/run_online_v3.py b3-tasks-file ({B3_BUILD})` |
| run_online_v3.py run.json | 1521: `guard/run_online_v3.py ` | 1524: `v3/guard/run_online_v3.py ` |
| run_online_v4.py build_tasks_doc | 340: `guard/run_online_v3.py tasks-file ({V3_VERSION})` | 341: `v3/guard/run_online_v3.py tasks-file ({V3_VERSION})` (comment "v3's file: v3's text") |
| run_online_v4.py build_b3_tasks_doc | 423: `guard/run_online_v3.py b3-tasks-file ({B3_BUILD})` | 424: `v3/guard/...` |
| run_online_v4.py run.json | 2524: `guard/run_online_v4.py ` | 2527: `v4/guard/run_online_v4.py ` |

Committed/recorded files: online_tasks.json written_by "guard/run_online_v3.py tasks-file (v3.p13.3)" sha 5f7b9b71...;
b3_tasks.json "guard/run_online_v3.py b3-tasks-file (v3.p14.b3)" sha 0394a99a... (both in gitignored output/eval_v3/,
mtimes Oct 23).

Rebuild (in memory, f4rebuild.py, nothing written to repo; outputs in scratchpad f4_*_oldstr.json):
- as-is (new string): b3 99d8d702... (!= file), tasks 76182621... (!= file); v3 and v4 builders give identical output.
- old string restored: b3 0394a99a... == file BYTE-IDENTICAL; tasks 5f7b9b71... == file BYTE-IDENTICAL (both v3 and v4 builders).
- Consequence today: load_b3_tasks_file() (run_online_v3.py:365) compares the file text with a fresh build -> refuses
  B3 with the new string, independent of the sha pin.

Pins of the two hashes (exact 64-char, predicate_correctness + docs):
- code: run_online_v3.py:140 TASKS_FILE_SHA256, :144 B3_TASKS_FILE_SHA256; run_online_v4.py:154, :158. (2 files x 2)
- tests: test_v4_v3_untouched.py:52,72 (b3) :74 (online); test_v4_interim.py:59-60; test_v4_metrics.py:86-87;
  test_v4_recompute.py:102-103; test_v4_report.py:98-99; audit_v4_online_recompute.py:106-107. (6 files; b3 7 hits, online 6)
- docs: preregistration_v4.md:336 (online), :337 (b3); reading_notes/metrics_costs.md:445, :456. Short prefixes:
  reading_notes/tgr_portability.md:127 (5f7b9b71…), output/implementation_log.md:2232, 2612.
- freeze records: output/eval_v4/v4_freeze.json (1 each) + both .superseded_* ; output/eval_v3/v3_freeze.md (online only).
- run outputs/logs: b3 hash total 86 occurrences in 67 files; online hash 266 occurrences in 189 files (mostly
  run.json, shard files, dryrun logs; committed logs: v4_B3v4_..._metrics.json, v4_B2v4_..._metrics.json).

Are the runners in a freeze record?
- run_online_v3.py: yes - v3_freeze.md (guard/run_online_v3.py = pre-B3 45ee28bd), V3_PINNED/B3_PATCHED (0daab01d),
  v4_freeze.json:978-980 (predicate_correctness/guard/run_online_v3.py 0daab01d). 9b87983 file = 0daab01d (matched).
  Now 2ab5644f.
- run_online_v4.py: v4_freeze.json:24-26 (predicate_correctness/guard/run_online_v4.py b82712b1) = 9b87983 file. Now b89e2189.
- Restoring the two build strings: CLOSER to 9b87983 (diff vs 9b87983: v3 87 -> 83 changed lines, v4 189 -> 185), not
  equal (sha 25a54c3c / 47ebd43c), because the rest of the reorg path edits remain.

## F5. v4_freeze

- Tool: PC/v4/scoring/v4_freeze.py (VERSION "v4_freeze 2"). Command (docstring):
  `python3 -B -m v4.scoring.v4_freeze --write --files-from output/eval_v4/freeze_list.txt --prereg ../docs/planning/tracker_v4/preregistration_v4.md --guide ../docs/planning/tracker_v4/reading_guide_v4.md`
  and `--check`. --replace copies the old manifest to <manifest>.superseded_<UTC> first.
- File list rule: method files = freeze_list.txt (89 paths, tracked in git, old layout "guard/direct_facts_v4.py ...",
  header "# v4 freeze list, 2026-10-24, after fix round 2") + every file of run_online_v4.freeze_required_files()
  (guard inputs, runner, soft_stop_v4, facts_v4_*.json, questions_v4.json, b3_tasks.json, v4_b1_summary/online_metrics/
  diagnosis/online_interim .py, v4_interim.sh) + 1 preregistration + 1 reading guide.
- Manifest output/eval_v4/v4_freeze.json (TRACKED in git, unchanged since efa0f84, sha 9b2733db...): keys counts,
  files, root (/home/azureuser/code_projects), version, written_by, written_utc 2026-10-24T10:15:13Z;
  per file {bytes, path, role, sha256}; counts method 202, preregistration 1, reading_guide 1, total 204.
- No "accepted exceptions", changelog or notes field in the manifest or the tool. The only history mechanism is the
  .superseded_<UTC> copies (two exist: 095524Z sha 10bbfb4e, 101513Z sha b8290026).
- `--check` now: 204 listed, 97 same, 1 changed (preregistration_v4.md: frozen 59b2dc20, now 027db5cb; changed by
  099fdb7 path move, before 9b87983), 106 missing (old-layout paths), 62 runner files not listed -> FAILED.
  test_v4_freeze passes (9 tests; uses made-up files).
- Citations of any v4 manifest hash (9b2733db, 10bbfb4e, b8290026) in tracker_v4_report.md, paper/outline_method.tex,
  preregistration_v4.md: 0 / 0 / 0. Report names the file/command only (v4_freeze 3 times: lines 424, 1038, 1085);
  tex 0 mentions of freeze; prereg mentions v4_freeze once. The hashes appear only in run outputs/logs
  (B2v4/B3v4 runs and committed metrics logs carry 10bbfb4e, the superseded manifest; B1v4 101513Z and Hv4 resumed
  shards carry 9b2733db).

## F6. eval_v2 manifest

- predicate_correctness/output/ is NOT gitignored entirely: 150 tracked files under it (eval/ 83, eval_v4/ 44,
  logs 12 exceptions, implementation_log.md, predicate_types.json, p* files). The manifest is ignored via
  .gitignore:11 `predicate_correctness/output/eval_v3/` (git check-ignore confirms).
- Current manifest sha dd54d0a6... (mtime 2026-12-07 13:29:44); old copy scratchpad/manifest_orig.sha256 = 5c85c90c....
- Pins of the manifest's own hash:
  - new dd54d0a6: only v3/state_tracker/frozen.py:40 (uncommitted).
  - old 5c85c90c: output/eval_v3/p1_freeze.md:10 and :130 (gitignored v3 freeze record, says "pinned in
    state_tracker/v3/frozen.py"), output/logs/v4_p6x_id_rules_struct.txt:157, output/logs/v4_A11_r2.txt:61 (gitignored logs,
    copies of frozen.py). Not in v4_freeze.json, not in any doc/test.
  - Indirect: test_v4_v3_untouched.py:335 compares against frozen.MANIFEST_SHA256 (no own constant). frozen.py's own sha
    is pinned in v3_freeze.md (d90e5db7), V3_PINNED, v4_freeze.json:1182, so editing frozen.py moves those.
