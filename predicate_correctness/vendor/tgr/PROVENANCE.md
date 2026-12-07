# Provenance of the partner copies (short)

Full history (per-file sha table, copy logs, Part 1/7/10 notes): git history of `from_shieldagent/PROVENANCE.md`
(last version before commit "P3.2: partner code to vendor/tgr ...").

## Sources
| source | commit | notes |
|---|---|---|
| `~/ShieldAgent` | `1bacdb0` | TGR / Rules+Judge, Direct, conversation runner. Every copied file equals the commit. |
| `~/opt/tau-bench-59a200c` | `59a200c` | τ-bench tools + data (byte-identical to the venv install `~/venvs/tau-bench`). |

## Licenses
- `LICENSE` (this folder): `~/ShieldAgent`, MIT License, Copyright (c) 2024 Zhaorun Chen.
- `../tau_bench_copy/LICENSE`: τ-bench, MIT License, Copyright (c) 2024 Sierra.

## What is where (since P3.2, reorg 2026-12)
| now | was (`from_shieldagent/...`) | content |
|---|---|---|
| `vendor/tgr/` (this folder) | `runner/` | partner code, unchanged; a sys.path root (`tracker.env.TGR_ROOT`). Absolute top-level imports (`repro_core`, `repro_runtime`, `method_tgr`, `exp_core`, `repro_online`, `policy_pipeline`, `utility`); prompts/config/model profiles found via `__file__`. |
| `vendor/tau_bench_copy/` | `tau_bench/` | τ-bench repo root copy (tools + data); loaded only by `base/state_tracker/tau_copy.py`. P5 removes it (use the venv package). |
| `data/rules/<domain>/` | `rules/` | frozen TGR rule sets (`~/ShieldAgent/tgr_rules/<domain>/frozen/`, iteration 5, tag `tgr-frozen-v1`) |
| `data/policies/` | `policies/` | policy texts (= τ-bench `envs/<domain>/wiki.md`) |
| `data/splits.json` | `splits/splits.json` | partner train/val/test labels of τ-bench test tasks (`~/ShieldAgent/output/reproduction/labels/`) |
| `data/partner_runs/<run>/<domain>/<guard>/` | `runs/` | partner saved runs (120 MB, gitignored; pinned by `data/manifests/eval_v2_data.sha256`) |

Deleted in P2: `code/` (duplicate of `runner/`), `gold/`, `scoring/`, `SHA256SUMS`. Gold lives only in the external
gold repo (`TRACKER_GOLD_DIR`); the no-gold tests refuse any gold path.

## Rules
- Never edit the vendored code. Path or import changes go in our wrappers (`tracker/env.py`, `base/guard/`).
- Run Python with `-B` (no `__pycache__` in the copy). `repro_runtime.aspm.load()` imports the uncopied
  `agent.tools`: never call it. `utility/utils.py` builds an Azure client at import: only for real LLM calls.
