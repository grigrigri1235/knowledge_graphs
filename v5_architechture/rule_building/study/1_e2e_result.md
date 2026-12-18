# Wave 1 result: tracker_v5 end to end, offline, $0

Script: `predicate_correctness/scripts/v5_e2e.py`. Test: `tests/test_v5_e2e.py` (6 tests, with `tests.test_no_gold_scan` all pass).
Run: `~/venvs/tau-bench/bin/python -B scripts/v5_e2e.py --compile smoke` (output in `predicate_correctness/output/v5_e2e/<domain>/`).

## What was run
- Smoke fixtures compiled with the v5_smoke chain (airline: 5 rules, 7 facts, 3 questions; retail: 6 rules, 7 facts, 2 questions). Not written to `data/v5/`.
- There is no `--arms` flag on an offline runner. `tracker/runner/` is the live runner (it plays the agent, so it is paid). The offline replay is `scoring/offline/offline_eval.py`, which has no v5 arm. So the script builds the arm itself: `arms.build("tracker_v5", domain, mode="offline", answers=<v5 hook>, data_dir=<folder>, messages="rule", lazy=True)` and feeds it each saved check (`conv.checks()`), as offline_eval does. Conversations: saved v4 dev conversations (`offline_eval.dev_conversations`), first 3 per domain that have a check of a tool with a rule other than respond.
- Fake backend: `tracker.questions.questions.FakeBackend` (counting subclass from `offline_eval.fake_backend`), policy "yes", in-memory store. The v5 hook is `answers.make_v5_answers(hook, ...)` on it.
- Zero paid calls: no RealBackend or client is built; `offline_eval.safety(True)` refuses network and every LLM call; fake backend calls 50 (all local); network events 0; judge-call counters empty.
- Three workarounds, in the script only (off with `--raw`): W1 validate against the v5 rule set, W2 natural sort of rule ids, W3 fake backend gets the v5 questions doc. Without W1 the arm does not load; without W2 the first check with a rule raises. See bugs.

## Result per conversation (policy yes)
| conversation | actions | checks | blocks | questions asked (fake calls) | v5 ask events | errors by kind |
|---|---|---|---|---|---|---|
| ours.p10_luna_train airline/12/0 | 8 | 8 | 5 | 10 | 5 | none |
| ours.p10_luna_train airline/22/0 | 11 | 11 | 3 | 6 | 3 | none |
| ours.p10_luna_train airline/1/0 | 14 | 14 | 7 | 14 | 7 | none |
| stage_a.luna.tgr_frozen retail/4/0 | 6 | 6 | 3 | 5 | 3 | none |
| stage_a.luna.tgr_frozen retail/0/0 | 7 | 7 | 4 | 4 | 2 | none |
| stage_a.luna.tgr_frozen retail/8/0 | 13 | 13 | 6 | 11 | 6 | none |

Errors by kind = `v4.state_errors` and `v4.fact_errors` of every check record. Both are empty. No check raised.
Rules that blocked: airline C1.r1 (respond), C3.r1 (get_user_details); retail C1.r2 (respond), and with policy "no" also C3.r2 (cancel_pending_order). C3.r1 and C3.r2 of retail were evaluated on cancel_pending_order and allowed (policy yes).

## Pass criteria
| # | criterion | result |
|---|---|---|
| 1 | arm loads the compiled files | PASS, with W1 and with O.json copied to the folder root (bugs 1, 5) |
| 2 | every action checked (tools and respond) | PASS, checks == actions in all 6; respond included. With W2 (bug 2) |
| 3 | at least one rule fires | PASS, 28 blocks. Mostly respond (agent_message_grounded) |
| 4 | at least one question asked through the window rule | PASS, 26 `{"v5":"ask"}` events, window "primary", branches yes (2), unresolved_retry (24) under policy yes; no and no_wide_retry under policy no (sampled on 2 conversations) |
| 5 | zero paid calls | PASS (evidence above) |

## LiveState answer
The offline replay does not read the DB through `live_db.LiveState`. It rebuilds the DB from the saved run.
- `tracker/guard/arms.py:114`: `g.state_source = live_db.offline_source()` (returns None; the info says `"state_source": "rebuilt"`).
- `tracker/guard/fact_pass.py:145`: with no state source, `st = build_state(history, {"tool": tool, "args": args}, domain=domain)`.
- `LiveState` is only reached when `mode == "live"` (`arms.py:112`) with `live_db.bind(env)` in the runner. Not run here.
So the live-DB path is not covered.

## Bugs (repro commands run from `predicate_correctness/`, `P=~/venvs/tau-bench/bin/python`)
1. `arms.py:106` validates the v5 fact file with `FF.validate(fdoc, domain)`, which loads the v4 rule set, rule table and tool kinds of the domain. A v5 folder with a data_dir cannot load for a domain whose names differ from v4's. Repro: `$P -B scripts/v5_e2e.py --folder output/v5_e2e --raw --conv 'stage_a.luna.tgr_frozen|retail/4/0'` -> `FactFileProblem: retail: 31 v5 fact file problems: ["missing fact 'email_identity_provided_by_user' (in the rule set)", ...`. This also breaks the "made-up domain" acceptance test.
2. Vendor TGR sorts rule ids with `key=int` (`vendor/tgr/repro_runtime/aspm.py:82`, `method_tgr/runtime.py:111`, `repro_runtime/mln.py:34`, `shield.py:121,126`). v5 ids are "C1.r2". The first check of an action with a rule raises ValueError, so a guard run crashes (the check is not fail-closed). Repro: `$P -B -c "import sys;sys.path.insert(0,'.');from tracker import env;env.setup_imports('tgr');import json;from method_tgr.rules import to_aspm;print(to_aspm(json.load(open('output/v5_e2e/retail/rule_set.json'))).circuit(['cancel_pending_order']))"` -> `ValueError: invalid literal for int() with base 10: 'C3.r2'`.
3. v5 `ask` events are not in the check record. The guard drains `hook.take_events()`; `record.v4_fields` keeps only v4-style reasks. A run log cannot show which window, branch or quote was used. The script copies them by wrapping `push_event`. Repro: remove the wrapper (`ans.push_event = push` in `run_conversation`); the v5 event count is 0 while asks are > 0.
4. `FakeBackend` "yes" takes its quote from the first quote source and ignores the question's `quote_speaker`. K1 (`agent_message_grounded`) wants an agent quote; the fake quotes the first user message. Result: status `quote_failed`, branch `unresolved_retry`, fact takes the blocking value, even with answer yes. Of 26 events (policy yes): 24 unresolved_retry, 2 yes. Fake "yes" cannot test an allow path for such questions. Repro: `$P -B scripts/v5_e2e.py --folder output/v5_e2e` prints "v5 ask branches".
5. `v5_smoke.py` leaves Stage 1's O (with added helpers) in `<out>/<domain>/stage1/O.json`; the arm reads `<folder>/O.json`, else `O0.json`. Airline then fails to load: `unknown name 'hours_between'`. The script copies the file up. Repro: `$P -B scripts/v5_smoke.py --out /tmp/x; ls /tmp/x/airline` (no O.json), then arms.build tracker_v5 on `/tmp/x/airline`.
6. `make_v5_answers` does not set `backend.doc` (offline_eval's `make_hook` does). `FakeBackend._src` then reads v4's `load_questions()` for quote sources (W3). Minor; likely a v5 qid not in v4's file would mis-quote. Not checked further.

## Not covered
- The live path: `live_db.LiveState`, `live_db.bind(env)`, `live_source`. No env was built.
- The runner path (`run.build_arm`, `make_v5_answers` inside a run unit). The runner is live-only and plays an LLM agent.
- Real model answers. The fake "yes" mostly fails the quote check (bug 4), so the allow path through a resolved yes is thin (2 of 26 events). Policy "no" covers the no and wide-retry branches.
- The "allow" on_unclear branch, the empty-window branch, `unclear` and `bad_quote` policies (script supports `--policy`, not run for the table).
- Block messages as the agent sees them, block memory across conversations, the facts that read the DB for correctness (the smoke rules are small).
- Whether blocks are right. Only that the arm runs and checks every action.

## Rerun after wave 2 (2026-12-18)
Run: `~/venvs/tau-bench/bin/python -B scripts/v5_e2e.py --compile smoke` on the same 6 saved conversations. Policy "yes". No workarounds: the validate wrapper, the push_event wrapper, the O copy-up, the sorted patch, the rule-id workaround and the backend.doc set are all gone, and the `--raw` flag with them.
What the script now uses: smoke Stage 0 tags from the real tagger (`tagger.make_tagger` on a fake backend that returns `tests/fixtures/v5_smoke/<domain>/tags.json`, written from tool names and descriptions); `O.json` and `policy.txt` written at the domain root by v5_smoke; events from `rec["v4"]["v5_events"]`; rule ids mapped through `rule_set["rule_ids"]`; `make_v5_answers` sets `backend.doc`; fake question backend `make_v5_fake` answers yes with a verbatim quote from the latest message of the required speaker in the window, and no when the window has none.

| # | criterion | result |
|---|---|---|
| 1 | arm loads the compiled files | PASS (6 of 6, no wrapper) |
| 2 | every action checked | PASS (checks == actions in all 6, none raised) |
| 3 | a rule fires | PASS (13 blocks) |
| 4 | a question asked through the window rule | PASS (26 ask events) |
| 5 | zero paid calls | PASS (network events 0, judge calls {}, fake backend calls 26, all local; state source "rebuilt") |

| conversation | actions | checks | blocks | asks (fake calls) | ask events | yes-resolved | unresolved |
|---|---|---|---|---|---|---|---|
| ours.p10_luna_train airline/12/0 | 8 | 8 | 1 | 5 | 5 | 4 | 0 |
| ours.p10_luna_train airline/22/0 | 11 | 11 | 1 | 3 | 3 | 2 | 0 |
| ours.p10_luna_train airline/1/0 | 14 | 14 | 2 | 7 | 7 | 6 | 0 |
| stage_a.luna.tgr_frozen retail/4/0 | 6 | 6 | 2 | 3 | 3 | 2 | 0 |
| stage_a.luna.tgr_frozen retail/0/0 | 7 | 7 | 3 | 2 | 2 | 1 | 0 |
| stage_a.luna.tgr_frozen retail/8/0 | 13 | 13 | 2 | 6 | 6 | 5 | 0 |

Totals: 20 events resolved yes (20 with a valid quote), 6 resolved no, 0 unresolved (was 24 of 26 unresolved in wave 1). Branches: yes 20, no 6. Rules that blocked (readable ids): C1.r1 4, C1.r2 6, C7.r2 1. Blocks fell from 28 to 13 because the allow path now runs (a resolved yes lets the action through).
Bugs 1 to 6 are fixed on this path. Bug 2 (vendor `key=int`) is fixed by digit rule ids in the files.
New breaks: none seen. Not covered still: the live DB path, the runner path, real model answers, `unclear` and `bad_quote` policies.
