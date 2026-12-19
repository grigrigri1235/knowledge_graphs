# p12 review (session 3, 2026-12-18): merge and triage
Code reviewed: a3e01fb..179957e on branch v5-extract. 15 reviewers (Opus, read-only). Notes: `review/p12/R01.md` .. `R15.md`. Brief: `briefs/review_p12_common.md`.
109 reviewer findings merge into 92 distinct rows.
Source ids are `R<nn>-<k>`. R01, R04, R12 and R14 number their findings F1, F2 ...; here they are written R01-1, R01-2 ...

Reach, used in the table:
- **hit**: it happens with the saved stand-in answers and the compiled outputs (run 2c, v5_e2e).
- **reachable**: it can happen on airline or retail with a new model answer. The shape is there today.
- **latent**: it needs a new domain (tool names, argument schemas, tool outputs) or bad hand-made data.

Counts: fail-open 31 (hit 0, reachable 22, latent 9), bug 25, weak-test 21, mismatch 15.
Type rule: a row is fail-open when it names a path that lets a step through that a rule meant to block, even if a model must first write a certain item. So P12-16 (R03 said mismatch) and P12-76 to P12-78 (R02 said "mismatch, fail-open risk") are typed fail-open. Their ids keep their place in the numbering.
Hit today: 2 rows, both not fail-open: P12-33 (over-block) and P12-38 (a count).
No fail-open is hit today. P12-15 might be (retail K3); nobody checked.

Two contradictions between notes, settled by reading the code:
1. R15's "checked and fine" says `tracker._rule_atom` maps a camelCase call name before `aspm.circuit`. That line (`guard/tracker.py:451-453`) runs only when `circuit is None`. The vendor `TGR._actions` (`runtime.py:79-81`) tests the real call name first and passes a circuit. So the mapping is dead on the live path. R11-1 and R13-1 stand (both confirmed through the vendor `_step`).
2. R12's "checked and fine" says an unclear answer with on_unclear "block" still blocks, because NOT sits only on the skip part. `fact_eval.py:826-828` sets a soft question part to the fact's blocking value and ignores the NOT in the combine. When the skip part is itself a question part, NOT flips that value. So R12's claim holds for a plain question part only. R15-1 stands (P12-6).

## 1. Merged findings
Order: fail-open reachable, fail-open latent, bug, weak-test, mismatch. Most severe first inside each group. P12-76 to P12-78 sit after P12-19, out of numeric order.
Paths are under `predicate_correctness/tracker/extract/` unless they start with another folder.

| id | type | where | scenario | reach | conf. | sources |
|---|---|---|---|---|---|---|
| P12-1 | fail-open | runtime_v5.py:212-218, 149-156, 172-174; window.py:256-260, 278-279; stage2_facts.py:718-740 | Rule `send_credit IMPLIES NOT user_refused`: "no" now allows. An empty window answers "no" with no call, a refusal before the floor is cut off, and an unquoted "no" is accepted. Each one allows. | reachable (0 of 22 sites today have "no" as the allowing answer) | high (mechanism), medium (reach) | R09-1 + R10-3 + R12-1 |
| P12-2 | fail-open | backends.py:63-65; stage1.py:270-273, 587-590; scripts/v5_standin.py:85, 107, 111 | C2.answer.json is empty, or the model refuses. The chunk is dropped, status "incomplete", 0 rules, exit 0. The guard loads the folder and blocks nothing. | reachable (any run) | high (stand-in), medium (real) | R06-2 + R14-1 |
| P12-3 | fail-open | guard/tracker.py:450; vendor repro_online/guards.py:21; ontology.py:54 | The respond step carries `content`. O and the D2 check use `text`. `'secret' not in args.get('text', '')` allows every reply. `args['text']` blocks every reply. | reachable (0 such reads in run 2c compiled facts) | high | R13-2 |
| P12-4 | fail-open | stage1.py:488; draft.py:207-230, 727-733; ontology.py:988 | A question item cites S42 of another chunk. Round 1 stubs it. Round 2 drops it, since the sentence fault is still there. Round 3 drops the rule that needs the member's agreement. | reachable | high | R05-1 |
| P12-5 | fail-open | draft.py:635-683; stage1.py:362-373 | C2 clears item q's bad skip, because skip_value true allows for C2's rule. C4 adds `renew_loan IMPLIES (NOT q OR z)`, where that skip should force a block. The judge is asked, and "no" allows. | reachable | high (mechanism), low (frequency) | R05-3 + R10-1 + R15-2 |
| P12-6 | fail-open | stage2_facts.py:590-592; facts/fact_eval.py:826-828, 1012-1013 | q1's skip is question q2, skip_value false, so the combine is "NOT a AND b". K2 is unclear, so part a takes the blocking value, and NOT flips it. The fact then follows K1, or allows. | reachable (the prompt discourages it, O.validate accepts it) | high | R15-1 |
| P12-7 | fail-open | ontology.py:693, 695-702 | `db('flight', F)['dates'].get('status') != 'cancelled'` (date level forgotten) or `db('product', P)['variants'].get('available')` passes with no problem and no skip. The item is always True. | reachable (airline flight.dates; variants and payment_methods in both) | high (gap), medium (frequency) | R04-1 + R04-2 |
| P12-8 | fail-open | ontology.py:717-718, 724, 736; language_spec.py:248-252 | `any(u.get('membrship') != 'vip' for u in [db('user', U)])`, or a `.get` on a code item that holds a row, is only skipped (INFO log). The item is True for every user. | reachable | high | R02-1 + R04-4 |
| P12-9 | fail-open | ontology.py:280-296, 704-713 | `any(x.get('qtty', 0) > 2 for x in args['lines'])`: D2 checks only `lines`. The typo is checked by nothing. The item is always False. | reachable, likely (airline has list-of-object arguments; not checked) | high (gap), low (frequency) | R04-10 |
| P12-10 | fail-open | facts/expr.py visit_call; ontology._check_expr; language_spec.py:40, 114; stage2_facts.py:216 | `len(events(tool='issue_refnd', ok=True)) == 0`: a typo or a safe name gives [] and the item is always True. A second refund goes through. | reachable | high (unchecked), medium (safe vs real name) | R02-2 |
| P12-11 | fail-open | prompts/tagger.md:13; tagger.py:31-34; stage0.py:384 | The prompt asks for the type of the argument, so a parent id and its type always agree. `add_note(member_id)` tagged "update member" passes the check. | reachable | medium | R07-1 |
| P12-12 | fail-open | tagger.py:106-112 | Rows `edit_note update member_id member` and `edit_note update note_id note`: the first wins. The log calls it a harmless duplicate. | reachable (stand-in answers get no schema check) | high | R07-2 |
| P12-13 | fail-open | tagger.py:90 | A row with "tag" twice ("update", then "read"), or "tools" twice: the last one wins, so a write tool becomes read. | reachable (stand-in path), low likelihood | high | R07-3 |
| P12-14 | fail-open | backends.py:48-64 | The stand-in reads request v1. A rerun rewrites it to v2. The answer made from v1 is accepted for v2, status complete, and a restriction is lost. | reachable (a rerun while a stand-in works) | high (mechanism), medium (frequency) | R06-1 |
| P12-15 | fail-open | runtime_v5.py:178-185, 223-235 | on_unclear "allow": call 1 says "no", call 2 says "unclear". The result is the allow value. | reachable (retail K3 is an allow question; whether it gets a wide window: not checked) | high | R12-8 |
| P12-16 | fail-open | helpers.py:20-24, 49-53; language_spec.py:206-207 | `try: ... except Exception: return 0` with input "not a date": `h(...) > 24` is False and the call goes through. The prompt says a helper error blocks. | reachable (0 of 7 saved helpers use try) | medium | R03-4 (R03 typed it mismatch) |
| P12-17 | fail-open | facts/fact_eval.py:715-724, 794 | An O helper returns None. `not oh(x)` is True, and so are wrapped forms under and/or, `if` filters and any/all. Only a bare `oh(x)` is caught. | reachable (needs a helper with a missing return) | high (mechanism), medium (reach) | R01-1 |
| P12-18 | fail-open | facts/expr.py:286-345; helpers.py:229-248 | A helper parses the argument "NaN". `h(...) > 24` and `h(...) <= 24` are both False, so the result depends on the operator, not on the blocking side. | reachable (agent-written text arguments) | high (mechanism), low-medium (reach) | R01-3 + R03-2 |
| P12-19 | fail-open | draft.py:640-654 | Item says_staff (bad skip, skip_value false) is the test of an exception subtype and is also used as `NOT says_staff`. Only {True} is seen, so the skip is cleared, and the exception can turn on. | reachable, narrow | high (mechanism), low (frequency) | R05-2 |
| P12-76 | fail-open | language_spec.py:232, 254-255 | The prompt says `<` on a non-number fails closed. `'1000' <= '90'` is True. A bool counts as a number in sum. | reachable (amounts stored as text) | high | R02-3 |
| P12-77 | fail-open | language_spec.py:41, 53 | `date('2024-05-15')` is midnight and `today` is 15:00. So `date(f['date']) == today` is always False, and "departs today" never blocks. | reachable (airline) | high (behaviour), medium (frequency) | R02-4 |
| P12-78 | fail-open | language_spec.py:52; prompts/stage1.md:28, 41, 261 | The prompt never says an item that reads `args['k']` may serve only actions with argument k. Reuse leads to a dropped rule (D2). | reachable | medium-high | R02-5 |
| P12-20 | fail-open | stage2_rules.py:132, 188-190; guard/tracker.py:451-453; vendor method_tgr/runtime.py:79-81 | Tool `renewLoan` gets the atom `renew_loan`. The vendor `_actions` tests the real name, finds no rule and allows: "no rules for this action". | latent (airline and retail names are snake_case) | high | R11-1 + R13-1 |
| P12-21 | fail-open | stage0.py:409-422; ontology.py:213-216; window._tool | `getMemberInfo` (read) and `get_member_info` (update): the real `get_member_info` call resolves to the read tool. Floor None, and the old "yes" counts again. Same for `date` and `date_tool`. | latent | high (mechanism), low (likelihood) | R04-6 + R08-2 |
| P12-22 | fail-open | stage0.py:376-389; window.py:138-145, 230-231, 262-275 | `update_email(member_id?)` is called twice with no member_id (or with 7731.0, None or ""). No key and no floor, so the first "yes" covers both calls. | latent (all 11 update target args on airline and retail are required) | high (mechanism) | R08-1 + R09-3 |
| P12-23 | fail-open | window.py:222-223; message_view.py:79-81, 242 | A write whose output is a dict or None counts as failed, so it never sets the floor. One "yes" covers two calls. | latent (τ-bench outputs are text) | high (mechanism), low (reach) | R09-2 |
| P12-24 | fail-open | stage0.py:305-317, 380 | `note_ids: anyOf[array, null]` has no "[]" in its path, so an update on it passes the "not a list" check. | latent | medium | R07-4 |
| P12-25 | fail-open | runtime_v5.py:152 | quote_speaker "customer", "" or missing widens to "either". The agent's own "Shall I go ahead" counts as the user's yes. | latent (bad data only) | high | R12-2 |
| P12-26 | fail-open | facts/fact_eval.py:720 | `ot([db('order', 'zz')])`: a None inside a list argument still runs the scoped helper. | latent (no real call site) | high (mechanism), low (reach) | R01-5 |
| P12-27 | fail-open | splitter.py:16, 78-81 | "may refund at most\n50. The agent must ask first." loses "50". The cap is in no sentence. | latent (0 such lines in the two policies) | medium | R11-3 |
| P12-28 | fail-open | stage1.py:197-203 | `FakeBackend("<typo>")` answers "no rule" for every chunk: status complete, 0 rules, no warning. | latent (test and smoke backend; the guard reads another folder) | high | R06-6 |
| P12-29 | bug | helpers.py:68-82, 99-109, 165-169 | A `match` pattern names attributes as plain text, so no attribute rule sees them. A helper returns the text of os.environ, which lands in logs. | reachable (needs such a model helper) | high | R03-1 |
| P12-30 | bug | helpers.py:165-169, 187-190 | `math.pi = 0` or `datetime.datetime = datetime.date` passes the check. It changes the shared module for the whole process, v4 arms included. | reachable | high | R03-3 |
| P12-31 | bug | helpers.py:87-96, 145-147 | `from datetime import sys as s` passes the check. On Python 3.12 the load fails (closed). On 3.8-3.11 it likely gives the real sys. | latent (Python version) | medium | R03-7 |
| P12-32 | bug | stage2_facts.py:579-590; facts/fact_file.py:124-125 | Code item `needs_ok = user_approved_fare_increase and fare_goes_up`: the part has no `question`. SF.check fails and the whole domain stops (closed). | reachable | high | R10-2 |
| P12-33 | bug | runtime_v5.py:93-101, 151-156 | A "yes" that quotes the pending reply fails the quote check. A question about the reply can pass only by quoting an older message (over-block). | hit (retail run 2c K2, v5_e2e airline K1; the fake backend hides it) | high (mechanism), medium (frequency) | R12-4 |
| P12-34 | bug | runtime_v5.py:143-150, 175-176; questions/questions.py:292-297 | Offline stand-in on `not ask_first_yes(...)`: a saved "block" becomes an allow. | latent (offline variants only; no negated site today) | high | R12-3 |
| P12-35 | bug | draft.py:244; stage1.py:560-584, 594; scripts/v5_standin.py:67-84, 126-128 | `{"code_items": 5}` crashes strip_runner_keys and skips finish(). A rerun that stops at PENDING or STALE keeps the old summary.json (failed false, 3 rules), compiled/ and per-chunk drafts. | reachable | high | R06-3 + R06-5 + R14-2 |
| P12-36 | bug | scripts/v5_standin.py:107, 111 | Exit 1 with 2 validator problems, but summary.json says `failed: false`. | reachable | high | R14-3 |
| P12-37 | bug | stage1.py:609, 622; scripts/v5_standin.py:104-105 | Prune drops C4.r2, then chunk C4 is lost. drops.rule is 1 and dropped_rules is []. A gate that reads only dropped_rules passes. | reachable | medium-high | R14-5 |
| P12-38 | bug | scripts/v5_standin.py:98 | A sentence cited only by an exception rule (S42 in v5_e2e airline) is listed as uncited. | hit (v5_e2e airline) | high | R14-4 |
| P12-39 | bug | stage0.py:305-317 | `"type": ["string", "null"]` raises TypeError. A list of lists gives `grid[][]` and O.validate fails. Stage 0 stops (closed). | latent | high | R07-5 + R08-3 |
| P12-40 | bug | facts/expr.py:326-333 | `min(r['price'] for r in rows)` passes the build but gives type_error on every check. Every rule that uses it blocks, and it does not count as a stub. | reachable (the prompt allows generators) | high | R01-2 |
| P12-41 | bug | facts/expr.py:296-306; facts/fact_eval.py:780-796 | `10 ** 400 / 3`, or a 5000-digit int as a part result, raises out of evaluate(). The guard's catch-all blocks. The docstrings say "never a raise". | latent | high | R01-4 |
| P12-42 | bug | guard/tracker.py:255, 485; facts/fact_pass.py:215 | Once P12-20 is fixed at `_actions` only, `rule_decided` gets the real name, finds no row and skips every question fact (over-block). | latent (follows P12-20) | medium | R13-4 |
| P12-43 | bug | stage0.py:384, 391 | The tagger says "loan" or "Order" for type `book_loan` or `order`. The exact compare fails, so the effect is unknown (over-block). | reachable | high | R08-5 (R08 typed it weak-test) |
| P12-44 | bug | stage0.py:446-450 | `cancel_order(order_id, target)`: the call arg takes the name `cancel_order__target`, and the target id becomes `cancel_order__target_2`. The prompt names `<tool>__target`. | latent | medium | R08-7 |
| P12-45 | bug | ontology.py:1000, 1030; draft._reach | Code items `ca = cb` and `cb = ca` with `derived_from: []` pass validate, so no cycle is found. A D1-era O passed with `--o0` is trusted. | latent (manual path only) | high (behaviour), low (impact) | R04-5 |
| P12-46 | bug | stage2_rules.py:137-142 | Exception C2.r5 cites S99, which does not exist. No error, and the citation is lost. | latent | high | R11-6 |
| P12-47 | bug | splitter.py:18-21, 95-97 | "The answer is no. Cancel only with consent." stays one sentence. A rule built from one half marks the other half as covered. | reachable | medium | R11-5 |
| P12-48 | bug | scripts/v5_standin.py:94, 96 | 21 stubs of 209 items (10.05%) shows 10.0 and passes a 10% limit. `--max-stub-rate nan` turns the gate off. | latent (needs 209+ items) | high | R14-7 |
| P12-49 | bug | scripts/v5_standin.py:93, 95 | rules_reaching_stub counts Stage 1 ids (exceptions included) over compiled rules. It can go above 100%. | latent | medium | R14-6 |
| P12-50 | bug | stage2_facts.py:447 | refresh_questions with no domain and no questions raises StopIteration (closed). | latent | high | R10-7 |
| P12-51 | bug | stage1.py:266-267 | A response with no status skips the cut-off check. | latent (the current SDK sets status) | low | R06-8 |
| P12-52 | bug | helpers.py:118 | 152 lines joined by "\r" pass the 80-line limit. The 4000-character and 600-node limits still hold. | latent | high | R03-6 |
| P12-53 | bug | runtime_v5.py:58-59, 154 | A "yes" whose quote is just "user" passes, since every user message holds "user: ". | reachable | high | R12-7 |
| P12-54 | weak-test | tests/test_arm_v5.py:225, 234; tests/test_extract_stage2_rules.py:99 | The FU9 tests call `_rule_atom` and `aspm.circuit` by hand and never `_step`. P12-20 passes them. | n/a | high | R11-2 + R13-3 |
| P12-55 | weak-test | ontology.py:626-628 | Field-check skips go to an INFO log that no run prints or counts. summary.json has no skip count. | n/a | high | R04-3 |
| P12-56 | weak-test | tests/test_extract_draft.py:466-515, 698-760 | Stub and skip tests stop after one validate_draft, so P12-4 passes. Args reads in a question skip or a subtype test have no test. | n/a | high | R04-7 + R05-4 |
| P12-57 | weak-test | tests/test_extract_ontology.py:898-956 | The FieldCheck fixture has no free-key map with typed elements, no nested_in type and no code item that holds a row. | n/a | high | R04-8 |
| P12-58 | weak-test | tests/test_formula_b1.py:160-172 | The None-into-helper test sets if_nonexistent by hand. Nothing ties it to set_if_nonexistent. | n/a | high | R01-6 |
| P12-59 | weak-test | tests/test_formula_b1.py:167, 179 | The "nested" test has no nested data. The v4-helper test runs with no scope. P12-17, P12-18, P12-40 and P12-41 have no test. | n/a | high | R01-7 |
| P12-60 | weak-test | tests/test_extract_helpers.py:37-46 | Rejection tests use only `x.attr`. No match pattern, attribute write, NaN or swallowed error. | n/a | high | R03-5 |
| P12-61 | weak-test | tests/test_extract_backends.py:104-110; tests/test_extract_stage1.py:190-199 | The R2-4 tests check a fresh folder. Deleting the unlink loop still passes. | n/a | high | R06-4 |
| P12-62 | weak-test | stage1.py:242-273 | RealBackend.complete has no test: status, empty text, budget pre-check. | n/a | high | R06-7 |
| P12-63 | weak-test | tests/test_extract_tagger.py:114-156; tests/test_extract_stage0.py:378-383 | No test for P12-12, P12-13 or P12-24. Most tagger tests use the old "write" tag. | n/a | high | R07-6 |
| P12-64 | weak-test | tests/test_extract_stage0.py:15-17 | The `info()` helper makes every argument required, so no test can see P12-22. No nullable or list-of-list fixture. | n/a | high | R08-4 |
| P12-65 | weak-test | tests/test_extract_window.py:278-283, 385-391 | Mutant M1 (a failed create sets the floor) and M7 (any write tool sets it) fail 0 of 35 tests. | n/a | high | R09-4 |
| P12-66 | weak-test | tests/test_extract_stage2_facts.py:333-334 | `unittest.main()` sits before the last 4 classes. Run as a script, 9 F4 tests do not run. `-m unittest` runs them. | n/a | high | R10-5 |
| P12-67 | weak-test | tests/test_extract_stage2_facts.py:352-358, 376-390, 453-465 | The "int id" case runs on an empty stub. No evaluated "a OR b" skip case. UnboundStub tests only blocking value True. | n/a | high | R10-6 |
| P12-68 | weak-test | tests/test_extract_splitter.py:36-38 | The coverage check strips the same marker the splitter strips, so P12-27 passes. | n/a | high | R11-4 |
| P12-69 | weak-test | tests/test_arm_v5.py:308-320 | The FU12 test blocks through missing_field (empty questions file), not the MissingInput path it names. | n/a | high | R12-5 |
| P12-70 | weak-test | tests/test_extract_runtime_v5.py:244-256 | The stand-in skip test fakes the hook. No test that a real Questions hook with an empty quote stays quote_failed. | n/a | high | R12-6 |
| P12-71 | weak-test | tests/test_arm_v5.py (test_offline_source_label_and_broken_package) | No FileNotFoundError inside a real package folder. No `tau_bench.envs.<domain>.x` case. | n/a | high | R13-6 |
| P12-72 | weak-test | tests/test_v5_standin.py | No lost-chunk, exit-1, rerun-to-PENDING or stub-limit test. test_forced_drop pins exit 0. | n/a | high | R14-8 |
| P12-73 | weak-test | language_spec.py:170, 232, 236; tests/test_language_spec.py | The drift test pins file equal to generator. The Not-allowed operator line and "unary minus" are literal text. NODE_SAMPLES has one sample per label. | n/a | high | R02-6 |
| P12-74 | weak-test | language_spec.py:205-208, 243-255; tests/test_language_spec.py:136-152 | The fail-closed prose (division by zero, non-bool result, None into a helper ...) is not pinned to the engine. | n/a | high | R02-7 |
| P12-75 | mismatch | scripts/v5_standin.py:53, 90; scripts/v5_smoke.py:83; stage2_facts.py:655-665 | No runner passes `warnings=`. Stage 2 stubs are only logged and are not in the stub rate. A respond rule stubbed here blocks every reply. | reachable (0 such stubs today) | high | R15-3 |
| P12-79 | mismatch | facts/expr.py:9-11, 18, 21, 24; facts/fact_eval.py:54-55 | Docstrings still say a None in `== != in` blocks. B5 reverted that. | n/a | high | R01-8 |
| P12-80 | mismatch | draft.py:509-524, 883-887 | In one round a field typo stubs the item and a bad arg drops the rule. With the typo alone the rule stays. The result depends on round order. | reachable | high (behaviour), low (impact) | R05-5 |
| P12-81 | mismatch | tagger.py:23, 58-63, 123; stage0.py:470, 475 | `as_write` strips and lower-cases, so " READ " through `tags=` counts as read. H1 says only the exact "read". A model "write" is not logged. | latent (make_tagger is exact) | high | R07-8 + R08-6 |
| P12-82 | mismatch | tagger.py:99-114 | Extra keys are ignored and missing required keys are accepted, against SCHEMA. | reachable | high | R07-7 |
| P12-83 | mismatch | prompts/tagger.md:6 | The read line lost "in this system or outside it". A send-email tool is no longer clearly a change. | reachable | low | R07-9 |
| P12-84 | mismatch | plan.tex section 6, items 1 and 4 | plan.tex leaves out agreed3 B (a user message that names the id) and the create and unknown-effect floors. | n/a | high | R09-5 |
| P12-85 | mismatch | stage2_facts.py:622-623 | Each fact's `missing` text says a nonexistent object makes the part false. Since F4 it takes the blocking side. | n/a | high | R10-4 |
| P12-86 | mismatch | stage2_rules.py:11, 14, 16 | The docstring says actions are original tool names. Since R2-7 they are atoms. | n/a | high | R11-7 |
| P12-87 | mismatch | splitter.py:15, 113-116, 129 | In "#" mode, "# of bags allowed is 2" becomes a chunk title and cannot be cited. | latent | low | R11-8 |
| P12-88 | mismatch | runner/run.py:251, 257 | The runner builds the v5 hook from v4's questions file. | latent (the live v5 path is not used) | high | R12-9 |
| P12-89 | mismatch | guard/arms.py:86-96 | Any FileNotFoundError under envs/<domain>/, or a prefix match ("air"), counts as "no env package". A broken package gives empty_db (closed). | latent | high | R13-5 |
| P12-90 | mismatch | scripts/v5_standin.py:71 | The Stage 0 log (tagger fallbacks, skipped foreign keys) is thrown away. | reachable | high | R14-9 |
| P12-91 | mismatch | prompts/stage1.md:121, 261; language_spec.py:68, 100 | Stale or loose prompt lines: derived_from "exactly", the generator label, no loop-variable rule, a DISCOURAGED example that does block. | reachable (over-block or wasted model effort) | high | R02-8 |
| P12-92 | mismatch | ontology.py:312 | The docstring names `args_problems`, which does not exist. | n/a | high | R04-9 |

## 2. Who decides
**Pipeline matters (the user decides):** P12-1 (Q1), the exit-code half of P12-2 (Q2), the respond part of P12-75 (Q2), P12-16 (Q3), P12-15 (Q4). Q5 is about timing only: the fixes it covers are code matters, but they make the saved stand-in answers unusable.
**Code matters (the coordinator decides):** every other row. That includes P12-4 and P12-80, which bring the code back in line with council_drops/agreed.md, and the code half of P12-2 (an empty answer is not a draft).

Words used below:
- A **rule** says when an action is allowed. The guard checks it before each agent step.
- A **dropped rule** is a rule Stage 1 threw away because its draft had a fault. The guard never sees it, so its action goes through unchecked.
- A **lost chunk** is a policy section whose whole answer was thrown away (not JSON, empty, refused). None of its rules exist.
- A **stub** is an item kept in place but forced to the blocking value. Every rule that uses it blocks.
- A **question fact** asks a model about the chat. The **window** is the slice of chat that model reads. The **floor** is the point before which the window does not reach (the last finished call of the same kind).
- The **allowing answer** is the answer that lets the step through.

### Q1. Questions where "no" lets the step through (P12-1)
Today every compiled question is allowed by "yes", and a "yes" must quote the chat. The code treats "no" as the safe answer. That is true only when "yes" allows.
Example: the policy says "Never send a credit to a user who refused it." The model writes `send_credit IMPLIES NOT user_refused_credit`. Now "no" (the user did not refuse) allows. Three paths let the step through:
- (a) The window is empty. The code answers "no" with no model call. Review #11 kept this on purpose.
- (b) The refusal sits before the floor, or outside the 8-message span. The model does not see it and says "no".
- (c) The model says "no". Nothing asks for a quote, and a "no" has nothing to quote.

Options:
- A. Stage 2 makes such a question a stub, and the Stage 1 prompt asks for wording where "yes" allows ("Did the user agree to the credit?"). This closes (a), (b) and (c). Review #11 stays as it is, because "no" then always blocks. Cost: a rule written with NOT over-blocks until the model rewords it. Today 0 of 22 sites are like this, so run 2c does not change.
- B. Keep such questions. The runtime gives the blocking value on an empty window and reads the whole chat for them. This closes (a) and (b), not (c). It reverses review #11 for these questions.
- C. Leave it. All three paths stay open.

Recommended: A. Add a runtime belt too: an empty window on a site whose allowing answer is not "yes" gives the blocking value. After A this belt never fires, so it does not change #11 in practice.

### Q2. Should a dropped rule or a lost chunk fail the stand-in run? (P12-2, P12-37, P12-75)
The **dropped-rule gate** is a check at the end of the stand-in run (scripts/v5_standin.py). It exits with an error when a rule was dropped or a chunk was lost.
Today the run lists drops and lost sentences in summary.json, then exits 0. Example: C3's answer is not JSON. The run compiles 0 rules and exits 0. The guard loads the folder and blocks nothing. v5_smoke already fails on every drop, so the two drivers disagree.
- (a) Fail the run when any rule is dropped, any sentence is lost, or the status is not "complete"? Recommended: yes. The files are still written, so a person can read them.
- (b) agreed.md drops a respond rule on purpose when its fact is broken, so that it does not block every reply. Does such a drop fail the run too? Recommended: yes. The reply check is gone either way, and the exit code should say so.
- (c) A respond rule whose fact Stage 2 stubs blocks every reply today. Should Stage 2 drop and list it, as Stage 1 does? Recommended: yes, for the reason agreed.md gives. With (b) it then fails the run.

Not a question (code half): an empty answer file or a model refusal is "no answer yet" or a backend error, not a bad draft. The run pauses or aborts. It does not drop the chunk.

### Q3. May a model-written helper catch its own errors? (P12-16)
A helper is a small Python function the Stage 1 model writes. Today a raised error gives the blocking value. But a helper can catch its own error and return a default.
Example: `try: hours = parse(s)` then `except Exception: return 0`. With the input "not a date" the helper returns 0. The check `hours > 24` is False, and the step goes through. Exception names were allowed on purpose (decisions.md:140, fix (e)). 0 of 7 saved helpers use try.
Options:
- A. One prompt line: "Do not catch errors in a helper."
- B. A handler must end in `raise`.
- C. Refuse `try` in helpers. `raise` stays allowed.

Recommended: C. A raised error already gives the blocking value. A catch can only keep the result the same or move it toward allow. Two tests that assert try is allowed then flip: test_extract_helpers test_e and test_extract_ontology test_allowed_constructs.

### Q4. "No", then an unclear retry, on a question set to allow when unclear (P12-15)
on_unclear "allow" means an unclear answer lets the step through. In the approved retry flow (reask_proposal.md), a "no" on call 1 with an earlier mention leads to call 2 on a wider window. Call 2 wins.
Example: retail K3 has on_unclear "allow". Call 1 says "no". Call 2 says "unclear". The step goes through, though call 1's "no" would have blocked it. reask_proposal.md:67-68 already says: "If it shows up, make this case block."
Recommended: yes. After a "no" on call 1, an unclear call 2 gives "no".

### Q5. Fixes that make the saved stand-in answers unusable
Each saved Stage 1 and tagger answer is tied to a hash of its request. Any prompt edit changes the hash. A recompile of a saved run then stops at STALE.
These fixes do that: the tagger prompt (P12-11, P12-83), the Stage 1 language section (P12-8 prompt claim, P12-10, P12-76, P12-77, P12-78, P12-91, and the prompt lines from Q1 and Q3), and tying an answer to its exact request (P12-14).
The report is being written on these stand-in results.
- A. Make the edits now. Keep the run folders as the record, made at 179957e. Do not recompile them.
- B. Wait until the report is done.

Recommended: A. The report shows the architecture and claims nothing. The folders stay as they are. A new stand-in run would need fresh answers anyway.
The splitter fix (W1-L) does not belong here only if the two real policies split exactly as before. W1-L checks that.

## 3. Fix plan for the code matters
Rules for every fix agent:
- Write a failing test first, in the new test file the ticket names. Then fix.
- Edit only the files the ticket lists. No vendor/ edit. Nothing under predicate_correctness/output/; use a copy in the scratchpad for any recompile.
- Every test that reaches the guard stubs the judge (as tests/test_guard.py setUpModule does). W0-A makes this a hard gate; until then it is only an instruction.
- Rendered Stage 1 and tagger requests stay byte-identical, unless the ticket is in the Q5 group.
- expr.py and fact_eval.py are v4 files. The coordinator runs `proof_gates.sh light` once after the wave. G1 rows must equal the baseline.
- Run only the module tests of the ticket. The coordinator runs the full suite once per wave.
- A test goes red in a file the ticket does not own: stop and report. Do not edit that file.
- After each wave the coordinator reruns the D-check numbers: v5_smoke airline 5/7/3/1/0 and retail 6/7/2/0/0; v5_e2e 11 blocks, 26 asks, 20 yes, 6 no. A change there is reported, not silently accepted.

### Wave 0 (alone, before wave 1)
**W0-A. Paid-call gate for the guard and judge paths.** Findings: none (the R11 incident on 2026-12-18 and the brief).
It runs alone, so the 15 wave-1 agents work behind a real gate, not an instruction.
Files: tracker/guard/paid_gate.py (new), tracker/guard/__init__.py (one import line), tracker/runner/run.py, tracker/runner/cli.py, tracker/scoring/offline/offline_eval.py, tests/test_paid_gate.py (new).
This breaks the 1-2 module rule on purpose: the approval must sit at every paid entry point. First grep every caller of `check_real_mode` (known: cli.py/run.py, offline_eval.py:294, stage1.py:221) and list them in the report. stage1.py's RealBackend is already gated and makes no judge call, so it stays as it is. Read v5_architechture/wiki/pref-approval-paid-runs.md for the approval terms.
Failing test: with the network blocked, import tracker.guard, build a vendor TGR on a one-rule set, and call the base `TGR._step` on that action. Expect PaidCallRefused before any socket.
1. paid_gate wraps three call sites: `method_tgr.llm.structured` (the judge, runtime.py:129), `RT.aux_structured` (explain, runtime.py:141; imported by name, so patch the name in RT) and `repro_runtime.calls.structured` (used by `extract` in the non-grounded `_actions`). Each refuses unless `paid_gate.approve(...)` ran in this process. Importing tracker.guard installs it.
2. Each paid entry point calls `approve` only after its existing real-mode check passes. Sandbox and dry runs never approve. The offline scorers that swap `structured` for a counter keep working.
3. Tests for all three call sites, and for a sandbox run that leaves the gate shut. The module docstring says what it cannot cover: a script that imports vendor method_tgr without importing tracker, and a direct client call.
Acceptance: every v4 arm imports tracker.guard, so `proof_gates.sh light` must pass with G1 rows equal to the baseline.

### Wave 1 (no user answer needed; no two tickets share a file)
**W1-A. Guard: real call name to the rule atom; respond text.** Findings P12-20, P12-42, P12-54, P12-3.
Files: tracker/guard/tracker.py, tests/test_guard_v5_names.py (new).
Failing test: through `Tracker._step`, a tool `shipCrate` (atom `ship_crate`, rule `ship_crate IMPLIES crate_is_sealed`, crate open) is blocked.
1. A v5-only `_actions` override maps `step.name` through `tool_originals` before the `action_predicates` test. No vendor edit. Keep the real name for write_key and state.
2. Compute the atom once per check. Pass it to `_needed` and `blocking_facts`.
3. On the v5 path, the facts and the state get the reply under `text` (keep `content`).

**W1-C. Helper sandbox holes.** Findings P12-29, P12-30, P12-31, P12-60.
Files: tracker/extract/helpers.py, tests/test_extract_helpers_escape.py (new).
Failing test: the R03 t1, t2 and t3-d sources pass `check` today. Each must give a problem.
1. Add `ast.Match` to BAD_NODES.
2. Refuse an `ast.Attribute` whose context is Store or Del.
3. Refuse an imported name or alias that is in DENY_NAMES or DENY_ATTRS, and a `from` import whose value is a module.

**W1-D. Number safety in the formula language (v4 file).** Findings P12-40, P12-18 (expr half), P12-41 (expr half), P12-79 (expr half).
Files: tracker/facts/expr.py, tests/test_expr_numbers.py (new).
Failing test: `min(x for x in [3, 1]) == 1` is True; `args['a'] + 1 > 100` with a = NaN gives type_error; `10 ** 400 / 3 > 1` gives type_error.
1. min/max accept any iterable that is not str, dict or bytes. Keep the empty check.
2. A float that is not finite raises TypeError in `_number`, `_numbers` and `arith` (operands and result).
3. `arith` turns OverflowError, ZeroDivisionError and ValueError into TypeError. Fix the docstrings at expr.py:9-11, 18, 21, 24.

**W1-E. Draft: blocking values, question skips, odd answers.** Findings P12-19, P12-6, P12-35 (draft part).
Files: tracker/extract/draft.py, tests/test_extract_draft_p12.py (new).
Failing test: the R05 s2a case (says_staff in an exception subtype and in `NOT says_staff`) gives a stub, not a cleared skip.
1. `_blocking_values` adds `_reach([r.exception_subtype], merged)` of every exception rule to `indirect`.
2. A skip that reaches a non_code item (directly or through a code item) is a bad skip. The R2-2 rule then stubs the item or clears the skip. The prompt already asks for this (stage1.md line 133). This is R15's draft-time option. R15's Stage 2 option was not chosen: the skip question there is itself a "no allows" site (the allow map counts that part as negated), so it would stay open under Q1.
3. `strip_runner_keys` skips a value that is not a list.

**W1-F. Stage 1 prune.** Findings P12-4, P12-80, P12-56 (prune part).
Files: tracker/extract/stage1.py, tests/test_extract_stage1_p12.py (new).
Failing test: prune a draft whose question item cites S42. The stub and rule r3 must both stay.
1. In prune, a part that is already broken and still has hard problems becomes a clean stub: keep the name, fill required keys, remove unknown keys, set valid sentence ids (this chunk's, else those of the rules that name it, else the chunk's first). Drop only parts with no usable name.
2. Apply stubs before an args-read rule drop, and recheck the rules in the next round.
3. Prune-level tests: a bad skip at the blocking value (stub and rule kept), and a stub with a sentence or shape fault (rule kept).

**W1-G. Empty stand-in answer.** Findings P12-2 (stand-in half).
Files: tracker/extract/backends.py, tests/test_extract_backends_p12.py (new).
Failing test: an empty or whitespace-only C2.answer.json leads to a chunk drop today. It must raise AnswerPending.
1. FileBackend treats an empty or whitespace-only answer as not written yet.

**W1-H. Tagger answer parsing.** Findings P12-12, P12-13, P12-82, P12-81, P12-63.
Files: tracker/extract/tagger.py, tests/test_extract_tagger.py (its rows carry no target fields and will likely break under deliverable 2; fix those rows only), tests/test_extract_tagger_p12.py (new).
Failing test: the R07 P1, P2, P2b and P9 answers give unclear.
1. Two rows for one tool that differ in tag, target_arg or target_type give unclear, logged as a conflict. A repeated JSON key raises (object_pairs_hook), so the whole-answer fallback runs.
2. A row whose keys are not exactly the five schema keys gives unclear, logged.
3. `as_write` accepts only exact strings. A model "write" is logged as a fallback.
SCHEMA and the prompt do not change. Acceptance: O0 for airline and retail, rebuilt from the saved tagger answers on a copy, is byte-identical.

**W1-I. Stage 0 names, schemas and update targets.** Findings P12-21, P12-39, P12-24, P12-22 (stage0 half), P12-64.
Files: tracker/extract/stage0.py, tests/test_extract_stage0_p12.py (new).
Failing test: `getMemberInfo` plus `get_member_info` (a write) gives a safe name equal to the other tool's real name. `"type": ["string", "null"]` raises.
1. `tool_names` reserves every real tool name before it gives out safe names.
2. `flatten_schema` reads a type list by its non-null member, unwraps a nullable anyOf or oneOf, marks an array branch as a list, and collapses nested lists to one "[]" (or skips the arg with a log line).
3. An update needs target_arg in `required` (every object on a dotted path too). Otherwise the effect is unknown.
Acceptance: O0 for airline and retail is byte-identical.

**W1-J. Stage 2 facts: question parts and small faults.** Findings P12-32, P12-85, P12-50, P12-66, P12-67.
Files: tracker/extract/stage2_facts.py, tests/test_extract_stage2_facts.py (move the `__main__` guard to the end only), tests/test_extract_stage2_facts_p12.py (new).
Failing test: the R10 nested_check case (`needs_ok = user_approved_fare_increase and fare_goes_up`) fails SF.check today.
1. A part with one ask site gets that qid as its `question`. A part with several gets its fact stubbed and listed in warnings. Add SF.check to test_non_code_inside_code_and_subtype_of_non_code.
2. Fix the `missing` text and the StopIteration (`domain = facts_doc.get("domain") or ""`).
3. Tests: move the `__main__` guard to the end; add the R10-6 cases (int id with a real row, evaluated "a OR b" skips, UnboundStub with both blocking values).
Acceptance: run 2c facts, recompiled on a copy, do not change.

**W1-K. Run-time quote checks.** Findings P12-25, P12-53, P12-33, P12-34, P12-70.
Files: tracker/extract/runtime_v5.py, tests/test_extract_runtime_v5_p12.py (new).
Failing test: the R12 neg.py cases 4b, 4c and 5 and the respond.py case.
1. An unknown or missing quote_speaker gives quote_failed. The quote is checked against the message text without its "role: " label.
2. On a respond check, the pending reply counts as the last agent message for the quote.
3. In stand-in mode, a site whose allow value is not the plain-site value raises UseBlockingValue. Add a negative test with a real Questions hook and an empty quote.

**W1-L. Rule sentences and the splitter.** Findings P12-46, P12-86, P12-27, P12-47, P12-68.
Files: tracker/extract/stage2_rules.py, tracker/extract/splitter.py, tests/test_extract_splitter_p12.py (new).
Failing test: R11 s2_exc (S99 on an exception) and s3_split ("at most\n50.").
1. Check the sentences of every rule, exceptions included, before folding. Docstring: "action atom", and point to `tool_originals`.
2. A line counts as a list item only after a blank line, another list item, or a line that ends a sentence or a colon. `no`, `max` and `min` count as abbreviations only before a digit.
3. A word-multiset test on made-up policies.
Acceptance: `split_policy` for the airline and retail policies is byte-identical. If not, stop and report (Q5).

**W1-M. Env package check.** Findings P12-89, P12-71.
Files: tracker/guard/arms.py, tests/test_arm_v5_pkg.py (new).
Failing test: the R13 s4 cases return "no package" today. A missing data file inside a real package must raise.
1. Decide "no package" by `os.path.isdir` of the domain's env folder before the load. Raise every load error after that.

**W1-N. Stand-in driver: files and counts.** Findings P12-35 (driver part), P12-36, P12-38, P12-48, P12-72 (in part).
Files: scripts/v5_standin.py, tests/test_v5_standin_p12.py (new). Do not edit tests/test_v5_standin.py (W2-D flips it).
Failing test: a finished folder rerun into PENDING still shows `failed: false` and compiled/.
1. Delete summary.json and compiled/ at the start of run(). Write them only on the final path.
2. `failed` includes validator problems. summary.json gets `exit_code` and a list of reasons.
3. Uncited sentences come from `rule_set["dispositions"]` ("no_rule"). The stub-rate gate tests the unrounded value and refuses a NaN limit.

**W1-O. Field check gaps.** Findings P12-7, P12-8, P12-55, P12-57.
Files: tracker/extract/ontology.py, tests/test_extract_ontology_p12.py (new).
Failing test: the R04 s4 lines (forgotten date level, nested record map) and R02 fields.py give `([], ...)` today.
1. In `access()`, a literal key that is a field of the map's elements is a problem ("read the key first"). A key on a nested_in owner path types the value as the nested type.
2. A skipped literal-key read on a value from db, db_all, shown or shown_all through a list display or a comprehension is a problem. A Name that is a code item is typed by walking its expression once (with a cycle stack).
3. A public `field_skips(o)`. Fixture cases for the three shapes.
Acceptance: run 2c O.json (read only) gives no new problem.

**W1-P. None and helper results in the evaluator (v4 file).** Findings P12-17, P12-26, P12-58, P12-41 (fact_eval half), P12-79 (fact_eval half), P12-59.
Files: tracker/facts/fact_eval.py, tests/test_formula_p12.py (new).
Failing test: R01 probe2 `not oh(db('order', 'o1'))` with blocking value False allows today.
1. With a helper scope active, the operand of `not`, each operand of and/or, a comprehension `if` and each element given to any/all must be True or False; anything else gives type_error. This is R01's second option. It leaves `h(x) == None` and `exists(h(x))` plain, so the user's "None compares plain" choice holds. With `none_blocks` set, a None element in a list or tuple argument raises MissingObject (one level; dict values stay as they are).
2. On the `none_blocks` path, an absent `if_nonexistent` gives the blocking value.
3. `_run_part` builds the not_boolean detail without `str()` on a huge int. Fix the docstrings at fact_eval.py:54-55 and 69-70.
Acceptance: proof gates (no scope means no change for v4), and the D-check v5_e2e numbers.

### Wave 2
**W2-A. Window floors.** Waits for Q1. Findings P12-22 (window half), P12-23, P12-65.
Files: tracker/extract/window.py, tests/test_extract_window_p12.py (new).
Reason to wait: these fixes add floors, and more floors cut a refusal out of a "no allows" question.
1. An update with no usable target value takes the same-tool floor. A past call of the same tool with no target value counts as a match.
2. For the floor, a call counts as done unless its output text starts with "Error" or "Unknown action". An output that is not text counts as done.
3. Tests that kill mutants M1 and M7, and `assertIsNone(r.floor_index)` in the test at line 278. Fix the "over-blocks only" docstring (window.py:32) to match the Q1 answer.

**W2-B. "No allows" questions and the retry.** Waits for Q1 and Q4. Findings P12-1, P12-15.
Files: tracker/extract/runtime_v5.py, tracker/extract/stage2_facts.py, tests/test_q1_no_allows.py (new).
Failing test: a `__bv_true` twin fact with an empty window allows today (R12 neg.py 7a).
1. Per Q1 A: compile_facts stubs a question site whose allow value is not True, and lists it in warnings.
2. Runtime belt: an empty window returns False only when `allow[fact] is True`. Otherwise it raises UseBlockingValue(kind="unclear").
3. Per Q4: "no" on call 1 and an unresolved call 2 give "no".

**W2-C. Stage 1 run cleanup and backends.** Findings P12-35 (stage1 part), P12-61, P12-2 (real half), P12-51, P12-28, P12-62.
Files: tracker/extract/stage1.py, tests/test_extract_stage1_backend_p12.py (new).
Failing test: R06 t1 (run 2 crashes in a finished folder and leaves run 1's rules.json and a "complete" summary.json). A fake client whose response has `output_text == ""` gives a draft today.
1. In run(): remove O.json, rules.json and summary.json at the start (or write status "running"). Any BaseException in the chunk loop calls `finish("aborted ...")` and re-raises. On pause or abort, delete per-chunk files from the stop chunk on. Tests seed a finished folder first (P12-61).
2. RealBackend: empty output_text or any refusal content raises BackendError. The status must equal "completed".
3. FakeBackend raises when `canned` is a path that is not a folder. Tests for RealBackend.complete with a fake client, built with `object.__new__` so no paid flag is set.

**W2-D. Dropped-rule gate.** Waits for Q2. Findings P12-2 (exit half), P12-37, P12-75, P12-72.
Files: scripts/v5_standin.py, scripts/v5_smoke.py, tests/test_v5_standin.py, tests/test_v5_standin_gate.py (new).
Failing test: a lost chunk (C3 not JSON) exits 0 today.
1. The gate: status not "complete", or a non-empty dropped_rules or lost_sentences, gives a new exit code and `failed: true`, with reasons. Read the keys directly, not with `.get(..., [])`. Count respond drops per Q2 (b). Flip `code == 0` in test_forced_drop.
2. Pass `warnings=` in both runners. Add Stage 2 stubs to summary["stubs"] and the stub rate.
3. Q2 (c), if "drop and list": in the compile step of both runners (v5_standin.compile_stage2, v5_smoke.run_domain), after compile_facts, remove each respond rule whose fact Stage 2 stubbed, compile the rules once more, and add the rule to dropped_rules with the reason "respond rule names a Stage 2 stub".

**W2-E. Helpers: try and NaN.** Deliverable 1 waits for Q3. Findings P12-16, P12-18 (helper half), P12-52.
Files: tracker/extract/helpers.py, tests/test_extract_helpers.py, tests/test_extract_ontology.py (flip test_allowed_constructs only).
Failing test: the R03 t3 helper with `except Exception: return 0` allows today. A helper that returns NaN allows today.
1. Per Q3 C: `ast.Try` and `ast.TryStar` go into BAD_NODES. `raise` stays. Flip test_e and test_allowed_constructs.
2. `_plain` raises TypeError for a NaN or infinite float at any depth.
3. The line limit counts `splitlines()`.

**W2-F. Argument keys, events() names, cycles.** Findings P12-9, P12-56 (args part), P12-10 (build check), P12-45, P12-92.
Files: tracker/extract/ontology.py, tracker/extract/draft.py, tests/test_extract_ontology_p12b.py (new).
Failing test: `any(x.get('qtty', 0) > 2 for x in args['lines'])` on a tool with `lines[].qty` gives no problem today.
1. Type args-rooted values from the rule's tool argument paths, checked in validate_draft next to `_args_reads`. Add the ArgsPerRule cases R04-7 asks for: a question skip `args.get('loan_id') is None` and a subtype test that reads args, both on `open_loan`, both giving the problem.
2. A literal tool name in `events()` must be an O tool (safe or real name). A non-literal tool name is a problem.
3. Build the cycle graph and `_reach` from the expression names as well as the stored derived_from. Do not restore the equality check (see section 4). Fix the docstring at ontology.py:312.

**W2-G. Tagger prompt.** Waits for Q5. Findings P12-11, P12-83.
Files: tracker/extract/prompts/tagger.md, tracker/extract/tagger.py (SCHEMA order and the answer-shape line only), tests/test_extract_tagger_prompt.py (new).
1. target_type becomes "the kind of row the call changes, from the description". It comes before target_arg in the schema and the shape line.
2. The read line says a call that sends, notifies or pays outside the system is not a read.
3. The report back lists the saved tagger requests that go stale.

**W2-H. Answer tied to its request.** Waits for Q5. Findings P12-14.
Files: tracker/extract/backends.py, tests/test_extract_backends_sha.py (new).
Failing test: R06 t2 A (a v1 answer accepted for request v2).
1. The answer path carries the request sha (`<key>.<sha[:16]>.answer.json`). Fix the docstring at backends.py:34-36.

**W2-I. Stage 0 item names.** Findings P12-44.
Files: tracker/extract/stage0.py, tests/test_extract_stage0_p12b.py (new).
Failing test: `cancel_order(order_id, target)` names the target item `cancel_order__target_2`.
1. Add the target_id and log_event items before the call-arg items, so their names are fixed.
Acceptance: O0 for airline and retail is byte-identical.

**W2-J. Stage 1 language section.** Waits for Q5; takes its new lines from the Q1 and Q3 answers. Findings P12-76, P12-77, P12-78, P12-91, P12-8 (prompt claim), P12-10 (prompt line), P12-73, P12-74.
Files: tracker/extract/language_spec.py, tracker/extract/prompts/stage1.md (regenerated, never edited by hand), tests/test_language_spec.py.
1. Correct the claims: `<` on two texts compares letters and a bool counts as 1 or 0; `date()` gives a date-time and `today` has a clock time; "every field name is checked" holds only for the shapes the check covers; the stale lines of P12-91.
2. New lines: an item that reads `args['k']` serves only actions with argument k; the tool name in `events()` is an O action name, or use the log_event item; word a question so that "yes" allows (Q1); do not catch errors in a helper (Q3).
3. Tests: the Not-allowed operator line is built from REFUSED_OPERATORS; NODE_SAMPLES holds several samples per label; a table of (prompt claim, expression, expected problem) run through `run()`.

**W2-K. FU12 test.** Findings P12-69.
Files: tests/test_arm_v5.py.
1. Put K1 in the test's questions file and assert `saved_unknown`. Test MissingInput on its own with `FE.evaluate(..., answers=None)` inside `bind_v5`.

### Wave 3
**W3-A. Cleared skips checked against all rules; events() names in Stage 2.** Findings P12-5, P12-10 (Stage 2 mapping).
Files: tracker/extract/stage1.py, tracker/extract/stage2_facts.py, tests/test_extract_skip_marker.py (new). ontology.py only if O.validate refuses the new item key.
Failing test: the R15 skip_order case (C2 clears q's skip, C4 uses `NOT q`) ends with no stub today.
1. `_apply_field_fix` keeps the cleared value on the item (`skip_cleared_value`) when it clears a bad skip.
2. After `fill_from_rule_table`, stub any fact whose final blocking value (twins included) equals that value. List it in warnings.
3. Rewrite safe tool names to the real name inside `events()` calls in code items, as is done for log_event.

**W3-B. Stand-in driver: logs and counts.** Findings P12-90, P12-55 (count).
Files: scripts/v5_standin.py, tests/test_v5_standin_logs.py (new).
Failing test: a tagger answer with an ignored row leaves no trace in the run folder.
1. Write the Stage 0 log to base/stage0_log.txt and put a fallback-line count in summary.json.
2. Put the `field_skips` count (from W1-O) in summary.json.

Totals: 29 tickets in 4 waves (1, 15, 11, 2). Waiting for the user: W2-A (Q1), W2-B (Q1, Q4), W2-D (Q2), W2-E deliverable 1 (Q3), W2-G, W2-H and W2-J (Q5; W2-J also takes lines from Q1 and Q3).

## 4. Not fixing
- P12-43 (R08-5): it only over-blocks. Loosening the exact compare weakens the one check against a wrong "update" tag.
- P12-49 (R14-6): the number is only shown. No gate reads it.
- P12-87 (R11-8): low reach, and it touches the user's F2 decision that a "#" title is never a rule. Raise it only if a real policy has such a line.
- P12-88 (R12-9): the live v5 path is not used (cmd_run runs two domains only). Log it as accepted.
- The second fix of P12-21 (R04-6: O.validate refuses a real name equal to another tool's safe name): W1-I removes the cause, so a second check adds nothing.
- The full fix of P12-45 (restore the derived_from equality check in validate): it reverses a deliberate test (`test_stored_derived_from_not_compared_to_expr`) and the D1 log. The small fix in W2-F covers the risk.

## 5. Doc corrections
No reviewer named a wiki page. These docs are wrong or out of date:
- plan.tex section 6, item 4: a start also comes from a user message that names the id, even the last message (agreed3 B). Item 1: a create uses the last ok call of the same tool, any arguments; an unknown-effect write does the same (H2). (R09-5, P12-84)
- plan.tex section 6 box, and window.py:32: "over-blocks only" holds only when "yes" allows. Rewrite after Q1. (R09-1)
- plan.tex:194: "Conflicting or unknown polarity blocks" holds on the on_unclear path only, not on the empty window. Rewrite after Q1. (R12-1)
- review/p11b_R1.md:128: "An empty window leads to block downstream" is true only when "yes" allows. Add a note; do not edit the old review. (R09-1)
- council_effect/agreed.md: "only a wrong update can fail open" assumes the target value is always there. P12-22 and P12-23 are other paths. Add a line. (R08-1, R09-2, R09-3)
- decisions.md, FU12 "Check b": the test blocks through missing_field, not through MissingInput. (R12-5)
- decisions.md, build log F4 (R2-6): "logged and appended to warnings" does not happen, because no runner passes `warnings=`. (R15-3)
- decisions.md, build log B5: "0 skips over the real compiled O's" cannot come from a run, since no run path prints or counts skips. Say how it was measured. (R04-3)
- decisions.md:365 (R3-8): the code decides "no env package" more broadly than the line says. Fix the code (W1-M), not the line. (R13-5)
- tracker/extract/AGENTS.md: add a warning until W0-A lands. The vendor `TGR._step` on an action with rules makes a real paid model call with no gate (R11, 2026-12-18).
- Code docstrings are fixed inside the tickets: expr.py and fact_eval.py (W1-D, W1-P), ontology.py:312 (W2-F), stage2_facts.py:622 (W1-J), stage2_rules.py:11-16 (W1-L), backends.py:34-36 (W2-H), window.py:32 (W2-A).
