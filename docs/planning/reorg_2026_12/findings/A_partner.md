# A_partner: predicate_correctness/from_shieldagent/ + base/tests/check_copies.py

Investigated read-only. Python used for the import trace: ~/venvs/tau-bench/bin/python (tau_bench 0.1.0 installed, not editable).

## 0. Facts that drive everything

- The folder is NOT only runner/ tau_bench/ gold/ code/ scoring/. It also has `rules/` (0.2 MB), `policies/` (20 KB), `splits/` (8 KB), `runs/` (120 MB). Total 129 MB; 120 MB of it is runs/.
- `runs/` is gitignored (.gitignore line: `predicate_correctness/from_shieldagent/runs/`). The other 146 files are in git. Moving runs/ must be a plain `mv`, plus a .gitignore edit. Nothing backs it up.
- `code/` is a strict byte-identical subset of `runner/` (7 files; checked with cmp). It is redundant.
- `scoring/exp_core/model_profiles.json` is byte-identical to `runner/exp_core/model_profiles.json`.
- The `tau_bench/` copy (48 files) is byte-identical to the same files in the installed `~/venvs/tau-bench/.../site-packages/tau_bench` (checked with diff -r: zero differences; the installed package has more files: agents, types, user, tasks, env.py, wiki.md, ...). `policies/<domain>_wiki.txt` is byte-identical to the installed `tau_bench/envs/<domain>/wiki.md` (checked with cmp).
- `third_party/tau2-bench` is a different package (`tau2`, own data dir). It has NO tau_bench v1 files. No duplication with it. (third_party/ is gitignored.)
- Live runs (online + offline) use the venv's installed `tau_bench` for env/user/agent/tasks. The copy in from_shieldagent/tau_bench is used only by the stdlib-only loader `base/state_tracker/tau_copy.py` (tools + data + policy text) and by one test (reads tool source text).
- The partner source repo still exists: ~/ShieldAgent (write_guard forbids opening it).

## 1. Inventory

Live = imported/read/run by base/, v3/ or v4/ (v3 is being deleted; "live" below means needed by v4 or the base code v4 uses).

### 1a. Top-level and small folders

| path | purpose | lines/size | status (who uses it) | target |
|---|---|---|---|---|
| LICENSE | partner MIT license | 20 | keep (legal) | tgr_baseline/LICENSE |
| PROVENANCE.md | where each copy came from + per-file sha table | 393 / 55 KB | docs; sha table goes away with SHA256SUMS | tgr_baseline/PROVENANCE.md, trimmed (drop "Files" table, keep sources/licenses/what-is-where) |
| SHA256SUMS | sha256 of every copy | 19 KB | read by v4/guard/direct_facts_v4.py (`_sums`, `check_direct_inputs`), base/state_tracker/load_steps.py (report), run_online_v4 guard_input_files, check_copies.py | DELETE (user decision: no hash checks) |
| rules/{airline,retail}/{rule_set.json,manifest.json,rules.md} | frozen TGR rule sets | 1711+92+164, 2033+91+175 | LIVE DATA. paths.RULES_DIR: tgr_tracker.py, run_online.py, points_tgr.py, tgr_tracker_v4.py, load_steps.py, predicate_types.py, tgr_to_aspm.py, v4_diagnosis.py (own RULES_DIR const), run_online_v4 (reads manifest.json tools_sha256), test_v4_question_texts. Pinned by eval_v2 data manifest (6 lines) | tgr_baseline/rules/ |
| policies/{airline,retail}_wiki.txt | policy text (= tau_bench wiki.md) | 70, 81 | LIVE DATA. tau_copy.policy_text, direct_facts_v4.load_policy (own path const + sha pins), state.py | stays a tau-bench-owned file: tau_bench_v1/policies/ (see 2) |
| splits/splits.json | partner train/val/test labels of tau-bench test tasks | 232 | LIVE DATA. paths.SPLITS_FILE: run_online.py, find_points.py, load_steps.py, run_online_v4 (own const + sha in plan), v4_online_metrics (own const), audit_v4_online_recompute. Pinned by eval_v2 manifest (1 line) | tgr_baseline/splits.json |
| runs/<run>/<domain>/<guard>/{episodes.jsonl,run_*.json} | saved partner runs: luna_train_v5 36M, nano_train 65M, luna_val 20M; guards none/direct/tgr | 120 MB | LIVE DATA (big, gitignored). paths.episodes_path (tgr only): load_steps, find_points, offline_v3 (partner.* datasets used by v4_offline_eval), replay*, decide_again, type_counts; v4_online_metrics.PARTNER_RUNS (none/direct/tgr baselines). Pinned by eval_v2 manifest (32 lines) | tgr_baseline/runs/ |

### 1b. runner/ (59 files, 368 KB): the partner TGR / Rules+Judge + Direct + runner code

Putting runner/ on sys.path makes these top-level packages importable: exp_core, method_tgr, policy_pipeline, repro_core, repro_online, repro_runtime, utility. Import trace done with the live v4 modules (import of v4.scoring.v4_offline_eval, v4.guard.run_online_v4, direct_facts_v4, feedback_v4, tgr_tracker_v4, base.guard.run_online/offline, base.fork.offline_v3, then exp_core.models, exp_core.run_online, repro_online.episode/guards, repro_runtime.calls/plan/shield/direct).

| file(s) | purpose | lines | status | note |
|---|---|---|---|---|
| method_tgr/runtime.py | TGR guard (judge call, Alg, Conversation, TGRConfig, load_rule_set) | 159 | LIVE code | pinned in manifest; imported by tgr_tracker(+_v4), points_tgr, offline_v3, direct_facts, run_online_v4 |
| method_tgr/feedback.py | actionable feedback (feedback C) | 50 | LIVE code | imported by v3/v4 feedback modules, v4_message_check; pinned in manifest |
| method_tgr/llm.py, prompts.py, policy_text.py | judge LLM wrapper, prompt loader (__file__-relative), rule sentence numbering | 46, 36, 36 | LIVE code (loaded by runtime.py/rules.py) | |
| method_tgr/rules.py | rule BUILDER + `to_aspm`, `RESPOND` | 267 | LIVE for `to_aspm`, `RESPOND`; the builder part is unused | imported by tgr_tracker_v4, feedback_v4, direct_facts_v4 |
| method_tgr/prompts/judge.md | the judge prompt | 27 | LIVE DATA (pinned in manifest; read via __file__ by prompts.py; also rendered by base/fork/points_tgr.py) | |
| method_tgr/prompts/*.md other 14 (rules_system, rules_user, form_*, scope, predicates_*, dispositions, no_dispositions, actions_*, example_*, repair) | rule-building prompts | ~105 | dead at runtime (only rules.py builder paths read them) | keep with vendor code; `prompts.hashes()` only used in builder metadata |
| repro_runtime/direct.py, prompts.py, shield.py, calls.py | Direct arm; prompt loader; Shield helpers (action_text, render_feedback, EXPLAIN_SCHEMA); LLM call/Meter/structured | 26, 34, 153, 81 | LIVE code | Direct arm = direct.py + prompts/direct.md |
| repro_runtime/prompts/direct.md | Direct prompt | 9 | LIVE DATA | |
| repro_runtime/prompts/{explain,extract,planner_*,relevance,search,vocab,binary_check}.md | ASPM Shield + non-actionable TGR feedback prompts | ~110 | dead for the arms we run (explain.md only if `actionable_feedback=False`) | |
| repro_runtime/aspm.py, mln.py, verify.py | ASPM/MLN math used by TGR (also copied in code/) | 113, 114, 68 | LIVE code | mln.py pinned in manifest. aspm.load() imports `agent.tools` (not present): never call |
| repro_runtime/plan.py, extract.py, vocab.py | Shield planner/extractor (ASPM pipeline) | 137, 23, 37 | loaded (imported by shield.py) but never executed in our arms | |
| repro_core/taubench_steps.py, ltlf.py | Step/render_history, LTLf | 82, 298 | LIVE code (also in code/) | |
| repro_core/llm.py, config.json | LLM config reader; `llm_config()` (effort, max_output_tokens, cache_dir, timeout) | 112, 26 | LIVE code + LIVE DATA (config.json read via ROOT/`__file__`) | |
| repro_core/taubench_run.py | partner smoke CLI | 126 | DEAD (only imported by repro_online/run.py) | |
| repro_online/guards.py, episode.py | Direct/TGR guard classes, make_step; run_episode loop | 121, 126 | LIVE code | episode.py pinned in manifest; DirectGuard.__init__ opens a `policy_docs/` folder that does not exist: v4 builds it with `DirectGuard.__new__` + own policy loader |
| repro_online/run.py | partner CLI (reads ROOT/output/reproduction/labels/splits.json) | 95 | DEAD | |
| exp_core/models.py | role->model profiles, `activate`, CACHE_ROOT, base_client() | 305 | LIVE code | `models.CACHE_ROOT` is assigned by base/guard/run_online.py and v4 run |
| exp_core/model_profiles.json | per-role model profiles (luna-dev, nano-agent-luna, ...) | 34 | LIVE DATA (ROOT/exp_core, via __file__) | duplicate in scoring/exp_core (dead) |
| exp_core/run_online.py | partner online runner; only `build_guard` is called (base run_online line 472, tgr_frozen) | 147 | LIVE (one function) | |
| policy_pipeline/llm.py | partner LLM class with cache | 137 | LIVE code | imported by repro_core/llm.py |
| utility/utils.py | Azure managed-identity OpenAI/Anthropic client at import | 188 | lazy-LIVE (only for real LLM calls: models.base_client, policy_pipeline/llm.py `_get_client`). Needs anthropic, openai, azure.identity | not imported offline |
| __init__.py files | | tiny | live | |

Not-in-runner bytecode: no __pycache__ present in from_shieldagent (runner_path.setup sets dont_write_bytecode; tau_copy too).

### 1c. code/ (7 files, 52 KB): DUPLICATE, delete

repro_core/{__init__,ltlf,taubench_steps}.py, repro_runtime/{__init__,aspm,mln,verify}.py. All byte-identical to the runner/ twins.
Used by: `paths.add_code_path()` called from `base/state_tracker/load_steps.py` (needs repro_core.taubench_steps) and `tgr_to_aspm.py` (needs repro_core.ltlf, repro_runtime.aspm). `decide_again.py`/`replay.py` rely on those having put it on the path.
Target: DELETE. Replace `add_code_path()` by the single runner/vendor path setup (same files, same behaviour). This also removes the cross-copy sha check in runner_path.setup (`SHARED_PACKAGES` merging loop), which exists only because both copies define `repro_core` / `repro_runtime`.

### 1d. tau_bench/ (48 files, 7.3 MB)

Layout: `tau_bench/LICENSE`, `tau_bench/tau_bench/{__init__.py(4 lines), envs/__init__.py, envs/base.py, envs/tool.py, envs/<domain>/{__init__.py, data/{__init__.py, *.json, readme.md(retail)}, tools/*.py}}`.
- Data: airline flights 46k lines/reservations 70k/users 17k; retail orders 60k/users 9k/products 5k. About 7 MB.
- Tools: 14 airline + 16 retail tool classes (`invoke`, `get_info`).
- LIVE: tools/*.py, data/__init__.py + data/*.json, envs/tool.py, LICENSE. Loaded only by `base/state_tracker/tau_copy.py` (`PKG_DIR = paths.TAU_DIR/tau_bench`), with private module names `_pc_tau_copy_<domain>_tools|_data`, and a temporary fake `tau_bench`/`tau_bench.envs` package in sys.modules. Consumers: state.py, v4_message_check.py, feedback_v4.py, direct_facts test, offline.py, run_online (preload).
- Read as text by `v4/tests/test_v4_question_texts.py` (`ENVS = TAU_DIR/tau_bench/envs`, scans tool sources).
- DEAD (reference only, never loaded): envs/base.py, envs/__init__.py, tau_bench/__init__.py, envs/<domain>/__init__.py, retail data/readme.md.
- Not the one used by live conversations: `run_online*.py` do `import tau_bench; get_env(...)` from the venv.

### 1e. gold/ (4 files, 56 KB) and scoring/ (16 files, 392 KB)

- gold/{__init__,context,airline,retail}.py: partner gold predicate code. No import anywhere in base/v3/v4 (would break the no-gold tests). Only references: strings inside the no-gold tests and docs; the old result tree `output/eval/agent/predicates` is a SYMLINK to `../../../from_shieldagent/gold`.
- scoring/: partner metric/gold-scorer scripts and their inputs (scripts/tgr/metrics.py, scripts/reproduction/{p6_metrics,p6_gold_score,gold_compare}.py, scripts/validate_aspm.py, policies/gold_v2/{checks.py,README.md}, policies/{predicates,curated,tau_bench}/*.json, aspm/*_aspm.json, exp_core/model_profiles.json duplicate). Only driver was `scoring/p10_eval.py`, which was removed in commit f0f7a24 (repo clean-up). No code in base/v3/v4 reads or runs anything here. Old result tree `output/eval/{aspm,exp_core,policies,scripts}` are SYMLINKS into `from_shieldagent/scoring/...`.
- Status: both DEAD for current code (gold: by design, never imported). Keep as archive of how P10 gold scoring was done.

### 1f. base/tests/check_copies.py (160 lines)

Checks every copy against SHA256SUMS and against ~/ShieldAgent and ~/opt/tau-bench-59a200c sources (git blob ids). Run by hand only (`python3 tests/check_copies.py`). Never imported. Referenced by docs and one name in v3/tests/test_no_gold_import.py line 330 (a file list). Target: DELETE (user decision: partner SHA256SUMS/check_copies removed).

## 2. Proposed names and target layout

The partner code is "TGR + Direct baseline + conversation runner". Proposal (all inside predicate_correctness/, no top-level rename of unrelated folders):

```
tgr_baseline/                      # was from_shieldagent/. Partner TGR/Rules+Judge + Direct baseline, vendored as-is
  LICENSE
  PROVENANCE.md                    # trimmed; no sha table
  src/                             # was runner/ ; THE sys.path ROOT (packages: exp_core, method_tgr, policy_pipeline,
                                   #   repro_core, repro_online, repro_runtime, utility)
  rules/<domain>/{rule_set.json,manifest.json,rules.md}
  splits.json                      # was splits/splits.json
  runs/<run>/<domain>/<guard>/...  # 120 MB, gitignored
tau_bench_v1/                      # the stdlib-loadable tau-bench v1 env copy (see decision D2)
  LICENSE
  tau_bench/envs/{tool.py, <domain>/{tools/, data/}}     # drop dead reference files
  policies/<domain>_wiki.txt       # was from_shieldagent/policies/
gold/   (or archive/partner_gold/) # NOT importable, no __init__.py, outside sys.path; only reached by path from scoring
  predicates/{context,airline,retail}.py   # was gold/ (drop __init__.py so it is not a package)
  partner_scoring/...              # was scoring/ (dead; keep as archive)
```
Deleted: code/, SHA256SUMS, base/tests/check_copies.py, scoring/exp_core/model_profiles.json duplicate (inside archive, optional).

Why `src/` as sys.path root and not a real package: all partner files use absolute top-level imports (`from repro_core...`, `from method_tgr...`, `import policy_pipeline.llm`, `from utility.utils import client`). Turning it into a package `tgr_baseline.src...` means editing about 45 import lines in partner code; keeping it as a sys.path root costs one `sys.path.insert` inside the future env/paths module (deepening #3: `setup_imports()`).

Keep the folder name `gold` (or at least a name containing "gold"): the no-gold tests detect by the substring "gold" in module names/paths and a hard-coded `pc/from_shieldagent/gold` dir. Update them with the new dir.

## 3. Moves / merges

| old | new | reason |
|---|---|---|
| from_shieldagent/ | tgr_baseline/ (git mv; runs/ plain mv + .gitignore line) | the name is wrong (not ShieldAgent: TGR baseline) |
| from_shieldagent/runner/ | tgr_baseline/src/ | sys.path root, partner code untouched |
| from_shieldagent/code/ | DELETE | byte-identical subset of runner |
| from_shieldagent/rules/, runs/, splits/splits.json | tgr_baseline/rules/, runs/, splits.json | live data, partner-specific |
| from_shieldagent/policies/ | tau_bench_v1/policies/ | = tau-bench wiki.md; used by tau_copy, state.py, Direct arm |
| from_shieldagent/tau_bench/ | tau_bench_v1/ (trim dead files) | env copy for stdlib loader; see D2 |
| from_shieldagent/gold/ | gold/predicates/ (drop __init__.py) | non-importable, no live user |
| from_shieldagent/scoring/ | gold/partner_scoring/ | dead, gold-adjacent (gold_v2, p6_gold_score) |
| from_shieldagent/SHA256SUMS, base/tests/check_copies.py | DELETE | decision: no hash checks |
| base/state_tracker/paths.py constants (CODE_DIR, TAU_DIR, RULES_DIR, POLICIES_DIR, RUNS_DIR, SPLITS_FILE, SHA256SUMS, FROM_SA, add_code_path, rule_set_path, episodes_path) | new env/paths module (#3): ROOT, TGR_DIR, RULES_DIR, RUNS_DIR, SPLITS_FILE, TAU_DIR, POLICIES_DIR, rule_set_path, episodes_path, setup_imports() | one place; no `add_code_path`, no SHA256SUMS |
| base/guard/runner_path.py (`setup`, `RUNNER_DIR`) | folded into `setup_imports()` of the paths module | with code/ gone the SHARED_PACKAGES merge + sha check is dead; keep `sys.dont_write_bytecode = True` and `PC_DIR` on path |
| base/state_tracker/tau_copy.py | stays as the stdlib tau-bench env loader (name e.g. `tau_env.py`; domain-parameterised, #3/future tau2) | only user of the tau_bench copy; thread-safe loader is subtle, move unchanged |
| v4/scoring/v4_diagnosis.py RULES_DIR, v4_online_metrics SPLITS_FILE/PARTNER_RUNS, audit_v4_online_recompute SPLITS, direct_facts_v4 POLICY_REL/SUMS_REL/DIRECT_FILES/POLICY_SHA256/check_direct_inputs/_sums | use the paths module; delete SUMS/DIRECT_FILES/sha pins, keep `load_policy` (read file, no sha) | own path recomputation + sha pins |

## 4. Hazards

1. **eval_v2 DATA manifest pins from_shieldagent paths** (`output/eval_v3/manifest_eval_v2_data.sha256`, 807 lines, self-hash `MANIFEST_SHA256` in v3/state_tracker/frozen.py). 44 lines are from_shieldagent: rules 6, runs 32, splits 1, and 5 CODE/prompt files (method_tgr/feedback.py, runtime.py, prompts/judge.md, repro_online/episode.py, repro_runtime/mln.py). Also CLOSED_FOLDERS = eval_v2, p10, from_shieldagent/runs, from_shieldagent/rules (any new file = failure). Renaming the folder means: rewrite those lines with the new prefix (hashes of the files stay the same; moves do not change content), drop the 5 code lines and the base/* method-code lines (code checks go away), and re-compute the manifest's own hash. The manifest check is the one the user wants to keep, and frozen.py is in v3 (deleted), so the check code (`check_manifest`, `read_manifest`, closed folders) must be extracted to its new home first.
2. **Pinned eval_v2 outputs hold the old path as text.** `output/eval_v2/fork_points*.jsonl`, fork_rates*, stage_b/*.json, checks/ref/* contain `"episodes_path": "from_shieldagent/runs/<run>/<domain>/tgr/episodes.jsonl"`. They are hashed in the manifest, so they must not be edited. `base/fork/rebuild.py:102` (`read_line(fp.episodes_path,...)`, relative to PC_DIR) and `rebuild_check.py:295` read them. Needs a tiny legacy-prefix resolver (`from_shieldagent/runs/` -> new runs dir) in the paths module, or a symlink `from_shieldagent -> tgr_baseline`. Recommend the resolver.
3. **Old results with symlinks:** `output/eval/{aspm,exp_core,policies,scripts}` and `output/eval/agent/predicates` are relative symlinks into from_shieldagent/scoring and /gold. They break on rename. They are old result trees only, nothing runs them; either re-point them or leave dangling (note it).
4. **No-gold tests**: v4/tests/test_v4_no_gold_import.py (and v3 one, deleted) hard-code `pc/from_shieldagent/gold` (runtime check, line ~254) and ban text patterns `from_shieldagent/gold`, `scoring/`, `agent/predicates`, `ShieldAgent/*`, `gold_v2`, `p6_gold_score`, `validate_aspm`. Strict dirs scanned: base/guard, v3/guard, v4/guard, v4/state_tracker. After the move: new gold path in the test; no live guard text may contain `scoring/` or `gold` path parts. Do not name any new live folder `agent` (banned import root) or put "gold" in a live module name. Do not create `__init__.py` in the gold folder and keep it out of sys.path.
5. **Top-level module names are global.** runner/ on sys.path exposes `repro_core`, `repro_runtime`, `method_tgr`, `exp_core`, `policy_pipeline`, `repro_online`, `utility`. Never put the parent folder (formerly from_shieldagent/) on sys.path: `code/` would shadow stdlib `code` (PROVENANCE note). After deleting code/ this particular risk is gone, but a folder named `utility` or `agent` elsewhere would collide.
6. **`__file__`-relative data inside partner code (must move together, no code edit needed):** method_tgr/prompts.py -> `<method_tgr>/prompts/*.md`; repro_runtime/prompts.py -> `<repro_runtime>/prompts/*.md`; repro_core/llm.py and repro_runtime/calls.py -> `ROOT/repro_core/config.json` where ROOT = runner dir; exp_core/models.py -> `ROOT/exp_core/model_profiles.json`. Keep the `src/` internal layout exactly.
7. **ROOT-relative caches and policy_docs in partner code.** `repro_online/guards.py` DirectGuard opens `ROOT/policy_docs/<domain>_wiki.txt` (not present): already bypassed in v4 with `DirectGuard.__new__` + own loader (direct_facts_v4.direct_guard). When merging/rewriting the Direct arm keep that bypass or add a policy path argument. `exp_core/models.CACHE_ROOT`, `repro_core/config.json cache_dir` (`output/repro/_llmcache`), `repro_runtime/calls.tool_loop_cache_dir`, and `policy_pipeline/llm.DEFAULT_CACHE` resolve under ROOT = src/ (would create src/output/...) unless overridden. base/guard/run_online.py assigns `models.CACHE_ROOT`; run_online's write guard is the only thing preventing writes into the vendored tree. Keep it, or the write guard must allow only output/.
8. **Import-time side effects in vendored code:** `utility/utils.py` builds an Azure client at import (needs anthropic, openai, azure.identity); only imported lazily, and with stdout/stderr suppressed in models.base_client. Offline eval must not import it. `repro_runtime.aspm.load()` imports non-existent `agent.tools`: never call.
9. **tau_copy is stdlib-only and exists to avoid litellm/pydantic.** It temporarily plants fake `tau_bench` and `tau_bench.envs` modules in sys.modules (then removes them). Tools do `from tau_bench.envs.tool import Tool`. Keep tools/data layout (`<root>/tau_bench/envs/<domain>/{tools,data}`) or change PKG_DIR together. The tau2/tau3 ports will need a second loader; make `domain` + `benchmark` parameters here.
10. **Hash/freeze consumers to delete in step with the moves:** direct_facts_v4 (SUMS_REL, DIRECT_FILES, POLICY_SHA256, check_direct_inputs), run_online_v4.guard_input_files (lists runner/rules/policies, splits, SHA256SUMS), test_v4_run_online.test_guard_inputs (asserts `from_shieldagent/runner/repro_online/episode.py` etc.), load_steps.py (reports `sums.get(...)` equal to SHA256SUMS; `paths.SHA256SUMS`), check_copies.py. Not mine to edit but they name my paths.
11. **tools_sha256 check is data-consistency, not a code freeze.** `rules/<domain>/manifest.json["input"]["tools_sha256"]` is compared with the sha of the tool schemas (run_online.py:791-799, run_online_v4 2386-2396). Decide with the other areas whether it stays; it protects that rules were built for these tool schemas. Recommend: keep (cheap, data-only).
12. **Docs that name from_shieldagent** (will go stale): predicate_correctness/README.md, ../next_time.md, ../codebase_structure.md, docs/planning/{tracker_v4,vm_migration}/*.md, base/state_tracker/README.md and many docstrings in base/v3/v4. Old planning docs can stay as history.
13. **git:** runs/ is not tracked, so `git mv` of the folder will not move it; do `mv` for runs/, update `.gitignore` (`predicate_correctness/tgr_baseline/runs/`), and keep ownership of the 120 MB data in mind (no backup).

## 5. Open decisions

D1. Name of the folder. Options: `tgr_baseline/` (recommended; matches the "TGR"/"Rules + Judge" baseline wording in the brief), `partner_baseline/`, `baselines/tgr/`.
D2. tau_bench copy: keep or delete?
 - Facts: 100% byte-identical to the venv's installed tau_bench; not a copy of tau2-bench; 7.3 MB, tools + data are real inputs to the tracker (state replay) and to question-text tests.
 - Keep (recommended for now): stdlib-only, no venv needed, frozen against a venv upgrade; trim the 5 dead reference files; name `tau_bench_v1/`.
 - Delete: resolve `importlib.util.find_spec("tau_bench").submodule_search_locations[0]` without importing it, point tau_copy there, drop 7 MB. Then tools/data silently follow whatever the venv holds. Do this only if the data manifest would also pin the tau_bench data.
D3. Gold + partner scoring: keep as archive (recommended, nothing live) or delete. They are the only evidence of how P10 gold scoring was computed and the old output/eval symlinks point there. If kept: no __init__.py, new gold path in the no-gold test.
D4. Vendored partner code: edit or untouched? Hash checks are going away, so the code could be pruned (dead: repro_core/taubench_run.py, repro_online/run.py; builder prompts; ASPM Shield modules) or imports rewritten into a real package. Recommend: leave untouched for now (the frozen TGR baseline is a claim of the thesis; pruning saves ~30 KB, changes nothing). Revisit if the tau2 port needs `domain` parameters inside partner code.
D5. Legacy-path handling for pinned eval_v2 files (hazard 2): resolver in paths module (recommended) vs. leaving a symlink `from_shieldagent -> tgr_baseline` vs. re-baselining the eval_v2 files (changes hashes of pinned data: not recommended).
D6. Keep the 5 partner code lines in the eval_v2 DATA manifest? They are code, not data; the user said drop all code-hash pins. Recommend dropping them (and the base/* lines) and re-baselining the manifest self-hash once, after the folder rename, in one commit.
D7. `policies/` home: tau_bench_v1/policies (recommended: it is tau-bench's wiki.md, byte-identical) vs staying with the baseline. If the Direct arm text is ever different from tau-bench's wiki, it should stay with the baseline.
