# paid_gate notes (case reviewer)

LEAD-1: `module_map.md` row 1 lists `assert_tgr_safe(rule_set, config)`. The frozen contract has no such function. Suggested ruling: drop it from the map in the final merge (shared file, not edited by G3). No case. Blocks nothing.

LEAD-2: path of a callable that B11 replaces in an already-imported module. Contract is silent except B12. Suggested ruling: the module's B11 import path (`client` for `utility.utils`, `tgr_judge` for the judge modules). Tests do not assert it (PG-073, 097, 099). Blocks nothing.

LEAD-3: conftest switch (TODO in `tests/v5/conftest.py`). When the lead switches the conftest to `v5.paid_gate.install()`:
- Call it with `allow_subprocess=True`. Otherwise B22 refuses every `subprocess.Popen` in the pytest process, and every child-process paid_gate case fails. B23 writes `install(forbid_reads=…)` and does not fix the flag, so this needs no amendment.
- The old conftest serves stub `openai`/`anthropic`/`litellm` modules. B7 says no stub. Drop them.
- The old conftest allows DNS of loopback names and spawns of non-network tools. The contract refuses every name lookup (B3) and, with `allow_subprocess=True`, allows all spawns. Network spawns (curl, az) are then blocked only by B3 inside the spawned process if it is Python. Suggested ruling: accept; tests spawn only `sys.executable`. Not a guard behavior change for v5 runs, since build and replay do not pass `allow_subprocess=True`.
Blocks PG-085..087 (they fail with AssertionError until the switch).

LEAD-4: B13 names `make_completion` without a module. Cases put it in `tau_bench.envs.user` next to `completion`. Suggested ruling: patch it there. B13 does not say "already imported" is covered; no case for that.

LEAD-5: B21 states only reads under `_llmcache` are refused. Suggested ruling: refuse any `open` there (read or write), same as B18 does for fragments. Not tested.

LEAD-6: B18 "resolved path". Cases test normpath and cwd-relative paths (PG-031, 093). Symlinks are not tested. Suggested ruling: `os.path.abspath` is enough; `realpath` is allowed.
