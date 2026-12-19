# G1 × G2 seam: 10 failing G2 tests after the real G1 modules landed

Run: `pytest tests/v5/test_build_{reports,stages,xgroup,xgroup_b,xgroup_c}.py tests/v5/test_stage2_review1.py` → 10 failed, 128 passed.
Diagnosis was read-only. Probes stubbed `paid_gate.install` and set `TAU_BENCH_DIR` in memory to find the next cause behind each failure.

| test | cause | wrong side | fix |
|---|---|---|---|
| BLD-122 `[_tagger_pending]` (test_build_reports.py:325) | `AnswerPending("x")`. The real class needs `(key, request_path)` (backends.md:10, v5/backends.py:26). | G2 test | `AnswerPending("tag_airline", Path("x"))` |
| BLD-43/44 `[AnswerPending]` (test_build_stages.py:25 `_exc`) | `_exc` calls `cls(msg)` with one arg. Contract needs two. | G2 test | `_exc`: `e = cls(msg, Path(msg))` (2nd arg is `request_path` / `answer_path`) |
| BLD-43/44 `[StaleAnswer]` (test_build_stages.py:25) | Same. `StaleAnswer(key, answer_path)` (backends.md:11, backends.py:36). | G2 test | same `_exc` fix |
| BLD-22 (test_build_xgroup.py:12) | 1) `paid_gate.install` is a G3 skeleton. It raises `NotImplementedError` (v5/paid_gate.py:35). That gives `internal error: NotImplementedError`. 2) With a stub gate, the next stop is `env load: TAU_BENCH_DIR not set`. `make_cfg` passes no `env_root` (envload.md B4: "Tests always pass env_root"). | G3 (paid_gate skeleton) + G2 test | wait for G3 paid_gate. Also pass `env_root=<tau_bench/envs>` in `make_cfg`. Gate alone is NOT the only cause. |
| BLD-58 (test_build_xgroup_b.py:7) | paid_gate skeleton, then no `--env-root`. With a stub gate and `TAU_BENCH_DIR` set, it passes (exit 3, `PENDING at tagger`). | G3 + G2 test | add `--env-root <tau_bench/envs>` to argv (and G3 gate) |
| BLD-59 (test_build_xgroup_b.py:15) | paid_gate + env root as above. Then the test writes `{"tools": []}` as `<key>.answer.json`. FileBackend needs `{"request_hash", "text"}` (backends.md B8, backends.py:128). So it gets a `BackendError`, then "aborted at tagger", exit 2. | G3 + G2 test | write `{"request_hash": json.load(req)["request_hash"], "text": json.dumps({"tools": [...]})}` plus `--env-root`. Not checked: whether `tools: []` passes tagger validation. |
| BLD-120 (test_build_xgroup_c.py:9) | The fake Stage 1 gives `FakeRule` (no `exception_of`, `condition`, ...) to the real `stage2.compile`. The check at v5/stage2/__init__.py:127 raises `Stage2Error("rules is not a list of Rule")`. stage2.md:53 says rules are `draft.Rule` objects. | G2 test (fakes) | `make_rule` in g2_build_fakes.py:70 returns `v5.draft.Rule(id, chunk, action, condition="...", sentences, description=None, exception_of=None, exception_subtype=None)` with a condition over O names |
| BLD-121 (test_build_xgroup_c.py:23) | paid_gate skeleton. Then no env root. Then the smoke drafts dir `tests/fixtures/v5_smoke/airline/` does not exist (build.py:457, build.md B21/B38). So there is no `tag_airline` canned answer: "aborted at tagger", exit 2. | G3 + G2 test | add the fixture dir `tests/fixtures/v5_smoke/airline/tags.json` (+ drafts) and `--env-root`. Not checked: later stages once tags load. |
| BLD-124 (test_build_xgroup_c.py:31) | `make_compiled` uses the empty `make_o`, so O has no `added_sub` record. The real `O.kind("added_sub")` returns None (ontology/__init__.py:183). build.md:156 allows `kind: str or null` from the O record. | G2 test | give `make_compiled` an O that holds the item `added_sub` (e.g. `kind="code"`), or assert `row["kind"] == o.kind("added_sub")` |
| STG2-220 (test_stage2_review1.py:70 `_attr_o`) | The real `Item.__setattr__` (ontology/__init__.py:107) sends kind keys into `extra`. Then the test runs `it.extra = {}` and wipes them. So `expr`/`skip` are gone: `bad_item`, `under_renewal_limit` and `user_asked_renew` lose their database parts. G1's `extra` + `__setattr__` was accepted in review (p2/g1/reviews/ontology_r1.md:21). | G2 test | in `_attr_o`: `object.__setattr__(it, k, v)` in place of `setattr(it, k, v)` |

## Summary
- G1 module code: no fault found. Every G1 behavior matches its contract.
- G2 module code: no fault found.
- G2 tests and fakes: wrong in all 10 (exception ctor arity, FakeRule, missing env root, missing smoke fixture, answer-file format, empty O, `extra` wipe).
- G3 paid_gate skeleton also blocks BLD-22/58/59/121. It is not the only cause for any of them.
