# Session C log

- 2026-12-19: user approved plan.md. Removed 6 phase-2 worktrees (all merged, clean).
- 2026-12-19: wall note. Session C test writers work in the main checkout (no skeleton worktree). The wall is by instruction: they read contracts, facts, tests and pytest output only, never code bodies under predicate_correctness/v5/.
- 2026-12-19: batch 1 launched: C0.1 (BLD tests), C1.1 trace, C1.2 disputes, C1.3 G1 AR rulings, C1.4 G2+G3 AR rulings.
- 2026-12-19: C1.2 done. RB/disputes.md: 21 rows, all "test wrong". Open: D-G2-X3 not applied (smoke fixture dir missing; likely the C0.1 BLD tests). D-G2-1, D-G2-2 contract fixes owed → add to C1.5 apply list. 12 rows have no commit found ("not verified").
- 2026-12-19: C0.1 done. BLD_22/58/59 already pass. BLD_121 fixed test side (smoke fixture tags.json + C1.json). Full suite 4445 pass, 4 skip, 0 fail. No dispute. This also settles D-G2-X3.
- 2026-12-19: C1.1 done. trace.md: 543/564 F rows have cases; 49 G facts added; 95 of 689 facts have no case (list in trace.md 'Facts with no case'). Phase 3 reviewers get this list for their slice.
- 2026-12-19: C1.3 done: 13 G1 items: ADOPT 8, MODIFIED 4, REJECT 1; no code needed; tests SPL-48, SPL-130..132, T2..T8. C1.4 done: ADOPT 18, MODIFIED 6; code: formula/check.py bad_record for non-text subtype; 7 blind tests. User batch: Q4 only (ruler recommends B).
- 2026-12-19: C2.1 done: RB/cases/e2e.md 51 cases (A17 B8 C7 D19). Agent used 135k tokens (over 100k; retro candidate: too many contracts read). C2.2 Opus case review launched. Batch 2 running: C1.5 contracts, C1.6a/b tests, F4 guard, F5 paid_gate diff, F6 paid_gate rest, Q4 PDF.
- 2026-12-19: C1.6a done: 13 G1 ruling tests in tests/v5/test_*_sc_ar.py (splitter, ontology, stage0, draft, tagger), all pass (regression only). Cases appended to RB/cases/*.md.
- 2026-12-19: C1.5 done: 59 contract/module_map edits, 36 rows in RB/amendments.md 'Session C'. Stale lines fixed (O.save, arg names, source_for).
- 2026-12-19: C1.6b done: 16 G2/G3 ruling tests; 14 pass, 2 fail as expected (formula non-text subtype name → bad_record). Gap: guard Pending.args side of arg-path not covered (left to F4/e2e).
- 2026-12-19: formula bad_record fix committed ab1924e. Suite 4474 pass, 4 skip. Note: conftest refused one network call (socket=1) somewhere in the suite; find the test later.
- 2026-12-19: O1 (envload/backends/tagger) GAPS: 0 blocker, 2 should (O1-1 non-text request_hash → exit 3 not 2; O1-2 fake backends no type check). Fix batch later.
- 2026-12-19: O3 (ontology 1-450) GAPS: 0 blocker, 4 should (test expr non-text; unknown test keys; bad foreign_keys/nested_in hides other problems; broken:false round-trip B8).
- 2026-12-19: F4 (guard) GAPS: 2 blocker, 2 should. F4-1 Guard.load expects <dir>/compiled/ but replay passes compiled/ itself → every real replay exits 2 (probe confirmed; guard.py:162-165, replay.py:331,343). F4-2 call named respond → reply pseudo-tool allow/no_rule, not unknown_tool (follows ontology B39 by the letter; needs ruling).
- 2026-12-19: O4 (ontology 451-end, names) GAPS: 0 blocker, 4 should (respond B16 exemption too wide, links F4-2; ok:1 read differently by fact_eval/state; tool real names not checked unique — lead decides: add check, fail closed; provenance error text). names.py clean.
- 2026-12-19: O2 (stage0) GAPS: 0 blocker, 2 should (O2-1 objects inside lists skip map rules B17/B19, path spelling l[].k; O2-2 record-level field keys with '.' not checked, state reads null silently; contract gap B16).
- 2026-12-19: C2.2 done (Opus 125k, over limit): e2e.md reviewed, 51 cases; seams ruled (v1 layout; source_for(inputs,o,*,live_env); staff binding via fk; simplified drafts ok). Lead decides E2E-030 key_args: keyed by Arg.path per G3 ruling.
- 2026-12-19: O5 (splitter/stage1) GAPS: 1 blocker O5-1 (P3 prompt never says earlier-chunk parent needs global id; bare exception_of attaches to wrong parent; fix in prompt per user rule), 5 should (prompt meaning gaps, 690-char example, splitter B5). Brief fix: reviewers used system python (no pytest); brief_review.md now names the venv.
- 2026-12-19: F3 (formula condition) GAPS: 0 blocker, 2 should. F3-1 deep nesting → RecursionError not FormulaSyntaxError, build crashes (fail closed); lead raises to fix (catch → FormulaSyntaxError). F3-2 atoms/polarity TypeError on hand-built tree (unreachable).
- 2026-12-19: e2e kit written (tests/v5/e2e_kit.py + smoke pass). Guard.load takes build out dir per contract; replay passing compiled/ is F4-1.
- 2026-12-19: F5 (paid_gate 09789a7 fixes) GAPS: 1 blocker F5-1 (fix 7 skip fires for any relative read of a missing path → F8.5 tripwire blind for deleted v4 data dirs; paid_gate.py:530-535), 8 should (fixes 2-6 incomplete). Fix 1 clean.
- 2026-12-19: F6 (paid_gate rest) GAPS: 1 blocker F6-1 (re-entrancy skip: signal handler/GC finalizer inside hook ungated; no v5 trigger; lead downgrades to SHOULD, fix if cheap), 3 should (sys.modules key vs __name__, vendor pre-import bare name, fragments not normalized).
- 2026-12-19: e2e slice D: 19/19 pass on first run (writer flags: check for loose asserts). Slice A: 16/17, E2E-016 fails (zero-step assistant message → blocked False; guard B24 says True; code likely wrong).
- 2026-12-19: O7 (draft_checks 1-330) GAPS: 4 blockers (O7-1..4: model faults raise DraftCheckError exit 2; contract says check_and_fix never raises on a bad draft), 1 should. O9 (stage2 init+checker) GAPS: 0 blocker, 4 should (O9-2 check misses blocking_value vs polarity and flipped combine: fail open on bad compiled file).
- 2026-12-19: INCIDENT: hit the 5-hour usage limit with 17 agents running. 13 agents stopped mid-work: O6, O8, O10, O11, O11b, O12, O13, O14, O15, F1, F2, e2e B+C, paid_gate tests. Lesson: keep at most ~8 agents running at once. Resume via SendMessage in batches of 6 after reset.
- 2026-12-19: F1 (formula check) GAPS: 1 blocker F1-1 (helper named min/max/abs/round/exists not reserved; built-in runs; guard allows; check.py:278), 4 should. F2 (formula evaluate) GAPS: 2 blockers: F2-1 NaN/inf into a helper not blocked (evaluate.py:442-449, breaks T39); F2-2 = F1-1 (fix in ontology/names.py RESERVED). 3 should (sum on floats, NaN into db/date/.get, huge int → internal). F1 and F2 used 144k / 127k tokens (over limit).
- 2026-12-19: e2e slice B+C: 9/15 pass. Fails: 023/027/028/032/029 call-arg code facts (nonfree_bags_right, valid_cancel_reason) error unbound_name; 030 key_args not mapped to Arg.path (AR-G3 not applied in code). Real e2e seam bugs; go to the fix batch.
- 2026-12-19: lead handoff at about 110k context. Resumed O6 O8 O10 O11b O15 (plus paid_gate tests, O13, O14 running). O11, O12 left for next session. See handoff.md.
- 2026-12-19: O10 (stage2 facts/files) GAPS: 3 blockers, all 'build passes, guard cannot load' (fail closed): O10-1 subtype whose parent reads a question (facts.py:213-220; needs amendment: fact_eval wants question part last); O10-2 contract conflict stage2 B19 vs fact_eval B21 (question source with null id); O10-3 B38 stub not spread to code atoms. Needs an AR ruling first.
- 2026-12-19: O8 (draft_checks 331-end + field_check) GAPS: 1 blocker O8-1 (subtype parent cycle: stubs keep edges, apply_draft raises, exit 2; __init__.py:394-401, :329), 3 should.
- 2026-12-19: O6 (draft) GAPS: 0 blocker, 2 should (O6-1 = F3-1 deep nesting RecursionError, fix in formula condition.py:109; O6-2 broken subtype skips parent_unknown, caught later). Confirms O5-1 fix goes in prompt.py only.
- 2026-12-19: paid_gate review tests: tests/v5/test_paid_gate_sc_review.py (PG-101..113, 16 items): 14 fail (expected, builder next), 2 pass (F5-4, F5-5: check why). No network call.
- 2026-12-19: O14 (fact_eval) GAPS: 0 blocker, 1 should (O14-1 nested subtype unclear_allow flag/question result not passed to guard record; verdict right). Prior 5 fixes landed.
- 2026-12-19: O11b (build) CLEAN: 0 blocker, 0 should, 3 nits. review_build_2 fix landed; --tags passes table= correctly.
- 2026-12-19: O13 (state/questions) GAPS: 1 blocker O13-1 (shown() never finds records whose id field stage0 added, B20 [L8]; state.py:302-309; airline user.id_field=user_id → shown('user',…) always None; needs a lead rule for bare-record outputs), 1 should (O13-2 set_answer allow with no allow entry → unclear_block, B17 says unclear_allow).
- 2026-12-19: O15 (replay) GAPS: 0 blocker, 2 should (O15-1 BackendError escapes main on --answers non-dir, exit 1 not 2, replay.py:361; O15-2 load_saved reads folder names from absolute path not root, B7: episodes.jsonl under --data skipped, 0 conversations exit 0). Prior 3 fixes correct. All agents of part 1 finished.
- 2026-12-19: USER ANSWER Q4 = C, without simulation: "we can just see again the current database state". Meaning: in a live run, the guard checks each call right before it runs, against the live DB after the earlier calls of the same message have run. No effect model. Next: guard/state contract amendment (per-call check, re-read live DB), blind test (two writes in one message: call 2 sees call 1's effect), fix. Not checked yet: whether the vendor loop runs calls one by one so the guard can sit between them.
- 2026-12-19: part 2 start. Wrote fix_batch.md (lead-owned tracker, 14 rows) and brief_fix.md (test writer + builder rules). Lead decision F2-3: formula `sum` uses Python `sum` (T44 names Python as reference).
- 2026-12-19: part 2 batch 1 (8 agents): O11, O12 reviews; ruler R1-R5 → ar_rulings_c2.md; recon (vendor loop one call at a time? network test); FX-PG builder; FX-FM, FX-DC, FX-RP test writers.
- 2026-12-19: FX-RP tests e88b08e: 4 tests, all fail. Builder launched.
- 2026-12-19: FX-DC tests b8d8491 (15 fail), FX-FM tests 50711ac (29 fail, 2 controls). Lead: O8-4 keep 9 kinds; F1-4 add check.ACCEPTED_FORMS (fixes B37); F3-2 fix in code. Builders launched.
- 2026-12-19: recon (recon_loop_net.md): old tgr loop `vendor/tgr/repro_online/episode.py:75-76` keeps only the first tool call per message, so a guard sees call 1 only. tau2 `orchestrator.py:324` runs calls one at a time. Told the user (Q4 precondition). Net test = tests/v5/test_replay_c.py:288 raises PaidCallRefused("socket") on purpose; fix: "fake" (test-side edit, give to a later test writer).
- 2026-12-19: FX-RP built 743ba54 (4 pass, grep clean). Dispute rp_081 (asserts compiled/): lead rules test wrong; test fixer launched with rp_096 kind fix. FX-S1 test writer launched.
- 2026-12-19: O12 (conversation+window) GAPS: 0 blocker, 1 should (O12-1 has_id misses overlapping match, window.py:89; fix lookahead). FX-CW test writer launched.
- 2026-12-19: FX-DC built 803fe03 (15 pass). Note O8-3: every loop over a [] path now logs unknown_loop unchecked (O has no list/map flag); more warnings, no block change. O8-4 warning dropped.
- 2026-12-19: test fixer 6b3d6df: rp_081 asserts compiled.parent, rp_096 kind fake; test_replay_c 26 pass. FX-S0 and FX-S2 (O9 + O10-3) test writers launched.
- 2026-12-19: FX-S1 tests 1de8f58 (6 fail; O5-1/2/3/5 assert review phrases). Lead ruled O5-6: adopt; splitter B5 amended (plain line ending ':' is a lead-in), amendments.md row owed after ruler. FX-CW test (1 fail). Retro candidate: FX-CW writer said "no pytest" (did not use venv despite brief).
- 2026-12-19: FX-S0 tests 05037ef (8 fail). Lead ruled + amended stage0: SC-O2-1 list-element objects use map logic, spelling `l[].[]`; SC-O2-2 key with '.' or '[]' raises Stage0Error (fail closed; not in tau data).
- 2026-12-19: O11 (helpers) GAPS: 1 blocker O11-1 (_import_hook helpers.py:206 refuses time/_strptime that datetime C code imports → strptime/strftime helpers always HelperError, facts always block), 2 should (O11-2 set order varies by hash seed: lead skips, spec allows set; O11-3 `from math import nonexistent` passes check_helper).
- 2026-12-19: FX-S2 tests 42085d9 (9 fail, 1 pass kept as guard). Builder held until R2 so O10-1/2 tests join first.
- 2026-12-19: FX-HL tests (6 fail, 2 guards). Builder launched.
- 2026-12-19: FX-CW built 3526fde (has_id lookahead). Note: test_stage1_c.py had 1 fail during FX-S1 build; recheck after.
- 2026-12-19: FX-S1 built (6 pass, stage1+splitter 283 pass). PROMPT_VERSION now s1-3: old cached Stage 1 answers keyed by request hash will miss (matters for stand-in run).
- 2026-12-19: FX-S0 built 38f66a6 (8 pass; backends + stage0). B17 wording fixed: map in list element folds into l[] (ontology _PATH_RE rejects [].[]).
- 2026-12-19: rulings R1-R5 (ar_rulings_c2.md, contracts + amendments.md): R1 call named respond → unknown_tool, B16 exemption only generic respond, O4-3 unique real names; R2 per-part question source, question part last (a AND p), 2+ questions → stub; R3 shown serves added-id records (keyed map or bare record via the call's one arg); R4 FactResult.inner, guard logs nested; R5 per-call check, msg holds at most one call, 2+ call steps in one check → guard_error several_calls. User batch: none. Ruler used 108k (over).
- 2026-12-19: ruler found likely FAIL OPEN: code part whose source is a question runs as the question alone (fact_eval.py:459-461, _question_part :536 ignores expr). Second ruler launched.
- 2026-12-19: FX-FM built 647e154 (31 pass; formula/* + names.py). Owed contract edits: helper named like a formula function → bad_record field name (formula B45); 5 new RESERVED names (ontology B14). Given to ruler 2.
- 2026-12-19: FX-HL built (8 pass, 2 commits). Lead: post-load 'all imports pass' too wide; sent builder back to narrow to a fixed stdlib-internal list. Launched: ruler 2 (R6 fail-open, R7 B45, R8 B14, R9 amendments rows), test writers FX-S2 (O10-1/2), FX-ON, FX-ST, FX-GD.
- 2026-12-19: FX-HL narrowed: runtime import allowlist datetime math time _strptime locale _locale calendar; __import__/importlib refused statically.
- 2026-12-19: FX-ON tests (11 fail, 3 guards). Builder launched.
- 2026-12-19: FX-S2 O10-1/2 tests 44e88ea (5 fail). FX-S2 builder launched. FX-ST tests de53b1a (6 fail, 6 pass incl. 3 B5a). Lead O13-2: follow B17 as amended by G3-A1 (set_answer allow → unclear_allow); writer adding test.
- 2026-12-19: FX-GD tests 6938072 (5 fail; R5 per-call live read already works, pinned). Lead: gd_117-119 superseded by R5 → writer updates them + FakeO kind/original. Builder waits FX-E2E.
- 2026-12-19: FX-ST O13-2 test 5011603. Builder launched.
- 2026-12-19: 3rd agent failed to find pytest (FX-CW writer, FX-GD writer used bin/pytest ok, FX-ON builder stubbed pytest). Brief now has a bold pytest line at top. FX-ON builder sent back (O3 not done, uncommitted). gd_117/118 updated to R5 (13dd3e5+); gd_119 expects several_calls (fails until FX-GD).
- 2026-12-19: FX-ON built 51efed9 (ontology -k 387 pass).
- 2026-12-19: FX-ST built 9006f30 (13 pass; state + questions).
- 2026-12-19: FX-E2E f5dea36 (fact_eval.py only): 023/027/028/029/032 root cause FactBook._collect_bare_names skipped call_arg/target_id items → now from Pending.args[path]; 030 fact_eval maps key_args item names → Arg.path before questions.ask (needs fact_eval contract line). 016 disputed: conversation B6 makes empty assistant msg one respond step → allow; test expects block. To ruler 2. E2E-015 flaky once in full run (watch). stage2_facts::stg2_74 failing (check after FX-S2).
- 2026-12-19: FX-S2 built a3d7f59 (15 pass; stub spread, R2, checker polarity/combine/types, load errors). Lead full run: 10 fail, 4656 pass: guard x6 (FX-GD), pg_106 (FX-PG running), e2e 016 (dispute), e2e 015 (passes alone, fails in full run: order dependence), stg2_74 (superseded by R2, lead rules test wrong). Launched FX-GD builder, 015 diagnoser, stg2_74 fixer.
- 2026-12-19: FX-PG built efcf007 (paid_gate.py; 15/16). pg_106 disputed (test uses except on a non-exception class). F5-4/F5-5 early passes were by accident (old gate replaced fake's marker helper); real bug now fixed. Builder used 124k (over; retro candidate).
- 2026-12-19: ruler 2 ac78c04 (ar_rulings_c3.md): R6 part with question source runs its own expr, question name = answer, unclear blocks, set block → blocking value, set allow → expr with q True then False; R7 B45, R8 B14, R9 rows. User batch none. O10-3 adopted as reviewed (built in a3d7f59).
- 2026-12-19: launched FX-FE test writer (R4 + R6) and Fable arbiter (E2E-016, PG-106, key_args contract line).
- 2026-12-19: stg2_74 updated to R2 (b60264f), test_stage2_facts 52 pass.
- 2026-12-19: FX-FE tests c596fa8: fail open confirmed (tenure 3 → True; not q with yes → True). Opus builder launched. Owed: guard side of R4 (log inner questions/allows) after FX-GD + FX-FE.
- 2026-12-19: FX-GD built 080250e (guard.py; 9 pass, gd_119 pass). Lead: gd_080 (reply args {}) superseded by F4-4/B31 → test wrong. 'fake O without tools skipped' in load = test-fake workaround; remove once fakes carry tools (with guard R4 side).
- 2026-12-19: E2E-015 root cause: replay() defaulted gate_start to 0, so earlier tests' refusals in the process-global gate counted (O15 NIT 3 was real). Fixed bc56db8 (replay.py). Launched guard test writer part 2 (gd_080, fakes carry tools, R4 guard side).
- 2026-12-19: arbiter b14a455 (ar_rulings_c4.md): R10 E2E-016 test wrong (conversation B6 wins: empty reply = respond step → allow no_rule; guard B24 wording fixed); R11 pg_106 test wrong (use except grpc.RpcError + isinstance); R12 fact_eval B19b, questions B28 for key_args → Arg.path. No user batch. Test writer launched.
- 2026-12-19: guard tests part 2 a26a303 + fixture fix: gd_080 to F4-4, fakes carry tools, 5 R4 tests (4 fail until fact_eval inner + guard). R5 second-call test passes again (fixture gap from adding tools).
- 2026-12-19: R10-R12 tests df031b7: E2E-016, pg_106 pass on current code; R12 duplicate path fails → added to FX-FE builder.
- 2026-12-19: C3.1 runbook 0e4da3d (standin_runbook.md): FileBackend {request_hash,text}; Haiku answers {answer,quote,missing}; 10 luna_val airline tasks. Unverified: stage1 file names; --tasks picks ~30 rows (3 per task).
- 2026-12-19: FX-FE built 3b82584 (fact_eval.py): R6 fail open closed (expr runs, every unclear/error/no-backend → blocking value, code/subtype never allow), R4 inner, R12 dedupe. Suite 4690 pass. Lead rules D-FE-O14: test wrong (after R6 a subtype never allows); rewrite with a nested question (non_code) fact. Launched test fixer + guard R4 builder.
- 2026-12-19: O14 inner test rewrite committed but FAILS: compiler turns bare question name inside code expr into the outer fact's own question part (R2), so inner is empty. Likely after R2+R6 inner only holds nested CODE facts (never allowed_unclear). Open: rewrite test as nested code fact g with a question part used bare in f → f.inner[g].question set, allowed_unclear False. Lead near 120k: handoff.
- 2026-12-19: FX-GD part 2 built (guard _log_nested over inner; tools fallback removed). Suite 4693 pass, 2 fail (both test bugs: O14 inner setup; R4 test reuses tmp_path).

## 2026-12-19 part 3
- Red tests fixed (9f0d33c), suite 4695 pass, 4 skip, 0 fail. Bookkeeping rows (amendments, fix_batch) committed.
- Recon: recon_multicall.md, recon_standin_tasks.md. Retro: retro_part3.md.
- User approved plan_multicall (8c63c0d). D1: calls after a blocked call do not run, each gets a "not run" reply (user: "skip yes"). D2-D6 as lead picked.
- Lead convention C4 (from retro): rulers get 2-3 rulings each; rows over about 60k expected work split in halves.
- Lead ruling D-RP-B3 (2026-12-19): test_rp_025 and test_rp_088 pin the old relabel, which plan B (user approved) forbids. Tests wrong. Fix: place the file under <set>/library/none/. No folder-name heuristic in code. B3 code at f143803.
- Lead ruling D-R5-130 (2026-12-19): test bug, call_step(0, 1) passed 1 as name. Lead fixed it (one line). A3 landed; full suite 4714 pass, 4 skip, 0 fail.
- 2026-12-19 stand-in run done (build 25 rules exit 0; replay 168 checks, 15 blocks: 8 true, 6 false, 1 unclear; standin_results.md). Analysis agent used 140k (over 100k budget): next time split block analysis from rule listing. Runbook: TAU_BENCH_DIR line added by lead.
- User ruling 2026-12-19 (A3 review item 3): no --first-call-only flag; old baselines not needed. Items 1, 2, 4 ruled minor by user, delegated to Fable (F1 bad args = block, F2 cap per message, footer counter reset).
- 2026-12-19 A3 review F1/F2 landed (tests 9567a91, code 0a16c46, suite 4731 pass). Lead ruling: bad-args call is not a guard block, never runs, count unchanged (builder: also unchanged when earlier calls in that message ran; new result key n_invalid_args). Footer: deliberate refusals dropped by fixture (8adbdfb, 0af8a32); public gate snapshot/restore in progress.
- 2026-12-19 gate snapshot()/restore() public API (9bee849); conftest and tests use it, no direct leak-wiping resets. Full suite 4734 pass, 4 skip, footer refused 0.

## 2026-12-19 part 4
- Start at dfe61d5. Goal: 3 stand-in fixes (standin_results.md §5), blind tests first, then $0 stand-in rerun + report. Recon agents: recon_part4_fix{1,2,3}.md.
- User 2026-12-19 part 4: away. Do not ask unless major. Minor decisions go to Fable. Progress past major decisions as far as possible; park them for the user. If handoff needed, start a new coordinator session with full handoff + skills.
- 2026-12-19 rulings ar_rulings_part4.md (Fable, 9f65077). R1 hours_since built-in; R2 subtype-free exception for record-free actions; R3 K2 lesson + s1-4; R4 code-only widen (transfer whole chat, agent-quoted all agent msgs, cap 12k chars). M1 (tool output in window) major, parked for user, pick defer.
- Lead process pick: test writers T1-T3 also update the old pinned tests R6 lists (builders never edit tests, per brief_fix). Plan doc writer runs in parallel (user said "just go").
- 2026-12-19 tests T1 46d9d39, T2 c3287d6, T3 f2cf082; plan dfc7409. Builders: A Sonnet (formula), B Opus (exception, marked subtle), C Sonnet (window), D Sonnet (prompt). Lead pick: R4 cap gaps settled by T3 tests (base window not counted; retry None stays None).
- 2026-12-19 builders done: A, B, C 267c9c6, D; F1-3 dispute ruled test wrong (ef05f59). Full suite 4760 pass, 4 skip, 0 fail. Stand-in rerun dir output/v5_rebuild_standin_p4/ (tagger answer copied, hash-checked). Build exit 2, no reason printed: diagnoser running. Opus review running (reviews/review_part4_fixes.md).
- 2026-12-19 exit 2 cause: build refuses an out dir with no build.log (build.py:111-113 _clear, "out dir is not a build dir"), reason not printed. Clean route used: let build create dir, then copy tagger answer (hash match True). Env fix queued: print the refuse reason on stderr (test first); runbook note. Stage 1 stand-ins: standin_brief_p4.md, one fresh Sonnet per chunk.
- 2026-12-19 stand-in run 1 aborted after C2 (dir output/v5_rebuild_standin_p4_abort1). C1 dropped S8 transfer rule (note_p4_c1_s8.md: likely prompt-caused by new exception line, n=1). Review review_part4_fixes.md: 0 blocker, 3 SHOULD (RV4-1 W2 keyed on unknown effect only; RV4-2 P3 "together" contradicts null subtype; RV4-3 hours_since missing in P10). Lead: fix RV4-1..3 + exit-2 message, Fable rules prompt wording, then fresh rerun.
- 2026-12-19 round 2 landed: tests d3c4204 + R7 pins; P4-R2 83b25f9 (W2 tagged record-free, exit-2 reason); R7 de877f5; P4-D2 prompt s1-5. Dispute P4-D2 P7-3 accepted by lead. Fresh stand-in run 2 starts in output/v5_rebuild_standin_p4/.
- 2026-12-19 run 2 Stage 1: C1 kept S8 rule (r5). C5 wrote hours_since code for 24h (fix 1 took). C5 did NOT write S47 as transfer exception (S46+S47 on cancel rule again): fix 2a not taken by stand-in, kept per answer-once rule. C4 stand-in used miniconda python3 (brief fixed to full path).
- 2026-12-19 run 2 build exit 5: stub rate 21.7% (5 stubs, all "bad key_args: <bare arg> is not a call_arg or target_id item of O"). Regression from the new key_args lesson (part 3 had key_args []). Fable R8 diagnosing + ruling. Run 2 answers kept as is (answer-once).
- 2026-12-19 R8 built 34cbbc2 (bare key_args resolved via rule action, draft B43b). K8-6 test bug (validate args) sent back to T. Run 2 dir renamed output/v5_rebuild_standin_p4_run2. Run 3 in output/v5_rebuild_standin_p4/: tagger + C1 reused (hash match), C2-C6 fresh.
- 2026-12-19 run 3 C5: hours_since again; S47 again on cancel rule, no transfer exception (2 of 2). Handoff written handoff_part5.md (lead context near 120k).
- 2026-12-19 run 3 build exit 0, 22 rules, 0 stubs. Handing off to a new coordinator session for replay, analysis, report.

## 2026-12-19 part 5
- Run 3 build exit 0, 22 rules, 0 stubs (d7ee897). Replay run 3: 12 blocks, 9 true, 2 false, 1 unclear (part 3: 15 blocks, 8/6/1). Fix 1 and 3 took; fix 2a did not (S47 not on transfer rule, 2 of 2).
- 18fe15d retro fixes (block_view, rule_map, brief lines).
- 8421f39 report_part4.
- dc0c170 replay run 3 analysis, rulings R9-R11 (Fable, minor), retro_part5. M1 parked for user.
- Work done in worktree session-c-p5 (background jobs cannot edit main checkout).

## 2026-12-19 part 6
- 19#7 s26 false block: runtime bug (formula.evaluate bools only; integer helper free_baggage_allowance -> not_bool; r12 blocked every book call). Fix 77c128e (bare names allowed in fact_eval). No new build.
- 4#8 s18 false block: Fable ruled note-only (build/Haiku variance on old gap; confirm question shows no call args). Not M1/M2. Open item.
- 9998c4a retro part 6. 47d822e block_view --vs + analysis brief lines.

## 2026-12-19 part 7
- a0705d1 run 4 replay after 19#7 fix: 168 checks, 158 allow, 10 block; only 19#7 s26 changed (replay_fix_diff.md).
- 69e288d build.py exits 2 before clearing compiled/ when TAU_BENCH_DIR unset; conftest autouse fixture sets it for tests.
- Report report_part6.pdf: 0168016, 5846d5a.
- Parked for user: M1, M2 (Fable pick b); merge v5-extract-p5 -> v5-extract (ff-only); push.
- 2026-12-19 user decisions: M1 defer (tool result is a fact; facts read records). M2 a, leave it; prompt s1-6 stays. Known limit: two-action sentences (S47) not reliably split per action (26#4, 26#13 in run 3; 29#5 in run 4). See ar_rulings_part4.md.
- 2026-12-19 phase 3 final report: notes 85274f4 (gaps), e1fc510 (build); draft 27331b1; Opus review b606fb8 (14 fixes). Sent to user. Index slip fixed 63313e5.

## 2026-12-19 part 9
- Spec fix LOG: L1 36ed6ae (7 edits), L2 0a12854 (13 edits). SHEET: S1 ce17edc (22), S2 c8041cd (23), 0 skipped. P1 rows e6f8863; P3 rows landed in c5b113e (lead's `commit -a`).
- Wave 6: drift_base.txt = c8041cd, contract_drift.sh exit 0, 79d0029.
- Recompile 6ff2a31: 39 pages, 0 errors, 1 overfull fixed, 6 medium fixed, 9 low (1 fixed, 8 open).
- Retro 16461e1; brief fixes 54b0850.
- Waiting on user: U1 (hook; Fable says no), U2 (recheck sheet tags; Fable says defer; candidates in edits_SHEET.md "Not changed here").
