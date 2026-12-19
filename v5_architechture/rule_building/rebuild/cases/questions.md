# Cases: questions (prefix QS)

Conventions. Tests use their own `FakeB` (a class with `complete(key, request)`, scripted replies, records calls), never `v5.backends.FakeBackend`. `Msg`, `Window`, `Windows`, `Pending` come from `v5.window` dataclasses. Reply JSON shorthand: `Y("q")` = `{"answer":"yes","quote":"q"}`, `N` = `{"answer":"no"}`, `U` = `{"answer":"unclear"}`. Default entry E: id K1, facts [f], question "Q1?", second "Q2?", quote_from user, key_args [], on_unclear block, allow {f: true}. Default window: user msg "I agree to it" (pos 0). Default pending: action `send`, args {}, reply_text None.

## Slice A: ask call table, on_unclear (QS-001..035, 067..075)

| id | input | expected | facts |
|---|---|---|---|
| QS-001 | T1: call 1 = Y("I agree"), retry window exists | outcome yes, answer yes, branch yes_first, 1 call (backend called once), quote "I agree" | F6.70, F6.71 |
| QS-002 | T1 with no retry window | same as QS-001, 1 call | F6.70 |
| QS-003 | T2: call 1 = N, retry None | outcome no, answer no, branch no_first, calls len 1, quote None | F6.71 |
| QS-004 | T3: call 1 = N, retry exists, call 2 = Y(passing quote on retry window) | outcome yes, branch retry, 2 calls; call 2 request user text starts `Question: Q1?` (wording 1) and shows retry window lines | F6.72 |
| QS-005 | T3: call 1 = N, call 2 = N | outcome no, branch retry, 2 calls | F6.72 |
| QS-006 | T3: call 1 = N, call 2 = U; entry on_unclear allow, allow {f: true} | outcome no, answer no (not unclear, not unclear_allow), branch retry | F6.72, F6.76 |
| QS-007 | T3: call 1 = N, call 2 = invalid text "banana" | outcome no, branch retry, calls[1].status invalid | F6.72, F6.69 |
| QS-008 | T3: call 1 = N, call 2 = Y with quote not in retry window | outcome no, calls[1].status quote_failed | F6.72, F6.82 |
| QS-009 | T4: call 1 = U, retry exists, call 2 = Y(quote in retry window) | outcome yes, branch second, 2 calls; call 2 user text starts `Question: Q2?` and shows retry window | F6.73 |
| QS-010 | T4: call 1 = U, call 2 = N | outcome no, answer no, branch second | F6.73 |
| QS-011 | T4: call 1 = U, call 2 = U, on_unclear block | answer unclear, outcome unclear_block, branch second | F6.73, F6.77 |
| QS-012 | T4: call 1 = Y with quote failing in first window (unresolved), retry exists, call 2 = Y ok | outcome yes, branch second, calls[0].status quote_failed | F6.69, F6.73 |
| QS-013 | T4: call 1 = invalid reply, call 2 = N | outcome no, branch second, calls[0].status invalid | F6.69 |
| QS-014 | T5: call 1 = U, retry None, call 2 = Y(quote in first window) | outcome yes, branch second; call 2 sends `Q2?` on first window text | F6.74 |
| QS-015 | T5: call 1 = U, retry None, call 2 = U, on_unclear allow, allow {f: true} | answer unclear, outcome unclear_allow | F6.74, F6.76 |
| QS-016 | T5: call 1 = Y with failed quote, retry None, call 2 = N | outcome no, branch second | F6.69, F6.74 |
| QS-017 | Never a 3rd call: every reply U, retry exists | backend called exactly 2 times | F6.66 |
| QS-018 | Never a 3rd call: call 1 N, retry exists, call 2 N | exactly 2 backend calls | F6.66 |
| QS-019 | Call 1 sends question wording 1 on first window: backend request 1 user text first line `Question: Q1?` | matches | F6.67 |
| QS-020 | `second` equals `question` ("Q1?"), call 1 U, call 2 sent as is | 2 calls; both requests carry `Question: Q1?` | G6.33 |
| QS-021 | `second` is "" and call 1 unresolved | raises QuestionEntryError at call 2; backend called once | G6.33 |
| QS-022 | `second` is "" but call 1 = Y ok | no error, outcome yes | G6.33 |
| QS-023 | on_unclear "allow", allow {f: true}, answer unclear (T5) | outcome unclear_allow | F6.76, F7.39 |
| QS-024 | on_unclear "block", answer unclear (T5) | outcome unclear_block (detail not asserted: contract does not fix it) | F6.77 |
| QS-025 | on_unclear "allow", allow {} while facts [f] | outcome unclear_block, detail "no allow entry" | F6.78, F7.41 |
| QS-026 | on_unclear "allow", facts [f, g], allow {f: true} (g missing) | unclear_block, detail "no allow entry" | F6.78, F7.41 |
| QS-027 | on_unclear "allow", allow {f: "yes"} (non-bool) | unclear_block | F6.80, F7.42 |
| QS-028 | on_unclear "allow", allow is a list, not a mapping | unclear_block | F7.42 |
| QS-029 | on_unclear "allow", allow {f: false} | unclear_allow (value not read) | F6.80, F7.40 |
| QS-030 | on_unclear "allow", facts [f, g], allow {f: true, g: false} | unclear_allow | F6.79, F7.40 |
| QS-031 | on_unclear key missing, answer unclear | unclear_block, detail "bad on_unclear" | F6.79 |
| QS-032 | on_unclear "ALLOW" (other string) | unclear_block, detail "bad on_unclear" | F6.79 |
| QS-033 | on_unclear 1 (non-string) | unclear_block, detail "bad on_unclear" | F6.79 |
| QS-034 | on_unclear "allow" and final answer yes | outcome yes (on_unclear not involved) | F6.75 |
| QS-035 | on_unclear "allow" and final answer no | outcome no | F6.75 |
| QS-067 | T4: call 1 = U, retry exists, call 2 = Y with quote not in retry window, on_unclear block | answer unclear, outcome unclear_block, branch second, calls[1].status quote_failed (failed yes is never yes) | F6.73, F6.69 |
| QS-068 | T4: call 1 = U, call 2 = invalid "banana", on_unclear block | answer unclear, outcome unclear_block, calls[1].status invalid | F6.73, F6.69 |
| QS-069 | T5: call 1 = U, retry None, call 2 = Y with quote not in first window | answer unclear, outcome unclear_block | F6.74, F6.69 |
| QS-070 | T4: call 1 = U, call 2 = U, on_unclear allow, allow {f: true} | answer unclear, outcome unclear_allow, branch second | F6.73, F6.77 |
| QS-071 | T3 with `second` = "": call 1 = N, retry exists, call 2 = N | no error; outcome no; call 2 user text starts `Question: Q1?` | G6.33, F6.72 |
| QS-072 | on_unclear allow, entry has no `allow` key, answer unclear (T5) | outcome unclear_block | F6.78, F7.40 |
| QS-073 | on_unclear allow, allow {f: 1} (int, not bool), answer unclear | outcome unclear_block | F7.40, F7.42 |
| QS-074 | on_unclear allow, facts [f], allow {f: true, other: "x"}, answer unclear | outcome unclear_allow (only names in facts are checked) | F6.77 |
| QS-075 | T4: call 1 = `{"answer":"yes","quote":"I agree","why":"x"}` (extra key), retry exists, call 2 = N | calls[0].status invalid; call 2 user text starts `Question: Q2?`; outcome no, branch second | F6.69, G6.8 |

## Slice B: empty window, set answer, no backend, errors (QS-036..066, 076..079)

| id | input | expected | facts |
|---|---|---|---|
| QS-036 | Empty window (first.msgs == ()), action send | no backend call, outcome no, answer no, branch empty_window, calls == (), quote None | F6.88 |
| QS-037 | Empty window with retry window that has messages | still empty_window, no call (retry ignored) | F6.88 |
| QS-038 | Empty window, on_unclear allow, allow ok | outcome no, not unclear_allow | F6.88, F7.41 |
| QS-039 | Empty first window, action respond, reply_text "Sure, deleting it" | call 1 is made; user text has `pending reply:` block and `Conversation:` with zero lines | F6.89 |
| QS-040 | Empty first window, action respond, reply_text "" | empty_window, no call | F6.88, F6.89 |
| QS-041 | Empty first window, action respond, reply_text None | empty_window, no call | F6.88 |
| QS-042 | Empty first window, action send with non-empty reply_text (not respond) | empty_window (reply_text ignored for non-respond) | F6.88, G6.26 |
| QS-043 | Empty window result, windows.kind "empty" | result.window_kind == "empty" | F6.15 |
| QS-044 | Non-empty result with kind "mention" | result.window_kind == "mention"; kind "fallback" copied too | F6.15, G6.28 |
| QS-045 | set_answer "block" | no backend call, branch set_answer, calls == (), quote None. Outcome and answer: BLOCKED (notes AMENDMENT 1) | F6.91 |
| QS-046 | set_answer "allow" | same as QS-045 (outcome/answer BLOCKED), no backend call | F6.91 |
| QS-047 | set_answer "block" with empty window | branch set_answer (beats empty_window) | F6.91 |
| QS-048 | set_answer with backend None | branch set_answer, no error | F6.91 |
| QS-049 | set_answer with a cache dict | cache stays empty and unread | F6.91 |
| QS-050 | set_answer "yes", "no", "unclear", "maybe" (one test each or parametrized) | raises QuestionEntryError; backend not called | F6.91 |
| QS-051 | set_answer "block" with two entries: question "Is X?" and question "Is X NOT true?" | both results equal except qid-free fields: same outcome, branch set_answer, no call (no inversion by text). Exact outcome value BLOCKED (AMENDMENT 1) | F6.92 |
| QS-052 | backend None, no set_answer, non-empty window | outcome error, branch error, detail "no backend", answer None | F7.38 |
| QS-053 | backend None, empty window | outcome error (no-backend check beats empty window) | F7.38 |
| QS-054 | Backend raises RuntimeError("boom") at call 1 | outcome error, branch error, detail == "boom", answer None | F6.80 |
| QS-055 | Call 1 U, backend raises at call 2 | outcome error, not unclear/call-1 answer | F6.80 |
| QS-056 | Call 1 N with retry, backend raises at call 2 | outcome error (not no) | F6.80 |
| QS-057 | Backend raises BackendError subclass (plain `BackendError("x")`) | outcome error | F6.80 |
| QS-058 | Backend raises `PaidCallRefused` | propagates out of `ask` unchanged (same object) | F6.80 |
| QS-059 | Backend raises `AnswerPending` | propagates out of `ask` | G6.9 |
| QS-060 | Backend raises `StaleAnswer` | propagates out of `ask` | G6.9 |
| QS-061 | Error is not retried: backend raising at call 1 is called once | 1 backend call | F6.80 |
| QS-062 | qid in result equals entry["id"] | "K1" | F6.6 |
| QS-063 | Entry missing `question`, backend given, non-empty window, no set_answer | QuestionEntryError; backend not called | F6.6 |
| QS-064 | Entry missing `id`, backend given, non-empty window, no set_answer | QuestionEntryError; backend not called | F6.6 |
| QS-065 | Outcome mapping: result.answer for T4 U/U is "unclear", answer for error is None | matches | F6.75 |
| QS-066 | `ask` called twice with same inputs and no cache: two independent results, no state | equal results, backend called twice as many | G6.27 |

| QS-076 | backend None, no set_answer, cache pre-filled with the call 1 key -> valid yes reply | outcome error, detail "no backend", branch error (no-backend check comes before cache use) | F7.38 |
| QS-077 | action respond, reply_text "I removed it", first window empty, quote_from agent, call 1 = Y("removed it") | outcome yes, branch yes_first, 1 call (quote from the pending reply counts) | F6.85, F6.89 |
| QS-078 | call 1 = U, backend raises `PaidCallRefused` at call 2 | propagates out of `ask` (same object) | B-X31 |
| QS-079 | call 1 = N, retry exists, backend raises `AnswerPending` at call 2 | propagates out of `ask`; no QResult | G6.9 |

## Slice C: render, key, parse (QS-101..139)

| id | input | expected | facts |
|---|---|---|---|
| QS-101 | render_request returns dict with exactly keys system, user; system == SYSTEM_PROMPT | matches | F6.6 |
| QS-102 | render_request(...)["system"] equals the 7-line contract text, typed out as a literal in the test (first line `You check one yes/no question about a conversation between a user and an agent.`, last line ends `something the user said.`) | exact equality. (Test through render_request so it fails on the skeleton) | F6.6 |
| QS-103 | render_request user text layout, key_args [], quote_from user, one user msg | lines exactly: `Question: Q1?` / `Quote from: user` / `Action: send` / `Conversation:` / `user: I agree to it` | F6.63, G6.10 |
| QS-104 | quote_from agent | line `Quote from: agent` | F6.6 |
| QS-105 | quote_from either | line `Quote from: user or agent` | F6.6 |
| QS-106 | wording 2 | first line `Question: Q2?` | F6.68 |
| QS-107 | key_args ["path"], args {"path": "/tmp/x", "mode": "w"} | `Action: send path=/tmp/x`; `mode` not present anywhere | F6.61, F6.64 |
| QS-108 | key_args ["a","b"] | `Action: send a=1 b=2` order of key_args | F6.64 |
| QS-109 | non-str value int 5, bool true, None, list [1,"é"], dict | `n=5`, `n=true`, `n=null`, `n=[1,"é"]` (compact, no ascii escape), `n={"k":1}` | B-X29 |
| QS-110 | str value with spaces and unicode "héllo wörld" | written as is: `name=héllo wörld` | B-X29 |
| QS-111 | key_args name absent from pending.args | `name=<missing>` | F6.64 |
| QS-112 | key_args with 3 names, via `ask` with a backend | QuestionEntryError; backend not called | F6.64 |
| QS-113 | key_args [] and args non-empty | action line only `Action: send`; no arg values anywhere in text | F6.63, F6.61 |
| QS-114 | Full args never shown: key_args ["a"], args {"a":1,"secret":"zzz"} | "zzz" not in user text | F6.61 |
| QS-115 | action respond, reply_text "Done, I removed it" | `Action: respond` then block `pending reply:` followed by the reply text on the next line, before `Conversation:` | F6.62, G6.26 |
| QS-116 | action not respond, reply_text set | no `pending reply:` block | F6.62 |
| QS-117 | respond with reply_text None, non-empty window | no `pending reply:` block (reply_text "" not tested: notes LEAD 3) | F6.62 |
| QS-118 | Window of user, agent, user msgs | lines `user: ...`, `agent: ...`, `user: ...` in order | G6.10 |
| QS-119 | Long message (5000 chars) | appears untruncated | G6.10 |
| QS-120 | Message text with newlines and unicode | text unchanged in line | G6.10 |
| QS-121 | request_key equals sha256 hex of `json.dumps([qid, wording, system, user], ensure_ascii=False, separators=(",",":"))` computed in test | equal | G6.11 |
| QS-122 | request_key differs for wording 1 vs 2 and for different qid | different | G6.11 |
| QS-123 | request_key is 64 lowercase hex chars; deterministic | true | G6.11 |
| QS-124 | request_key with non-ASCII user text uses ensure_ascii=False | matches expected hash | G6.11 |
| QS-125 | Key passed to backend.complete equals request_key of the request passed; also equals CallLog.key | equal | G6.11 |
| QS-126 | Backend request arg equals render_request output | equal | F6.6 |
| QS-127 | parse_answer('{"answer":"yes","quote":"hi","missing":"m"}') | ("yes","hi","m") | G6.8 |
| QS-128 | parse_answer('{"answer":"no"}') | ("no","","") | G6.8 |
| QS-129 | parse_answer for "unclear" with missing | ("unclear","","text") | G6.8 |
| QS-130 | Surrounding whitespace tolerated | parsed | G6.12 |
| QS-131 | One plain ```` ``` ```` fence around the JSON ("```\n{...}\n```"); and text before the opening fence | fence: parsed; text before fence: None. ```` ```json ```` not tested (notes AMENDMENT 2) | G6.12 |
| QS-132 | Bad JSON "yes" | None | G6.8 |
| QS-133 | Non-object (list, string, number) | None | G6.8 |
| QS-134 | Extra key `{"answer":"no","why":"x"}` | None | G6.8 |
| QS-135 | answer outside set ("maybe", "YES", true, missing) | None | G6.8 |
| QS-136 | quote wrong type (123, null) or missing wrong type | None | G6.8 |
| QS-137 | Prose before the JSON "Answer: {...}" | None | G6.12 |
| QS-138 | Two JSON objects | None | G6.12 |
| QS-139 | Invalid reply in ask gives CallLog status invalid, quote None | matches | G6.8 |

## Slice D: quote_ok (QS-140..165, 191)

| id | input | expected | facts |
|---|---|---|---|
| QS-140 | quote_ok: quote equals whole message from matching speaker | True | F6.82 |
| QS-141 | quote_ok: substring on word boundaries ("agree to") | True | F6.82 |
| QS-142 | quote_ok: "es" from "yes" | False (word boundary) | F6.82 |
| QS-143 | quote_ok: "gree" from "agree" (start not on boundary); "agre" from "agree" (end not on boundary) | both False | F6.82 |
| QS-144 | quote_ok: quote spans two messages | False | F6.82 |
| QS-145 | quote_ok: case difference "I AGREE" vs "i agree" | True | F6.82 |
| QS-146 | quote_ok: whitespace runs and newline in message vs single spaces in quote | True | F6.82 |
| QS-147 | quote_ok: leading/trailing spaces in quote | True (stripped) | F6.82 |
| QS-148 | quote_ok: curly quotes in message `“yes”` / `it’s`, straight in quote | True; and reverse | F6.82 |
| QS-149 | quote_ok: markdown `**` and backticks in message, absent in quote | True | F6.82 |
| QS-150 | quote_ok: `_` `#` `-` kept: quote "snake_case" vs message "snakecase" | False; message "snake_case" quote "snake_case" True | F6.82 |
| QS-151 | quote_ok: empty quote and whitespace-only quote | False | G6.8 |
| QS-152 | quote_ok: quote not in window at all | False | F6.82 |
| QS-153 | quote_ok: quote only in other window (not the one passed) | False | F6.82 |
| QS-154 | quote_ok speaker user: quote only in agent message | False | F6.83 |
| QS-155 | quote_ok speaker agent: quote only in user message | False; in agent msg True | F6.83 |
| QS-156 | quote_ok speaker either: matches in user msg, and in agent msg | both True | F6.83 |
| QS-157 | quote_ok speaker "both" / "" / "User" | False (no widening) | F6.84 |
| QS-158 | yes with bad quote_from in ask: unresolved, call 2 made | status quote_failed | F6.84 |
| QS-159 | respond, quote_from agent, quote in pending.reply_text only (window has no such text) | True | F6.85 |
| QS-160 | respond, quote_from either, quote in reply_text | True | F6.85 |
| QS-161 | respond, quote_from user, quote only in reply_text | False | F6.85 |
| QS-162 | non-respond action with reply_text containing quote, quote_from agent | False | F6.85 |
| QS-163 | respond, quote spans last window agent msg and reply_text | False | F6.85 |
| QS-164 | quote "user" / "agent" / "User:" / "agent:" with a matching-speaker message containing that word | all False | F6.86 |
| QS-165 | quote "user said yes" with matching message | True (label rule only for bare label) | F6.86 |
| QS-191 | quote_ok: message "I agree, fine." quote "I agree" (word followed by punctuation) | True |

## Slice E: quote check in ask, CallLog, cache, misc (QS-166..190)

| id | input | expected | facts |
|---|---|---|---|
| QS-166 | ask: yes with empty quote string | unresolved, calls[0].status quote_failed, T4/T5 path | F6.7, G6.8 |
| QS-167 | ask: quote check applies to call 2 yes (T3): bad quote → no | outcome no | F6.7 |
| QS-168 | ask: `no` or `unclear` with a bogus quote | no quote check, status no / unclear | F6.7 |
| QS-169 | ask T3: call 2 quote valid only in first window, not retry | quote_failed → no | F6.82 |
| QS-170 | ask T5: call 2 quote valid only in first window | yes (call 2 reads first window) | F6.82 |
| QS-171 | ask T1: call 1 quote valid in retry window only | quote_failed, goes T4 | F6.82 |
| QS-172 | CallLog fields for T4 and for T5 | T4: wording (1,2), window ("first","retry"), cached False; T5: wording (1,2), window ("first","first") | F6.68 |
| QS-173 | CallLog quote set for yes status, None for others | matches | F6.7 |
| QS-174 | QResult.quote is the deciding yes quote (call 2 quote in T3), None for no outcome | matches | F6.7 |
| QS-175 | cache given, empty: after success, cache[key] == raw reply text | stored raw (including fence) | G6.11 |
| QS-176 | cache hit: backend not called, calls[0].cached True, result same | matches | G6.11 |
| QS-177 | cache hit is re-parsed and re-quote-checked: cached yes whose quote fails in new window | quote_failed | G6.11 |
| QS-178 | cached invalid reply is stored raw and parsed again as invalid | status invalid, cached True | G6.11 |
| QS-179 | backend error is not stored in cache | cache empty | G6.11 |
| QS-180 | AnswerPending / StaleAnswer not stored; earlier successful call 1 stays | cache has key 1 only | G6.11 |
| QS-181 | cache hit counts toward calls tuple length | len(calls)==2 with both cached | G6.11 |
| QS-182 | cache None: no cache use, no error | ok | G6.11 |
| QS-183 | Same ask run twice with shared cache: second run backend never called | zero new backend calls | G6.11 |
| QS-184 | Cache key reuse across wording: call 1 and call 2 get different keys | different cache entries | G6.11 |
| QS-185 | Question text "Q1?" with `NOT` word etc.: question text passes through untouched | exact text in user | F2.23 |
| QS-186 | Question about conversation: result only yes/no/unclear_*; answer type never a bool | outcomes within QOutcome | F2.23 |
| QS-187 | allow polarity not read: entry allow {f: false} and yes → outcome yes | yes | F7.40 |
| QS-188 | Empty-window no with on_unclear allow documented limit: no extra belt, outcome no, not error | no | F6.90, F7.43 |
| QS-189 | window_kind copied on set_answer result and on error (no backend) | equals windows.kind | G6.28 |
| QS-190 | detail "" on yes/no outcomes | "" | F6.75 |

## Slice F: fence info string (QS-192, QS-193)

| id | input | expected | facts |
|---|---|---|---|
| QS-192 | parse_answer: reply wrapped in a ```json fence (opening fence with `json` info string) | parsed like a bare ``` fence | F6.82, G6.8 |
| QS-193 | parse_answer: reply wrapped in a ```python fence | None (invalid) | F6.82, G6.8 |

## Trace rows
F6.6 -> QS-062..064, 101..102, 126, 173 · F6.7 -> QS-166..168, 173, 174 · F6.15 -> QS-043, 044 · F6.61 -> QS-107, 113, 114 · F6.62 -> QS-115..117 · F6.63 -> QS-103, 113 · F6.64 -> QS-107, 108, 111, 112 · F6.66 -> QS-017, 018 · F6.67 -> QS-019 · F6.68 -> QS-106, 172 · F6.69 -> QS-007, 012, 013, 016 · F6.70 -> QS-001, 002 · F6.71 -> QS-001..003 · F6.72 -> QS-004..008 · F6.73 -> QS-009..013 · F6.74 -> QS-014..016 · F6.75 -> QS-034, 035, 065, 190 · F6.76 -> QS-006, 015, 023 · F6.77 -> QS-011, 024 · F6.78 -> QS-025, 026 · F6.79 -> QS-030..033 · F6.80 -> QS-027, 029, 054..058, 061 · F6.82 -> QS-008, 140..153, 169..171 · F6.83 -> QS-154..156 · F6.84 -> QS-157, 158 · F6.85 -> QS-159..163 · F6.86 -> QS-164, 165 · F6.88 -> QS-036..038, 040..042 · F6.89 -> QS-039, 040 · F6.90 -> QS-188 · F6.91 -> QS-045..050 · F6.92 -> QS-051 · F7.38 -> QS-052, 053 · F7.39 -> QS-023 · F7.40 -> QS-029, 030, 187 · F7.41 -> QS-025, 026, 038 · F7.42 -> QS-027, 028 · F7.43 -> QS-188 · F2.23 -> QS-185, 186 · G6.8 -> QS-127..139, 151, 166 · G6.9 -> QS-059, 060 · G6.10 -> QS-103, 118..120 · G6.11 -> QS-121..125, 175..184 · G6.12 -> QS-130, 131, 137, 138 · G6.26 -> QS-042, 115 · G6.27 -> QS-066 · G6.28 -> QS-044, 189 · G6.33 -> QS-020..022 · B-X29 -> QS-109, 110 · B-X31 -> QS-058 · Reviewer adds: F6.73 -> QS-067, 068, 070 · F6.74 -> QS-069 · F6.69 -> QS-067..069, 075 · F6.77 -> QS-070, 074 · F6.78 -> QS-072 · F7.40 -> QS-072, 073 · F7.42 -> QS-073 · G6.33 -> QS-071 · G6.8 -> QS-075 · F7.38 -> QS-076 · F6.85 -> QS-077 · F6.89 -> QS-077 · B-X31 -> QS-078 · G6.9 -> QS-079 · F6.82 -> QS-191

## Open points (reviewer rulings)
1. Set-answer outcome (B17 "outcome = set_answer" is not a `QOutcome`, `answer` undefined). Not settled by contract or facts. Moved to notes as AMENDMENT 1. Blocks the outcome/answer asserts of QS-045, 046, 051 only; the rest of those cases stands.
2. Required keys and order. Settled for tests: missing `id` or `question` → `QuestionEntryError` before any backend call (QS-063, 064); key_args > 2 same (QS-112). `on_unclear` and `allow` are not required (B10, B13 give their fallbacks). Order of entry errors vs set answer / no backend, and missing `second`/`quote_from`/`facts`/`key_args`: notes LEAD 1, LEAD 2; no case tests them.
3. Fenced cache raw: settled by B33 ("raw backend text"): stored unmodified (QS-175). T5 call-2 `CallLog.window` = "first" by B26 (QS-172 now covers it).
4. `pending reply:` layout: settled by the Files layout block: header line, then the reply text as is (multi-line kept), then `Conversation:` (QS-115). reply_text "" with a non-empty window: notes LEAD 3.
5. = point 2.
6. ```` ```json ```` fence: B27 says "one surrounding ``` fence; nothing else". Not tested either way. Notes AMENDMENT 2.
7. Test fakes: tests use their own fake backend. Exceptions come from the skeleton: `BackendError`, `AnswerPending`, `StaleAnswer` from `v5.backends`; `PaidCallRefused` from `v5.paid_gate`. Construct them directly; no other code from those modules is used.
8. QS-102 tests SYSTEM_PROMPT through `render_request` so it fails on the skeleton (the skeleton already holds the constant).

## Session C amendment tests (`test_questions_sc_ar.py`)

| id | case | expected | source |
|---|---|---|---|
| QS-SC-1 | `set_answer` block / allow (QS-045/046/051 asserts) | outcome `unclear_block` / `unclear_allow`, answer None, detail `set answer`, branch `set_answer`, calls (), quote None; same with `NOT` in question | G3-A1 |
| QS-SC-2 | ```` ```json ```` fence around valid answer; ```` ```jsonx ```` | parses; `None` | G3-A2 |
