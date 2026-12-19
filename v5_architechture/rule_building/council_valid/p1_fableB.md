# Council phase 1, member fableB: is each p12 finding valid?

Code: predicate_correctness at HEAD 179957e, read-only. Judged alone. No other member's file was read.
Verdict rule: "valid" means the mechanism exists at HEAD as the row describes it. A wrong type or reach goes in its own column and does not lower the verdict. "Partly valid" means the row's own scenario cannot run at HEAD as written, because an earlier check stops it, or because one of its halves does not hold.
Reach words: **hit** (happens with the saved outputs today), **new answer** (airline or retail, with a new model answer), **new domain**, **not live** (no pipeline path reaches it today).
My snippets: `/tmp/claude-1000/s/033045483522/scratchpad/valid/fableB/` (sites.py, p1_check.py, p6_check.py, p33_first_reply.py, twin.py, helpers_chk.py, lang.py). All $0. No guard step was run.
"ran Rnn x" means I read the reviewer's snippet first, then ran it. "read" means I read the cited code. "note" means I relied on the reviewer's note.

Counts: valid 90, partly valid 2 (P12-6, P12-21), invalid 0.
Reach corrected or narrowed on 12 rows: P12-6, 10, 15, 21, 23, 25, 31, 38, 45, 46, 50, 76. Type corrected on 3 rows: P12-6, 14, 28.
Hit today: P12-33 holds, and it is wider than the row says. P12-38 is not hit in any saved stand-in summary.
Fail-open rows hit today: none found. Scanned against the saved facts and O files: P12-1, 3, 7, 8, 9, 10, 15, 16, 22, 77. The other fail-open rows were judged from the code only.

## Table

| id | verdict | type ok? | reach ok? | reason | how checked | fix lives in |
|---|---|---|---|---|---|---|
| P12-1 | valid | yes | yes (new answer) | A rule `act IMPLIES NOT q` compiles, passes SF.check and stores allow False. The runtime answers "no" on an empty window with no polarity test. 0 of 22 sites today. | read; own p1_check.py, sites.py | prompt (word the question so "yes" allows); code belt optional |
| P12-2 | valid | yes | yes (new answer) | An empty answer is a str, fails the JSON parse, and the chunk is lost. Status "incomplete" still compiles, and the driver exits 0. The real half holds by reading: "" passes the `isinstance(text, str)` test. | read; own parse check | code |
| P12-3 | valid | yes | yes (new answer) | Vendor `make_step` and `offline_base.py:279` give `{"content": ...}`. O's respond argument is `text`. Nothing maps one to the other. 0 such reads in the saved facts. | read; own scan of facts | code |
| P12-4 | valid | yes | yes (new answer) | `stage1.py:488`: a part that is already broken and still has a hard problem is dropped. The rule that names it goes in the next round. | read; read and ran R05 s1 | code |
| P12-5 | valid | yes | yes (new answer) | The skip is cleared from the rules known at that chunk. O keeps no trace. A later NOT-use validates with no problem. | read; read and ran R15 skip_order, R05 s2 | both: prompt (no NOT on a question item, as P12-1) and code (recheck a cleared skip) |
| P12-6 | partly valid | no: bug (closed) at HEAD | no: not live at HEAD | The evaluator fault is real. But the fact cannot load: its skip part has source "question" and `question: null`, so FF.validate refuses it (same stop as P12-32). See council point 1. | read; own p6_check.py | code (prompt line 133 already forbids it) |
| P12-7 | valid | yes | yes (new answer) | A literal key on a map with a "[]" child counts as a data key. Both real O0 lines give `([], [])`. | read; ran R04 s4 on the real O0 | prompt (read a field with `x['k']`, which blocks on a wrong name) |
| P12-8 | valid | yes | yes (new answer) | Both shapes give `([], [skip])` on the real retail O0: a row in a list display, and a row held by a code item. 0 skips of this kind in the saved O files. | read; ran R04 s1; own run and scan | prompt (same line as P12-7; also drop the false "every field is checked" claim) |
| P12-9 | valid | yes | yes (new answer); "likely" is not shown | `_args_keys` takes the top segment only. `_rooted_in_args` reads are neither checked nor skipped. | read | prompt (same line as P12-7) |
| P12-10 | valid | yes | split: a typo is new answer; the safe-name half is new domain | Nothing checks the tool name in `events()`. On airline and retail the safe name equals the real name. All 10 literal names in the saved facts are real tools. | read; own scan of all saved facts | both: prompt (use the O log_event item, not a raw name) and code (safe name to real name) |
| P12-11 | valid | yes | yes (new answer) | Prompt line 13 asks for the type of the argument. `stage0.py:384` compares it with `refers_to` of the same argument. So the two agree by construction. Model behaviour is not shown. | read prompt and code | prompt (tagger prompt line 13) |
| P12-12 | valid | yes | yes (new answer) | `tagger.py:106-112` compares only the tag of two rows for one tool. The first row's target is kept. | read | code |
| P12-13 | valid | yes | yes (new answer), low | `json.loads` keeps the last of two equal keys. Nothing detects it. | read | code |
| P12-14 | valid | no: bug | yes, stand-in work flow only | With no answer file, the request file is rewritten and no stale test runs. An answer made from the old request then matches the new sha. | read | code |
| P12-15 | valid | yes | corrected: not hit today; new answer | The code path is as described. Retail K3 cannot reach it: its action has no id argument, so there is never a wide window. See council point 2. | read; read run 2c O.json, rule_set.json, questions.json | code |
| P12-16 | valid | yes | yes (new answer) | `ast.Try` is not refused and `Exception` is an allowed name. The helper returned 0 for "not a date". No saved helper uses try. | read; own helpers_chk.py | prompt (do not catch errors in a helper) |
| P12-17 | valid | yes | yes (new answer) | Only the part's final value is tested for True or False. `not oh(x)` on a None gives True with no problem. A helper with a missing return passes the check and returns None. | read; ran R01 probe2; own helpers_chk.py | both: prompt (every path of a helper returns a value) and code (the engine's True/False promise) |
| P12-18 | valid | yes | yes (new answer) | `_is_num` and `_plain` accept NaN. `> 100` and `<= 100` are both False. A helper `float('NaN')` returns nan. | read; ran R01 probe1; own helpers_chk.py | code |
| P12-19 | valid | yes | yes (new answer), narrow | `_blocking_values` never uses `exception_subtype` as a reach root. The run shows {True} and a cleared skip. | read; read and ran R05 s2 | code |
| P12-76 | valid | yes (by the review's type rule) | leans new domain | `'1000' <= '90'` is True and a bool counts in `sum`. The wrong allow needs an amount stored as text. Airline and retail amounts are numbers (not scanned in full). | own lang.py | prompt (correct the claim about `<` on texts) |
| P12-77 | valid | yes | yes (new answer, airline) | `date()` gives a date-time at midnight. Airline `today` carries 15:00. `==` between them is False. | read; own lang.py (today None there) | prompt (say `date()` and `today` are date-times) |
| P12-78 | valid | yes (by the review's type rule) | yes (new answer) | Prompt lines 28, 41 and 261 do not say an item that reads `args['k']` is only for actions with k. The drop itself is the user's D2 rule. | read prompt | prompt (an item that reads `args['k']` serves only actions with k) |
| P12-20 | valid | yes | yes (new domain) | `TGR._actions` tests `step.name` against the atoms. The tracker has no `_actions` override. `_rule_atom` runs only when circuit is None, and `_judge` always passes one. | read vendor and tracker; not run | code |
| P12-21 | partly valid | yes | new domain, and only the reserved-word form | The camelCase twin gives both tools one atom, and `compile_rules` raises (closed). The `date` plus `date_tool` twin passes that test and stands. | read; own twin.py | code |
| P12-22 | valid | yes | yes (new domain) | An empty `want` matches no event, so no floor, and no key gives the fallback window. 11 of 11 update targets are required today. | read; own count from O0 and tagger requests | code |
| P12-23 | valid | yes | new domain, and only if a tool message holds non-text content | `is_failure` counts any non-str output as failed. The floor code skips failed calls. | read | code |
| P12-24 | valid | yes | yes (new domain) | An `anyOf[array, null]` schema flattens to path `note_ids` with no "[]". | own snippet | code |
| P12-25 | valid | yes | corrected: not live | `runtime_v5.py:152` falls back to "either". Stage 2 refuses any other `quote_from`. Only a hand-edited questions file reaches it. | read | code |
| P12-26 | valid | yes, low | yes: no call site today | Only top-level arguments are tested for None. The helper ran with `[None]`. | read; ran R01 probe2 | code |
| P12-27 | valid | yes | yes (new policy text) | "50." at a line start is taken as a list marker and dropped. | own splitter run | code |
| P12-28 | valid | no: bug (test backend, no guard path) | yes: not live | A canned path that does not exist gives the default "no rule" answer for every chunk. | read | code |
| P12-29 | valid | yes | yes (new answer) | `ast.Match` is not refused. `case datetime(now=nw)` returned the wall clock and `case str(format=fm)` gave `str.format`. The os.environ step was not rerun. | own helpers_chk.py | - |
| P12-30 | valid | yes | yes (new answer) | An attribute in Store context passes the check (`math.pi = ...`). | own helpers_chk.py | - |
| P12-31 | valid | yes | corrected: not live on this Python (3.12) | The check passes. The load fails with ImportError, which is closed. | own helpers_chk.py | - |
| P12-32 | valid | yes | yes (new answer) | The part has source "question" and no `question`. SF.check gives "a question part must name its question". | ran R10 nested_check | - |
| P12-33 | valid | yes | yes (hit), and wider than the row says | On the real compiled files a yes that quotes the reply fails the quote test. On the first reply of a chat no yes can pass at all. See council point 3. | read; own p33_first_reply.py (no guard) | - |
| P12-34 | valid | yes | yes: not live | The inversion holds for a site under `not`. No such site can load today: an inlined question and a question skip both fail SF.check (P12-32, P12-6). | read | - |
| P12-35 | valid | yes | yes (new answer) | `enumerate(5)` raises TypeError outside any try, so `finish()` never runs. `v5_standin.run` never removes summary.json or compiled/. | read; own snippet | - |
| P12-36 | valid | yes | yes | `"failed": stub_fail` at line 107, exit 1 on problems at line 111. | read | - |
| P12-37 | valid | yes | yes, low | Rule drops are kept only when the chunk applies. The `drops` count is raised either way. The chunk still shows in lost_sentences. | read | - |
| P12-38 | valid | yes | corrected: not hit; new answer | The formula is wrong. But none of the 7 saved stand-in rule sets has an exception-only sentence. v5_e2e airline has S42, and that folder is built by v5_smoke, which has no uncited list. | read; own scan of all rule sets | - |
| P12-39 | valid | yes | yes (new domain) | A type list raises "unhashable type: 'list'". A list of lists gives `grid[][]`. | own snippet | - |
| P12-40 | valid | yes | yes (new answer) | The validator accepts it. Every run gives type_error. | ran R01 probe1 | - |
| P12-41 | valid | yes | yes | OverflowError leaves `evaluate()`. The 5000-digit case was not rerun. | ran R01 probe1 | - |
| P12-42 | valid | yes | yes (follows P12-20) | `rule_decided` skips rows whose action is not the given name, then returns True. The file is `tracker/guard/fact_pass.py`, not `facts/`. | read | - |
| P12-43 | valid | yes | yes (new answer) | Exact compare at `stage0.py:384`. Over-block only. | read | - |
| P12-44 | valid | yes | yes (new domain) | Call-arg items are added first, so the target item gets `__target_2`. | own snippet | - |
| P12-45 | valid | yes | corrected: not live (manual `--o0` only) | Not rerun. The cycle graph uses the stored list by the reviewer's snippet. | note; partial read | - |
| P12-46 | valid | yes | corrected: not live on the pipeline path | `compile_rules` tests only the folded rules. But draft V2 (`draft.py:728`) tests the sentences of every draft rule, exceptions included, before this point. | read both | - |
| P12-47 | valid | yes | yes (new policy text) | "The answer is no. Cancel only with consent." stays one sentence. | own splitter run | - |
| P12-48 | valid | yes | yes | The rate is rounded before the test. A NaN limit makes every test False. | read | - |
| P12-49 | valid | yes | yes | Stage 1 ids over compiled rules. Shown only. | read | - |
| P12-50 | valid | yes | not live: compile_facts always sets a domain | StopIteration with no domain and no questions. | own snippet | - |
| P12-51 | valid | yes | yes, low | `status not in (None, "completed")`. | read | - |
| P12-52 | valid | yes | yes | 152 lines joined by "\r" pass. The same text with "\n" is refused. | own snippet | - |
| P12-53 | valid | yes | yes (new answer) | Texts are "role: text" and the quote test runs on them. | read | - |
| P12-54 | valid | yes | n/a | Both tests build a bare Tracker and call `_rule_atom` by hand. | read tests | - |
| P12-55 | valid | yes | n/a | INFO log, and the skip list is dropped at `ontology.py:626-628`. | read | - |
| P12-56 | valid | yes | n/a | The P12-4 run shows the gap passes. Test lines not read one by one. | ran R05 s1; note | - |
| P12-57 | valid | yes | n/a | All three shapes pass silently in the runs for P12-7 and P12-8. | note; runs above | - |
| P12-58 | valid | yes | n/a | The test passes `nonexistent=blocking` by hand. With no `if_nonexistent` the value is False. | read test; ran R01 probe2 | - |
| P12-59 | valid | yes | n/a | The "nested" case passes None at the top level. | read test | - |
| P12-60 | valid | yes | n/a | Only `x.attr` forms. No match, attribute write or NaN case in the file. | read test; grep | - |
| P12-61 | valid | yes | n/a | Not rerun. | note | - |
| P12-62 | valid | yes | n/a | The only RealBackend tests in test_extract_stage1.py are the two refusals in `__init__`. | grep | - |
| P12-63 | valid | yes | n/a | 8 "write" tags in the tagger tests. Missing cases not checked one by one. | grep; note | - |
| P12-64 | valid | yes | n/a | `info()` sets `required: list(props)`. | read test | - |
| P12-65 | valid | yes | n/a | M1 and M7 fail 0 of 35. M2 fails 1, so the harness works. | ran R09 s2_mutants (in memory) | - |
| P12-66 | valid | yes | n/a | `unittest.main()` at line 337. Four classes follow it. | read test | - |
| P12-67 | valid | yes | n/a | Not rerun. | note | - |
| P12-68 | valid | yes | n/a | The check strips `\d+[.)]` before it looks for the line. | read test | - |
| P12-69 | valid | yes | n/a | The test edits facts.json only. The questions-file claim was not rerun. | read test; note | - |
| P12-70 | valid | yes | n/a | The test replaces `hook.ask` with a lambda. | read test | - |
| P12-71 | valid | yes | n/a | Not rerun. | note | - |
| P12-72 | valid | yes | n/a | No lost-chunk or exit-1 test. test_forced_drop asserts code 0. | grep | - |
| P12-73 | valid | yes | n/a | Lines 170, 232 and 236 are literal text. | read | - |
| P12-74 | valid | yes | n/a | The test pins only `==`, `!=`, `>` on None and one missing argument. | read test | - |
| P12-75 | valid | yes | yes (new answer) | Neither runner passes `warnings=`. The 0-stubs count was not rescanned. | read | - |
| P12-79 | valid | yes | n/a | The docstrings say a None in `== !=` blocks. The engine gives plain True or False. | read; own lang.py | - |
| P12-80 | valid | yes | yes (new answer) | Three drop lists for the three cases, as the row says. | read and ran R05 s4 | - |
| P12-81 | valid | yes | yes: not live for make_tagger | `as_write` strips and lower-cases. A model "write" passes `WRITE_TAGS` with no fallback line. | read | - |
| P12-82 | valid | yes | yes (new answer) | Rows are read with `.get`. Extra and missing keys are never tested. | read | - |
| P12-83 | valid | yes | yes, low | The diff removed "in this system or outside it". "sends, pays" stays under update. | read diff | - |
| P12-84 | valid | yes | n/a | plan.tex lines 171 and 174 give only the update floor and "a user reply after it". | read | - |
| P12-85 | valid | yes | n/a | The text says "the part is false". `set_if_nonexistent` gives the blocking side. | read | - |
| P12-86 | valid | yes | n/a | Docstring lines 11, 14 and 16 still say original names. | read | - |
| P12-87 | valid | yes | yes (new policy text) | "# of bags allowed is 2" became a chunk title and is in no sentence. | own splitter run | - |
| P12-88 | valid | yes | yes: not live | `make_answers_hook` is called with no `doc=` at both lines. | read | - |
| P12-89 | valid | yes | yes | Wording fix: the prefix match is on module names only. The file-path test adds a separator. A missing file inside a real package does count as "no package". | read | - |
| P12-90 | valid | yes | yes | `o0, _log = ...` and `_log` is never written. | read | - |
| P12-91 | valid | yes | yes | Lines 121 and 261 say "exactly". `args and args['k'] > 5` gives not_boolean or missing_argument, so it blocks. | read; own snippet | - |
| P12-92 | valid | yes | n/a | No `args_problems` exists. | read | - |

## Fix lives in (added on the coordinator's request)
The last column covers the 31 fail-open rows. All 31 are valid or partly valid.
- **prompt**: the hole opens only because of what the model writes. A prompt line can make the model's default writing block.
- **code**: the pipeline code is wrong whatever the model writes.
- **both**: a prompt line moves the default, and a code fault stays without a code fix.

Counts: prompt 9 (P12-1, 7, 8, 9, 11, 16, 76, 77, 78), both 3 (P12-5, 10, 17), code 19 (the rest).
Three prompt lines cover 5 of the 9 prompt rows and the prompt half of 2 "both" rows. The other 4 (P12-11, 76, 77, 78) each need their own line.
1. Word a question so that "yes" allows, and never put NOT on a question item (P12-1, and the prompt half of P12-5).
2. Read a field with `x['k']`. A wrong name then gives the blocking value. Use `.get` only when the policy speaks about absence (P12-7, 8, 9). The prompt today calls `.get` legal and says a missing field "truly lacks it", which is false for the unchecked shapes.
3. Do not catch errors in a helper, and return a value on every path (P12-16, and the prompt half of P12-17).
A prompt line lowers the chance. It does not close the hole: a model can still write the other form. For P12-1, 7, 8, 9 and 16 a code check is the only sure stop. That is the user's call, not mine.
Rows typed "code" that a model answer triggers (P12-4, 12, 13, 19): the trigger is a model slip, but the code then breaks a rule the project already set (keep the stub, one tag per tool, stub when the blocking value is unknown). So the fix is code.

## What the council should look at
1. **P12-6 and P12-34 are closed today by the fault in P12-32.** Any part with an ask call gets source "question". Only the main question part gets a `question` id. So a question inside a skip, or inside a code item, fails FF.validate, and `arms.build_v5_tracker` refuses the folder. W1-J item 1 ("a part with one ask site gets that qid") removes that stop. If it lands before W1-E item 2 and before the Q1 answer, P12-6 and the "under not" forms of P12-1 and P12-34 become reachable. Order the tickets, or make W1-J stub such a part.
2. **P12-15 is not hit.** The review left this open. Retail K3's one rule is on `transfer_to_human_agents`. Its only argument `summary` has no `refers_to`. So there is no key, no mention and no wide window. A "no" on call 1 ends there and blocks.
3. **P12-33 is hit, and it is worse than the row says.** Run 2c retail has `respond IMPLIES (reply_neutral)` (C1.r19), asked by K2 with `quote_speaker` "agent". The reply is not in the window. On the first reply of a chat the window holds no agent message, so no yes can pass, whatever the judge quotes. That reply is always blocked. On a later reply a yes passes only with a quote from an older agent message. v5_e2e airline and retail K1 behave the same. The e2e fake answers "no" there, so the runs do not show it.
4. **P12-38 is not hit.** None of the 7 saved stand-in rule sets has an exception-only sentence. v5_e2e airline has one (S42), but that folder is built by v5_smoke, which has no uncited list.
5. **P12-21: only half stands.** `getMemberInfo` plus `get_member_info` gives both tools the atom `get_member_info`, and `compile_rules` raises "two tools share an original name". The reserved-word twin (`date`, `date_tool`) is not stopped.

## Missed by the review (seen while checking, not hunted)
- The link in point 1: the fix for P12-32 opens P12-6. The review lists both rows and never ties them.
- The first-reply case in point 3. R12 notes it inside R12-4. The merged row P12-33 does not carry it, and it needs no certain model answer.
- `fact_eval.py:1012-1013`: the `rests_on_soft` branch sets `how = "blocking_value"` and keeps the computed value. The label and the value can disagree. The review names it only inside P12-6.
- Field-check skips do exist on the run 2c O files: 4 on airline and 4 on retail, all of the kind "a record is passed to a helper; fields read inside it are not checked". The B5 line "0 skips" in decisions.md holds only for the other kind ("type of the value not known statically"). This adds to P12-55 and to the doc correction on B5.
- P12-42 cites `facts/fact_pass.py`. The file is `tracker/guard/fact_pass.py`.
- The helper count "0 of 7" does not match the folders: run 2c holds 4 helpers and v5_e2e holds 1 (11 helper items over all saved runs). None uses try, so the claim itself holds.

## Not checked
- Model behaviour on any prompt (P12-11, P12-83, P12-78).
- The paid guard path: P12-20 and P12-3 were read, not run.
- R03 t5 (os.environ), R01 probe3 (5000-digit int), R04 s3 (cycle), R06 t1 to t3, R13 s1 to s5, R14 s1 to s6: not rerun.
- P12-17, 18 and 76 against the saved facts (no scan for a helper that returns None or NaN, or for a text-to-text `<`).
- Whether NaN can reach a tool argument through the τ-bench parser.
