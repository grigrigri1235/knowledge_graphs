# Council phase 1, member fableA: is each p12 finding valid?

Code: predicate_correctness at HEAD 179957e. Read-only. No repo file edited. No paid call. No vendor `_step` run.
My snippets: /tmp/claude-1000/s/033045483522/scratchpad/valid/fableA/ (fields.py, twin.py).
My snippets: also skipq_draft.py and arm_loads.py (it reuses the R14 harness with my own temp folder).
Reviewer snippets I reran: R01 probe1-3, R02 claims + events, R03 t1 t2 t3 t4 t5, R05 s1 s2 s4, R06 t1, R07 probe, R08 s2, R09 s2_mutants (M1, M7, M2, in memory), R10 nested_check, R12 neg + no_then_unclear + respond, R15 all three. None of them reaches the judge.
Read in full before the run: R03, R05, R06 t1, R09, R10, R12, R14 harness + s1 + s6, R15. Checked only by grep for unsafe calls, then judged by their output: R01 probes, R02 claims and events, R07 probe, R08 s2. Every row that leans on those four also has a code read behind it (P12-10, 11, 12, 17, 18, 24, 26, 39, 40, 41).
Not rerun on purpose: R11 s1_camel, R13 s1/s3/s5, R12 fu12 (they go through the vendor `_step`). Those rows are settled by code read.

Rules I used:
- **valid**: the mechanism holds in the code, and every named example holds.
- **partly valid**: the core holds, but one named example or sub-claim is wrong.
- **invalid**: the mechanism does not hold. Needs a file:line or a run as proof.
- A wrong type or reach alone does not lower the verdict. The fix goes in its column.
- Reach words: "hit" = hit today. "reachable" = possible with a new model answer. The review's "latent" covers two brief values. I write "new domain" or "not a live path" where it matters.
- **Hit rule (one rule for both hit rows):** a row is "hit" when the fault shows on the saved answers or compiled outputs as they are, with no new answer from the extraction model. This is the review's own meaning. It does not mean a saved file records the wrong effect.
- **Fix lives in** (added on the coordinator's request, for the 31 rows the review types fail-open): "prompt" = the hole opens only because of what the model writes, or our prompt text is itself wrong. "code" = our pipeline code is wrong whatever the model writes. "both" = the model's default writing can be made to block, and a code check is also missing. "-" = not a fail-open row.
- How checked: **run** = I ran a snippet. **read** = I read the cited code. **note** = I read the reviewer note only.

Counts: valid 89, partly valid 3 (P12-21, P12-72, P12-78), invalid 0.
Type corrections: P12-28, P12-37, P12-42, P12-43, P12-76, P12-78. Reach corrections: P12-41, P12-76. Two "not checked" notes closed: P12-9 (reachable on airline), P12-15 (retail K3 is not hit).

| id | verdict | type ok? | reach ok? | reason | how checked | fix lives in |
|---|---|---|---|---|---|---|
| P12-1 | valid | yes | yes | An empty window returns False with no call (runtime_v5.py:213-218). When the fact blocks on True, False allows. The pipeline makes that shape: a NOT-use gives blocking value True (fill_from_rule_table, or the `__bv_true` twin). neg.py case 7a shows it. Cases 1-2 use a hand-built `not ask_first_yes` part, which SF.check refuses today (P12-32). All 22 sites today have allow = true (3+2+5+12). | run (R12 neg.py 7a, 7b) + read + scan of the 4 questions.json | prompt |
| P12-2 | valid | yes | yes | An empty or whitespace-only C3 answer: exit 0, status "incomplete", 0 rules, failed false, and the offline v5 arm loads compiled/. RealBackend returns any text when status is completed (read only). | run (my arm_loads.py on the v5_nodeps fixture; no action checked) + read | code |
| P12-3 | valid | yes | yes | make_step gives `{"content": text}` (guards.py:21). tracker.py passes it unchanged as `args`. O names the arg `text`. So `args.get('text','')` is always ''. 0 such reads in run 2c and v5_e2e. | read + grep of outputs | code |
| P12-4 | valid | yes | yes | Round 1 stubs the item. Round 2 drops it because the sentence fault is still there. Round 3 drops r3. The drop is listed, so it is visible. | run (R05 s1) | code |
| P12-5 | valid | yes | yes | `_blocking_values` sees only this draft and earlier rules. After the skip is cleared the item keeps no trace. A later NOT-use validates with no problem. | run (R05 s2b, R15 skip_order) | code |
| P12-6 | valid | yes | yes | validate_draft and prune accept a skip that names another question item (no problem, no drop). Stage 2 builds "NOT a AND b" with a question-source part a. fact_eval.py:826-828 sets a to the blocking value. Line 1012 keeps the computed value. bv False gives True. | run (my skipq_draft.py, R15 skip_q, soft_neg) + read | code |
| P12-7 | valid | yes | yes | Both examples give ([], []) on the run 2c O: no problem, no skip. `access()` treats the literal as a data key when `p[]` is a prefix. | run (my fields.py on run 2c O) | both |
| P12-8 | valid | yes | yes | A row in a list display is only listed in `skipped`. `_check_expr` sends that to an INFO log (ontology.py:626-628). | run (my fields.py) + read | both |
| P12-9 | valid | yes | yes (closes "not checked") | A loop variable over `args[...]` is "rooted in args", so no check and no skip. D2 checks only the top key. Airline book_reservation has passengers[], flights[] and payment_methods[] as lists of objects. | run (my fields.py) + scan of O | both |
| P12-10 | valid | yes | yes | Nothing checks the tool name inside `events()`. A typo passes the build and gives [] at run time. | run (R02 events) + read | both |
| P12-11 | valid | yes (indirect) | yes | tagger.md:13 asks for the kind of row "that argument identifies". stage0.py:384 compares it with the arg's own refers_to. So the check cannot catch a parent id. add_note tagged update/member passes. | run (R07 probe P10) + read | prompt |
| P12-12 | valid | yes | yes | tagger.py:106-112 compares only the tag. Two update rows with different targets: the first wins, logged as "same tag". | run (R07 probe P1b) + read | code |
| P12-13 | valid | yes | yes (low) | json.loads keeps the last of a repeated key. Nothing detects it. Needs a hand-written or stand-in answer. | read | code |
| P12-14 | valid | yes (indirect; "bug" fits as well) | yes | The answer file carries no sha. The request file is rewritten on every run while no answer exists (backends.py:60). An answer written from request v1 then matches the stored v2 sha. | read | code |
| P12-15 | valid | yes | yes. Retail K3 is NOT hit | "no" on call 1 with a wide window leads to call 2. An unclear call 2 gives the allow value (runtime_v5.py:178-185, 223-235). K3 serves only transfer_to_human_agents. That tool has no id arg, so no keys, no mention, no wide window. | run (R12 no_then_unclear) + read of retail rule_set and O | code |
| P12-16 | valid | yes | yes | `ast.Try` is not refused and `Exception` is a safe builtin. With "not a date" the helper returns 0, the fact is False and bv is True. 0 of the 4 helpers in run 2c use try (I did not count the other 3). | run (R03 t3 c) | prompt |
| P12-17 | valid | yes | yes | `not oh(x)` with a None result gives True, how "combine", for both blocking values. Only the bare call is caught as not_boolean. | run (R01 probe2) | both |
| P12-18 | valid | yes | yes | NaN makes `>` and `<=` both False, in the language and from a helper. `_plain` accepts NaN. json.loads accepts the token NaN. | run (R01 probe1, R03 t3 b) | code |
| P12-19 | valid | yes | yes (narrow) | `_blocking_values` returns {True} with r7 present, so the skip is cleared. Without r7 it returns None and stubs. | run (R05 s2a) | code |
| P12-20 | valid | yes | yes (new domain) | No file under tracker/ defines `_actions`. The vendor `_actions` tests `step.name in action_predicates` (runtime.py:79-81). A camelCase name is not there, so "no rules for this action". `_rule_atom` runs only when circuit is None (tracker.py:451-453). | read + grep (not run: paid path) | code |
| P12-21 | partly valid | yes | yes (new domain) | `_tool` matches `name` before `original`, so the mis-resolve is real. But for getMemberInfo listed first, Stage 2 stops: compile_rules raises "two tools share an original name" (stage2_rules.py:132-134). The date / date_tool pair passes Stage 2 and stands. | run (my twin.py) + read | code |
| P12-22 | valid | yes | yes (new domain) | stage0 never reads `required`. With no target value `_target_values` is [], so no key and no floor. All 11 update targets are in `required` in the tau_bench schemas (4 airline, 7 retail). | read + run (schema check) | code |
| P12-23 | valid | yes | yes (new domain) | `is_failure` is True for any output that is not text (message_view.py:79-81). The entry gets ok False, so it sets no floor. | read | code |
| P12-24 | valid | yes | yes (new domain) | A schema with anyOf has no "type", so flatten_schema emits the path with no "[]". The update passes the list check. | run (R07 probe P6) + read | code |
| P12-25 | valid | yes | not a live path (bad data only) | `SPEAKERS.get(q.get("quote_speaker") or "either", SPEAKERS["either"])` widens on any unknown value (runtime_v5.py:152). | run (R12 neg.py 4b, 4c) + read | code |
| P12-26 | valid | yes | not a live path (no call site) | `_bind` tests only top-level arguments for None (fact_eval.py:720). A None inside a list reaches the helper. | run (R01 probe2) + read | code |
| P12-27 | valid | yes | yes (new policy text) | The line "50. The agent must ask first." matches the list-item pattern. "50" is in no sentence. | run (own split_policy call) | code |
| P12-28 | valid | no: bug. No guard reads this output | not a live path | A canned path that is not a folder falls through to the "no rule" answer for every chunk (stage1.py:197-203). Status complete, 0 rules. | read | code |
| P12-29 | valid | yes | yes | `ast.Match` is not refused. A class pattern keyword reads an attribute with no `ast.Attribute` node. The helper returned the text of os.environ. | run (R03 t1, t5) | - |
| P12-30 | valid | yes | yes | An attribute Store or Del passes `check`. math.pi became 0 in the process. | run (R03 t2) | - |
| P12-31 | valid | yes | yes (Python version) | `check` gives [] for `from datetime import sys as s`. On this venv (3.12) datetime has no module attribute. The 3.8-3.11 effect is not checked. | run (R03 t3 d) | - |
| P12-32 | valid | yes | yes | compile_facts passes. SF.check says "a question part must name its question". In v5_standin that is a problem and exit 1. The files are still written. | run (R10 nested_check) + read (fact_file.py:124-125) | - |
| P12-33 | valid | yes | yes (hit, by the rule at the top) | The pending reply is not in the window, and a "yes" must quote an agent message in it. Retail 2c K2, v5_e2e airline K1 and v5_e2e retail K1 all ask about the reply. No real judge has run, so no saved file records the over-block. | run (R12 respond.py: real window code, scripted answers) + read of the questions.json files | - |
| P12-34 | valid | yes | not a live path | Stand-in gives "no" for a saved False. Under a literal `not ask_first_yes` the fact becomes True. That part shape is hand-built in the snippet; SF.check refuses it today (P12-32). It becomes live if W1-J lets such parts through. With the twin shape the stand-in value passes straight through, so no flip. | run (R12 neg.py 6) + read | - |
| P12-35 | valid | yes | yes | parse_response accepts any JSON object. `{"code_items": 5}` raises TypeError in strip_runner_keys, outside the try. Run 1's rules.json (4 rules) and "complete" summary stay. v5_standin returns on PENDING before it rewrites summary.json; compiled/ stays (read only). | run (R06 t1) + read | - |
| P12-36 | valid | yes | yes | `"failed": stub_fail` only (line 107). The exit is 1 when `problems` is not empty (line 111). | read | - |
| P12-37 | valid | weak: a count mismatch more than a bug | yes | `rule_drops` is extended only when the chunk is kept (stage1.py:622). `summary["drops"]` counts every drop. The lost chunk still shows in lost_sentences and status. | read | - |
| P12-38 | valid | yes | yes (hit, by the rule at the top) | Line 98 reads only `rule_set["rules"]` sentences. An exception's sentence is not there. On the saved v5_e2e airline rule set the formula lists S42, which the dispositions mark "exception". No saved summary records it: v5_e2e has no stand-in summary, and run 2c has 0 exception rules. | run (scan of the 4 rule sets; R14 s1 read, same formula) + read | - |
| P12-39 | valid | yes | yes (new domain) | A type list raises "unhashable type: 'list'". Nested lists give `grid[][]`. | run (R08 s2) | - |
| P12-40 | valid | yes | yes | `_numbers` refuses a generator: type_error on every check. The build accepts it. | run (R01 probe1) | - |
| P12-41 | valid | yes | too low: a huge int argument from the agent reaches it too. Still closed | `arith` catches overflow only for `**`. `/` on a huge int raises OverflowError out of evaluate. `str()` of a 5000-digit int raises ValueError. | run (R01 probe1, probe3) | - |
| P12-42 | valid | weak: a constraint on the P12-20 fix, not a fault today | not a live path | `rule_decided` skips rows whose action is not the name passed (fact_pass.py:215). With the real name every row is skipped, so the rule counts as decided. | read | - |
| P12-43 | valid | no: deliberate exact compare, over-block only. Not a bug | yes | `a.refers_to != t_type` is an exact compare (stage0.py:384). A near name gives unknown effect. | run (R07 probe P5) + read | - |
| P12-44 | valid | yes | yes (new domain) | Call-arg items are added before the target_id item (stage0.py:446-450). `add` renames the second one `__target_2`. | read | - |
| P12-45 | valid | yes | not a live path (manual `--o0`) | The cycle graph uses the stored derived_from (ontology.py:1000). The stored list is not compared with the expression (line 1030). | read | - |
| P12-46 | valid | yes | not a live path (validate_draft stops S99 from a model) | The sentence check loops over `final`, the non-exception rules (stage2_rules.py:137-142). | read | - |
| P12-47 | valid | yes | yes | "no" is in the abbreviation set. "The answer is no. Cancel only with consent." stays one sentence. | run (own split_policy call) | - |
| P12-48 | valid | yes | yes (needs 209+ items) | 21/209 rounds to 10.0, and `10.0 > 10.0` is False. `x > nan` is always False. | read | - |
| P12-49 | valid | yes | yes | Stage 1 rule ids (exceptions included) over the compiled rule count. Shown only. | read | - |
| P12-50 | valid | yes | yes | `next(iter({}.values()))` raises StopIteration when there is no domain and no question (stage2_facts.py:447). | read | - |
| P12-51 | valid | yes | yes | `status not in (None, "completed")` lets None through (stage1.py:266). | read | - |
| P12-52 | valid | yes | yes | 152 lines joined by "\r" give [] from `check`. The same source with "\n" is refused. | run (R03 t4) | - |
| P12-53 | valid | yes | yes | Every window text starts with "user: " or "agent: ". The quote "user" is a substring. | run (R12 neg.py 5) | - |
| P12-54 | valid | yes | n/a | Both FU9 tests call `_rule_atom` and the aspm by hand. | read | - |
| P12-55 | valid | yes | n/a | Skips go to `_LOG.info` only. summary.json has no skip count. | read | - |
| P12-56 | valid | yes | n/a | P12-4 passes the suite today, so no test runs prune to the end on that case. | run (R05 s1) + note | - |
| P12-57 | valid | yes | n/a | The fixture has one list of objects (`cards[].card_id`). grep finds no nested_in type in it. The P12-7 and P12-8 shapes pass today. | grep + run (my fields.py) | - |
| P12-58 | valid | yes | n/a | The test passes `nonexistent=blocking` by hand (test_formula_b1.py:160-165). | read | - |
| P12-59 | valid | yes | n/a | The "nested" test uses `oh(args.get('z', None)) and True`: no nested data. | read | - |
| P12-60 | valid | yes | n/a | The rejection tests use `x.<attr>` only. No match, attribute write or NaN case. | read + grep | - |
| P12-61 | valid | yes | n/a | Both tests start from a fresh folder (`self.go()` on a new dir, `TemporaryDirectory`). The "delete the unlink loop" mutation was not rerun. | read | - |
| P12-62 | valid | yes | n/a | Tests build RealBackend only to see `__init__` refuse. No call of `complete`. | grep | - |
| P12-63 | valid | yes | n/a | P12-12, P12-13 and P12-24 pass today, so no test covers them. | note + run (R07 probe) | - |
| P12-64 | valid | yes | n/a | `info()` sets `"required": list(props)` (test_extract_stage0.py:15-17). | read | - |
| P12-65 | valid | yes | n/a | M1 and M7: 35 tests run, 0 fail. M2 as control: 1 fails. | run (R09 s2_mutants, in memory) | - |
| P12-66 | valid | yes | n/a | `unittest.main()` is at line 336-337. Four classes follow it. The count of 9 tests is not checked. | read | - |
| P12-67 | valid | yes | n/a | The int-id case evaluates with an empty row set (`self._eval(o, facts, "vip_member", {}, args)`). UnboundStub uses blocking value True only. | read | - |
| P12-68 | valid | yes | n/a | The test strips `^\d+[.)]\s+` from each line before it looks for the text. | read | - |
| P12-69 | valid | yes | n/a | The test writes facts.json only. Which path blocks was not traced by me: this verdict rests on the R12 note (fu12.py, not rerun: it goes through `_step`). | read (test) + note | - |
| P12-70 | valid | yes | n/a | The test replaces `hook.ask` with a lambda. No test uses a real Questions hook with an empty quote. | read | - |
| P12-71 | valid | yes | n/a | The test mocks `load_data_fresh` with ImportError and ModuleNotFoundError(name="numpy_x") only. | read | - |
| P12-72 | partly valid | yes | n/a | Stub-limit tests exist: `test_stub_rate_under_limit_is_reported` and `test_forced_stub_over_limit_exits_5_and_keeps_files`. What is missing is a case at the limit (R14 F8 says this; the merged row does not). The other three gaps and the pinned `code == 0` hold. | read | - |
| P12-73 | valid | yes | n/a | The operator tuple and "and unary minus" are literal text in generate() (language_spec.py:232, 236). | read | - |
| P12-74 | valid | yes | n/a | P12-76 shows one such prose claim that the engine does not keep. | read + run | - |
| P12-75 | valid | yes | yes | Neither runner passes `warnings=` (v5_standin.py:53, v5_smoke.py:83). `stubs` comes from Stage 1 only. | read | - |
| P12-76 | valid | no: mismatch. It fails open only when numbers are stored as text | no: new domain. In the airline and retail O every amount, price and count is integer or number, in types and in tool args. The only digit texts are zip, last_four and flight_number | `'1000' <= '90'` gives True. `sum([True, 1]) == 2` gives True. The prompt says a non-number fails closed and a bool is not a number. | run (own check) + scan of O types and args | prompt |
| P12-77 | valid | yes | yes | `date('2024-05-15') == date('2024-05-15 15:00:00')` is False. The airline policy says "The current time is 2024-05-15 15:00:00 EST". | run (own check) | prompt |
| P12-78 | partly valid | no: mismatch (a prompt gap; the drop is listed and is the user's D2 rule) | yes | "Never says" is too strong. stage1.md:41 says it for call_arg and target_id items, also through derived items. Line 261 says "each rule's arguments belong to its own action". Only a raw `args['k']` inside a reused item is not spelled out. | read | prompt |
| P12-79 | valid | yes | n/a | expr.py:9-11 still says a None in `== != in` is a TypeError. The run shows `oh(..) == False` with None gives False, how "combine". | read + run (R01 probe2, R02 claims) | - |
| P12-80 | valid | yes | yes | Typo + bad arg: stub and r1, r5 dropped. Typo only: stub, rules kept. | run (R05 s4) | - |
| P12-81 | valid | yes | yes | `as_write` strips and lower-cases (tagger.py:61). "write" passes line 123 with no log line. | read | - |
| P12-82 | valid | yes | yes | `entry()` uses `.get`. Extra keys are ignored and missing keys become None. | run (R07 probe P9) + read | - |
| P12-83 | valid | yes | yes (low) | The phrase is gone, and "update" now needs "a row that already exists". One wording fix: the phrase was on the old "write" line, not the read line (git diff a3e01fb..HEAD). Line 20 still pushes away from "read". | read (diff) | - |
| P12-84 | valid | yes | n/a | plan.tex not read by me. This verdict rests on the R09 note. | note | - |
| P12-85 | valid | yes | n/a | The `missing` text says "A nonexistent object: the part is false" (stage2_facts.py:622-623). set_if_nonexistent gives the blocking side. | read | - |
| P12-86 | valid | yes | n/a | The docstring lines 11, 14, 16 say "original". The code uses `orig.values()`, the atoms. | read | - |
| P12-87 | valid | yes | yes (new policy text) | "# of bags allowed is 2" becomes the chunk title and gets no sentence id. | run (own split_policy call) | - |
| P12-88 | valid | yes | not a live path | run.py:257 calls `make_answers_hook(sandbox, p["questions_store"], ...)` with no `doc=`. That the default doc is v4's file rests on the R12 note. | read (partial) + note | - |
| P12-89 | valid | yes | yes (new domain) | `e.name.startswith(f"tau_bench.envs.{domain}")` is a prefix match. Any FileNotFoundError under envs/<domain>/ counts (arms.py:86-96). | read | - |
| P12-90 | valid | yes | yes | `o0, _log = stage0.build_domain(...)` and `_log` is never used (v5_standin.py:71). | read | - |
| P12-91 | valid | yes | yes | Two of four checked. stage1.md:121 still says derived_from lists "exactly" the names, though code computes it. The label "generator expression inside a call" is wrong: a bare `(x for x in args)` validates. The loop-variable and DISCOURAGED claims rest on the R02 note. | read + run (R02 claims) + note | - |
| P12-92 | valid | yes | n/a | ontology.py:312 names `args_problems`. grep finds no such function. | read + grep | - |

## Notes for phase 2

1. **Zero invalid.** I looked hardest at the rows most likely to be wrong: P12-13, P12-14, P12-21, P12-37, P12-42, P12-78. Each mechanism is in the code. Three have a wrong sub-claim.
2. **"Hit".** P12-33 and P12-38 are both hit by the review's meaning: the shape is in the saved outputs and needs no new extraction answer. Neither wrong effect is recorded in a saved file. No real judge has run (P12-33). No stand-in summary exists for v5_e2e (P12-38). If the council wants "hit" to mean "seen in a saved run", both rows become "reachable" and no row is hit.
3. **Hand-built shapes.** R12 neg.py cases 1, 2 and 6 use a `not ask_first_yes` part written by hand. The pipeline does not make that part today (SF.check refuses it, P12-32). P12-1 still holds through the twin shape (case 7). P12-34 is not live until W1-J lands, and W1-K item 3 should be tested on the shape W1-J makes.
4. **P12-15.** The review's "might be hit (retail K3)" is settled: it is not.
5. **Type rule.** The review's own type rule makes P12-76 and P12-78 fail-open. I say mismatch for both. If the council keeps the review's rule, the fail-open count stays 31. With my types it is 28 (P12-28, P12-76, P12-78 leave).

## Fix lives in: counts and reasons

Counts over the 31 review fail-open rows: prompt 6 (P12-1, 11, 16, 76, 77, 78), both 5 (P12-7, 8, 9, 10, 17), code 20.
- **Prompt, the model's wording opens the hole:** P12-1 (word the question so that "yes" allows), P12-16 (do not catch errors in a helper; a raised error already blocks).
- **Prompt, our own prompt text is wrong or silent:** P12-11 (the tagger prompt asks for the type of the argument, not of the changed row), P12-76 (text compare and bool claims), P12-77 (`date()` is midnight, `today` has a clock time), P12-78 (raw `args['k']` in a reused item).
- **Both:** P12-7, P12-8, P12-9 (a direct read `x['k']` raises on a wrong key and blocks; `.get` hides it. The static check also has gaps), P12-10 (name rule for `events()` in the prompt; no build check on the name), P12-17 (every helper path returns True or False; the evaluator lets a None through `not`).
- **Code:** the rest. P12-6 is code because the prompt already asks for this (stage1.md line 133) and the code still accepts it. P12-18 is code because a NaN argument from the agent gives the same result whatever the model wrote.
- A prompt line alone leaves a "prompt" row reachable: nothing forces the model to follow it. Whether a check should back each line is for the council and the user.

## Findings the review missed (seen while checking; I did not hunt)

1. Stage 2 already stops one case of P12-21. With `getMemberInfo` listed before `get_member_info`, both tools get the atom `get_member_info`, and compile_rules raises "two tools share an original name". That is closed, but the error text points at the wrong cause. W1-I removes the case.
2. v5_e2e retail K1 (`agent_message_grounded`) has the same shape as P12-33. The row names only retail 2c K2 and v5_e2e airline K1.
3. P12-41 reach: `args['a'] / 3` with a very large int from the agent raises the same OverflowError. JSON allows such an int. So this is not only a constant in a model-written expression.
