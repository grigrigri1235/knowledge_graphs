# Reorg brief (shared by all investigators)

Repo: /home/azureuser/code_projects. Package: predicate_correctness/ (research code: a cheap policy guard for
tool-using LLM agents on tau-bench airline/retail; "tracker v4" = the method; "TGR"/"Rules + Judge" = partner baseline).
Read next_time.md, codebase_structure.md, predicate_correctness/README.md first (skim).

READ-ONLY. Do not edit anything in the repo. Write your full findings to your output file (path in your task).

## Decisions already made by the user
- Delete v3/ entirely. Code v4 uses gets MERGED into the v4 modules that use it (no legacy/ folder).
  v4's tracker subclasses v3's tracker and uses `_rebind` to run v3 function code objects: these go away by merging.
- Delete base/ as a folder: its live code moves to where it fits best.
- Partner code folder from_shieldagent/ (129 MB: runner/ = TGR code+prompts, tau_bench/ = tau-bench copy + DB data,
  gold/ = gold labels, code/, scoring/) is not really "shieldagent": rename it, and move what we use to where it fits.
  Gold labels must stay outside any importable folder ("no gold import" tests must keep meaning).
- Drop the `tgr_tracker_v3` arm everywhere. Keep the `direct` arm (it currently runs on v3 code) and frozen TGR baseline.
- Remove ALL code-hash/freeze/pin checks (v3 pins, check_frozen_v3, v4 freeze gate, v4_freeze.json, identity driver,
  partner SHA256SUMS/check_copies, runner_path cross-copy sha check). Keep only the eval_v2 DATA manifest check.
- Drop version suffixes in names (facts_v3_<domain>.json -> facts_<domain>.json, *_v4.py -> plain names, etc.).
- Shared test fixtures (Ctx, MIA, OLIVIA from v3/tests/test_v3_message_view.py) -> tests/fixtures; delete v3 tests.
- Planned deepenings to fit into the new layout:
  #1 one small "check context" interface for fact helpers (tool(), args(), db(kind,id), initial_db(), view(), ask(qid))
     instead of ~100 reach-ins to message_view/questions privates; explicit register_all() instead of import-time registration.
  #2 one guard session `open(domain, answers, mode=live|offline|capture)` -> new_conversation(), check(), last_message_inputs;
     owns block memory; one arm registry {name: factory} used by runner and offline eval (today 5 builders, `_accepts`
     reflection, private `tgr._step` in offline eval).
  #3 one env/paths module: ROOT, out(step,...), setup_imports(), python(kind) from env vars; no PC_DIR recompute in 34 files,
     no sys.path hacks in 62 files, no hard-coded interpreters.
- Future: code will be ported to new benchmarks (tau2 telecom, tau3 banking/airline/retail, ...): domain should be a parameter.
- Behaviour must not change: offline dev check (`PYTHONHASHSEED=0 ~/venvs/tau-bench/bin/python -B -m v4.scoring.v4_offline_eval
  --backend standin --workers 8 --out-dir X`, run from predicate_correctness/) is deterministic; rows file must stay identical.
- Old results under output/ stay as files.

## Your output file format
1. Inventory table: every file in your area -> purpose (1 line), lines, live/dead (who imports/runs it), target location+name.
2. Moves/merges: concrete list "old path[:symbols] -> new path", with reasons.
3. Hazards: import cycles, global-name coupling, data files read at runtime by path, sys.path tricks, things other
   areas must know (name them).
4. Open decisions for the user (each with your recommendation).
Then return to the caller a summary of <=350 words: proposed target layout for your area, top hazards, open decisions.
