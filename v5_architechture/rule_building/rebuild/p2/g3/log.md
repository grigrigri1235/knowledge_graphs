# G3 log (lead)

## 2026-12-19
- Worktrees: `/home/azureuser/wt/v5-p2-g3` (branch `v5-p2-g3`), `/home/azureuser/wt/v5-p2-g3-tests` (branch `v5-p2-g3-tests`), both from `v5-extract@bae2e0c`.
- Lane brief: `RB/p2/g3/lane_brief.md`.
- Lead decided: trace rows are written at the end of each case file; the lead joins them into `trace_rows.md`. Case-side open points go to `RB/p2/g3/notes/<module>.md` in the tests worktree; the lead moves them to `amendment_requests.md` / `user_questions.md`.
- Lead decided: Opus builder for paid_gate and guard only (as the user's first message says). fact_eval gets a Sonnet builder and an Opus reviewer, even though `module_map.md` pairs it with guard.
- conversation LEAD-1..3 ruled (see tests worktree `RB/p2/g3/notes/conversation.md`). LEAD-3: a dict `arguments` is taken as args, because real saved runs may store dicts and treating them as errors would change guard results.
- questions: case review done (170 cases, 5 slices). G3-A1, G3-A2 raised. LEAD 1-4 accepted as suggested.
- state: case review done (118 cases, 3 slices). Reviewer LEAD rulings accepted (tests worktree notes/state.md). For Session C: module_map drops the `o` parameter of `source_for`; contract and skeleton have it.
- 2026-12-19: disk filled (0 MB) mid-run; user freed space. All files checked: py_compile OK, 323 new tests fail only with NotImplementedError. Lead rulings for case/test agents: tests worktree RB/p2/g3/notes/lead_rulings.md. Replay A1-A3 and window A1 adopted provisionally so lanes keep moving; listed in amendment_requests G3-A3..A7 and user_questions Q1-Q3.
- conversation: ACCEPTED (reviews/conversation_2.md), 127/127 tests, commits fa650bd + 666557a.
- 2026-12-19: window builder ran git stash in the shared worktree (restored, stash empty after). Lane brief now forbids stash/checkout/reset/restore.
- state: builder found state.py at 0 bytes (disk-full loss), rewrote; 130/130. Event args key: Arg .name if present else .path. For Session C: fact_eval FE-171 assumes pending key = compiled Bind.arg; guard writes Arg.path; stage2 must compile Bind.arg as the O Arg.path.
- paid_gate: 97/100 at commit above. Lead accepts: network tools refused even with allow_subprocess=True (stricter than LEAD-3).
- window review 1: FIX (has_id Unicode). Lead ruled L-a (F6.48 key filter as written), L-b (try next file), L-c; cases WN-193..200 added via tests worktree lead_rulings.md.
- state review 1: FIX. Fixes 1-3 taken (copy cost, weak refs, non-dict/list table → ReadUnknown). Fix 4 deferred (Arg.name gap). Cases ST-119..124 added. Conftest switched to v5.paid_gate (991c075).
- 2026-12-19 handoff: lead context past the new 120k limit. next_time_g3.md written. Running at handoff: Fable paid_gate review, Fable FE-049 arbiter.
- 2026-12-19: user answered Q1-Q3 yes. Continue in this session (no handoff). Priority: merge paid_gate into v5-extract once accepted, tell G1.
- 2026-12-19 PAUSE (planning session: usage limit). No new agents. State:
  - ACCEPT: conversation, questions (questions_2; json fence 6a8e2d6 + QS-192/193 after it, not re-reviewed), window (window_2), state (state_2).
  - FE-049 test fixed per arbiter; fact_eval 210/210, questions 195/195 (404 together).
  - Still running at pause: Fable paid_gate review (reviews/paid_gate_1.md), Fable guard review (guard_1.md), Fable arbiter RP-050/070/071 (disputes.md), Opus fact_eval review (fact_eval_1.md), Opus replay review (replay_1.md).
  - On resume: read those 5 files; fix batch; merge paid_gate into v5-extract first and tell "G1 stages 0-1 rebuild"; then the rest.
- RP-050/070/071 ruled (arbiter): the tests are wrong; step = Step.index. On resume a tests-worktree writer fixes those three tests per the ruling in disputes.md. Amendment for Session C: errors.jsonl `step` wording and case row RP-050.
- replay review 1: FIX (3: forbid_reads fragments to install, gate_refused = count delta, set_answers try/except fails open). Lead: take all 3; B5 wording to amendment_requests on resume. Case ideas RP-102..106 (ids clash with existing RP-102..104; renumber RP-105..109).
- fact_eval review 1: FIX (5; no fail-open). Lead: take all 5 on resume. G3-A1 divergence (fact_eval set allow = not blocking value; questions set allow uses allow[fact]) stays with Session C; fact_eval applies set answers itself, so questions' path is not used by fact_eval.
- paid_gate review 1 (Fable): FIX, 7 fixes (audit hook liveness, multiprocessing spawn, pre-imported grpc/pycurl/uvloop + held shared_llm refs, import_module with finder removed, argv word scan false refusal, dir_fd paths). Lead items: PG-089 flaky (fragment 'z' vs mktemp basetemp), conftest passes '_llmcache' as fragment (drop it), reused --basetemp gives 69 errors. On resume: Opus builder applies 1-7, a test-infra agent fixes conftest + a tests-worktree writer fixes PG-089; Fable re-review; then merge paid_gate first.
- 2026-12-19 resume rules (planning session, user OK): stay paused until told. Then: no new case lists or tests; one builder per module; one code review per module, no re-review (tests + grep of fixed lines decide); disputes batched to one Opus arbiter; few lead turns, batches. Priority: paid_gate fixes + merge first, then guard, fact_eval, replay. Case ideas from reviews (RP-105..109, paid_gate M1-M14) are dropped under rule (1); exception allowed only for the 3 replay tests the arbiter ruled wrong and PG-089 flake, which are fixes to existing tests.
- guard review 1 (Fable): FIX, 1 should-fix (load must check every rule is in a circuit and every circuit key is an O action, else GuardLoadError; today such a rule is never selected → no_rule allow) + 5 low (bad id ValueError → GuardLoadError; except Exception lets SystemExit/_Abort through; ...). On resume: Opus builder applies all. L1 → user_questions Q4.
