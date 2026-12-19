# G2 disputes

## D-G2-1 (lead, from build review 1, 2026-12-19): BLD-36 `--tags` must not call `get_tags`
- Review: build then makes `TagResult(tags=<raw dict>)` itself, so stage0 gets plain values, not `Tag` objects, and tagger B4, B7-B10 and the fallback count are skipped. Tagger contract suggests `tagger.get_tags(..., table=table, backend=None)`.
- Question: is BLD-36 right that build must not call `get_tags` when `--tags` is given?

### Rulings
**D-G2-1: TEST-WRONG** (arbiter, Fable high, 2026-12-19). The review is right. No user question: the contracts settle it.
- Why. Tagger contract: `get_tags(..., table=...)` is the table path (B1: `table` not None → `source="table"`, backend never called). Tagger Files row: "`--tags FILE` | `build` reads, passes a `dict`". Tagger "Not in scope" gives build only the file read. Stage0 contract: `tags` is `tagger.TagResult`, `tags.tags[<name>]` is a `Tag`, and "`build`: pass `TagResult` straight in". Stage0 B48 needs `tags.log` (the `tags_source: table` line of tagger B4). Tagger B7-B10 (text entry, object entry, bool/None, tool left out → `unclear`) exist only inside `get_tags`. Build CLI row "the tagger is not asked (G3.12)" means no model call for tags. It does not mean `get_tags` is skipped.
- Case BLD-36 new text. Setup: `tags_path` = valid JSON object in the contract shape, e.g. `{"get_x": {"tag": "read"}}` (not `{"effect": ...}`); fake `get_tags` records calls and returns `w.tag_result`. Expect: `get_tags` called exactly once, with `domain`, the `tool_schemas` of `DomainInputs`, and `table ==` the parsed file dict; `build_o`'s 2nd argument `is` the `TagResult` the fake returned; exit 0. The `backend` argument is not pinned (None or the run backend, B1 never calls it).
- Test `test_BLD_36_tags_path_skips_tagger`: drop `assert "get_tags" not in w.calls` and the `_tags_entries` helper. Assert `w.calls.count("get_tags") == 1`, `w.args["get_tags"][0]` kwargs `table == {"get_x": {"tag": "read"}}`, `w.args["build_o"][0][1] is w.tag_result`, `exit_code == 0`. Rename to `..._passes_table_to_tagger`.
- Unchanged: BLD-37/38 (`bad tags file` is found before the tagger, so `get_tags` and `build_o` not called), BLD-39, BLD-14 order, BLD-41.
- CONTRACT-FIX for the Session C merge, build CLI row `--tags FILE`: replace "with it the tagger is not asked" by "with it no tagger model call is made: build calls `tagger.get_tags(domain, tool_schemas, table=<the dict>)` (tagger B1)".

## D-G2-2 (lead, from build review 1): build fake `O.save` vs `ontology.save(o, path)`
- `g2_build_fakes.py` patches `O.save` (raising=False). The ontology contract and skeleton have only module-level `ontology.save(o, path)`. ar_rulings stage2 #9 already says `ontology.save(o, path)`.
- Question: must build tests fake `v5.ontology.save` instead?

### Rulings
**D-G2-2: TEST-WRONG (the fake)** (arbiter, 2026-12-19). Same as ar_rulings S2-9. Build must call `ontology.save(o, path)`.
- Why. Ontology contract Interface: module functions `save(o, path)` and `load(path)`; B7-B9 describe `save`. `O` has no `save` method. `raising=False` on `v5.ontology.O.save` adds a method that does not exist, so a build that calls `o.save(path)` passes here and fails on G1's real `O` in Session C.
- Fake fix in `g2_build_fakes.py`: delete `ps("v5.ontology.O.save", o_save, raising=False)`. Add `def save(o, path)` (same small JSON body, plus `w._enter("save", o, path)`) and `ps("v5.ontology.save", save, raising=False)`. Build calls it as `ontology.save(...)` (FK rule: `module.func`).
- `v5.ontology.O.unknown_effect_tools` stays patched on the class: it is a real `O` method (ontology B67, build B26, S13).
- Case text: `cases/build.md` FK line 6 and changelog line 155: `O.save` → `ontology.save(o, path)`.
- Tests that rely on the wrong fake: none patch `O.save` themselves (only fakes line 314). Every run that gets past Stage 0 goes through it. Tests that assert `O.json` exists: `test_build_cli.py:145`, `test_build_stages.py:50, 57, 278, 291`. No assert changes needed there, only the fake.
- CONTRACT-FIX (already in S2-9): build contract "Calls used" line (`ontology.O.save`) and Files row `O.json` ("via `O.save`") → `ontology.save(o, path)`.

## D-G2-3 (lead, from build review 1): BLD-100/101 `rules_reaching_stub` given as a float
- Stage1 contract S34 / skeleton type `Stage1Result.rules_reaching_stub` as `list[str]` (rule ids). BLD-100/101 fakes give 25.0 / 0.0, and build copies `float(...)`. ar_rulings AR-G2-B4: copy filtered to kept rules.
- Question: what does build put in `summary.rules_reaching_stub` (percent of kept rules from the id list?), and how must BLD-100/101 change?

### Rulings
**D-G2-3: TEST-WRONG** (arbiter, 2026-12-19). AR-G2-B4 stands. `Stage1Result.rules_reaching_stub` is `list[str]` of global rule ids (stage1 Interface, S34). `summary.rules_reaching_stub` is a float percent (build B24, summary table).
- What build writes: numerator = entries of `Compiled.rule_set["rules"]` whose `rule_id`, or one id in its `folded`, is in the stage1 list. Denominator = `len(rule_set["rules"])`. 0 rules → `0.0`. Always a float. Stage 2 not reached → `0.0`. Build never does `float(stage1.rules_reaching_stub)`.
- Fake fix: `make_stage1_result` default `rules_reaching_stub=0.0` → `()` stored as `list(...)`. This default is used by every build test that makes a `Stage1Result`.
- Case BLD-100 new text. Setup: 4 kept rules in `rule_set` (`C1.r1..C1.r4`). 3 params: (a) list `["C1.r1"]` → 25.0; (b) list `["C1.r1", "C9.r9"]` (C9.r9 not a kept rule) → 25.0; (c) list `["C1.x1"]` with `rules[1]["folded"] = ["C1.x1"]` → 25.0. Each: exit 0, value is a float. Drop the sentence "Case with Stage 2 drops or stubs not pinned".
- Case BLD-101 new text. Setup: `rule_set` with 0 rules. 2 params: list `[]`, and list `["C1.r1"]` (a stage 1 rule that Stage 2 dropped). Expect: `0.0` (float, no ZeroDivisionError), exit 6 with `no rules`.
- Tests to change: `test_build_reports.py` `test_BLD_100_rules_reaching_stub_copied` (line 96, rename `..._percent_of_kept`), `test_BLD_101_zero_rules` (line 104), `test_BLD_109_report_only_keys_no_gate` (line 177: `50.0` → `["C1.r1"]`). `test_build_cli.py:228` (`isinstance(..., float)` on the summary) stays right.
- No user question: report only, no gate reads it.

## D-G2-F1 (formula builder, test pass, 2026-12-19): FORMULA-424 helper fixture fails its own static check
- Test: `tests/v5/test_formula_check.py::test_formula_424_checks_against_scope_from_o`. Case: FORMULA-424.
- Contract: formula B45 (content_problems runs `helpers.check_helper`); helpers B3 ("The function is named `name`, else `function`").
- Why: `helper_item('h1', ['a'])` uses the default python `def f(a): return a`. So `check_helper(src, 'h1', ['a'])` returns `function: ... named 'h1', got 'f'`, and `content_problems` adds OProblem `('h1', 'python', 'helper_static')`. The test wants `set(records) == {'c2', 'c3'}` and gets `{'h1', 'c2', 'c3'}`.
- Fix proposal: in the test, pass `python="def h1(a):\n    return a\n"` to `helper_item`. Or give `helper_item` a default python named after `name` in the shared fixture.
- Ruling (arbiter, 2026-12-19): TEST-WRONG. Formula B45 says `content_problems` runs `helpers.check_helper`, and helpers B3 says the function must be named `name`. So the default `def f(a)` is a real `helper_static` problem for `h1`, and the code is right to report it. Fix in the test only: build the helper as `helper_item("h1", ["a"], python="def h1(a):\n    return a\n")`. Keep the asserts as they are (`set(ps) == {"c2", "c3"}`, c2 `("expr", "arg_count")`, c3 `unknown_type`). Do not change the shared `helper_item` default: the case fixture row fixes that text and other tests pass `python=` or patch `check_helper`. Case row FORMULA-424 should be read with that `python=` argument.

## Builder (stage2 test pass) disputes
- test_STG2_3, _4, _5, _30, _47 (tests/v5/test_stage2_rules.py), cases STG2-3/4/5/30/47: tests read `c.facts` as name→fact. Contract Compiled line 26 + `facts.json` section: `c.facts` is the file dict `{schema_version, domain, facts:{...}}`. test_stage2_files.py uses `c.facts["facts"]`. Rules tests should use `c.facts["facts"]`. Code follows the contract.
  - Ruling (arbiter, 2026-12-19): TEST-WRONG, all five. Contract `Compiled.facts` is "file facts.json", and the `facts.json` section gives the top as `{schema_version, domain, facts: name→Fact}`. `Compiled.questions` is the `questions.json` file dict the same way. The case words "facts keys" / "facts `{}`" mean the inner map. The other three stage2 test files already read `c.facts["facts"]`. Change the rules tests to: STG2-3 `set(c.facts["facts"]) == {"under_renewal_limit", "no_fines"}`, loop over `c.facts["facts"].values()`, `"TRUE" not in c.facts["facts"] and "FALSE" not in c.facts["facts"]`. STG2-4 and STG2-5 `c.facts["facts"] == {}` (other asserts stay). STG2-30 `c.facts["facts"]["staff_member"]["rules"] == ["1"]` and the same for `no_fines`. STG2-47 `c.facts["facts"] == {} and c.questions["questions"] == {} and c.drops == []`. Code keeps the file-dict shape.
- test_STG2_146 (test_stage2_files.py), case STG2-146: code item expr `"user_asked_renew AND loan__renewals < 2"` uses condition syntax; `formula.parse_expr` rejects `AND` (FormulaSyntaxError), so no closure. Item expr must be Python (`user_asked_renew and loan__renewals < 2`).
  - Ruling (arbiter, 2026-12-19): TEST-WRONG. Formula B1/B2: an item `expr` is one Python expression with lower-case `and`/`or`/`not`. Upper-case `AND` is condition grammar only (B26). The case row does not ask for a bad expr; it asks for a non_code item reached through a kept code item. Build the item as `code("needs_q", "user_asked_renew and loan__renewals < 2", ("S5",))`. The assert stays: `len(Q(c, "user_asked_renew")) == 1`.
- test_STG2_208: needs real `ontology.load` (G1, NotImplementedError). Should be XG or patch `v5.ontology.load`.
  - Ruling (arbiter, 2026-12-19): TEST-WRONG. Not XG: the case review says STG2-196..208 use `patch_o_io` and only STG2-217 is XG. Change to `def test_STG2_208(monkeypatch, tmp_path): patch_o_io(monkeypatch)` then `with pytest.raises(stage2.CompiledFormatError): stage2.load(tmp_path / "nope")`. Drop the unused `ok()` call. The fake `ontology.load` raises `FileNotFoundError` for the missing `O.json`. Code duty under B53: `stage2.load` must turn a missing dir or missing `O.json` (that `FileNotFoundError`, or its own existence check) into `CompiledFormatError`.

## D-HELPERS-73 vs AR-G2-H1 (builder, review-1 fix pass)
- Old case HELPERS-73 (`x.a = 1`, `y=[]; y.a = 1` → no `module_attr_write`) contradicts AR-G2-H1 and new HELPERS-158/160 (same bodies → `module_attr_write`).
- helpers.py follows AR-G2-H1 (any attribute store/delete). `test_HELPERS_73_local_attr_write` (2 params) fails until the case/test is retired or flipped. Lead to decide.
- Lead ruling on D-HELPERS-73 (2026-12-19): TEST-WRONG. HELPERS-73 predates AR-G2-H1. Under AR-G2-H1 `x.a = 1` and `y=[]; y.a = 1` give `module_attr_write`. Flip HELPERS-73 and its test to expect it.

## D-FORMULA-429a (builder, formula review-1 fix pass)
- Test `test_formula_nested_non_finite[429a]`: `args['d'] == {'a': 1}` with `d={'a': nan}`, wants `non_finite`. Case row FORMULA-429 has `args['d'] == {'a': nan}`.
- Both use a dict display. Formula B9 refuses dict display (`refused_form`). `evaluate` runs `check_expr` first, so the result is blocked `refused` before any run. Blocks either way (fail closed).
- Code follows B9. The deep NaN check itself is covered by 429b and `test_formula_429_dict_literal_with_nan_arg_on_right` (both pass).
- Fix proposal: drop 429a, or assert blocked with kind `refused`. Case row FORMULA-429 first form should read `args['d'] == args['e']` (as the extra test already does).
- Lead ruling D-FORMULA-429a (2026-12-19): TEST-WRONG. A dict display is refused by B9 at check time, so it never runs and blocks either way. Dropped 429a; 429b covers nested NaN.

## G2 build XG after G3 merge (diagnoser, 6c3303a)
- D-G2-X1 (test_BLD_22, BLD_58, BLD_59, BLD_121): TEST-WRONG. Cause: no env root, so `load_domain` raises `TAU_BENCH_DIR not set` (envload B4, 1e:3: "Tests always pass env_root"). Fix: new `real_env_root()` in `g2_build_fakes.py` (TAU_BENCH_DIR if set, else the v1 root from seam_decisions S5). BLD-22 passes `env_root=` to `make_cfg`. BLD-58/59/121 pass `--env-root`. BLD-22 and BLD-58 pass after this.
- D-G2-X2 (test_BLD_59): TEST-WRONG. Cause: the test wrote the tagger answer as bare `{"tools": []}`. FileBackend wants `{"request_hash", "text"}` (backends B5, B8), so it raised BackendError: "aborted at tagger", exit 2. Fix: read `request_hash` from the request file, write `{"request_hash": h, "text": "{\"tools\": []}"}`. Asserts unchanged. Passes.
- D-G2-X3 (test_BLD_121): TEST-WRONG (setup), open. Cause: the smoke drafts dir `tests/fixtures/v5_smoke/airline/` does not exist (deleted in step 0, ce04449). So the canned backend has no `tag_airline` answer: "aborted at tagger", exit 2 (build.py:457, build.md B21/B38). Code is right. Fix needs a new fixture dir (`tags.json` = a tagger answer for all 14 airline tools, plus `<chunk_id>.json` drafts that give no stub, drop or problem). That is outside the G2 test files, so not done. Lead to assign. Not checked: later stages once tags load.
