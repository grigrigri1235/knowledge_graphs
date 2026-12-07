# F. Cross-cutting: paths/bootstrap, data files, output/, stale docs

Investigator F. Read-only. All counts below are from grep/find; no repo code was run.
Scope of counts: "base+v4" excludes v3 (v3 is being deleted). Brief's numbers (34 / 62) are the totals with v3:
PC_DIR recomputed in 27 files base+v4 (+7 v3 = 34); `sys.path.insert/append` in 45 files base+v4 (+17 v3 = 62).

---------------------------------------------------------------------------------------------------------------
## 0. Proposed target (summary)

```
<PROJECT>/                       = today's predicate_correctness/   (ROOT; the dir with pyproject.toml)
  pyproject.toml                 name predicate-correctness, no deps; `pip install -e .` into ~/venvs/tau-bench
  predicate_correctness/         the ONLY importable code package (name kept, see D1)
      env.py                     the single env/paths module (section 1)
      ...                        (other agents: guard/, state/, scoring/, ...)
  tests/                         (+ tests/fixtures/)  not importable by the package; run `python -m unittest discover -s tests -t .`
  data/                          inputs read by live code, no code in it (section 2)
      rules/<domain>/rule_set.json, manifest.json, rules.md        partner frozen rule sets (bytes never edited)
      rule_tables/<domain>.json            was output/eval_v3/rule_table_<domain>.json (generated, see 2.3)
      facts/<domain>.json                  was v4/state_tracker/facts_v4_<domain>.json
      questions/questions.json             was v4/state_tracker/questions_v4.json
      lookups/<domain>.json, lookups/tool_table.json     was base/state_tracker/lookups_*.json, tool_table.json
      predicate_types.json                 was output/predicate_types.json
      policies/<domain>_wiki.txt           was from_shieldagent/policies
      splits.json                          was from_shieldagent/splits/splits.json
      tasks/online_tasks.json, b3_tasks.json   was output/eval_v3/
      manifests/eval_v2_data.sha256        was output/eval_v3/manifest_eval_v2_data.sha256
      partner_runs/<run>/<domain>/<guard>/ was from_shieldagent/runs (120 MB, gitignored)
      gold/                                was from_shieldagent/gold (no __init__.py, nobody imports it; see 4.5)
  vendor/tgr/                    renamed from_shieldagent/: runner/ (sys.path ROOT, prompts+config inside), tau_bench/ (tools+db copy), LICENSE, PROVENANCE.md
  output/                        stays as is (results, caches, logs); old results not moved
```
Keep `output/` where it is: old run.json / fork points / docs store paths relative to the project dir ("output/eval_v3/B2/...").

---------------------------------------------------------------------------------------------------------------
## 1. Path / bootstrap handling (deepening #3)

### 1.1 What exists today (base+v4)
| pattern | where | count |
|---|---|---|
| `PC_DIR = dirname(dirname(dirname(abspath(__file__))))` (depth-3 from `<pkg>/<sub>/file.py`) | write_guard, runner_path, paths, feedback_v4, v4_merge_overlays, v4_offline_eval, v4_cases, v4_freeze, v4_message_check, v4_online_metrics, v4_dev_check, v4_dev_answers, 14 v4/tests files, audit_v4_online_recompute | 27 files (+ aliases `PC_DIR = M.PC_DIR` in v4_diagnosis, v4_report, v4_b1_summary, `PC_DIR = paths.PC_DIR` in run_online_v4) |
| `sys.path.insert(0, <same 3-dirname>)` guarded by `if __package__ in (None, ""):` so a file can run as a script | 26 files (all guard/scoring/state_tracker modules + tests) | 26 |
| `sys.path.insert(0, PC_DIR)` / `(0, pc)` / `(0, PC)` in tests+scripts | 19 test files, build_questions_A4, v4_identity_driver, build_questions_fixture_v4 | ~19 |
| `sys.dont_write_bytecode = True` | | 44 files |
| `from base.guard import runner_path; runner_path.setup()` at import time | base/guard/tgr_tracker.py:38-40, v4/guard/direct_facts_v4.py:90-92, v4/guard/feedback_v4.py:134-136 (+ lazy calls in run_online.py:767, run_online_v4.py:2367, test_v4_run_online 1871/1946, v4_identity_driver:79) | 8 files |
| `paths.add_code_path()` side effect (puts from_shieldagent/code on sys.path) | base/state_tracker/tgr_to_aspm.py:21, load_steps.py:40 | 2 |
| `from base.state_tracker import paths` for OUTPUT_DIR/RULES_DIR/... | | 33 files |
| `LITELLM_LOCAL_MODEL_COST_MAP=True` set via setdefault | run_online_v4.py:132, base/fork/rebuild.py:237, rebuild_check.py:112 (+ test ENV dicts) | 3 + tests |
| absolute `/home/azureuser/code_projects/predicate_correctness` | build_questions_A4.py:10, v4_identity_check.sh:13, v4_run_tests_parallel.sh:12, v4_dry_all.sh:14, v4_interim.sh:33, v4_cases_gen/make_v4_A15.py:3, gen_a17.py:2 (+ docstring run lines) | 7 |
| hard-coded interpreter `/home/azureuser/miniconda3/bin/python3` | v4_after_run.sh:33, v4_interim.sh:40 (DEF_PY), v4_identity_check.sh:45; many docstring "Run:" lines; **asserted by a test** (test_v4_run_online.py:1822 expects the string `a check every 300s: /home/azureuser/miniconda3/bin/python3 -B -m v4.scoring.v4_online_interim`) | |
| hard-coded `~/venvs/tau-bench/bin/python` | v4_run_tests_parallel.sh:14 (overridable `V4_TEST_PY`), v4_dry_all.sh:36, v4_identity_check.sh:15, test_v4_run_online.py:54 (VENV_PY) + docstrings | |
| hard-coded tau-bench package location with `python3.12` | base/fork/rebuild_tasks.py:17 (`VENV_TAU`; reads `tasks_*.py` and `envs/user.py` from site-packages by file path, with `ast`), v4/tests/audit_v4_online_recompute.py:105 (`TAU_ENVS`), v4_form_check.py:31 (`~/opt/tau-bench-59a200c/...`, exists on this VM) | |
| `~/ShieldAgent` forbidden root | base/guard/write_guard.py:28 (`FORBIDDEN_ROOTS`) | 1 |
| `~/ShieldAgent`, `~/opt/tau-bench-59a200c` as copy SOURCES | base/tests/check_copies.py:27-28 (dies with the SHA256SUMS/check_copies decision) | 1 |

Env vars used today: only `PYTHONHASHSEED` (must be `0` at process start: v4_offline_eval.py:1263 refuses otherwise), `PYTHONDONTWRITEBYTECODE`, `LITELLM_LOCAL_MODEL_COST_MAP`, `V4_TEST_PY` (tests runner), `V4_INTERIM_PY` (watcher), `GIT_OPTIONAL_LOCKS` (check_copies), test-only `FAKE_*`. No Azure env vars: model access = managed identity inside `runner/utility/utils.py`; model names/prices = `runner/exp_core/model_profiles.json` (found via `__file__`).

### 1.2 Proposed `predicate_correctness/env.py` (stdlib only, imports nothing from the package, safe to import first)
```python
ROOT      # Path. $PC_ROOT, else derived ONCE here: Path(__file__).resolve().parents[1]
REPO      # ROOT.parent (docs/ writes: v4_report writes REPO/docs/reports; figures dir) ; $PC_REPO
DATA      # ROOT/"data"    ($PC_DATA)
OUTPUT    # ROOT/"output"  ($PC_OUTPUT)         <- write_guard allowed root
VENDOR    # ROOT/"vendor"/"tgr"  ($PC_VENDOR)   <- the partner runner folder lives at VENDOR/"runner"

def data(*parts) -> str                 # DATA/parts
def out(step, *parts, mkdir=False)      # OUTPUT/step/parts  ("eval_v4", "dev", ...) ; out("logs", name) for logs
def rel(path) -> str                    # path relative to ROOT, "/" separated (what run.json etc. record)
def resolve(rel) -> str                 # ROOT/rel; plus LEGACY map {"from_shieldagent/runs": data/partner_runs, ...} for old recorded strings (see hazard H3)
# typed accessors (one-liners over data()): rule_set(domain), rules_manifest(domain), rule_table(domain), facts(domain),
#   lookups(domain), tool_table(), predicate_types(), questions(), policy(domain), splits(), tasks(name), partner_runs(run, domain)
def setup_imports()   # idempotent, ONE place: sys.dont_write_bytecode=True; os.environ.setdefault LITELLM_LOCAL_MODEL_COST_MAP=True;
                      # insert VENDOR/runner at sys.path[0] (needed: partner code uses absolute top-level imports
                      # repro_core/repro_runtime/method_tgr/exp_core/utility); NO sha cross-check; NO project-root insertion (package is installed)
def python(kind="tau") -> str  # "tau": $PC_PY_TAU, else ~/venvs/tau-bench/bin/python if it exists, else sys.executable
                               # "tau3": $PC_PY_TAU3, else REPO/.venv_tau3/bin/python  (third_party/tau2-bench, future ports)
                               # "std": sys.executable   (stdlib-only scripts; recommend dropping the miniconda interpreter, see D4)
def tau_bench_dir(kind="tau") -> str   # $TAU_BENCH_DIR, else dirname(importlib.util.find_spec("tau_bench").origin)  (no python3.12 literal)
def child_env(**extra) -> dict         # os.environ + PYTHONHASHSEED=0, PYTHONDONTWRITEBYTECODE=1, LITELLM_LOCAL_MODEL_COST_MAP=True (for subprocess/tests)
```
Rules: no gold locator in env (the no-gold test flags `"gold"` path constants and opened basenames in scanned dirs; gold is never reachable by `env`).
Env vars (all optional, defaults above): `PC_ROOT PC_REPO PC_DATA PC_OUTPUT PC_VENDOR PC_PY_TAU PC_PY_TAU3 TAU_BENCH_DIR`; process-level `PYTHONHASHSEED=0` stays an operator duty (cannot be set from inside Python), `child_env()` sets it for children.
`DOMAINS`: do NOT put one global tuple in env (see hazard H8).

### 1.3 How entry points are invoked after the reorg
- Package name `predicate_correctness` (D1). Every entry is a module: `python -B -m predicate_correctness.<area>.<module> ...`; works from any cwd once installed (`pip install -e <ROOT>` into ~/venvs/tau-bench, once; one line in README / next_time.md). Without install: `cd <ROOT> && python -B -m ...` still works (cwd is on `sys.path` for `-m`) — so install is a convenience, not a requirement.
- Delete all `if __package__ in (None, ""): sys.path.insert...; __package__ = ...` blocks (26 files) and the "run as a file" docstring variants (`python3 base/state_tracker/load_steps.py works too`). Scripts are `-m` only. Same for test files: `from predicate_correctness import env`, no `PC_DIR`.
- Tests: `tests/` at ROOT (empty `code_projects/tests/` exists today; decide with the layout agent whether tests live at repo root or at ROOT), run `python -B -m unittest discover -s tests -t <ROOT>`. `v4_run_tests_parallel.sh` becomes a small Python module using `env.python()` and `child_env()` (also drops its hard-coded `PC=`).
- Shell scripts (v4_after_run.sh, v4_interim.sh, v4_dry_all.sh): replace `PC=...` with `PC=${PC_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}` and `PY=${PC_PY_TAU:-...}`, or (recommended) port to `python -m` modules; they are only wrappers around `python -m` calls. v4_identity_check.sh dies with the identity driver.
- Every `Run:` line in docstrings (about 40 in base+v4) names `base.`/`v4.` modules and the interpreters: update mechanically with the module rename.

### 1.4 Moves/merges for this area
| old | new | why |
|---|---|---|
| base/state_tracker/paths.py (all constants) | predicate_correctness/env.py | single module; constants become accessors; `FROM_SA/CODE_DIR/TAU_DIR/RULES_DIR/POLICIES_DIR/RUNS_DIR/SPLITS_FILE/SHA256SUMS/STATE_TRACKER_DIR/TESTS_DIR/OUTPUT_DIR/LOGS_DIR`, `rule_set_path`, `episodes_path`, `steps_path`; `DOMAINS`/`RUNS`/`RUN_DOMAINS` go to a small domain-registry module (other agents) |
| paths.add_code_path() + from_shieldagent/code/ | deleted | `diff -r code runner`: every shared file is byte-identical, `code/` is a strict subset of `runner/` (only ltlf.py/taubench_steps.py/aspm.py/verify.py/mln.py). tgr_to_aspm/load_steps/replay can import from the runner path. This also removes the "two packages named repro_core" merge hack |
| base/guard/runner_path.py | folded into env.setup_imports() (about 6 lines) | the sha cross-check (`_sha256`, `RunnerPathError`, the pkg_path merge loop) goes with the code/ folder and with the "no hash checks" decision |
| 8 import-time `runner_path.setup()` calls | one explicit `env.setup_imports()` call per entry point (cli main) and one in a tests helper | removes the hidden chains (H7) |
| 27 `PC_DIR = dirname(...)` | `env.ROOT` (or `env.out(...)`, `env.data(...)`) | depth-3 recompute breaks silently when folders move |
| 26 `__package__` hacks, ~19 test `sys.path.insert` | deleted | package is importable (install or cwd) |
| 44 `sys.dont_write_bytecode = True` | env.setup_imports() | one place |
| write_guard.OUTPUT_DIR/PC_DIR | `env.OUTPUT` | keeps the same behaviour (writes allowed only under output/; `~/ShieldAgent` forbidden) |
| base/fork/rebuild_tasks.py `VENV_TAU` and audit_v4_online_recompute `TAU_ENVS` | `env.tau_bench_dir()` | no `python3.12` literal; the repo's tau_bench copy has NO tasks_*.py (only tools+data), so the real install must be located |

---------------------------------------------------------------------------------------------------------------
## 2. Data files that live inside code folders, and how they are located today

### 2.1 Inventory (code folders only)
| file | bytes | purpose | located by (today) | live? | target |
|---|---|---|---|---|---|
| v4/state_tracker/facts_v4_airline.json | 156K | 66 facts, expressions, parts, sources | `os.path.join(V4_FACTS_DIR, f"facts_v4_{d}.json")` feedback_v4.py:150/253 (PC_DIR based); `FACTS_V4_REL` tgr_tracker_v4.py:112 (relative to PC_DIR, read in `load_checked_facts_v4`); v4_offline_eval.py:920; run_online_v4.FACTS_V4_DIR; v4_merge_overlays V4_FACTS; test_v4_* | live (core) | data/facts/airline.json |
| v4/state_tracker/facts_v4_retail.json | 75K | same | same | live | data/facts/retail.json |
| v4/state_tracker/questions_v4.json | 44K | the 12 tiny questions (texts, schema, few-shots) | `QUESTIONS_V4_PATH = dirname(__file__)/questions_v4.json` questions_v4.py:142; v4_diagnosis.py:75 (PC_DIR); check_fewshot_overlap.py:22 | live | data/questions/questions.json |
| base/state_tracker/lookups_airline.json / lookups_retail.json | 20K / 9.7K | v2 lookup expressions per code-type predicate | `lookup_format.lookups_path()` = `paths.STATE_TRACKER_DIR/lookups_<d>.json` (also hashed in tgr_tracker.py:57-59 and v3 pins, replay.py:582) | live (base TrackerTGR + v2 lookups; v3/v4 trackers sit on it) | data/lookups/<domain>.json |
| base/state_tracker/tool_table.json | 11K | per tool: changes_db, kinds, ids | `state.TOOL_TABLE_PATH`, `lookup_format.py:252` via `paths.STATE_TRACKER_DIR` | live | data/lookups/tool_table.json (or tools/tool_table.json) |
| base/state_tracker/README.md | 23K | docs of the old parts 1-8 | - | stale doc | delete or docs/ (section 4) |
| v3/state_tracker/facts_v3_{airline,retail}.json | 152K / 73K | v3 facts | `facts_format_v3.facts_path`, v3 tracker pins; **kept code still opens them:** v4/scripts/v4_merge_overlays.py:56 (base of the v4 merge), v4 tests (question_texts, metrics, direct_facts, run_online, guard fixtures via build_questions_fixture_v4) | dead after merge ONLY if the merge script is dropped (D6) | delete |
| v3/state_tracker/questions_v3.json | 18K | v3 questions | `Q.QUESTIONS_PATH` (questions.py:94, dirname(__file__)); v4_merge_overlays.py:57; build_questions_A4.py:14 | same | delete |
| v4/tests/fixtures_v4/guard/facts_v4_{airline,retail}.json | 152K / 73K | **byte-identical copies of v3 facts** (cmp = same) used by test_v4_guard (FIX_DIR) | `FIX_DIR = PC_DIR/v4/tests/fixtures_v4/guard` | test | tests/fixtures/ (regenerate from real facts or keep; decide with the tests agent) |
| v4/tests/fixtures_v4/feedback/facts_patch_v4.json | 4K | patch applied to the v3 fact file in test_v4_feedback | `HERE/fixtures_v4/feedback` | test | tests/fixtures/ |
| v4/tests/fixtures_v4/questions_v4_fixture.json | 15K | fixture built by build_questions_fixture_v4.py | `HERE/fixtures_v4` | test | tests/fixtures/ |
| v3/scripts/{README.md,SHA256SUMS,*.sh} | small | archive copies of v3 session scripts | - | dead | delete (v3) |
| v4/scoring/v4_after_run.sh, v4_interim.sh; v4/scripts/v4_dry_all.sh, v4_run_tests_parallel.sh, v4_identity_check.sh | 9K/8K/3K/2K/3K | wrappers | hard-coded PC/PY | partly live | see 1.3; identity_check dies |

### 2.2 Data inside from_shieldagent/ (the partner copy) and how it is located
| path | size | content | located by | live? | target |
|---|---|---|---|---|---|
| rules/<domain>/{rule_set.json,manifest.json,rules.md} | 204K | frozen TGR rules (98 rules) | `paths.RULES_DIR` (tgr_tracker.py:208, tgr_tracker_v4.py:576, direct_facts_v4.py:319, run_online.py:238/466, run_online_v4.py:2393 (manifest.json), v4_diagnosis.py:74, v3_audit, points_tgr, runner guards via `rules_dir`) | live; also hashed in the eval_v2 manifest | data/rules/ |
| policies/{airline,retail}_wiki.txt | 20K | policy texts (equal to files_given/*_wiki.md: `cmp` same) | `POLICY_REL` direct_facts_v4.py:130 (sha256-checked; check goes), tau_copy.policy_path | live (direct arm, TGR) | data/policies/ (files_given/ stays as the human copy, or point to it: D7) |
| splits/splits.json | 8K | train/val/test partition of tau-bench test tasks | `paths.SPLITS_FILE` (run_online*.py, find_points.py:104, v4_online_metrics.py:237, audit_v4_online_recompute.py:103) + manifest | live | data/splits.json |
| runs/<run>/<domain>/<guard>/{episodes.jsonl,run_*.json} | 120M (gitignored) | partner saved runs: luna_train_v5, nano_train, luna_val | `paths.episodes_path`, `paths.RUNS_DIR` (offline_v3.dataset_spec "partner.*", find_points, v4_online_metrics PARTNER_RUNS:238, load_steps) + manifest | live (dev check: partner.luna_train_v5) | data/partner_runs/ |
| tau_bench/tau_bench/envs/<domain>/{tools/*.py,data/*.json} | 7.3M | tool code + DB json + LICENSE | `paths.TAU_DIR` -> tau_copy.PKG_DIR (file-path loader, not sys.path) | live | vendor/tgr/tau_bench/ (unchanged) |
| runner/** (code + prompts/*.md + repro_core/config.json + exp_core/model_profiles.json) | 368K | partner TGR + conversation runner | `runner_path.RUNNER_DIR`; **inside the runner every data file is found via `os.path.dirname(__file__)` / ROOT = dirname(dirname(__file__))**: method_tgr/prompts.py PROMPT_DIR, repro_runtime/prompts.py PROMPT_DIR, repro_core/llm.py:25 config.json, repro_runtime/calls.py:32/80 config.json, exp_core/models.py:39 model_profiles.json, exp_core/models.py:30 `CACHE_ROOT` (overridden by base/guard/run_online.py to output/_llmcache/...), repro_core/llm.py:42 cache_dir (overridden) | live | vendor/tgr/runner/ MOVED AS A UNIT; prompts/config/profiles must NOT be split off into data/ (that would edit partner code; imports are absolute top-level names: `repro_core`, `repro_runtime`, `method_tgr`, `exp_core`, `repro_online`, `utility`, `policy_pipeline` — 70 import lines — so the folder is a sys.path ROOT and cannot be nested into our package) |
| code/ | 52K | Part-1 subset of runner (identical bytes) | `paths.CODE_DIR`/add_code_path | dead after the change above | delete |
| scoring/ (aspm, exp_core/model_profiles.json copy, policies/{curated,gold_v2,predicates,tau_bench}, scripts/{reproduction,tgr,validate_aspm.py}) | 392K | partner scoring scripts + gold policies; no import/open anywhere in base/v4/v3 (grep `from_shieldagent/scoring` = 0 hits outside docs) | only the deleted `scoring/p10_eval.py` built `output/eval/` symlinks to it | dead | delete or archive (D8); contains gold material, keep out of the package either way |
| gold/ (`__init__.py`, context.py, airline.py, retail.py) | 56K | gold predicate code | referenced ONLY by the no-gold tests (string constants) and PROVENANCE | dormant | data/gold/ without `__init__.py`, or `gold/` at ROOT; test constant `gold_dir` (test_v4_no_gold_import.py:254) and `GOLD_PATTERNS` ("from_shieldagent/gold") must be updated to the new path |
| LICENSE, PROVENANCE.md (56K), SHA256SUMS (20K) | | | SHA256SUMS read by direct_facts_v4 (sha check), load_steps.py:254, run_online_v4.py:770 (guard_input_files) | SHA256SUMS dies with check_copies/partner hash checks; PROVENANCE.md keep (rewrite paths) | |

### 2.3 Live inputs that sit in output/ (not in code folders) and are generated by v3 code
Not in git (gitignored dirs `output/eval_v3/`, `output/eval_v2/`, `output/online/`). Losing the VM loses them.

| file | size | generator | readers | recommendation |
|---|---|---|---|---|
| output/eval_v3/rule_table_{airline,retail}.json | 112K / 116K | v3/state_tracker/rule_table.py (reads rule_set.json, method_tgr.rules.to_aspm, repro_runtime.verify.rule_value; deterministic; its main() first runs check_manifest) | facts_format_v3.rule_table_path/validate, tgr_tracker_v3.load_rule_table (RULE_TABLE_REL), feedback_v3/v4 (arg), v3_audit.TABLE, run_online_v4.guard_input_files; every v4 guard build | MOVE (copy first) to data/rule_tables/<domain>.json, keep the generator (merge rule_table.py into the v4 rules module: needed for every new domain) |
| output/eval_v3/online_tasks.json, b3_tasks.json | 24K / 16K | v3 runner "fresh build" (run_online_v4 `tasks-file`/`b3-tasks-file` compare file vs fresh build; pinned `TASKS_FILE_SHA256`, `B3_TASKS_FILE_SHA256`, `V3_VERSION`, `B3_BUILD` strings that name v3) | run_online_v4 (TASKS_FILE), v4_online_metrics, audit_v4_online_recompute, freeze list | MOVE to data/tasks/; keep the fresh-build-equals-file check as a data check, drop the sha pins and the "v3.p13.3" version strings |
| output/eval_v3/p1_check_index.jsonl | 16M | v3 p1 index script (not in the tree any more) | v3_audit.INDEX -> v3_labels.load_index -> v4_offline_eval (dev check) | KEEP in place (old result + dev-check input), address through a named constant in the dev-check module via `env.out("eval_v3", ...)` |
| output/eval_v3/tool_labels.jsonl, tool_labels_holdout.jsonl | 4.4M / 116K | v3 p3 labelling | v3_audit.LABELS -> v3_labels.load_tool_labels (dev); holdout file only by holdout path (v4 refuses holdout) | KEEP in place, same |
| output/eval_v3/questions_answers.jsonl | 13M | written by v3 real runs (ANSWERS_REL, questions.py:95) | v4_offline_eval.V3_STORE (read-only, dev keys only, DevOnlyStore), v3_p12.STORE | KEEP in place (read-only store) |
| output/eval_v3/B2/B2_20261023T155537Z_c842d895, B3/B3_20261023T190740Z_9bf882c0 | 120M / 34M | v3 online runs | v4_online_metrics BASELINE_PLAN, run_online_v4 BASELINES, audit_v4_online_recompute V3_BASELINE (arms none, direct, tgr_frozen read as baseline; tgr_tracker_v3 arm to be dropped from the lists; `direct_facts_v3` arm folders exist and are refused) | KEEP in place; name them once (one baselines table in the metrics module), purity rule "never open eval_v3 as a live folder" keeps working only if the dir keeps its name |
| output/eval_v3/manifest_eval_v2_data.sha256 (+ .pre_reorg) | 120K each | `frozen.py --build` (refused if exists) | check_manifest from run_online_v4:2328, v4_offline_eval:1265, v4_message_check:1531, test_v4_v3_untouched | MOVE to data/manifests/eval_v2_data.sha256 (tracked in git, 120K); see D2 |
| output/predicate_types.json (+ .md, p3_agent_review.json) | 16K | hand-written | base/state_tracker/predicate_types.TYPES_JSON (tgr_tracker.py, points_tgr, lookup_format.validate...), also hashed in 3 pins | MOVE to data/predicate_types.json |
| output/eval_v2/stage_a/<agent>/<guard>/episodes*.jsonl | 227M | v2 Stage A runs | base/fork/offline_v3.dataset_spec "stage_a.*" (dev sets stage_a.luna.tgr_frozen/tgr_tracker), schema.STAGE_A_DIR | KEEP in place (closed folder of the manifest) |
| output/online/p10_luna_train (+val, nano_train, smoke) | 17M+... | v2 p10 online runs | offline_v3 "ours.p10_luna_train" (`ONLINE_DIR`), manifest glob `output/online/p10_*` | KEEP in place |

---------------------------------------------------------------------------------------------------------------
## 3. output/ : who writes, who reads

Top level of predicate_correctness/output (2.8G): `_llmcache` 1.5G, `eval_v2` 381M, `eval_v3` 367M, `eval_v4` 302M, `logs` 163M (2375 files), `online` 53M, `archive` 9.2M, `eval` 1.9M, plus loose p2/p3/p6/p8/p10 files and `steps_*.jsonl` (13M), `implementation_log.md` (232K). There is no `code_projects/output`.

| dir | written by | read by live code? | verdict |
|---|---|---|---|
| output/logs/ | every command (stdout redirects), `paths.LOGS_DIR`; v4_message_check JSON, v4_online_metrics (`v4_<step>_<run>_metrics.*`, `_diagnosis.json`), watchers' locks | metrics files read by docs/reports/paper/method_figs/src/extract_v1.py (ROOT/"predicate_correctness/output/logs/v4_{B2v4,B3v4,Hv4}_*_metrics.json", file names hard-coded) and make_v4_figures.py (numbers copied by hand) | KEEP; the six whitelisted final files are tracked in git (.gitignore). If output/logs ever moves, extract_v1.py breaks |
| output/_llmcache/ | judge/structured/tool-loop caches from runner `models.CACHE_ROOT` overridden to `output/_llmcache/<...>` (run_online.py:321 `v2_<out_root>_<agent>`, run_online_v4 LLMCACHE_DIR, find_points `LLMCACHE_DIR`/`_find_cache_dir`) | live runs (cost saving), points_tgr reads caches (key[:2]/key.json) | KEEP, never touched; needed for repeat live runs, NOT for the standin offline check ($0) |
| output/eval_v4/ | v4 runs (B1v4,B2v4,B3v4,Hv4/<run_id>/...), dryrun/, dev/ (offline_*_rows.jsonl, ledger), cases/ (K*.jsonl, answers.jsonl, SHA256SUMS), overlays/, fix1/fix2, v4_freeze.json (+4 superseded), freeze_list.txt, questions_answers_v4.jsonl (3.9M), form_check/message_check/dev_check/cases_check reports | LIVE INPUTS: `questions_answers_v4.jsonl` (V4_STORE; soft_stop_v4 QUESTIONS_FILES for spend; real-mode store), `cases/answers.jsonl` (CASES_STORE), `dev/dev_spend_ledger.jsonl` (spend cap). Run folders are read by metrics/report/diagnosis/after_run. `overlays/` only by v4_merge_overlays (build-time). `v4_freeze.json`, `freeze_list.txt` only by the freeze machinery | KEEP in place (V4_ROOT = env.out("eval_v4")); delete freeze files' readers; old files stay. `dev/offline_standin_rows.jsonl` is THE reference for "rows file must stay identical" (rows hold no path strings: grep for from_shieldagent/output/v3/v4 = 0 hits; keys arm ids `v3`, `v3sj`, `fz`, `ck`, `ds` like `stage_a.luna.tgr_frozen` are data) |
| output/eval_v3/ | v3 era | see 2.3 (baselines, labels, store, manifest, tasks, rule tables). `dryrun/` 154M, `harm/`, `b3_prep/`, p*_.md reports, `v3_freeze.md` (hash-checked by test_v4_v3_untouched; goes) | old results, plus the inputs of 2.3; name must stay (purity guard string `V3_RUN_ROOT`) unless D3 |
| output/eval_v2/ | v2 (base.guard.run_online --out-root, base.fork.find_points writes `fork_points_saved.jsonl`, `fork_rates_saved.json`, `checks/rebuild*.md`) | stage_a runs (dev sets), stage_b (offline_v3 "stage_b" family), fork points (rebuild_check) | closed folder of the data manifest: ANY new file there = "added" = check fails. Keep read-only; code that writes there (base/guard/run_online Stage A, find_points) must be dropped or pointed elsewhere (other agents) |
| output/online/p10_* | v2 online | offline_v3 "ours.*", manifest | keep |
| output/eval/ | built by deleted `scoring/p10_eval.py`: 41 symlinks (`output/eval/{policies,exp_core,aspm,agent/predicates,scripts}` -> `../../from_shieldagent/scoring/...`) + saved gold.jsonl/metrics | NO reader in base/v4/v3/docs scripts (grep). Docs (next_time/codebase_structure) say "read by the offline dev sets": **wrong** (dev sets read from_shieldagent/runs) | dead old result. Renaming from_shieldagent breaks the 41 relative symlinks (tracked in git as symlinks) -> delete the symlink farm, keep gold.jsonl results as files, or leave dangling |
| output/p2..p10 loose files, steps_*.jsonl, p6_values.jsonl, p8_changes.jsonl, p10_metrics.json, predicate_types.* | old Parts 2-10 scripts (base/state_tracker/load_steps, run_lookups, p7_sample, decide_again, type_counts; base/guard/offline.py) | only by those old scripts; **predicate_types.json is the one live input** | old results; move predicate_types.json (2.3) |
| output/archive/ | cleanup tarballs | no | old |
| output/implementation_log.md | manual | no | old |

Implication: nothing needs to be moved out of `output/` except the small deterministic inputs in 2.3 (rule tables, tasks, manifest, predicate_types). Everything else is addressed through `env.out(...)` and stays byte-identical, so old logs, run.json paths and the manifest of eval_v2 data remain valid.

---------------------------------------------------------------------------------------------------------------
## 4. Docs and scripts that reference code paths (would go stale)

Pattern checked: `predicate_correctness`, `from_shieldagent`, `base|v3|v4/<sub>`, `*_v3.py|*_v4.py`, `facts_v[34]`, `questions_v[34]`, `output/eval_v*`, `v4_freeze`, `SHA256SUMS` (hits per file).

Must be edited after the reorg (live docs / live scripts):
| file | hits | note |
|---|---|---|
| codebase_structure.md | 18 | whole tree + "Notes" + "Run the tests" rewritten; its statement that `output/eval/` is read by dev sets is wrong |
| predicate_correctness/README.md | 26 | code map table, "How to run a module" (`python -B -m v4.guard...`), the manifest note |
| next_time.md | 4 | "Where things are", Known problems (stale manifests; freeze goes away), venv path |
| README.md (root) | 1 | link to predicate_correctness/README.md map line |
| predicate_correctness/base/state_tracker/README.md | 11 (300 lines) | describes old parts 1-8; delete or move to docs |
| predicate_correctness/from_shieldagent/PROVENANCE.md | 56K | folder names, "Never edit a copy", `tests/check_copies.py`, `state_tracker/paths.py::add_code_path` instructions |
| docs/reports/tracker_v4_report.md | 29 | cites module paths and run commands (the report is a result doc; at minimum add a "paths as of the run" note) |
| docs/reports/paper/method_figs/src/extract_v1.py | reads `ROOT/"predicate_correctness/output/logs"` | keep logs location or update; hard-coded file names of final metrics |
| docs/reports/paper/method_figs/src/{check_numbers.py, check_tex.py, common.py, f*_*.py} | use `ROOT = parents[5]`, `docs/...` only; `sys.path.insert(Path(__file__).parent)` (harmless local import) | no change unless docs move |
| docs/reports/figures/make_v4_figures.py | docstring line 3 only (numbers hand-copied) | cosmetic |
| docs/reports/paper/outline_method.tex | 0 code-path hits | none |
| .gitignore | paths `predicate_correctness/from_shieldagent/runs/`, `predicate_correctness/output/...` | MUST be updated with the rename (else the 120 MB runs and the 2.8 GB output become trackable); also add new data/ ignores (data/partner_runs/) |
| v4/scoring/v4_report.py | `REAL_OUT_DIR = REPO/docs/reports`, reads `docs/reports/tracker_v3_report.md` and `tracker_v3_full_report.md` (do not exist any more) | writes into docs; keep `env.REPO` for this |
| write_guard consumers (v3_offline_eval/v4_offline_eval) | `FIG_DIR = PC/../docs/reports/figures` allowed for writes | offline eval writes figures into docs/reports/figures; keep in env (`env.REPO/"docs"/"reports"/"figures"`) |
| tests asserting literal strings | test_v4_run_online.py:1822 (miniconda path), :284-285 (file lists naming `v3/guard/tgr_tracker_v3.py`, `from_shieldagent/...`), test_v4_form_check.py:39 (forbidden words incl. `from_shieldagent`), test_v4_no_gold_import.py (GOLD_PATTERNS, gold_dir, `_MODULE_STRING` regex, `SCORING_PARENTS`, `STRICT_DIRS`) | all are path/name strings that change with the move |

Frozen history docs that cite old paths and are fine to leave stale (add one line "paths as of 2026-10"): docs/planning/tracker_v4/{preregistration_v4.md (40 hits), code_change_map.md (35), overview.md (10), predicate_table.md (6), cases_spec.md, reading_guide_v4.md, reading_notes/* (port_map.md 50, v3_structure.md 30, metrics_costs.md 16, tgr_portability, tgr_build_method, facts_rules, tiny_questions, tau3_*)}, docs/planning/vm_migration/{refreeze_evidence.md 159, facts_round1.md 76, rebaseline_note.md 21, plan.md 11, plan.html 2}. `docs/planning/tracker_v4/banking_seal.sha256` is about tau2-bench, untouched. `run_online_v4.RESUME_AMENDABLE_DOCS` points at preregistration_v4.md (freeze machinery, goes).

---------------------------------------------------------------------------------------------------------------
## 5. Hazards (things other areas must know)

H1. **Row-identity constraint.** Offline rows file contains no path strings (grep 0 hits), so path moves do not touch it. But (a) keys that are DATA and must not be renamed by the "drop suffix" rule: arm ids `none, direct, direct_facts_v4, tgr_frozen, tgr_tracker_v4`, step ids `B1v4 B2v4 B3v4 Hv4`, row keys `v3`, `v3sj`, `fz`, `rec["v3"]/rec["v4"]`, dataset names `stage_a.luna.tgr_frozen`/`ours.p10_luna_train`/`partner.luna_train_v5`, `tracker.version "v4"`, `facts: "v4"` switch values, fact-file `v3_source` field; old results, `extract_v1.py` and `check_numbers.py` read them. (b) order: file order in `offline_v3.dataset_spec` uses `paths.DOMAINS` = (airline, retail); changing it reorders rows (see H8).
H2. **Kept manifest is path-keyed and mixes data and code.** `frozen.py` lists: all of `output/eval_v2/`, `output/online/p10_*/`, `from_shieldagent/runs/`, `from_shieldagent/rules/`, `from_shieldagent/splits/splits.json` (data) AND `METHOD_FILES` (16 code files, lookups json, predicate_types.json, runner code, judge.md = code hashes). Self-pin `MANIFEST_SHA256` in code. Any rename of `from_shieldagent` or move of rules/splits/runs/lookups forces a REBUILD (`--build` refuses if file exists). To keep "only the eval_v2 DATA manifest check", drop the METHOD_FILES group, keep the 4 data groups, rebuild with new paths, drop or keep the self-pin (D2). `CLOSED_FOLDERS` semantic: a new file under output/eval_v2 or output/online/p10_* fails the check. Current manifest is already stale (next_time.md); a `.pre_reorg` copy exists.
H3. **Recorded relative paths.** (a) fork points: `fork_points_saved.jsonl` etc. in closed `output/eval_v2/` store `episodes_path: "from_shieldagent/runs/..."` relative to the project dir (31 lines in the saved file), read by base/fork/rebuild.py (`read_line(fp.episodes_path)`) and rebuild_check.py:295 (`PC_DIR/episodes_path`). The files cannot be edited (manifest). If rebuild tooling stays, `env.resolve()` needs a LEGACY prefix map; if Stage-B/fork tooling is dropped (it only serves v2 forks), no problem. (b) run.json / BASELINES store `run_dir` and `task_file` relative to the project dir (`output/eval_v3/B2/...`, `output/eval_v3/online_tasks.json`): readers `run_online_v4.py:2038-2055` join with `pc_dir`; if tasks files move to data/tasks, update the BASELINES entries and `TASKS_REL` and decide whether to resolve old run.json strings through `resolve()`. (c) `output/eval/` symlinks (41), relative, break on rename of from_shieldagent.
H4. **Runner is a sys.path root.** Absolute top-level imports (70 import lines), `__file__`-relative prompts/config/profiles/CACHE_ROOT; it must remain one folder on sys.path (`env.setup_imports()` inserts `VENDOR/runner`). Never nest it in the package; never split prompts to data/. `from_shieldagent/` itself must not be put on sys.path (its `code/` folder would shadow the stdlib module `code`; resolved by deleting code/). `sys.dont_write_bytecode` must be set before importing the runner or `__pycache__` lands in vendor/.
H5. **Gold test is path-sensitive.** test_v4_no_gold_import scans STRICT dirs for `"gold"` path constants and the text `from_shieldagent/gold`, and at runtime audits opens of basenames containing "gold" and module files under `from_shieldagent/gold`. After the move: update `GOLD_PATTERNS`, `gold_dir`, `STRICT_DIRS`/`V4_EXTRA_GLOBS`/`SCORING_PARENTS` (new package/sub names); keep gold dir off `sys.path` and outside the package so the test still means something; env.py must not mention gold. Both `v3/tests/test_no_gold_import.py` (deleted) and v4's currently scan `base/guard`, `v3/guard`, `v4/guard`, `v4/state_tracker`.
H6. **Import-time setup chains** (hidden coupling): `base.fork.points_tgr` -> `base.guard.tgr_tracker` -> `runner_path.setup()`; `rebuild_check` relies on points_tgr's side effect ("path set by base.fork.points_tgr"); `decide_again` relies on `tgr_to_aspm` (`add_code_path()` at import) for `repro_runtime.mln`; `direct_facts_v4`, `feedback_v4` set the runner path at import; v4/state_tracker/__init__ and base/state_tracker/__init__ import-order-sensitive. `feedback_v4` also registers helper names through `from v3.state_tracker import code_helpers/message_view/questions  # registers names` (that is deepening #1, not mine).
H7. **Module names as strings** (change with the rename, not caught by grep-imports): run_online_v4.py:186-192 `V3_RUNNER_MODULE, V4_MODULE, DF4_MODULE, QV4_MODULE, FREEZE_MODULE, B1_SUMMARY_MODULE, INTERIM_MODULE` (+ `WATCHER_SCRIPT = "v4/scoring/v4_interim.sh"`), tgr_tracker_v4.py:101-102 `FEEDBACK_MODULE, FREEZE_MODULE` (+ `_rebind(..., FEEDBACK_MODULE=...)` of v3 code objects), v4_offline_eval.py:682 default `"v4.guard.feedback_v4"`, v4_freeze.py:53 `RUNNER_MODULE`, v4_merge_overlays.py:65/273 module lists and `importlib.import_module("v4.state_tracker.questions_v4")`, test _MODULE_STRING regex, `INPUT_FILES` tuples in tgr_tracker_v4.py (file paths recorded into run.json for input hashes: provenance, relative to project dir; decide if kept as list-of-files without hashing, D5), `FREEZE_REQUIRED_EXTRA`, `guard_input_files()` (walks base/v3/v4 folders). run.json written by old runs stores these names too; new runs will differ, acceptable.
H8. **`DOMAINS` order differs per module on purpose or by accident:** paths.py `("airline","retail")` (drives dataset file order and rows order), v4_online_metrics `("airline","retail")`; run_online_v4.py:212, v4_merge_overlays.py:55, v4_form_check.py:36 `("retail","airline")` (unit ordering, shards). A blind dedupe changes row order or shard assignment. Use a registry with explicit per-use ordering (e.g. `domains(order="alpha")`), or keep two named tuples; check that the offline rows file is still identical.
H9. **tau-bench task files come from the venv by path** (`rebuild_tasks.TASK_FILES`, `audit_v4_online_recompute.TAU_ENVS`, v4_form_check `~/opt/...`); the vendored tau_bench copy has tools+data only. Needs `env.tau_bench_dir()`; for τ² / τ³ ports a second kind (`tau3`: `.venv_tau3`, `third_party/tau2-bench`) plus per-benchmark task loaders; `_no_user`/`venv_available()` in rebuild_check keys on this.
H10. **v3 data still opened by "kept" code:** v4_merge_overlays (facts_v3/questions_v3 + overlays in output/eval_v4/overlays), build_questions_A4.py (questions_v3.json), run_online_v4 (`from v3.guard import direct_facts_v3 as DF` for the `direct` arm builder and `_policy` loader at lines 1328/2397; direct_facts_v3 reads `POLICY_REL`, `SUMS_REL`), v4 tests (question_texts, metrics, direct_facts, run_online, guard fixtures via build_questions_fixture_v4). Decide before deleting `facts_v3_*`/`questions_v3.json` (D6). The `direct` arm needs the policy loader and `to_aspm`/`DirectGuard` path from direct_facts_v3 -> merge into v4 direct arm.
H11. **Writes outside output/:** v4_report -> `docs/reports/`; offline eval figures -> `docs/reports/figures`; check_numbers.py -> `docs/planning/paper/outline_number_check.md`. write_guard roots: `[OUTPUT_DIR]` or `[OUTPUT_DIR, FIG_DIR]`; keep `env.REPO` for these.
H12. **Stale exact-string tests**: any test comparing the miniconda interpreter string, `v3/...` file lists, `from_shieldagent/...` file lists breaks mechanically (list under section 4).
H13. **Depth-based roots**: moving modules into different depth breaks every `dirname x3`; with env.ROOT derived once from `env.py`'s own location this is fixed in one place. Do the env module BEFORE moving files.

---------------------------------------------------------------------------------------------------------------
## 6. Open decisions for the user (with recommendation)

D1. Top-level package name. Recommend KEEP `predicate_correctness` (matches repo/folder/docs/.gitignore; kills the generic top-level names `base`, `v3`, `v4` that can collide in the venv; shorter alias unnecessary). Cost: long `-m` paths and a stutter dir `predicate_correctness/predicate_correctness/`; acceptable (standard layout). Alternative `pguard`/`pc`: only if you accept renaming all docs.
D2. Eval_v2 data manifest: (a) keep path-keyed manifest of data only (eval_v2, online/p10_*, partner_runs, rules, splits), rebuild once at the new paths, drop METHOD_FILES and the code self-pin; (b) or stop path-keying (store relative-to-DATA names). Recommend (a), location data/manifests/eval_v2_data.sha256 (tracked in git). Note: the rule/split/run files move, so the rebuild is mandatory; run `--build` only after all moves, with the old manifest saved aside.
D3. Keep output dir names `eval_v2`, `eval_v3`, `eval_v4`. Recommend KEEP (367 MB + docs + run.json + purity strings depend on the names; "old results stay as files"). Only the code/data names lose version suffixes.
D4. Interpreters: one interpreter (the tau-bench venv) for everything vs two kinds. Recommend `python("tau")` for anything that touches tau_bench/litellm/runner and `sys.executable` ("std") for stdlib-only scoring; drop the hard-coded miniconda path, rewrite the test that asserts it. Needs one decision whether miniconda python must stay supported.
D5. Run provenance: `guard_input_files()`/`INPUT_FILES` record per-file sha256 into run.json. That is code-hash recording, not a gate. Recommend drop hashing entirely (consistent with "remove all code-hash checks"), keep run.json fields that identify data (rule set sha, tasks file sha as DATA, splits sha).
D6. Is the overlay merge (v4_merge_overlays + output/eval_v4/overlays + build_questions_A4) still a live tool? Recommend NO: facts_v4/questions_v4 are now the source of truth; delete the merge script, build_questions_A4.py, the v3 inputs, and keep overlays as old files. Then facts_v3/questions_v3 and the `_rebind` machinery have no reader.
D7. Policy text: use `files_given/*_wiki.md` (human copy, byte-equal to partner's policies) or `data/policies/*_wiki.txt`. Recommend data/policies/ (the live path, text equals files_given; files_given stays for people).
D8. Partner `scoring/` (392K, dead, contains gold_v2 policies, `scripts/`) and `gold/`: delete scoring/ (git history keeps it), keep gold/ outside the package (data/gold/, no `__init__.py`) only if you still want a gold scorer for the paper's "illegal writes" metric; otherwise delete too and keep the no-gold test as a guard on `data/`.
D9. Fork/Stage-B tooling (base/fork/{find_points,rebuild,rebuild_check,rebuild_tasks,points_tgr,schema}) is the only reader of recorded `from_shieldagent/...` episodes_path strings and the only writer into closed output/eval_v2. Recommend decide with the base-area agent; if kept, add the LEGACY prefix map to `env.resolve()`, if dropped none is needed (offline_v3 dataset loading itself only needs episodes_path()).
D10. Where `tests/` lives: repo root `code_projects/tests/` (an empty dir exists) or `<ROOT>/tests/`. Recommend `<ROOT>/tests/` next to pyproject (editable install, `unittest discover -s tests -t .`); remove the empty one.
D11. Data location for facts/questions: `data/` (tracked, versioned with the code, loaded via `env.data()`) vs package data inside `predicate_correctness/` (loaded via `importlib.resources`). Recommend `data/` outside the package per your "data separate from code"; accessors in env, one place to change when new domains arrive (`data/facts/<domain>.json`).
