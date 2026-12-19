# build cases (G2, designer)

Fake convention (FK): tests monkeypatch the stage functions on their own modules (`v5.envload.load_domain`, `v5.tagger.get_tags`, `v5.stage0.build_o`, `v5.splitter.split`, `v5.stage1.run_stage1`, `v5.stage2.compile/check/write`, `v5.paid_gate.install`) and build must call them as `module.func(...)` (not `from x import f`). Contract lists these calls as seams but gives no injection parameter; this is the assumed seam. Fake results are built from G1/G3/G2 dataclasses (`Stage1Result`, `Compiled`, `TagResult`, `DomainInputs`). Default fake world: 1 chunk C1 with sentences S1,S2; 2 kept rules citing S1,S2; no drops; stage2.check -> []. "OK world" = that. Every case also asserts summary.json == result.summary and key order of B32 unless stated.

Reviewer additions to FK:
- Also fake `v5.ontology.validate` (returns [] in the OK world), and patch module function `v5.ontology.save(o, path)` (writes a small JSON file) and `v5.ontology.O.unknown_effect_tools` (returns []) on the class. These are G1 bodies.
- Fake `v5.paid_gate.install` returns a fake gate whose `count()` returns 0 unless the case says otherwise. Fake `v5.backends.FileBackend`, `CannedDraftBackend` and `RealBackend` with small recorder classes.
- Every OK-world run uses an empty `out` dir (or one holding `build.log`); see B3.
- `rules` in the summary is derived from `Compiled.rule_set` (S35). The fake `Compiled.rule_set` must hold as many kept rules as the case says (shape per `RB/contracts/stage2.md` Files, `rule_set.json`). Uncited sentences come from `rule_set["dispositions"]` rows `{sentence, disposition, rule_ids, reason, model_rule_ids}`.
- stdout lines (`DROPPED RULE`, `STUB RATE`, `PENDING at`, `build: exit <n>`) are checked through `main([...])` with capsys, never through `run_build` alone. The contract says `main` prints the report lines.
- A Stage 2 stub is unbindable when its `reason` starts with `unbound name` (stage2 contract `Stub`).

## Slice A: arguments, CLI, folder, order, files

| id | input | expected | source | XG |
|---|---|---|---|---|
| BLD-1 | `parse_args(["--domain","airline"])` | BuildConfig domain airline, backend file, max_stub_rate 10.0, smoke False, out_dir name matches `build_airline_\d{8}T\d{6}Z` under `output/` | CLI table, F2.1 | |
| BLD-2 | `parse_args([])` | BuildArgError (domain required); `issubclass(BuildArgError, ValueError)` | CLI | |
| BLD-3 | `main([])` | returns 2, message on stderr, no file created | CLI, Errors table | |
| BLD-4 | `parse_args` with all flags (`--policy --env-root --tags --out --backend canned --drafts-dir --max-stub-rate 5`) | fields map to config exactly | CLI | |
| BLD-5 | `--bogus` flag | BuildArgError; `main` returns 2 | CLI "Unknown flags are errors" | |
| BLD-6 | `--backend xyz` | BuildArgError | CLI | |
| BLD-7 | `--max-stub-rate abc`, `nan`, `inf`, `-inf` (4 params) | BuildArgError each; via `main` exit 2, stderr text, `--out` dir not created | B19, F7.76 | |
| BLD-8 | `--max-stub-rate -1` | BuildArgError | B19 | |
| BLD-9 | `--max-stub-rate 0` | accepted, 0.0 | B19 | |
| BLD-10 | `--smoke` | config backend "canned", smoke True; out_dir is a temp folder (not under `output/build_`); drafts_dir == `tests/fixtures/v5_smoke/airline` (ends with that path) | CLI, B21 | |
| BLD-11 | `--help` | `main(["--help"])` returns 0, usage printed, no file made. No flag name contains model/key/endpoint/spend (usage text check) | CLI | |
| BLD-12 | `--drafts-dir D` without canned, then run_build (OK world) | one warnings.jsonl line `{"stage":"build","chunk":null,"part":null,"kind":"ignored_flag",...}`; exit 0 | B30, A1-X17 | |
| BLD-13 | OK world, empty out dir | exit 0; files exist: O.json, stage0.log, build.log, warnings.jsonl, summary.json, compiled/ (fake write output), compiled/build_ok.json == `{"exit_code": 0}` | B1, B12, F2.19 | |
| BLD-14 | OK world, record call order in fakes | order: paid_gate.install, load_domain, get_tags, build_o, split, run_stage1, compile, check, write, with one `save` after build_o and before write (position otherwise free) (changed per D-G2-2 ruling, 2026-12-19); `build_ok.json` is written after summary.json (mtime/recorded order) | B1, F2.3 | |
| BLD-15 | OK world, fakes record O passed | run_stage1 receives the O returned by build_o; stage2.compile receives the O returned by stage1 (grown) | B1 "each stage sees O as left" | |
| BLD-16 | OK world; fake `install` records `forbid_reads` | install called first, before any file read (load_domain not yet called); `set(forbid_reads)` == {`data/facts`, `data/rule_tables`, `data/rules`, `data/questions`, `data/tool_table.json`} (paid_gate B19 text) | B5, A1-X6 | |
| BLD-17 | OK world, run three times into the same out | `build.log` of run 2 and run 3 byte-identical (both are reruns into a finished folder); no digit run like `\d{4}-\d{2}-\d{2}` or `\d{2}:\d{2}`; every line starts `build: `; events used are within the 11 allowed; contains start, backend, end | B4, F2.19 | |
| BLD-18 | build.log content, OK world | event order is start, backend, clear, tags, stage0, split, stage1, stage2, check, gate, end (subsequence) | B4 | |
| BLD-19 | OK world, no warnings from stages | `warnings.jsonl` exists and is empty | B30 | |
| BLD-20 | stages return warnings (stage1 warning, stage2 warning, stage0) | one JSON line each, keys in order stage, chunk, part, kind, detail; stage field matches source | B30 | |
| BLD-21 | OK world | summary.json text == `json.dumps(summary, indent=2)` up to a trailing newline; all 19 keys in the order of the table, types as stated | B32, Files | |
| BLD-22 | `--smoke`-free OK world, backend real (cfg.backend="real", no fakes for backends) | exit 2, reasons contain `paid call refused`, failed true, no build_ok.json, no network call (patch `socket.socket.connect` to raise), `litellm` not in sys.modules after | B6, 1e:22, F8.1 | XG (RealBackend + paid_gate real) |
| BLD-23 | cfg.backend="real" with fake `backends.RealBackend` whose every method raises PaidCallRefused; fake get_tags calls a backend method | exit 2, reasons ["paid call refused"], summary written, no build_ok.json | B6, B9 | |
| BLD-24 | Fake paid_gate: Gate.count() returns 0 at start and 2 at end, no exception | exit 2, `paid call refused` in reasons, `gate_refused` == 2, failed true, no build_ok.json | B5, A1-X5 | |
| BLD-25 | Gate.count 3 at start, 3 at end | gate_refused 0; exit 0 in OK world (count is a difference, not the raw value) | B5 | |
| BLD-26 | Gate.count 1 at start, 3 at end | build.log `end` line contains `2` (end minus start), not `3` | B5, B39 | |
| BLD-27 | Source scan: build.py module text and imported names | no `tau_bench`, no `litellm`, no `v5.guard`/`v5.replay` import in build.py text; in an OK-world run with every `v5.guard` public function patched to raise, exit is 0 | B34, B2 | |
| BLD-28 | `parse_args(["--domain","airline","--backend","canned"])` | drafts_dir default ends with `tests/fixtures/v5_smoke/airline`; smoke False | CLI --drafts-dir | |

## Slice B: clearing, tags, envload, pending, abort, internal errors

| id | input | expected | source | XG |
|---|---|---|---|---|
| BLD-30 | out holds old O.json, stage0.log, build.log, warnings.jsonl, summary.json, compiled/rules.json, compiled/build_ok.json; OK world | old files gone before first stage (fake load_domain checks absence); new ones written | B3, F4.162, F7.79 | |
| BLD-31 | out holds build.log, tagger/request.json, tagger/answer.txt, tagger/k.request.json, tagger/k.answer.json, stage1/x.answer.json | request.json and answer.txt removed (rewritten later from TagResult); k.* and stage1/* kept | B3, A1-X16 | |
| BLD-32 | out holds `build.log` + stale compiled/old.json | old.json gone, build proceeds, exit 0 | B3 | |
| BLD-33 | out holds an unrelated file `notes.txt` and no build.log | exit 2, reasons == [`out dir is not a build dir`], `failed` true, `result.summary` has all 19 keys, notes.txt content unchanged, load_domain fake not called, no `compiled/` created. Whether summary.json is written into that dir is not asserted (AR-G2-B1) | B3, A1-X15 | |
| BLD-34 | out does not exist | created, build runs | CLI --out | |
| BLD-35 | Failed run (exit 6) into a folder that had an old pass (build.log, summary.json with exit 0, compiled/build_ok.json) | no `build_ok.json` after | B3, F7.79, B31 | |
| BLD-36 | `tags_path` valid JSON object `{"get_x": {"tag": "read"}}`, fake get_tags records calls and returns `w.tag_result` | get_tags called once with `table ==` the parsed dict; build_o 2nd arg `is` the returned TagResult; exit 0 (changed per D-G2-1 ruling, 2026-12-19) | CLI --tags, G3.12 | |
| BLD-37 | `tags_path` missing | exit 2, reason `bad tags file`, get_tags and build_o not called, summary written, stage1_status null | A1-X17 | |
| BLD-38 | `tags_path` bad JSON; and JSON list (2 params) | same as BLD-37 | A1-X17 | |
| BLD-39 | tags_path points to a file that does not exist yet; fake install() creates it with a valid table | exit 0, no `bad tags file` (so the read came after install) | B5, A1-X17 | |
| BLD-40 | fake load_domain raises EnvLoadError("x") | exit 2, reasons ["env load: x"], summary written, build_o not called | B11 | |
| BLD-41 | DomainInputs.has_package False | exit 2, reason `env load: no env package for airline`, get_tags not called | B11, A1-X10, 1e:2 | |
| BLD-42 | load_domain receives cfg.policy_path and cfg.env_root unchanged | args equal | Interface | |
| BLD-43 | tagger raises AnswerPending | exit 3, pending true, failed false, stage1_status null, reasons ["pending at tagger"], stdout `PENDING at tagger`, O.json not required, summary written | B8, A1-X9 | |
| BLD-44 | tagger raises StaleAnswer | same as BLD-43 | B8 | |
| BLD-45 | tagger raises BackendError | exit 2, reason `aborted at tagger`, stage1_status null, failed true | B9, A1-X9 | |
| BLD-46 | fake get_tags raises PaidCallRefused directly | exit 2, `paid call refused` in reasons, stage1_status null, summary written, no build_ok.json | B6, Errors table "any guarded path" | |
| BLD-61 | fake get_tags raises BackendError with `__cause__` PaidCallRefused (gate count unchanged) | exit 2, `aborted at tagger` in reasons (B9 tagger rule). Extra `paid call refused` is allowed, not required (AR-G2-B2) | B9 | |
| BLD-47 | TagResult with request dict and answer text | `tagger/request.json` holds dict, `tagger/answer.txt` holds text | S53, Files | |
| BLD-48 | run_stage1 raises Stage1Pending naming chunk C2 | exit 3, stage1_status `pending at C2`, stdout `PENDING at C2`, O.json and stage0.log written, stage2.compile and stage2.write fakes not called, no build_ok.json, pending true, failed false | B8, F4.157 | |
| BLD-49 | run_stage1 raises Stage1Aborted at chunk C2 | exit 2, stage1_status `aborted at C2`, reason `aborted at C2`, O.json and stage0.log present, stage2 fakes not called, reasons == [`aborted at C2`], no build_ok.json | B9, F7.50, F4.158 | |
| BLD-50 | Stage1Aborted with `__cause__` PaidCallRefused | exit 2, reasons ["paid call refused"] | B9 | |
| BLD-51 | Stage1Aborted: no drop recorded, dropped_rules [] | abort never counted as drop; exit 2 not 6 | F7.50 | |
| BLD-52 | stage0.build_o raises Stage0Error | exit 2, reason `internal error: Stage0Error`, stage1_status null, failed true, summary written, no traceback out of run_build | B10 | |
| BLD-53 | param over exceptions: TaggerError, DraftCheckError, OntologyFormatError, Stage2Error, KeyError, RuntimeError raised from the matching stage | exit 2, reason `internal error: <ClassName>` | B10, A1-X8 | |
| BLD-54 | Stage2Error in compile with Stage 1 result present | exit 2; no exit 1/5/6 even if stage 1 had drops | B10, B12 | |
| BLD-55 | exception in `stage2.write` after compiled partly written | exit 2, no `build_ok.json` | B12 | |
| BLD-56 | crash after the compiled/ write (summary writer or later raises) | no build_ok.json | B12, A1-X3 | |
| BLD-57 | Stage1 pending + Stage 2 never ran | summary stage-2 keys empty: rules 0, stubs [], uncited_sentences {} (absent-equivalent), all keys present | B32, B25 | |
| BLD-58 | `--backend file` real FileBackend, empty tagger dir, real backends/tagger | exit 3, `tagger/<key>.request.json` written, stdout PENDING at tagger | B7, F4.159 | XG |
| BLD-59 | `--backend file`, tagger answer present, stage1 answer missing | exit 3 `pending at C1`, request file beside | B7 | XG |
| BLD-60 | run_stage1 raises Stage1Pending into a folder that had an old pass | no build_ok.json after; summary `pending` true, `failed` false, exit 3 | B8, B12 | |
| BLD-62 | out holds build.log and notes.txt | build runs (exit 0); notes.txt kept (only the B3 files are deleted) | B3 | |

## Slice C1: gates, rates, stubs (BLD-70..96)

| id | input | expected | source | XG |
|---|---|---|---|---|
| BLD-70 | OK world | exit 0, failed false, pending false, reasons [], rules 2, stub_rate 0.0, gate_refused 0 | F7.68, B1 | |
| BLD-71 | Stage1Result.dropped_rules has 1 entry (id R1, action A, sentences, reason, problems) | exit 6, reasons ["dropped rule"], summary dropped_rules has it, stdout `DROPPED RULE R1 A: <reason>`, no build_ok.json, failed true | B13, B23, F7.20, F0.7 | |
| BLD-72 | Compiled.drops has 1 item (rule id in Stage1Result.rules) and Stage1 dropped nothing | exit 6; entry `{id, action, sentences}` from matching Stage1 rule, plus its reason, `problems: []`; rules count excludes dropped rule | B13, A1-X4 | |
| BLD-73 | Stage1 drop + Stage2 drop | dropped_rules has Stage1 entries first, then Stage2 entries; one DROPPED RULE line each, same order | B13, B23 | |
| BLD-74 | Respond-rule drop with its own reason text (from stage2 drop) | exit 6, reason text kept verbatim in the entry and printed line | B13, F7.18 | |
| BLD-75 | Rule dropped in a chunk that is later lost (Stage1Result.dropped_rules has it, lost_sentences {C2:[S3]}) | exit 6; reasons contain `dropped rule` and `lost chunk`; the dropped rule is in summary dropped_rules | B14, F7.30 | |
| BLD-76 | dropped_helpers has one helper, no dropped rules | exit 0; helper in summary dropped_helpers `{name, chunk, reason}`; no `dropped rule` reason | B15, G7.5 | |
| BLD-77 | lost_sentences {C2:["S3","S4"]}, status incomplete | exit 6; reasons contain `lost chunk` and `stage 1 incomplete`; lost_sentences copied | B13, B16, F7.28 | |
| BLD-78 | status `incomplete` only (no lost) | exit 6 reason `stage 1 incomplete` | B13 | |
| BLD-79 | rules = 0 after Stage 2, status complete | exit 6 reason `no rules` | B13 | |
| BLD-80 | stub rate: 1 stub / 10 added parts, limit 10.0 | rate 10.0; exit 0 (equal passes) | B17, B35, F7.74, F7.80 | |
| BLD-81 | 1 stub / 9 added parts (11.111…) vs limit 10.0 | exit 5, reason `stub rate above limit`, stdout `STUB RATE 11.11% above limit 10.00%` | B17, B35, F7.75 | |
| BLD-82 | 1 stub / 3 added parts (rate 33.333…), `max_stub_rate` 33.33. Rounded to 2 decimals the rate equals the limit; the exact value is above it | exit 5, reason `stub rate above limit`, summary stub_rate == 100/3 (approx 1e-9), stdout via main `STUB RATE 33.33% above limit 33.33%` | B17, F7.75 | |
| BLD-83 | rate exactly equals limit as float (1/4 =25.0, limit 25) | exit 0 | B35 | |
| BLD-84 | denominator 0 | stub_rate 0.0, exit 0 | B18 | |
| BLD-85 | Stage 1 stubs: name X in C1 and name X in C2; 10 added parts | stub_rate 10.0 (X counted once); summary stubs has both rows, each with `stage: 1` | B18, F7.72 | |
| BLD-86 | Stage 1 stub X and Stage 2 stub X (same name) | Stage 2 stub has counts_in_rate true; 10 added parts → stub_rate 10.0 (numerator 1); summary stubs has 2 rows | B18, A1-X11 | |
| BLD-87 | Stage 2 stub with counts_in_rate false | not in numerator, still in summary stubs | B18, B29 | |
| BLD-88 | Stage 2 stub with counts_in_rate true | in numerator; `stubs` row has stage 2, chunk null, name and reason of the Stub, keys in order stage, chunk, kind, name, reason; a Stage 1 row is a copy plus `stage: 1`. `kind` value is checked in BLD-124 | B29, F5.37, A2-X3 | |
| BLD-89 | stub_rate JSON | exact float (e.g. 11.111111111111111), not rounded | B18, F7.73 | |
| BLD-90 | Compiled.stubs has Stub(name "x_field", reason "unbound name …", counts_in_rate False); check → [] | one `problems` line contains `x_field`; exit 0, reasons [] (stub alone never blocks) | B29, B20, A1-X12 | |
| BLD-91 | stage2.check returns ["p1","p2"] | exit 1, reasons ["cross-file problem"], problems == ["p1","p2"], failed true, no build_ok | B20, F7.78 | |
| BLD-92 | fake ontology.validate returns 2 OProblems; check → [] | `problems` contains `str(p)` for each; exit 1; reasons == [`cross-file problem`] (the one exit-1 reason; AR-G2-B3); validate called once, after run_stage1, with the O from Stage1Result and `content_check is formula.content_problems` | B37 | |
| BLD-93 | gates 1+5+6 all fire (check non-empty, rate above limit, one drop) | exit 6, reasons contain `cross-file problem`, `stub rate above limit`, `dropped rule` | B22, F7.77 | |
| BLD-94 | gates 1+5 fire | exit 5; reasons contain both | F7.77 | |
| BLD-95 | gates 1+6 fire; and 5+6 (2 params) | exit 6; reasons contain both fired reasons | F7.77 | |
| BLD-96 | one run per exit 0,1,2,3,5,6 (OK world, check non-empty, Stage1Aborted, Stage1Pending, rate above, drop) | failed false for 0,3; true for 1,2,5,6; pending true only for 3 | B22, Exit table | |
## Slice C2: gate timing, reports, smoke, main, summary shape (BLD-97..124)

| id | input | expected | source | XG |
|---|---|---|---|---|
| BLD-97 | stop before the end, 3 params: Stage1Aborted at C1, Stage1Pending at C1, stage2.compile raises Stage2Error | stage2.check fake not called; reasons == exactly the one stop reason (`aborted at C1` / `pending at C1` / `internal error: Stage2Error`); no gate reason | B12, F7.67 | |
| BLD-98 | exit 1, 5, 6 each | `compiled/` files still written (fake write ran), no build_ok.json | B12, F7.67, B31 | |
| BLD-99 | drops: 5 dropped rules | still exit 6 (no count limit), no accept-list option in parse_args (`--accept` is an unknown flag) | B36, F7.81 | |
| BLD-100 | 4 kept rules C1.r1..r4; rules_reaching_stub list: (a) [C1.r1] (b) [C1.r1, C9.r9] (c) [C1.x1] with rules[1].folded=[C1.x1] | each: summary rules_reaching_stub 25.0 (float); exit 0 (changed per D-G2-3 ruling, 2026-12-19) | B24, F7.83 | |
| BLD-101 | rule_set with 0 rules; rules_reaching_stub list [] or [C1.r1] | summary 0.0 (float, no ZeroDivisionError); exit 6 with `no rules` (changed per D-G2-3 ruling, 2026-12-19) | B24 | |
| BLD-102 | chunk C1 has S1,S2,S3; dispositions: S1 `rule`, S2 and S3 `no_rule` | uncited_sentences {"C1":["S2","S3"]}; exit 0 | B25, F7.84 | |
| BLD-103 | dispositions: S1 `exception`, S2 `no_rule` (C1 has S1,S2) | uncited_sentences {"C1":["S2"]} | B25, F7.85 | |
| BLD-104 | C2 lost (lost_sentences {"C2":["S3"]}); dispositions S3 `no_rule`, S1 `rule` | "C2" not a key of uncited_sentences; lost_sentences {"C2":["S3"]} | B25 | |
| BLD-105 | never-written rule: S2 has disposition `no_rule`, nothing dropped | uncited_sentences {"C1":["S2"]}; no `dropped rule` reason; exit 0 | B25, F7.49 | |
| BLD-106 | unknown_effect_tools from fake `O.unknown_effect_tools()` ["x_tool"] | summary list equals; exit 0 | B26, F7.86 | |
| BLD-107 | unchecked_reads 3 in Stage1Result | summary 3; exit 0 | B26, F7.87 | |
| BLD-108 | fake build_o yields 3 stage0 log lines `stage0: <event>: <tool>: <detail>`, 2 of them with events in `stage0.FALLBACK_EVENTS` (monkeypatch the set if empty) | stage0_fallback_lines 2; stage0.log kept in out | B27, F3.78, F3.79 | |
| BLD-109 | report-only keys all non-zero but no gate | exit 0 | B28, F7.88 | |
| BLD-110 | Stage1Result.status `complete`; and `incomplete` with a lost chunk (2 params) | summary stage1_status equals the status string | B33 | |
| BLD-111 | smoke, clean (real canned fakes: drafts dir with tags.json and C1.json; fake backends capture mapping) | exit 0; CannedDraftBackend mapping has `stage1_C1` and `tag_airline`; no guard call | B21, B38, F8.7 | |
| BLD-112 | smoke, chunk C2 has sentences and no draft file | mapping gets `stage1_C2` = `{"rules": [], "no_rule_reason": "smoke: no draft"}`; not a drop, not lost; exit 0 | B21, B38, F8.8 | |
| BLD-113 | smoke with a stage2 problem (check non-empty) | exit 1; reasons keep `cross-file problem` | B21 | |
| BLD-114 | smoke with a drop (gate 6) / smoke with stub rate above limit (gate 5) (2 params) | exit 1 for both; reasons keep real reason | B21, F8.7 | |
| BLD-115 | smoke with a stub below limit | exit 1 ("any stub exits 1") | B21 | |
| BLD-116 | smoke with Stage1Pending; smoke with Stage1Aborted (2 params) | exit 3 / exit 2 (not mapped to 1) | B21 | |
| BLD-117 | canned backend, chunk C2 with no sentences and no draft file | mapping has no `stage1_C2` key | B21 | |
| BLD-118 | `main(["--domain","airline","--out",D])` with OK world fakes | returns 0; stdout last line `build: exit 0` | main, stdout | |
| BLD-119 | `main` on exit 6 (drop), 5 (rate), 3 (Stage1Pending at C1), 2 (Stage1Aborted) | return value == n; stdout last line `build: exit <n>`; the `DROPPED RULE R1 A: <reason>` / `STUB RATE …` / `PENDING at C1` line comes before it | stdout contract | |
| BLD-120 | real stage2 + real formula, fake others | stage2.compile/check/write real on a tiny Stage1Result; exit 0 and `compiled/` non-empty | B1, F2.3 | XG (stage2 reads O through G1 ontology bodies) |
| BLD-121 | full airline smoke, real everything, `--smoke` against `tests/fixtures/v5_smoke/airline` | exit 0, summary keys full | F8.7 | XG |
| BLD-122 | summary of exit 2 (Stage0Error) and exit 3 (tagger AnswerPending) | all 19 keys in order; stage1_status null, rules 0, dropped_rules [], lost_sentences {}, stubs [], uncited_sentences {}, problems [], unchecked_reads 0, stage0_fallback_lines 0 | B32 | |
| BLD-123 | `--backend canned` without `--smoke`, one Stage 1 drop | exit 6 (smoke mapping applies only with `--smoke`) | B21, B38 | |
| BLD-124 | Stage 2 Stub for a name that is an added subtype in the final O | `stubs` row `kind` names the O record kind | B29, A2-X3 | XG (O lookup uses G1 ontology bodies) |

## Review-2 additions (lead, 2026-12-19)

| id | input | expected | contract | notes |
|---|---|---|---|---|
| BLD-125 | out dir seeded with an old build (cleared by B3); fake split raises RuntimeError | exit 2, reason `internal error: RuntimeError`; `O.json` exists and holds the Stage 0 ontology (`domain` airline, not the old `{}`); `save` called once | B9, B12, Files O.json | |
| BLD-126 | same seeded out dir; fake run_stage1 raises RuntimeError | exit 2; `O.json` exists with the Stage 0 ontology; `save` called once; no build_ok.json | B10, B12 | |
| BLD-127 | same seeded out dir; run_stage1 raises Stage1Aborted, then Stage1Pending, both with `partial` None (2 params) | exit 2 / exit 3; `O.json` exists with the Stage 0 ontology (not `{}`); `save` called once | B8, B9, B12 | |
| BLD-128 | good run, out dir seeded | exit 0; `save` called exactly once; `O.json` holds the final ontology | Files O.json | |

## Trace

F3.78 BLD-108 · F3.79 BLD-108 · F4.162 BLD-30 · F5.37 BLD-88,BLD-124 · F7.18 BLD-74 · F7.20 BLD-71 · F7.28 BLD-77 · F7.30 BLD-75 · F7.49 BLD-105 · F7.50 BLD-49,BLD-51 · F7.64 BLD-71 · F7.67 BLD-97,BLD-98 · F7.68 BLD-70 · F7.69 BLD-81 · F7.70 BLD-71,BLD-77 · F7.71 BLD-71 (context) · F7.72 BLD-85 · F7.73 BLD-89 · F7.74 BLD-80 · F7.75 BLD-81,BLD-82 · F7.76 BLD-7 · F7.77 BLD-93,BLD-94,BLD-95 · F7.78 BLD-91,BLD-96 · F7.79 BLD-30,BLD-35,BLD-60 · F7.80 BLD-80,BLD-81,BLD-82,BLD-83 · F7.81 BLD-99 · F7.82 BLD-71,BLD-73,BLD-119 · F7.83 BLD-100,BLD-101 · F7.84 BLD-102 · F7.85 BLD-103 · F7.86 BLD-106 · F7.87 BLD-107 · F7.88 BLD-109 · F0.1 BLD-13 (context) · F0.6 BLD-35,BLD-98 · F0.7 BLD-71 · F0.9 BLD-58 (context) · F1.7 BLD-14,BLD-27 · F1.8 BLD-99 (context) · F1.10 BLD-98 · F2.1 BLD-14 · F2.2 BLD-27 · F2.3 BLD-15,BLD-120 · F2.19 BLD-13,BLD-17 · F8.1 BLD-22,BLD-58 · F8.2 context · F8.3 context · F8.7 BLD-111,BLD-114,BLD-121,BLD-123 · F8.8 BLD-112 · F9.13 context

## Review

Reviewer (Opus), 2026-12-19. Final call on this list.
- FK: added fakes for `ontology.validate`, `ontology.save(o, path)`, `O.unknown_effect_tools`, the gate and the backend classes (all G1/G3 bodies). Added: stdout is checked through `main`, since `main` prints the report lines. Added: `rules` comes from `Compiled.rule_set`; unbindable = Stub reason starts `unbound name`.
- Fixed a wrong expectation: BLD-31 had no `build.log`, so B3 would exit 2. Added `build.log`. BLD-35 now names the old-pass files.
- BLD-33: pinned reasons, all summary keys in `result.summary`, notes.txt unchanged, no stage run. Left summary.json-on-disk open (AR-G2-B1).
- BLD-46: split. Direct PaidCallRefused → `paid call refused`. New BLD-61: BackendError with that cause → `aborted at tagger` required (AR-G2-B2).
- BLD-82: rewritten as 1/3 vs limit 33.33 (rounded equal, exact above → 5).
- BLD-92: pinned `str(OProblem)` in problems, reason `cross-file problem`, `content_check is formula.content_problems` (AR-G2-B3).
- BLD-100/101: rewritten. Copy of Stage1Result.rules_reaching_stub with no Stage 2 changes; 0 rules → 0.0. Stage 2 effect left open (AR-G2-B4).
- BLD-97: rewritten. The old input (Stage1Aborted plus a high stub rate) could not be built. Now 3 params: only the stop reason, check not called.
- Made vague cases exact: BLD-16 (5 fragments listed), BLD-17 (run 2 vs run 3), BLD-21, BLD-22, BLD-24, BLD-26, BLD-36, BLD-39 (install creates the tags file), BLD-48/49 (stage2 not called instead of "no compiled/"), BLD-75, BLD-85/86, BLD-88, BLD-90, BLD-93..96, BLD-102..105 (dispositions input), BLD-108, BLD-110, BLD-116, BLD-117, BLD-119, BLD-122.
- Added: BLD-28 (canned default drafts dir), BLD-61, BLD-62 (non-build files kept), BLD-123 (canned without smoke is not mapped), BLD-124 (Stage 2 stub kind, XG). BLD-2 and BLD-10 extended. Nothing removed.
- XG check: BLD-22, 58, 59, 120, 121, 124. BLD-120's reason corrected. The rest use seams and are not XG.
- Slices: A = BLD-1..28 (28), B = BLD-30..62 (33), C1 = BLD-70..96 (27), C2 = BLD-97..124 (28).
