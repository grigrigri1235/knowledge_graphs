# Review build 1 (Opus medium, 2026-12-19)

Scope: `predicate_correctness/v5/build.py` at 2ec032b (diff from fcfaef6). Tests: 136/136 pass (cli, stages, gates, reports). XG files not run.

## Verdict: FIX

Fixes 1-3 break every real (non-fake) run. The tests pass because their fakes match the code, not the G1 contracts. So fixes 1-3 also need a dispute on the named test, filed by the lead (builders do not edit tests).

## Fix list

1. build.py:282-283. `--tags` builds `tagger.TagResult(source="table", tags=<raw dict>, log=[])` itself. Wrong against tagger contract:
   - `TagResult.tags` is `dict[str, Tag]`. Raw values (`"read"`, `{"tag": ...}`) reach `stage0.build_o`, which reads `tags.tags[name]` as a `Tag` (stage0 "Tag to effect"). Likely AttributeError → `internal error`.
   - Skips tagger B4 (first log line `tags_source: table`), B7-B9 (entry → `Tag`), B10 (missing tool → `unclear` + `tool_unclear` line, `table_key_ignored`). So `stage0_fallback_lines` (build B27) is wrong too.
   - Fix: `tags = tagger.get_tags(cfg.domain, inputs.tool_schemas, table=table, backend=None)`. Tagger B1 already never calls a backend on the table path; that is what build "tagger is not asked" means.
   - Test conflict: BLD-36 (`test_build_stages.py:135-142`) asserts `get_tags` is not called. Dispute: it should assert no `tag_<domain>` backend call and `table=` passed.
2. build.py:193-195. `o.save(path)`. Ontology contract line 36: `save(o, path)` is a module function; the skeleton `O` has no `save` method. Real run → AttributeError → exit 2 `internal error`. Fix: `ontology.save(o, run.out / "O.json")` (also fits the seam rule). Build contract "Calls used" says `ontology.O.save`; that text is stale (same as stage2 case-review item 9). Test conflict: `g2_build_fakes.py:314` patches `v5.ontology.O.save` with `raising=False`. Dispute: patch `v5.ontology.save`.
3. build.py:218. `float(s1.rules_reaching_stub)`. Stage1 contract line 21 and draft_checks line 52: it is `list[str]`, global ids of kept rules that reach a stub. `float(list)` → TypeError → `internal error` on every real run. Build B24 wants a percent over kept rules. Fix: `len(set(s1.rules_reaching_stub) & set(kept)) / len(kept) * 100` (0.0 when no kept rules). This is the "recompute over Stage 2-kept rules" reading of AR-G2-B4 for drops; Stage 2 stubs still not counted (lead rules). Test conflict: `g2_build_fakes.py:122` and BLD-100 pass a float (25.0). Dispute: pass a list of ids.
4. build.py:109-110 with 381-391. On `out dir is not a build dir` the code still writes `build.log`, `warnings.jsonl`, `summary.json` into the refused folder. Two harms: it touches a folder B3 refused, and the new `build.log` makes the folder pass the B3 test next run, so a rerun then deletes `O.json`, `summary.json`, `compiled/` etc. in a folder that was never a build dir. Fix: on this stop write nothing; return the summary in `BuildResult` only (AR-G2-B1 reviewer reading). Same for a crash before `_clear` passed (e.g. `paid_gate.install` raising): do not write into an unchecked folder. BLD-33 allows either way.
5. build.py:211-213. Stage 2 stub rows have `kind: None`. Summary table (`stubs` row, A2-X3): Stage 2 rows take `kind` from the O record. Fix: `kind = c.o.kind(st.name)` (or `s1.o.kind`).
6. build.py:228-229. The unbindable-stub line is skipped when any problem string contains the stub name as a substring. B29: each unbindable stub is a line in `problems`. A validate or check problem that only mentions the name hides it. Fix: drop the `not any(st.name in p ...)` filter (dedupe only exact equal lines if needed).
7. build.py:416/423 (low). argparse `allow_abbrev` is on, so `--dom`, `--smo` are accepted. CLI: "Unknown flags are errors". Fix: `allow_abbrev=False`.

Nits (no fix needed): unused `chunks` param of `_make_backends`, unused `gate`/`start_count` of `_execute`, unused `kset`, `_rate` overwritten later by `_finish_stage2`.

## Checked and fine
- $0: `paid_gate.install(forbid_reads=<5 B19 fragments>)` is the first step; `count()` taken right after and at end; higher end count → exit 2 `paid call refused`, `gate_refused` = end - start, count in `build.log` `end`. Only `--backend real` builds `RealBackend`; no client or network code in build. `PaidCallRefused` from any stage → exit 2. `parse_args` only does `mkdtemp` for `--smoke` without `--out` (a write, no read, no network).
- Gate order and codes: 6 over 5 over 1, all reasons listed (B22); stub rate exact `>` (B17); smoke maps 5/6 → 1 and stubs → 1 (B21); 2 and 3 stop before gates; `failed`/`pending` per table; `build_ok.json` only on exit 0, after summary (B12).
- Clearing (except fix 4): deletes only the 5 named files, `compiled/`, `tagger/request.json`, `tagger/answer.txt`, all under `--out`; keeps `<key>.*` files and `stage1/`. A symlinked `compiled/` makes `rmtree` raise (internal error), not follow.
- Seams: `envload.load_domain(domain, env_root=, policy_path=)`, `stage0.build_o(inputs, tags)` → `(o, log)`, `stage0.FALLBACK_EVENTS`, `splitter.split`, `stage1.run_stage1(chunks, o, backend)`, `Stage1Pending/Aborted` `.status/.chunk_id/.partial/__cause__`, `stage2.compile(o, rules, chunks, warnings=)`, `check`, `write`, `ontology.validate(o, content_check=formula.content_problems)`, `FileBackend(dir)`, `CannedDraftBackend(mapping)`, `RealBackend()` match their contracts.
- Contract rows with no code: none found beyond fixes above. B34 (no v4 data, no `tau_bench`) holds.

## Open items: which reading the code follows
- AR-G2-B1: code writes the summary into the refused dir (not the reviewer reading). See fix 4.
- AR-G2-B2: tagger `BackendError` → `aborted at tagger`; if the gate count rose, `paid call refused` is appended. A raw `PaidCallRefused` from the tagger → `paid call refused` only. Fits BLD-61.
- AR-G2-B3: validate problems go to `problems` as `str(p)` and fire exit 1 with `cross-file problem`. Reviewer reading.
- AR-G2-B4: code copies the Stage 1 value (copy reading), but the copy crashes on the real type. See fix 3.
