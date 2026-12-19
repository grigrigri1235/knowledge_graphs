# Fixes, slice A1 (build start + safety)

Slice contracts: paid_gate, backends, envload, ontology, tagger, stage0, splitter, build.
Files read: `briefs/common.md`, `briefs/merge.md`, `briefs/council.md` (slice table), `council/A1_fable.md`, `council/A1_opus.md` (whole), `editor_open.md`, `trace.md` (owner lookup), `facts/sec_misc.md` and `facts/sec_7.md` (the 7 trace facts only).
B lines opened: ontology B1–B69 (one line each, for the `OProblem.code` map), stage0 B20, backends B22 and B27, build B5, B18, B20, B21 and the Errors table, stage1 Errors table.
Not checked: every other B line the councils cite was taken on their word. Seam claims against guard, state and stage2 were not opened.

| fix | from | target contract | B line | edit (exact new text or exact change) | severity |
|---|---|---|---|---|---|
| A1-X1 | A1-F13 | backends | B22 | Replace "lost chunk at build" with "an aborted build (exit 2) at build; never a drop or a lost chunk". | major |
| A1-X2 | A1-F28 | backends | B20 | Delete `make_backend` and its B line. Build and replay name the backend classes directly. | minor |
| A1-X3 | A1-F1, A1-O1 | build | B1, B3, B12, B31 | New last step of `run_build`: write `compiled/build_ok.json` = `{"exit_code": 0}`, only on exit 0, after the summary. B3 deletes it with the rest of `compiled/`. B31: "a build that does not exit 0 leaves no `compiled/build_ok.json`; that file is what tells the guard". Test: exit 1, 5, 6 and a crash after the `compiled/` write each leave no `build_ok.json`. Guard side is A1-X22. | blocker |
| A1-X4 | A1-F2, A1-O3 | build | B13, B14, B23 | B13: "`dropped_rules` = `Stage1Result.dropped_rules`, then one entry per `Compiled.drops` item: `{id: rule_id, action, sentences}` taken from the matching `Stage1Result.rules` entry, plus its `reason` and `problems: []`. `rules` = the rules left after Stage 2 drops." B14 and B23: gate 6 and the `DROPPED RULE` lines read this merged list. Test: a Stage 2 drop alone → exit 6. | blocker |
| A1-X5 | A1-F3, A1-O9 | build | B5, B39 | B5: "take `Gate.count()` right after `install()` and again at the end. A higher end count → exit 2, reason `paid call refused`, even when no exception reached the build." Add summary key `gate_refused` (int, end minus start). | major |
| A1-X6 | A1-F18 | build | B5 | B5: `install(forbid_reads=…)` passes the five path fragments of paid_gate B19 (list them by name). | minor |
| A1-X7 | A1-O4 | build | Errors table, B6, B8, B9 | Errors table: replace the `AnswerPending, StaleAnswer` and `BackendError` rows for Stage 1 with: "`Stage1Pending` → B8, exit 3" and "`Stage1Aborted` → B9, exit 2; reason `paid call refused` when `__cause__` is `PaidCallRefused`". Keep the backend rows for the tagger. stage1 table already maps `StaleAnswer` to `Stage1Pending`. | major |
| A1-X8 | A1-F8, A1-O5 | build | Errors table, B10 | B10 row names `TaggerError`, `Stage0Error`, `Stage2Error`, `OntologyFormatError`: exit 2, reason `internal error: <Class>`. Exit 1 means only a cross-file problem. Errors tables of tagger, stage0 and stage1 change to match (A1-X47, A1-X43, A1-X44). | major |
| A1-X9 | A1-F16, A1-O13 | build | B8, B9, B33 | B8: tagger pending → `stage1_status` null, reason `pending at tagger`, stdout `PENDING at tagger`. B9: tagger abort → reason `aborted at tagger`. | minor |
| A1-X10 | A1-F7, A1-O10 | build | B11 | Add: "`has_package` false → stop before the tagger, exit 2, reason `env load: no env package for <domain>`." envload B5 stays. Depends on user item 1. | major |
| A1-X11 | A1-F14, A1-O11 | build | Files (summary `stubs`), B18, B29 | Summary stub row = `{stage: 1 or 2, chunk: str or null, kind: str or null, name: str, reason: str}`. Stage 1 rows copy `chunk`, `kind`, `name`, `reason`. Stage 2 rows have `chunk` and `kind` null. B18 numerator: distinct `name`s of Stage 1 stubs plus Stage 2 stubs with `counts_in_rate` true. | major |
| A1-X12 | A1-O17 | build | B20 | Add: "Gate 1 fires only when `stage2.check(c)` is non-empty. Unbindable-stub lines in `problems` never fire it (smoke B21 aside)." | minor |
| A1-X13 | A1-F17, A1-O15 | build | B21, B38, Files `stage1/` row | B21: "`tags.json` is a tagger answer `{"tools": [...]}`, served as key `tag_<domain>`. For each chunk id with sentences and no draft file, build serves `stage1_<id>` the draft `{"rules": [], "no_rule_reason": "smoke: no draft"}` in the `draft_format` shape." Files `stage1/` row: delete "and per second call". | minor |
| A1-X14 | A1-F15, A1-O14 | build | B25 | Add: "build computes `uncited_sentences`. Per chunk of `split` not in `lost_sentences`: `chunk.sentence_ids` minus the `sentences` of every rule left after Stage 2 drops (exception rules included)." | minor |
| A1-X15 | A1-F31 | build | B3, Files (`warnings.jsonl` example) | Example chunk `c3` → `C3`. B3: "clear `compiled/` only when `--out` is empty or holds `build.log`; otherwise exit 2, reason `out dir is not a build dir`." | minor |
| A1-X16 | A1-O16 | build | B3 | B3 also deletes `tagger/request.json` and `tagger/answer.txt`. It keeps `<key>.request.json` and `<key>.answer.json`. | minor |
| A1-X17 | A1-F18, A1-O28 | build | B30, CLI `--tags` | B30: `--drafts-dir` without `canned` → warning `ignored_flag`. `--tags`: read in `run_build` after `install()`. Missing file, bad JSON or not an object → exit 2, reason `bad tags file`, before the tagger. | minor |
| A1-X18 | A1-F12 | build | B37 | B37: "after Stage 1, build calls `ontology.validate(final_o, content_check=formula.content_problems)`. Every problem goes to `problems` and fires exit 1." | major |
| A1-X19 | trace | build | covers: | F0.1, F0.9, F1.8, F8.2, F8.3, F9.13: `context only: aim and status text, no behavior`. F7.71: `context only: superseded by F7.70 (B13, B14)`. | minor |
| A1-X20 | A1-F6, A1-O12 | envload | B4 | B4: "`env_root` None and `TAU_BENCH_DIR` unset → `EnvLoadError("TAU_BENCH_DIR not set")`. A resolved root (given or from the variable) that is not a directory → `EnvLoadError`. No built-in path." Delete the machine path and the "lead confirms" note. Tests always pass `env_root`. Depends on user item 2. | major |
| A1-X21 | A1-F27, A1-O23 | envload | B9, B10, B12 | B9: a tool file with zero or two Tool classes → `EnvLoadError`. B10: stub `tau_bench`, `tau_bench.envs`, `tau_bench.envs.tool` with no `__path__`, so any other `tau_bench` import fails as `EnvLoadError`. Restore prior `sys.modules` entries on return. Test: with none before, `"tau_bench" not in sys.modules` after `load_domain`. B12: return type `Any`. | minor |
| A1-X22 | A1-F1 (merged A1-O1) | guard | B1 | Add: "`Guard.load` raises `GuardLoadError("build not passed")` when `compiled/build_ok.json` is missing." Not in `stage2.load` (Fable fix). | blocker |
| A1-X23 | A1-F11, A1-O8 | ontology | `OProblem`, B11 | Add a code table. `shape`: B11. `name`: B13, B14. `namespace`: B15, B16, and the new B16 check (A1-X26). `type`: B30, B31, B32. `reference`: B33, B34, B48, B53. `tool`: B36, B38, B42–B46. `item`: B49–B52, B54, B55. `cycle`: B58. `broken`: B62, B64. Codes from `content_check` come from formula (A1-X51). | major |
| A1-X24 | A1-F9, A1-O7, A1-F25 | ontology | B17, B18 | B17: replace "`n_` in front of a leading digit" with "`n_` in front when the result does not start with a letter; ASCII only". B18: remove the `[pending C3.1]` tag, mark `[lead]`. B25 stays as written. | major |
| A1-X25 | A1-F25, A1-O29 | ontology | B54 | No change. Ruling recorded: `skip` set with `skip_value` null → problem. Both null → valid. | minor |
| A1-X26 | A1-F30 | ontology | B16, `OProblem` | B16 add: "a tool `name` equal to another tool's `original` → problem". `OProblem`: "`str(p)` leaves out a None `record` or `field`". | minor |
| A1-X27 | A1-F12 | ontology | B56, B57 | `validate(o, content_check)`: no default. Callers pass `formula.content_problems`, or `None` on purpose (stage0 only). | major |
| A1-X28 | A1-O21 | ontology | B57 | Replace "skipping every broken record" with: "`validate` passes the whole O to `f` and appends its result unfiltered. `f` skips broken records." | minor |
| A1-X29 | A1-O22 | ontology | Interface `kind()` | Replace the `...` with the full list: `type`, `subtype`, `db_field`, `call_arg`, `target_id`, `log_event`, `code`, `non_code`, `helper`, None. Tools are not in the namespace. | minor |
| A1-X30 | A1-F5 | paid_gate | B11, B12 | B11: "a module name matches when it equals a listed name or ends with `.<listed name>`." Add: "`install()` with a listed module already in `sys.modules` replaces every public callable of that module with a refuser." | major |
| A1-X31 | A1-F29, A1-O18 | paid_gate | B3, B18, B22 | B3: add audit events `socket.sendmsg`, `socket.gethostbyaddr`, `socket.getnameinfo`. Refuse every name lookup. Refuse connect, send, sendmsg and bind only for AF_INET/AF_INET6 tuple addresses. B18: also watch `os.listdir` and `os.scandir`. | minor |
| A1-X32 | A1-F28 | paid_gate | B15, B16 | Once U1 is confirmed (guard builds no TGR): delete `assert_tgr_safe` and path `tgr_judge`. Until then mark both `[pending U1]`. | minor |
| A1-X33 | A1-F4 (merged A1-O2) | paid_gate | B22, B11, B24, header | B22: "refuse audit events `subprocess.Popen`, `os.system`, `os.posix_spawn`, `os.exec` (`path="subprocess"`) unless `install(allow_subprocess=True)`." B11: the finder also refuses import of `grpc`, `pycurl`, `uvloop`. Header: replace "every paid or networked path raises" with the stated limit: "C-level network code not in the B11 list is not seen". B24: test each refused event. | blocker |
| A1-X34 | A1-O19 | paid_gate | B23 | Install from the repo-root `conftest.py`, so every pytest session is gated, not only `tests/v5/`. | minor |
| A1-X35 | A1-F20 | splitter | B5, B6, B7 | Add: "a `\d+.` or `\d+)` line is a list item only when the line before is blank, a heading or a list item. Otherwise it is a continuation (B6)." Test: `- The fee is` / `25. Refunds ...` keeps `25.` in the sentence. | minor |
| A1-X36 | A1-F21 (merged A1-O26) | splitter | B1, B2 | Add to both: "documented limit: a title is never a rule source." No warning line. | minor |
| A1-X37 | A1-O27 | splitter | B20 | Replace the reason with: "No `.` occurs before `EST.`, so the line is one sentence." | minor |
| A1-X38 | A1-F10, A1-O6 | stage0 | `FALLBACK_EVENTS`, B27 link | `FALLBACK_EVENTS = {"row_ignored", "table_key_ignored", "tool_unclear", "answer_unusable"}`. No `effect_unknown`. The line `effect unknown: N of M` is not counted. | major |
| A1-X39 | A1-F9, A1-O7 | stage0 | B7–B11 | Replace the naming rules with: "uses `names.safe_name`, `names.singular`, `names.type_name`, `names.item_name`, `names.tool_names`; rules in ontology B17–B27." Keep the examples, fixed to ontology: `_x` → `n__x`, `getURLNow` → `get_url_now`, a taken type name → prefix first, then `_2`. | major |
| A1-X40 | A1-F19 | stage0 | B18 | B18: "all int or float with at least one float → `number`. A bool is never int." | minor |
| A1-X41 | A1-F19, A1-O24 | stage0 | B20 | Add: "if `<type>_id` is already a field, use `<type>_id_2`. The added field's value is the record key; `state` serves it with each row." | minor |
| A1-X42 | A1-F22, A1-O25 | stage0 | B30 | Add to check 5: "`required` is read as given. A nullable arg listed there counts as required; a nullable type does not change check 5." Case list includes an optional target arg, a nullable one and a list-of-lists arg. | minor |
| A1-X43 | A1-F8, A1-O5 | stage0 | Errors | `Stage0Error` → "build: exit 2, reason `internal error: Stage0Error`". | major |
| A1-X44 | A1-F8, A1-O5 | stage1 | Errors | "any other exception" row: exit 1 → exit 2, reason `internal error: <Class>`. | major |
| A1-X45 | A1-F26, A1-O20 | tagger | B12, B13, B14 | B12: "same input → same request dict"; it is about `request["user"]`. B13, B14: "`TAGGER_SYSTEM` (`request["system"]`) contains …". Remove "full prompt text". | minor |
| A1-X46 | A1-F10, A1-O6 | tagger | B29, `TagResult` | Delete `TagResult.fallback_count` and the sentence "build copies it". Build B27 counts `stage0.log` lines in `FALLBACK_EVENTS` only. | major |
| A1-X47 | A1-F8, A1-O5 | tagger | Errors | `TaggerError` → "build: exit 2, reason `internal error: TaggerError`". | major |
| A1-X48 | A1-F23, A1-O trap rulings | traps.md | P12-11, P12-43 | Verdict → `documented limit` (tagger B13, B25; stage0 B33). No contract change. | minor |
| A1-X49 | A1-F24, A1-O trap rulings | traps.md | P12-2, P12-62 | P12-2: cite backends B27 and build B8. P12-62: verdict `covered` by backends B18. | minor |
| A1-X50 | A1-F32, A1-O trap rulings | traps.md | P12-1, P12-9, P12-16 | Verdict → `documented limit` (F7.57; F7.59 with F7.65; F7.61). No A1 change. | minor |
| A1-X51 | A1-F11 | formula | `content_problems` | List its codes: `expr`, `skip`, `helper`, `derived_from`, `subtype_test`. | major |

## Rejected

- A1-O2 fix (sitecustomize bootstrap, refuse only non-`sys.executable` children): Fable gives a different fix for the same problem (A1-X33). Rule 1.
- A1-O1 placement in `stage2.load`: Fable puts the check in `Guard.load` (A1-X22). Rule 1.
- A1-O6 set without `answer_unusable`: Fable's set wins (A1-X38). Rule 1.
- A1-O8 code set (`duplicate`, `skip`, `provenance`): Fable's set wins (A1-X23). Rule 1.
- A1-O11 Stage 2 `kind` = first words of `reason`: Fable sets it null (A1-X11). Rule 1.
- A1-O26 warning line per title: Fable keeps it as a documented limit, F4.8 (A1-X36). Rule 1.
- A1-O28 reason `bad tag table: <message>`: Fable's reason `bad tags file` wins (A1-X17). Rule 1.
- A1-O4 stage1 half (`Stage1Pending.__cause__` may be `StaleAnswer`): already in the stage1 Errors table (`AnswerPending` or `StaleAnswer`, `[pending U7]`). Build half kept as A1-X7.
- A1-O7 user item (type-name clash rule): both councils pick ontology B25. Decided, not a user item.

## User items

1. Build with no env package (A1-X10). The spec gives the empty DB only for the guard at run time. Recommend: stop the build, exit 2. The build needs all three inputs (F0.2). An O with no tools drops every rule anyway.
2. `TAU_BENCH_DIR` required when `--env-root` is not given (A1-X20). The fixed machine path leaves the contract. Recommend: yes. A wrong machine then fails loud instead of building on an empty DB. Cost: run scripts must set the variable.

## Cross-slice

- A1-X22 (guard B1, slice B): `Guard.load` must refuse a folder with no `compiled/build_ok.json`. Needs B's agreement.
- A1-X41 (stage0 B20): `state` (slice B) must serve the record key as `<type>_id` when stage0 added that field.
- A1-X27 / A1-X18 (no `content_check` default; build validates final O): stage2 B55 (slice A2) also attaches `formula.content_problems`. A2 must agree on one call site so the O is not checked twice with different results.
- A1-X23 / A1-X51 (`OProblem.code` and formula codes): draft_checks (slice A2) matches on these codes.
- A1-X44 (stage1 Errors, slice A2): exit 1 → exit 2.
- A1-X32 (`assert_tgr_safe`): waits on user item U1 in `gaps_resolved.md`.
