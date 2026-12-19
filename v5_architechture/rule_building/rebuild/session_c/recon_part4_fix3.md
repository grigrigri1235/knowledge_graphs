# Recon part 4, fix 3: K3 window searches the whole chat

## 1. How a window is chosen today
- `window.py:223 windows(conv, step, pending, o, words)` takes NO question entry. One call per check, shared by every question (`guard.py:383-387` memo; `fact_eval.py:716-719` `st.windows`). Contract `window.md` B1: "takes no item".
- Order: floor (`_floor` :194) → last 8 msgs after floor (`SPAN`, :245) → match ids (`_match_ids` :157) → counted mention (:247-260) → else fallback (:261-270).
- Match ids come only from the pending call's type-referring args (reservation ids, user ids...). Not from the question text. For `book_reservation` (create) they are the non-owner `refers_to` args (`window.md` B15).
- 3-message fallback trigger (`window.py:261-270`, B49-B50): no counted mention. Window = last agent msg + last `FALLBACK_USER_TURNS`=2 user msgs, after the floor. Hit when ids are empty, or no message in the 8-span mentions one, or only agents mention one with no user after.
- `questions.ask` (`questions.py:200`) receives the finished `Windows` and only renders `first`/`retry` (`render_request` :95). It never picks messages. `quote_ok` (:184) checks the quote against the window the call read, speaker = `quote_from`.
- Compiled K3 (`output/v5_rebuild_standin/airline_build/compiled/questions.json`): keys `id,item,facts,question,second,quote_from="agent",key_args=["book_reservation__insurance"],on_unclear="block",allow,skip,skip_value,text_sha256`. No topic, keyword or window field. `key_args` is only rendered into the "Action:" line.
- 19#7: pending book_reservation at msg 26. Ids found but not in the 8-span → fallback = agent msg 24 + user msg 23 (+ earlier user). Insurance offer is agent msg 22. Not shown.
- 8#12 (guard case): no agent message mentions insurance at all (only the tool output at 9/23/25).

## 2. Where the topic comes from
Nothing carries it today. Options:
- A. No topic: for `quote_from="agent"` questions in a fallback, widen to ALL agent messages after the floor (plus the same last-2 user turns). Code only. Cost grows with agent message length. Nothing in the chat is filtered.
- B. Topic from `key_args` path tail ("insurance"). Code only but fragile (K3-only luck; other questions have `[]`).
- C. New optional entry field (e.g. `topic_words: [str]`) written by the builder; code keeps agent msgs that contain a word (case-insensitive, whole word), fallback if none. Touches: Stage 1 / draft output (`draft.py:~634`, where `quote_from` is built), builder prompt, `ontology/__init__.py:125` (non_code key list) and `:803` check, `stage2/checker.py:14` (`Q_KEYS`), `stage2/questions_file.py:18`, `questions.py:58/_check_entry`, contracts `questions.md` (entry fields, ~line 133), `draft.md`, `stage2.md`. Also bumps `text_sha256` inputs if the field is hashed.
- Fix is code-only under A or B; C needs schema + prompt + contracts. Never hand-edit compiled output; compiled files change only by rebuilding.
- Lead pick: A with a cap (see §5). Reason: no new builder duty, the stand-in build is unaffected, and the judge sees what the agent said. Reply to "topic" upgrades later if cost bites.

## 3. Tests that pin current behavior (`predicate_correctness/tests/v5/`)
- `test_window_a..f.py`, `test_window_sc_review.py` (~166 tests). Fallback pins: B49-B53, B61-B64, e.g. last-agent + 2 users. Run `grep -n fallback test_window_*.py` (27 hits). Under A, `windows()` itself stays unchanged, so these stay green.
- `test_questions_a..e.py`: build `Windows` by hand, so unaffected.
- `test_fact_eval_*.py` (`_ask_once`) and `test_guard_b/c.py`, `test_e2e_*`: use `windows()` through the guard. Any that assert the exact request text for a `quote_from="agent"` fallback case would change. Not enumerated; the builder runs `new_failures.sh`.
- Contract changes: `window.md` B1 ("takes no item") and B50/B51 if `windows()` gets the entry; `questions.md` if the widening lives in `ask`.

## 4. Blind test proposal
- Layer: guard/fact_eval seam (`FakeConv` + fake backend that records `request["user"]`), pattern from `test_window_f.py` fakes and `test_questions_a.py` FakeB. Not unit `windows()`: that API has no entry and shared windows are the point.
- Inputs (row 6, 19#7 shape, shortened): talks idx 1 user "rebook to JFK"; 2 agent "...add travel insurance for $30?"; 3 user "no"; 4 agent "Plan: round trip ... $x"; 5 user "Use the Visa, no thanks"; 6 agent "Please confirm"; 7 user "yes". Pending `book_reservation`, no done writes, ids not in the 8-span (fallback). Entry: `quote_from="agent"`, `key_args=[]`. Pad with ≥4 more msgs so msg 2 is outside "last agent + 2 users".
- Expect: request `user` text for K3 contains the line `agent: ...add travel insurance for $30?`. Backend answers yes with that quote → quote check passes → fact true.
- Fails today: the window is msgs 6,5,7 only; the backend never sees msg 2 (behavior reason, not an error).
- Guard case (row 14, 8#12): same shape with NO insurance word in any agent msg. Expect: the window request still has no insurance line; backend "no" → K3 false, block stays. Passes today and after (regression guard). Add a second guard: `quote_from="user"` question in fallback keeps the 3-message window exactly (other questions unchanged).

## 5. Risks
- Prompt size: all agent msgs in a long chat (30+ msgs, long tables). Cap needed: e.g. newest N agent msgs or a char limit. Ruling on N not made.
- Other questions affected: any `quote_from="agent"` or `"either"` question in fallback. In the stand-in rules that is K3 (rule 13) and maybe K5-style items; check `questions.json` `quote_from` counts before building.
- Floor still applies: msgs at or before the floor never enter (B51). Keep it.
- Cache keys change (`request_key` hashes the request): old replay answers are stale for those questions. Re-run stand-ins answer once; fine.
- `quote_from="user"` questions (K1, K2, K5) are not helped. K2's window is the other agent's task: it needs tool output + transfer summary, which `Window` drops by B3 (no tool text). That is a bigger window change in the same `windows()`/`Window` area. Overlap: if the K2 fix changes how `windows()` gets the `Window`/entry (e.g. per-entry windows, or a `Msg` kind for tool output), fix 3 should use the same hook. Plan them together, one signature change, not two.

## 6. Rulings
User ruling (pipeline matter):
- Does `windows()` get per-question input (contract `window.md` B1 changes), or is the widening added after it in `fact_eval`/`ask`? Also whether to add the builder field `topic_words` (option C).
Lead pick:
- Option A vs B, the cap on agent msgs, test layer, and wording of the new contract rows (suggest B-rows next to B50).
