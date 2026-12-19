# Traps: the 92 P12 findings vs contracts v0 (step 1c, 2026-12-19)

Merged from traps_1..4.md (Sonnet low, grep-based reads; council to spot-check). Verdicts as of commit 36a5f84 contracts.

| id | title (short) | verdict | where / what to add |
|---|---|---|---|
| P12-1 | "no" allows: empty window, cut-off refusal, unquoted "no" | not covered | Accepted limit: questions.md B14, B15, B19; window.md B30 (spec says keep, no belt). Add one line to draft_checks: warn (not block) when a question item's allowing answer is "no", so build output shows it. |
| P12-2 | Empty/refused C2 answer drops chunk, exit 0 | covered | backends.md B22 (blank answer = AnswerPending, exit 3), B18/stage1.md B18 (refusal/empty raised as BackendError); stage1.md B10, B12; build.md B8, B13, B16, B31 (lost chunk fires gate 6, exit 6). |
| P12-3 | respond step `content` vs `text` | covered | conversation.md B6 (reply step args = {"text": content}); ontology.md B38 (respond args exactly `text`); draft_checks.md B36 (args reads checked per action). |
| P12-4 | Cross-chunk sentence cite: stub, then drop, then rule lost | covered | draft_checks.md B11 (`unknown sentence id` stub), B14, B15 (stub not silently pruned, rule not dropped by the same fault), B4/B5 fixpoint; build.md B13 (any drop fails the build, never silent). |
| P12-5 | Cleared skip wrong for later chunk's rule | covered | draft_checks.md B40, B41, B42 (blocking value from rules alive at round start; unknown means stub); stage2.md B38, B41 (kept skip value re-checked over all rules, fixpoint). |
| P12-6 | Skip is a question part; NOT flips unclear value | covered | fact_eval.md header + fault table (every fault gives the fact's blocking value, not the part's), row 16, B4, B20 (unclear_allow skips combine); stage2.md B17 (skip part has `question: null`, `if_nonexistent` false). |
| P12-7 | `['dates'].get('status')` / `['variants'].get('available')` pass | covered | draft_checks.md B30, B32 (key on a data map or list that is a child field is a problem), B33 (stub `field not in type`). |
| P12-8 | `.get('membrship')` in row loop only skipped | covered | draft_checks.md B30, B31 (row in list display and code-item row are typed and checked), B33. Unchecked sites only logged for unknown shapes (B34). |
| P12-9 | Typo key in `args['lines']` element checked by nothing | not covered | draft_checks.md B43 says element keys are not checked. Add: check literal keys on list-of-object args against the O arg sub-paths (`lines[].qty`). |
| P12-10 | `events(tool='issue_refnd')` typo gives always-empty list | covered | formula.md B12 (tool must be a text constant in O action names, else `events_argument`); stage2.md B20 (rewrite to real name); stage1.md P8 prompt. draft_checks.md B44 defers to formula. |
| P12-11 | Tagger parent id and type agree, wrong tag "update" | not covered | tagger.md B25 and stage0.md B30 accept it (known hole); only prompt B13(a) helps. Add: Stage 0 check that flags an update tool whose target arg's other args look like new-record fields, or log it in `unknown_effect`/summary for a person. |
| P12-12 | Two tagger rows for one tool: first wins | covered | tagger.md B21 (rows that differ give unclear, `conflicting rows`), B20. |
| P12-13 | Repeated `tag` key: last wins | covered | tagger.md B16 (any JSON object with a repeated key makes the whole answer unusable). |
| P12-14 | Stand-in answer from request v1 accepted for v2 | covered | backends.md B5, B7, B21 (answer must carry the request hash; mismatch raises StaleAnswer, never returns old text); B22 (exit 3). |
| P12-15 | on_unclear "allow": no then unclear gives allow | covered | questions.md B5 (T3: call 2 anything but a quoted yes gives `no`), B11 (on_unclear applies only to T4/T5). |
| P12-16 | Helper `try/except: return 0` passes | not covered | helpers.md B8 and B27 allow `try` that catches and returns a value. Add: refuse a `try` whose handler returns a value (or any bare/`Exception` handler), so a helper error always reaches HelperError (B24). |
| P12-17 | O helper returns None; `not oh(x)` True | covered | formula.md B17 and the language rule "a non-bool under not/and/or/if/any/all blocks" (line 219); T52. |
| P12-18 | NaN from helper makes `>` and `<=` both False | covered | helpers.md B26 (NaN/inf anywhere in result is HelperError); formula.md T21, T39, T63 (non_finite blocks); fact_eval.md fault 6. |
| P12-19 | Exception-test item used as `NOT x`; skip cleared wrongly | covered | draft_checks.md B42 (mixed use means blocking value not known; exception test item takes polarity of subtype atom), B40 (unknown means stub `bad skip`). |
| P12-20 | `renewLoan` vs atom `renew_loan`: "no rules" allow | covered | guard.md stage-1 rows (real name maps to O name via `tool_by_real` before rule lookup; unknown name blocks `unknown_tool`); ontology.md B39; stage2.md B6 (circuits keyed by O names). |
| P12-21 | `getMemberInfo` and real `get_member_info` collide | covered | stage0.md B10 and ontology.md B20 (all real names reserved before safe names; safe name never equals another tool's real name); ontology.md B39 (`tool_by_real`). |
| P12-22 | Optional target arg missing: one "yes" covers two calls | covered | stage0.md B30(5) (update accepted only if target arg is required); window.md B23, B24 (no usable target id: floor is last same-tool call, any args, so the first "yes" is cut off). |
| P12-23 | Write with dict/None output counts as failed, no floor | covered | conversation.md B1, B2, B3 (non-text output is done; `is_done(None)` True); window.md B20. |
| P12-24 | note_ids anyOf[array,null] passes "not a list" | covered | stage0.md B25 (array-or-null is `list`) + B30(2) (list arg rejected for update) |
| P12-25 | quote_speaker widens to "either"; agent's own "Shall I go ahead" counts as yes | covered | questions.md B22 (any other value fails every quote, no widening); B23 (pending reply is agent text only) |
| P12-26 | None inside list arg still runs scoped helper | covered | fact_eval.md fault row 9 `none_to_helper` (None record or None inside a list arg) → blocking value |
| P12-27 | "at most\n50." loses "50" | covered | splitter.md B5 (plain lines joined with a space), B6, B13 (nothing cut out). Test must not strip the same marker as the splitter (P12-68) |
| P12-28 | FakeBackend typo key answers "no rule" | covered | backends.md B13 (unknown key raises BackendError unless explicit `default`); B16 canned has no default |
| P12-29 | match pattern attrs hidden; helper leaks os.environ | covered | helpers.md B9 (match attrs checked by B12), B11 (`os` refused name) |
| P12-30 | `math.pi = 0` mutates shared module | covered | helpers.md B10 (`module_attr_write`, also via alias and `+=`) |
| P12-31 | `from datetime import sys as s` | covered | helpers.md B5 (from-import may not name a module → `import` problem) |
| P12-32 | Code item reaching a question has no `question` on its part | covered | stage2.md B19 (one non_code reached → K id on the part). Only partial for "several reached": `question: null` with source `question`; stage2 `check` (B54) should say it is a stub or a refused item |
| P12-33 | "yes" quoting pending reply fails; older quote passes | covered | questions.md B23 (pending reply is an extra agent message, `agent`/`either`), B31 (separate `pending reply:` block), B20 (one message), B26 (window used) |
| P12-34 | Offline stand-in on `not ask_first_yes`: saved "block" becomes allow | covered | questions.md B18 (set answer never inverted; NOT applied to the fact value). Marked `[pending]` by drafter: lead must confirm |
| P12-35 | `code_items: 5` crashes; rerun keeps old summary/compiled | covered | stage1.md B9 (non-list part → DraftError → lost chunk, no crash); build.md B3 (delete summary.json, O.json, compiled/ before any stage), B8 (pending still writes summary). Per-chunk drafts under `stage1/` are kept on purpose (answers), so stale drafts are only stale-by-key (stage1 B22) |
| P12-36 | Exit 1 but summary `failed: false` | covered | build.md B22 and summary table (`failed` true for exit 1, 2, 5, 6), B31 |
| P12-37 | Prune drops rule, then chunk lost; gate reads only dropped_rules | covered | build.md B14 (gate reads `dropped_rules` kept across whole run, incl. lost chunks), B13 (lost chunk fires gate 6 by itself) |
| P12-38 | Sentence cited only by exception listed as uncited | covered | build.md B25 (exception-cited counts as cited); stage2.md B13 disposition `exception` |
| P12-39 | `["string","null"]` TypeError; list of lists `grid[][]` | covered | stage0.md B25 (type list → non-null member), B16 (inner lists below first level: `p[]` type list, no children) |
| P12-40 | `min(r['price'] for r in rows)` passes build, type_error at run | covered | formula.md B16 (build and run agree; generator inside min/max/sum/any/all) |
| P12-41 | `10 ** 400 / 3` or 5000-digit int raises out of evaluate | covered | formula.md B18 (never raises, OverflowError → blocked), T34, T37, B17; fact_eval.md B1 and fault row 6 (huge int part → fault, no raise). Add a test for a 5000-digit part result in fact_eval |
| P12-42 | `rule_decided` gets real name, finds no row, skips question facts | covered | guard.md row at line 68 (action = O name, once per check, before rule lookup); events() keys in state.md B22 carry both `tool` (O name) and `real`. Contract should state that every later lookup (rules, facts, questions) uses `Step.action`, never `Step.tool` |
| P12-43 | Tagger says "Order"/"loan" for type `order`/`book_loan`: effect unknown, over-block | not covered | stage0.md B30(4)/B33 keep the exact compare on purpose, but tagger.md B12 shows the model no type names. Add: `tagger_request` lists the exact O type names and says "target_type must be one of these, copied exactly". Needs a lead decision (P12 review kept this as over-block only) |
| P12-44 | Call arg `target` collides with `<tool>__target` | covered | stage0.md B13 (target ids and log events named before call args; arg becomes `<tool>__target_2`) |
| P12-45 | Cycle `ca = cb`, `cb = ca` with `derived_from: []` passes validate | covered | draft_checks.md B27 (cycles searched on names used by expressions, not only stored `derived_from`). Gap: manual `--o0` path. ontology.md B56 runs only when a `content_check` is passed; add: `build` always passes the formula `content_check` when it loads an O from a file |
| P12-46 | Exception cites S99, citation lost silently | covered | stage2.md B8 (unknown id on an exception drops it, reason `unknown sentence id`, counts as a rule drop → exit 6) |
| P12-47 | "no. Cancel" stays one sentence | covered | splitter.md B11 (two sentences), B8 (`No.` abbreviation limit only at start) |
| P12-48 | 10.05% shown as 10.0; `nan` turns gate off | covered | build.md B17 (exact value, never rounded), B19 (nan/inf refused, exit 2) |
| P12-49 | rules_reaching_stub over 100% | covered | build.md B24 (stubbed rules / kept rules, report only); draft_checks.md B21 (kept rules only) |
| P12-50 | refresh_questions StopIteration | no longer applies | No `refresh_questions` in any contract; stage2.md compiles questions from O (B17, B54) |
| P12-51 | no status skips cut-off check | no longer applies | backends.md B19 drops real client; stage1.md B12 derives status from lost chunks, not from a response field |
| P12-52 | `\r` joined lines pass 80-line limit | covered | helpers.md B15 (`splitlines()`, lone `\r` counts) |
| P12-53 | quote "user" passes | covered | questions.md B24 (speaker label alone fails), B20/B21 |
| P12-54 | FU9 tests bypass `_step` | not covered | Test case list must drive `Guard.check(conv, i)` (guard.md interface) end to end, not call atom or circuit helpers. Contract has no rule line for it |
| P12-55 | field-check skips not counted | covered | draft_checks.md B34 (logged and counted), `unchecked_reads` field; build.md B26 puts count in summary |
| P12-56 | stub/skip/args-read tests stop early | covered | draft_checks.md B36 (args reads), B40 (skip clear vs stub), B3/B4 (rounds to fixpoint); cases must run full check rounds |
| P12-57 | FieldCheck fixture lacks free-key map, nested_in, code row | covered | draft_checks.md B32 (data-keyed map), B34(d) (free-form field). `nested_in` type not named: cases must add it |
| P12-58 | None-into-helper test sets flag by hand | covered | formula.md T60/T61 (`helper_none_arg`); fact_eval.md B2/B3 (fault gives blocking value) |
| P12-59 | "nested" test has no nested data; no scope | covered | formula.md T61 (None at any depth), T63; helpers.md B23 (only top-level None counts) |
| P12-60 | rejection tests only `x.attr` | covered | formula.md B2 (allowed node list), T21/T39 (NaN); helpers.md B26 (NaN). Cases must cover match, attribute write, swallowed error |
| P12-61 | stale-file cleanup tested on fresh folder | covered | build.md B3 (delete O.json, summary.json, compiled/ first). Cases must seed a finished folder. Per-chunk files in `stage1/` are kept on purpose, so check stage1.md B15/B16 say what happens to them on abort |
| P12-62 | RealBackend.complete untested | no longer applies | backends.md B19, B110: no real client, budget or status path |
| P12-63 | no test for tagger P12-12/13/24; old "write" tag | covered | tagger.md B23 (non-exact tag → unclear); stage0.md B11, B33 (`write` tag → unknown effect) |
| P12-64 | `info()` makes all args required; no nullable/list-of-list | not covered | stage0.md: add one line on how nullable and list-of-list args count for the "required" check (B30 check 5 `target_arg is not required`) |
| P12-65 | window mutants M1, M7 survive | covered | window.md B20 (failed call never sets floor; read tool never sets it), B21 |
| P12-66 | `unittest.main()` hides 9 tests | no longer applies | Tests are rebuilt under pytest (rebuild_plan); not a contract matter |
| P12-67 | int id on empty stub; no OR-skip; UnboundStub one value | covered | fact_eval.md B14 (lazy OR/AND), B17/B18 (skip path); stage2.md B35 (unbindable name). Cases must cover both blocking values and a non-string id |
| P12-68 | coverage check strips same marker as splitter | covered | splitter.md B13 (whitespace-free equality, minus `#` and list markers). Test must strip markers independently of code |
| P12-69 | FU12 blocks via missing_field, not MissingInput | not covered | guard.md/replay.md: name the missing-input case (missing or empty questions file) and its decision, apart from `missing_field`. No contract line has it |
| P12-70 | No test: real Questions hook, empty quote stays quote_failed | covered | questions.md B25 (empty quote on `yes` fails the check). The behaviour is pinned; the test itself is for the test plan. |
| P12-71 | No test: FileNotFoundError inside a real package, tau_bench.envs.<domain> case | covered | envload.md B5, B6, B7 (no package only when the folder is missing; a missing file inside a package is `EnvLoadError`). B10: tau_bench never imported. |
| P12-72 | Stand-in: no lost-chunk, exit-1, rerun-to-PENDING, stub-limit test | covered | build.md B8 (pending exit 3), B13, B14, B16 (lost chunk → exit 6), B17, B35 (exit at the limit and above), B20 (exit 1). Test cases must be written from these lines. |
| P12-73 | Drift test: "Not allowed" line and "unary minus" are literal text | covered | formula.md B39 (line built from REFUSED_OPERATORS), REFUSED_FORMS needs >=2 samples, B38 (every FUNCTIONS name has a note). |
| P12-74 | Fail-closed prose (div by zero, non-bool, None into helper) not pinned to engine | not covered | Add a B line to formula.md: each fail-closed sentence in the language section is tied to a blocking kind (`zero_division`, `not_bool`, `none_compare`...) and a test checks that the sentence and the engine agree. B38/B39 pin only names and operators. |
| P12-75 | No runner passes `warnings=`; Stage 2 stubs not in stub rate; respond stub blocks replies | covered | stage2.md B25, B40, B42; build.md B18, B29, B30; build.md interface table `compile(..., warnings=)`. Respond rule that names a stub is dropped (B40). |
| P12-76 | `<` on text, bool in sum are fail-open and unsaid | covered | stage1.md P7 (`<` compares letters, bool counts 1/0 in sum); formula.md B17, T30 (bool not a number elsewhere). |
| P12-77 | `date(x) == today` always False | covered | stage1.md P7 says `date()` is midnight and `today` has a clock time; formula.md T25. |
| P12-78 | Prompt never says `args['k']` item serves only actions with arg k | covered | stage1.md P8 (says it); draft_checks.md B36 (rule dropped `args read not on action`); B43 for element keys. |
| P12-79 | Docstrings say None in `== != in` blocks | no longer applies | formula.md T2 (None == is allowed), T3, T4 (None only blocks in `<` and `in`). Docstrings are written fresh from the contract. |
| P12-80 | Field typo vs bad arg depends on round order | covered | draft_checks.md B3 (faults collected per round, then applied), B4 (result does not depend on check order), B5 cap. |
| P12-81 | `as_write` strips and lower-cases; model "write" not logged | covered | tagger.md B7 (no strip, no lower-case), B23 (tag not exact → unclear, logged `tool_unclear`); stage0.md B29 (only exact `read` is read). |
| P12-82 | Tagger accepts extra keys and missing keys against SCHEMA | covered | tagger.md B14 (exactly five keys), `tool_unclear` text `row keys are not exactly …` (log table). Check that the parse B line states both extra and missing keys fail; tagger.md B8 ignores extra keys only for the table path. |
| P12-83 | Tagger prompt lost "in this system or outside it" | covered | tagger.md B13 (c): "sends, notifies or pays outside the system is a change", verbatim. |
| P12-84 | plan.tex omits user-message-names-id start and create/unknown floors | covered | window.md B37, B40 (user mention counts, last message too), B25 and B26 (create and unknown-effect use last ok call of the same tool). |
| P12-85 | `missing` text says nonexistent object makes part false | covered | stage2.md B24 (`missing` = text with the fact's blocking value), B21. |
| P12-86 | Docstring says actions are original tool names | no longer applies | stage2.md B20 says only `events(tool=)` text gets real names; atoms are O names. Docstrings are written from the contract. |
| P12-87 | "# of bags allowed is 2" becomes a chunk title | not covered | splitter.md B1 treats any `^#{1,6}\s+\S` line as a heading. Low reach, and F2 says a `#` title is never a rule. Either accept and log, or add to B1: heading needs a non-digit-led word / a spec decision. Lead decides. |
| P12-88 | Runner builds v5 hook from v4 questions file | no longer applies | questions.md reads the Stage 2 `questions.json` (v5 shape); replay.md has no v4 file path. |
| P12-89 | Any FileNotFoundError or prefix match = no env package | covered | envload.md B5, B6, B7 (narrow rule, exact folder only). |
| P12-90 | Stage 0 log thrown away | covered | build.md B27 and file table (`stage0.log` kept in run folder, `stage0_fallback_lines` in summary). |
| P12-91 | Stale / loose prompt lines (derived_from, generator label, loop var, DISCOURAGED example) | covered | stage1.md P7 (derived_from computed by code, wrong list only a warning; DISCOURAGED example blocks; stale lines absent, with absent-token check). formula.md B42-style check in draft.md B42. |
| P12-92 | Docstring names `args_problems`, which does not exist | no longer applies | Docstring defect only. The new contracts name `draft_checks` B36 for args reads. Write docstrings from contracts. |
