# Council phase 1, member fableC: is each p12 finding valid?

Judged alone. Code at HEAD 179957e. I did not read the other members' files.
My snippets: `/tmp/claude-1000/s/033045483522/scratchpad/valid/fableC/` (scan.py, field.py, helpers_probe.py, p6_check.py, split.py). All $0, no network, no LLM, no vendor `_step`.
Reviewer snippets I re-ran: each was read in full. Three (R05 s1, R05 s2, R09 s1) were only grepped for `_step` and file writes before the run, and read in full after it. They call the real `prune`, `_blocking_values`, `validate_draft` and `pick_window`. None calls `_step` or writes a file.
`git status` after all runs: nothing new in predicate_correctness, no `vendor/tgr/output`.

Counts: valid 86, partly valid 6, invalid 0.
Partly valid (part of the scenario is wrong): P12-6, P12-21, P12-24, P12-72, P12-83, P12-84.
Reach wrong: P12-6 (not live), P12-38 (not hit), P12-47 (domain), P12-26, P12-41, P12-49 (model is enough). P12-33 and P12-76 are half right.
Reach refined (the review's "latent" is "not live" in the brief's terms): P12-25, P12-28, P12-31, P12-34, P12-42, P12-45, P12-46, P12-50, P12-51, P12-81, P12-88.
Type: P12-24 shows no let-through, so it is a bug. For P12-14 and P12-28 the review's rule gives fail-open; my own reading is bug.
No fail-open is hit today. The two "hit" rows (P12-33, P12-38) are not seen in any saved run.

Words used in the table:
- Reach values (from the brief): **hit** = happens on airline or retail today. **model** = possible with a new model answer on airline or retail. **domain** = needs a new domain (tools, schemas, outputs or policy text). **not live** = not on a path that runs today.
- "type ok?" uses the review's own type rule (a path that lets a step through counts as fail-open, even if a model must first write an item).
- **refined** in the reach column = the review said "latent"; the brief splits that into domain and not live.
- **fix lives in** (added at the coordinator's request, fail-open rows only): **prompt** = the hole opens only because of what the model writes, so the prompt should make the model's default writing block. **code** = the pipeline code is wrong whatever the model writes. **both** = a prompt change closes the default case and a code check is the backstop.
- How checked: **own** = my snippet. **rerun** = a reviewer snippet, read then run again. **read** = code read only.

## The table

| id | verdict | type ok? | reach ok? | reason | how checked | fix lives in |
|---|---|---|---|---|---|---|
| P12-1 | valid | yes | yes (model) | A fact with blocking value True gets allow value False. An empty window, a cut-off refusal and an unquoted "no" each give that value. All 22 compiled sites have allow True. | rerun (R12 neg.py cases 1, 2, 7, 8), own scan of 4 compiled sets, read | both. Prompt first: word every question so that "yes" allows. Code backstop: Stage 2 stubs a site whose allow value is not True |
| P12-2 | valid | yes | yes (model) | An empty or non-JSON answer loses the chunk. Status "incomplete" does not change the exit code: only the stub gate and `problems` do. | read (stage1.run, v5_standin.run) | code (the driver's exit code and `failed` flag) |
| P12-3 | valid | yes for the `.get` half. The `args['text']` half over-blocks (bug) | yes (model) | The vendor step holds `{"content": ...}`. tracker.py:450 passes it on unchanged. O and D2 know only `text`. 0 text reads in the 4 compiled sets. | read (guards.py:21, tracker.py:449-450, grep for a mapping: none), own scan | code (map `content` to `text` at the guard) |
| P12-4 | valid | yes | yes (model) | The sentence check runs on stubs too. Prune drops a part that is already broken. The rule that names it is dropped next round. | rerun (R05 s1), read | code (prune drops a stub) |
| P12-5 | valid | yes | yes (model), narrow | `_blocking_values` sees only this draft's rules and earlier ones. A cleared skip leaves no trace on the item. | rerun (R05 s2 case b), read | code (the skip check sees one chunk) |
| P12-6 | partly valid | yes | no: not live today | The flip under NOT is real (value True, how "blocking_value"). But this fact never loads: its skip part has source "question" and no question id, so SF.check and the arm's FF.validate refuse it (this is P12-32). It turns live if P12-32 is fixed by naming the question. | own (p6_check.py), rerun (R15 soft_neg.py, skip_q.py), read (arms.py:174-180) | both. Prompt: say plainly that a skip may not use a question item. Code: Stage 2 or the draft check |
| P12-7 | valid | yes | yes (model) | Both shapes return no problem and no skip on the real compiled O: `flight['dates'].get('status')` and `product['variants'].get('available')`. At run time `.get` gives a plain None. The second example allows only with a compare (R04 has `!= False`); bare, it gives None and blocks. | own (field.py on run 2c O.json), read (fact_eval `_get`) | both. Prompt: read fields with `x['k']`, so a wrong name blocks. Code: the field check misses these shapes |
| P12-8 | valid | yes | yes (model) | A row inside a list display is only "skipped". The skip goes to an INFO log with no handler. | own (field.py) | both. Same as P12-7 |
| P12-9 | valid | yes | yes (model). Checked: airline has `passengers[]` and `flights[]` object lists. Retail has none | An args-rooted read is neither checked nor skipped. D2 checks the top key only. | own (field.py), own O scan | both. Prompt: `x['k']` on arguments blocks on a wrong key. Code: nothing checks nested argument keys |
| P12-10 | valid | yes | yes (model) | `events(tool='typo')` passes the build. `events_where` then gives []. The `== 0` form allows. The `> 0` form over-blocks. | own (`_check_expr` on real O), read (state.py:316-319) | both. Prompt: use the O log_event items, not a raw tool name. Code: no check of the name |
| P12-11 | valid | yes | yes (model) | tagger.md:13 asks what the argument identifies. stage0.py:384 compares that with `refers_to` of the same argument. So they agree by wording. Needs the model to pick a parent id first. | read | prompt (tagger.md line 13) |
| P12-12 | valid | yes | yes (model) | tagger.py:106-112 compares the tag only. The first row wins and the log calls it harmless. | read | code |
| P12-13 | valid | yes | yes (model), stand-in path only, low | `json.loads` keeps the last duplicate key. No fallback line is logged. | read (tagger.py:90) | code |
| P12-14 | valid | yes by the review's rule. My own reading: a race bug, with a lost restriction as one of several results | yes (stand-in workflow only) | The answer file holds no sha. The request file is rewritten on every call with no answer. So an answer made from v1 passes the check against v2. | read (backends.py:48-65) | code |
| P12-15 | valid | yes | yes (model). Open point settled: not hit today | Call 2 wins, so "no" then "unclear" gives the allow value. Retail K3 sits only on transfer_to_human_agents. That tool has no id argument, so it never gets a wide window. | rerun (R12 no_then_unclear.py), own O and rule scan | code (the retry flow) |
| P12-16 | valid | yes | yes (model) | A helper that catches its error and returns 0 gives value False, how "combine", no problem. A raising helper blocks. No saved helper uses try. | own (helpers_probe.py), own scan | prompt ("do not catch errors in a helper") |
| P12-17 | valid | yes | yes (model) | A helper that returns None is caught only as a bare call. Under `not`, `or` and `all([..])` the part gives a plain value. | own (through H.wrap) | both. Prompt: every path of a helper returns a value. Code: a None result is caught only as a bare call |
| P12-18 | valid | yes | yes (model), low | NaN from `float('NaN')` passes `_plain`. Both `> 24` and `<= 24` are False with no problem. | own | code (no finite-number check). The helper itself is normal |
| P12-19 | valid | yes | yes (model), narrow | The exception subtype is not a reach root in `_blocking_values`. With `NOT says_staff` it sees {True} only and clears the skip. | rerun (R05 s2 case a), read | code |
| P12-76 | valid | yes | half right: mostly domain | `'1000' <= '90'` is True and `sum([True, True])` is 2. Airline and retail hold every amount as a number, and text against number raises and blocks. So today it needs both sides to be arguments the agent sends as text. | own (helpers_probe.py), own O scan | prompt (the fail-closed sentence is false for two texts) |
| P12-77 | valid | yes | yes (model, airline) | `today` is 2024-05-15 15:00 and `date('2024-05-15')` is midnight. The prompt calls both "date" and "current time" with no warning. | read (state.py:90-117, language_spec.py:41, 53) | prompt (say `today` has a clock time and `date()` gives midnight) |
| P12-78 | valid | yes (the path is a D2 rule drop) | yes (model) | The prompt covers call_arg and target_id items only. `args['k']` in a reused code item is named only in the last checklist line. draft.py:883-887 drops the rule. | read | prompt (say `args['k']` belongs to the rule's own action) |
| P12-20 | valid | yes | yes (domain). `tool_originals` is {} in all 4 compiled sets | `TGR._actions` tests the real call name. `tracker/guard` has no `_actions` override. `_rule_atom` runs only when `circuit is None`, and `_judge` always passes a circuit. | read (runtime.py:79-81, tracker.py:274-276, 451-453). Not run through `_step` | code |
| P12-21 | partly valid | yes | yes (domain), very unlikely | The first example cannot reach the guard: both tools get the atom `get_member_info`, and compile_rules raises "two tools share an original name" (stage2_rules.py:133-134). Only the reserved-word twin (`date` and `date_tool`) gets through. | read (stage0.py:409-422, stage2_rules.py:38, 132-134) | code |
| P12-22 | valid | yes | yes (domain) | No usable target value gives no key and no floor. The fallback window holds the old "yes". On airline and retail an empty id reaches the same window, but the call then fails in the env. | rerun (R09 s1 case C), read | code |
| P12-23 | valid | yes | yes (domain) | `is_failure` counts every non-text output as failed, so the floor is never set. | rerun (R09 s1 case B), read | code |
| P12-24 | partly valid | no: bug (no let-through shown) | yes (domain) | The list check is skipped for an `anyOf` list: confirmed by reading. No let-through was shown. A list as target id makes `db()` return None, which takes the blocking side. | read (stage0.py:305-317, 380) | code (not a let-through as shown) |
| P12-25 | valid | yes | refined: not live | An unknown `quote_speaker` widens to "either". Stage 2 refuses any value but user, agent, either. So only a hand-edited file reaches it. | rerun (R12 neg.py 4a-4c), read | code |
| P12-26 | valid | yes | no: model is enough, low | `_bind` checks top-level arguments only. With blocking value False the helper ran on `[None]` and the part gave True. A helper over `[db('flight', n) for ...]` on airline would do it. No such site today. | own (second probe, blocking False), read (fact_eval.py:720) | code |
| P12-27 | valid | yes | yes (domain: a new policy text) | "at most\n50. The agent..." loses "50". | own (split.py) | code (splitter) |
| P12-28 | valid | yes by the review's rule. My own reading: bug (a test backend with no warning) | refined: not live | A wrong canned path answers "no rule" for every chunk. The guard never reads that output. | read (stage1.py:191-203) | code |
| P12-29 | valid | yes | yes (model, needs a hostile helper) | A class pattern in `match` reaches `str.format` with check giving []. The os.environ route was not re-run. | own (harmless variant) | - |
| P12-30 | valid | yes | yes (model) | `math.pi = 0` passes check and load. The attribute rule ignores Store and Del. | own (check and load only, not run) | - |
| P12-31 | valid | yes | refined: not live on Python 3.12 | check gives []. The load fails here with ImportError, which is closed. | own | - |
| P12-32 | valid | yes | yes (model) | A part whose expression asks a question but has no question id fails SF.check. The driver then exits 1 and the arm refuses the folder. | own (p6_check.py, skip variant), read (fact_file.py:124-125) | - |
| P12-33 | valid | yes | partly: the shape is compiled today, the block is not seen in any saved run | Retail K2 and v5_e2e airline K1 ask about the pending reply with quote_speaker agent. The reply is not in the window. The stand-in skips the quote and the fake quotes an older message. It shows on the first real judge run. | rerun (R12 respond.py), own scan | - |
| P12-34 | valid | yes | refined: not live (offline stand-in only, no negated site) | The stand-in answers the question with the fact's saved value. Under `not` that flips. | rerun (R12 neg.py case 6) | - |
| P12-35 | valid | yes | yes (model, stand-in path) | `strip_runner_keys({"code_items": 5})` raises TypeError outside any try, so `finish()` never runs. A PENDING or STALE rerun returns before it touches summary.json or compiled/. | own (direct call), read | - |
| P12-36 | valid | yes | yes (model) | `"failed": stub_fail` only. Exit 1 comes from `problems`. | read (v5_standin.py:107, 111) | - |
| P12-37 | valid | yes | yes (model) | `rule_drops` grows only when the chunk applied. `summary["drops"]` counts every drop. No gate reads dropped_rules yet. | read (stage1.py:609, 622) | - |
| P12-38 | valid | yes | no: not hit. Reach is model | The count logic is wrong. But only v5_standin writes this list, and no stand-in run has an exception rule. S42 is the driver's logic applied by hand to v5_e2e, which has no such summary. | own scan (rule sets, rules.json, summaries), read | - |
| P12-39 | valid | yes | yes (domain) | `{...}.get(t)` with a list `t` raises TypeError. Closed. | read (stage0.py:314-315) | - |
| P12-40 | valid | yes | yes (model) | `min(x for x in ...)` passes validate and gives type_error on every check. The list form works. | own | - |
| P12-41 | valid | yes | no: model, not domain (a huge constant or argument). Very unlikely | OverflowError and ValueError leave `evaluate()`. The guard's catch-all at tracker.py:367-371 blocks. | own, read | - |
| P12-42 | valid | yes | refined: not live until P12-20 is fixed | `rule_decided` skips rows whose action is not the given name. With the real name no row fits, so it returns True. | read (fact_pass.py:210-221, tracker.py:485) | - |
| P12-43 | valid | yes | yes (model) | The compare at stage0.py:384 is exact. The tagger prompt never shows the type names. | read | - |
| P12-44 | valid | yes | yes (domain) | Call-arg items are added before the target item, so the target becomes `__target_2`. | read (stage0.py:446-450) | - |
| P12-45 | valid | yes | refined: not live (manual `--o0` only) | The cycle graph uses the stored list. The stored list is not compared with the expression. | read (ontology.py:1000, 1030) | - |
| P12-46 | valid | yes | refined: not live in the pipeline | compile_rules checks sentences of folded rules only. But Stage 1's sentence check already covers every rule, exceptions too. Only a hand-made rules.json reaches it. | read (stage2_rules.py:137-142, draft.py V2) | - |
| P12-47 | valid | yes | no: domain | "is no. Cancel" stays one sentence. The airline and retail policies have 0 such places. A model answer cannot make one. | own (split.py), own grep of the 2 policies | - |
| P12-48 | valid | yes | yes (domain size). NaN is operator input | The rate is rounded, then tested. `x > nan` is False. | read (v5_standin.py:94, 96) | - |
| P12-49 | valid | yes | no: model, not domain. Display only | Stage 1 ids (exceptions included) over compiled rules. | read | - |
| P12-50 | valid | yes | refined: not live (compile_facts always sets a domain) | `next(iter(...))` on an empty questions map. | read (stage2_facts.py:447) | - |
| P12-51 | valid | yes | refined: not live | `status not in (None, "completed")` lets None through. | read | - |
| P12-52 | valid | yes | yes (model), low | 152 "\r" lines: check gives []. The same text with "\n" is refused. | own | - |
| P12-53 | valid | yes | yes (model) | Window texts are "role: text", so the quote "user" is in every user message. | rerun (R12 neg.py case 5) | - |
| P12-54 | valid | yes | n/a | Both tests build a bare Tracker and call `_rule_atom` and `aspm.circuit`. Neither calls `_step`. | read (test_arm_v5.py:225-246) | - |
| P12-55 | valid | yes | n/a | Skips go to `_LOG.info`. No script sets up logging. Root level is WARNING with no handler. | read, own (field.py prints the root logger) | - |
| P12-56 | valid | yes | n/a | P12-4 passes the suite, so no test runs prune to the end on a stub with a lasting fault. | read, rerun (R05 s1 shows the gap) | - |
| P12-57 | valid | yes | n/a | The FieldCheck fixture uses the `cards` list. No free-key map, no nested_in type, no row-holding item. | read (test_extract_ontology.py:898-956) | - |
| P12-58 | valid | yes | n/a | The test passes `nonexistent=blocking` by hand. | read (test_formula_b1.py:160-165) | - |
| P12-59 | valid | yes | n/a | The "nested" test passes None at the top level. | read (test_formula_b1.py:167-172) | - |
| P12-60 | valid | yes | n/a | Every rejection test writes `x.attr`. | read (test_extract_helpers.py:37-46) | - |
| P12-61 | valid | yes | n/a | The pending test starts in a fresh folder, so "O.json does not exist" holds with or without the unlink loop. Mutant not re-run. | read | - |
| P12-62 | valid | yes | n/a | The only RealBackend tests in test_extract_stage1 are the approval refusals. | read (grep) | - |
| P12-63 | valid | yes | n/a | Tagger tests use read and write tags. No same-tag conflict, duplicate key or anyOf case. | read (grep) | - |
| P12-64 | valid | yes | n/a | `info()` sets `required = list(props)`. | read (test_extract_stage0.py:15-17) | - |
| P12-65 | valid | yes | n/a | The test at 278-283 asserts keys only. The failed-write test uses one update tool. Mutants not re-run. | read | - |
| P12-66 | valid | yes | n/a | `unittest.main()` is at line 337. Four classes follow it. | read | - |
| P12-67 | valid | yes | n/a | Not checked line by line. The claims match R10's run and the file layout. | read (light) | - |
| P12-68 | valid | yes | n/a | The check strips `\d+[.)]` from each line before the substring test. | read (test_extract_splitter.py:36-38) | - |
| P12-69 | valid | yes | n/a | The test folder's questions file is `{"questions": {}}`, so K1 is unknown. | read (test_arm_v5.py:70, 308-320) | - |
| P12-70 | valid | yes | n/a | The test replaces `hook.ask` with a lambda. | read (test_extract_runtime_v5.py:244-256) | - |
| P12-71 | valid | yes | n/a | The test mocks ImportError and a ModuleNotFoundError named `numpy_x` only. | read | - |
| P12-72 | partly valid | yes | n/a | No lost-chunk, exit-1 or rerun-to-PENDING test: true. "No stub-limit test" is wrong as written: an over-limit test exists (line 130, exit 5). Only the case at the limit is missing. | read (test_v5_standin.py) | - |
| P12-73 | valid | yes | n/a | The Not-allowed operator line is a literal tuple in `generate()`. The test reads REFUSED_OPERATORS. | read (language_spec.py:236, test names) | - |
| P12-74 | valid | yes | n/a | The tests pin None compares and one missing read. The other fail-closed claims have no test in that file. | read (light) | - |
| P12-75 | valid | yes | yes (model) | v5_standin.py:53 passes no `warnings=`. Stubs come from Stage 1's list only. | read | - |
| P12-79 | valid | yes | n/a | expr.py:9-11, 21 and fact_eval.py:54-55 still say TypeError. There is no compare rewrite in the code. | read, own (`.get` compare is plain) | - |
| P12-80 | valid | yes | yes (model) | `_args_reads` skips stubs. In the round where the item first fails it is not a stub yet. | read (draft.py:509-524, 883-887) | - |
| P12-81 | valid | yes | refined: not live (make_tagger is exact; only the `tags=` path) | `as_write` strips and lower-cases. `tag_effects` accepts "write" with no fallback line. | read | - |
| P12-82 | valid | yes | yes (model) | The row loop checks no key set. | read (tagger.py:99-114) | - |
| P12-83 | partly valid | yes | yes, low | The phrase was on the old "write" line, not the read line. The point holds in part: nothing now names an outside effect. But the update line still lists "sends, pays". | read (git diff a3e01fb..HEAD, read-only) | - |
| P12-84 | partly valid | yes | n/a | Agreed3 B and the create floor are missing from the list: true. The unknown-effect floor is there, in the box at plan.tex:180. | read (plan.tex:169-181) | - |
| P12-85 | valid | yes | n/a | The text is built at stage2_facts.py:622-623. | read | - |
| P12-86 | valid | yes | n/a | Lines 11, 14 and 16 say "original". The code writes atoms. | read | - |
| P12-87 | valid | yes | yes (domain) | "# of bags allowed is 2" becomes a chunk title with no sentence id. | own (split.py) | - |
| P12-88 | valid | yes | refined: not live | Both `make_answers_hook` calls pass no `doc=`. | read (run.py:250, 256) | - |
| P12-89 | valid | yes | yes (domain) | Any FileNotFoundError under the folder counts. `startswith` has no separator. Closed. | read (arms.py:86-96) | - |
| P12-90 | valid | yes | yes (model) | `o0, _log = ...` and `_log` is never used. | read (v5_standin.py:71) | - |
| P12-91 | valid | yes | yes (model) | stage1.md:121 and :261 still say "exactly" and "matches". The other lines match the code as read. | read | - |
| P12-92 | valid | yes | n/a | `args_problems` appears once in the repo, in that docstring. | read (grep) | - |

## Corrections that change a fix plan

1. **P12-6 and P12-32 are tied.** Today P12-32's check is what keeps P12-6's fact out of the guard. R10's fix for P12-32 ("set `question` to that qid") would let that fact load, and P12-6 would turn live. So fix P12-6 first, or in the same change.
2. **P12-21:** the camelCase twin is already stopped at compile. Only the reserved-word twin is left.
3. **P12-38 and P12-33 are not "hit" in any saved run.** P12-38 needs an exception rule in a stand-in run. P12-33 needs a real judge.
4. **P12-15:** the "nobody checked" point is settled. Retail K3 cannot get a wide window today.
5. **P12-47** needs a new policy text, not a new model answer. **P12-76** mostly needs a new domain (amounts stored as text).
6. **P12-25, P12-28, P12-31, P12-34, P12-45, P12-46, P12-50, P12-51, P12-81, P12-88:** not on a path that runs today. P12-42 runs only after P12-20 is fixed.
7. **P12-26, P12-41, P12-49:** a new model answer is enough. They do not need a new domain.

## Findings the review missed (seen while checking, not hunted)

1. `scripts/v5_standin.py:59-60`: `SF.write_files` runs even when `SF.check` returned problems. So compiled/facts.json and questions.json are written for a build that failed its own check. The arm refuses them (FF.validate), so this is closed. It adds to P12-35 and P12-36: the folder looks complete.
2. `plan.tex:180` says the unknown-effect window "only over-blocks". P12-1 shows that is false for a question where "no" allows. R09 says so in its note, but no row carries the doc fix.
3. The merged row for P12-9 and P12-15 each left a "not checked". Both are settled above (P12-9: airline has object-list arguments; P12-15: not hit).

## Not checked

- P12-20 through the vendor `_step` (a paid-call risk; the code read is clear).
- The os.environ route of P12-29, and running the `math.pi = 0` helper of P12-30.
- The mutants of P12-61 and P12-65 (they need repo edits).
- P12-67 and P12-74 line by line.
- P12-22's "all 11 update target args are required": the compiled O does not carry `required`, and I did not open the tool schemas.
- The "0 of 7 helpers" count: I saw 5 helpers in run 2c and v5_e2e, none with try. The other run folders were not opened.
