# Recon: Fix 2 (rule 5, transfer_to_human_agents)

Read-only. Paths: PC = `predicate_correctness/`, RB = `v5_architechture/rule_building/rebuild/`, SO = `PC/output/v5_rebuild_standin/`.

## 0. Facts found
- Rule 5 = `C1.r5`, condition `request_outside_agent_scope`, cites S8 only (SO `airline_build/compiled/rule_set.json`).
- S8 is in chunk C1. S47 is in chunk C5 (Cancel flight). The C5 builder cited S46+S47 on `C5.r3` (cancel, `no_segment_used`) = rule 22. It read S47 as "cannot help → cancel blocked" and dropped "transfer is needed" (SO `stage1/stage1_C5.answer.json`).
- `no_segment_used` is already DB code: `all(db('flight', f['flight_number'])['dates'][f['date']]['status'] not in ['landed','flying'] for f in db('reservation', args['reservation_id'])['flights'])`. It reads `args['reservation_id']`, so it cannot serve transfer (transfer has only `summary`).
- DB check: NQNU5R flights HAT214 2024-05-13 and HAT045 2024-05-14 are both `landed` (`third_party/tau2-bench/data/tau2/domains/airline/db.json`).
- O has `transfer_to_human_agents__summary` (call_arg item, layer0). So K2 could list it in `key_args` today, with no code change. The builder did not (`key_args: []`).
- Transfer tool: `effect: null` (tagger left it unknown), arg `summary` has no `refers_to`. So window kind "unknown" finds no ids → always fallback (`PC/v5/window.py:163-169`, `261-270`).
- Correction to standin_results row 4: the 26#4 K2 window DID show "NQNU5R: MCO–SEA, May 13–14; those travel dates have passed" plus "Please cancel IFOYYZ and NQNU5R" (replay request `answers/3b7f7ba0f1…`). Haiku still said no, correctly under the K2 text. The cause there is the missing S47 branch, not the window. 26#13's window (`ab3a906558…`) had no dates.
- 36#3 window: user asks to add insurance; agent says "insurance can't be added after the initial booking". K2's "No:" list has "a request that policy forbids". So the agent's policy framing pushed the no.

## 1. Where each part lives
| part | site | file:line |
|---|---|---|
| a | Stage 1 prompt: rules are constraints, AND-ed; exceptions need a subtype | `PC/v5/stage1/prompt.py:44-53` (_P3) |
| a | Stage 1 runs one chunk at a time; later chunks see earlier rules only as read-only list | `PC/v5/stage1/__init__.py:96-119`; `prompt.py:199-209`; contract `RB/contracts/stage1.md:50` (B1), `:116` (U3) |
| a | Exception pair rule (both set or both null) and parent checks | `PC/v5/draft.py:395-419`; contract `RB/contracts/draft.md:101-103` (B21-B23) |
| a | Exception fold `(P) OR (subtype AND (E))`, broken-exception drop | `PC/v5/stage2/rules.py:48`, `:58`; contract `RB/contracts/stage2.md:70-73` (B9-B12) |
| a | Subtype must bind to the action's target; transfer has none → stub | contract `RB/contracts/stage2.md:102-103` (B35, B36); `PC/v5/stage2/__init__.py:349` `bind_sources` |
| a | draft_checks closure text for exceptions | `PC/v5/draft_checks/__init__.py:427-434`, `:488` |
| a | Code item rule "args['k'] serves only actions with arg k" | `PC/v5/stage1/prompt.py:76-77` (_P8) |
| b | K2 text is LLM output, shaped by question lessons | `PC/v5/stage1/prompt.py:85-174` (_P10), lessons file `v5_architechture/rule_building/specs/question_style.md` (per `stage1.md:112`) |
| b | Rendered question = ask+defs+yes+no+default; key_args in action line | `PC/v5/questions.py:95-120`; contract `RB/contracts/questions.md:103-105` (B28-B30) |
| c | Window holds only user/agent text, never tool output | `PC/v5/window.py:242-243`; contract `RB/contracts/window.md:55` (B3) |
| c | Fallback = last agent msg + last 2 user msgs | `PC/v5/window.py:16`, `:261-270`; contract `window.md:140-141` (B49, B50) |
| c | Only key_args of the call are shown, never full args | `questions.py:108-114`; `questions.md:105` (B30) |

## 2. Change type per part
**a. S47 allow branch.** Not reachable by prompt alone. Why S47 only reached rule 22:
1. Chunks run one by one. C5 cannot edit C1.r5.
2. A new C5 rule on transfer would be AND-ed with rule 5. That narrows, it never widens.
3. The only widening tool is an exception. It needs `exception_subtype` (draft B21). A subtype must bind to the action's target type (stage2 B35). Transfer has no target. So any subtype on transfer becomes a stub.
4. The prompt frames every rule as "one policy constraint" (_P3). It says nothing about "X is needed" sentences that *permit* or *require* an action owned by another chunk's rule.

So "iff + transfer is needed → one rule" needs a code + contract change, then a prompt change. Options:
- **A1 (smallest).** Allow an exception with no subtype: `exception_of` set, `exception_subtype` null. Fold to `(P) OR (E)`. Changes: draft B21 (`draft.py:395-397`), stage2 B9/B10 (`rules.py:48,58`), draft_checks closure (`draft_checks/__init__.py:427-434`), prompt _P3 (+ bump `PROMPT_VERSION`, `prompt.py:15`). Prompt adds: "A sentence in this chunk that says an action of an earlier rule is needed or allowed is an exception of that rule (global id), not a new rule."
- A2. Let a draft amend an earlier rule's condition by global id. Bigger: new draft key, apply order, dispositions.
- A3. Splitter puts all transfer sentences in one chunk. Domain-specific. Not general.
Lead pick: A1. But it weakens a design guard (exceptions waive only for a named subset). So it needs a user ruling.

The new branch atom `segment_used_on_cancel_request` is LLM build output (code item + maybe a question). See §3.

**b. Sharpen K2.** K2 text is LLM output. So the fix is a prompt change in _P10 (a general lesson, not airline words): "For 'outside the scope of your actions': a request that no tool of O can do is outside scope, even if the agent words its refusal as a rule. A request a tool can do but policy forbids is in scope. Name the tools from O; do not paraphrase them." Optional code change instead (lead pick vs user): render the O tool list into scope questions. Not proposed; it needs a way to mark a question as a scope question (schema change).

**c. Widen K2 window.** Three separate pieces:
- c1. Show `summary` arg: prompt/LLM output only (`key_args: ["transfer_to_human_agents__summary"]`). Item already in O. Prompt can say: "For an action whose only args are free text (a summary or a note), list that arg in key_args." No code change.
- c2. Past 3 messages: code + contract change in `window.py:261-270`, `window.md` B49/B50. Same site as Fix 3 (K3).
- c3. Tool output in the window: code + contract change, reverses `window.md` B3 and the questions render (`questions.py:117-119`). Large: tool outputs are long JSON; quote check (`questions.py:184-197`) has no tool speaker. Lead view: skip c3. Put DB facts (flight dates, status) in code (§3), not in the judge's window.

## 3. segment_used as a DB fact
Yes. It can be code, no question:
`any(any(db('flight', f['flight_number'])['dates'][f['date']]['status'] in ['landed', 'flying'] for f in r['flights']) for r in shown_all('reservation'))`
- Uses `shown_all` (records shown in tool outputs, `PC/v5/state.py:250-253`). No `args` read, so it works on transfer.
- Or by date: `date(f['date']) < today`. `f['date']` is `YYYY-MM-DD`, which `date()` parses.
- The catch: "some shown reservation has a used segment" is not "the user asks to cancel that one". So the branch needs `AND user_asks_cancel` (a question, quote_from user). Without it, any chat that showed a past trip allows any transfer. Mismatch risk stays (used trip shown, cancel asked on another). Lead view: acceptable, because transfer `on_unclear` is already `allow`.
- This is LLM build output. The prompt can only steer (e.g. "a fact about a record the call does not name: read it from `shown_all`").

**Overlap with Fix 1 ("now" constant).** `today` already exists: formula value (`PC/v5/formula/check.py:113`), parsed from S1 (`PC/v5/state.py:33-41`), passed in (`PC/v5/fact_eval.py:559`), and the language section tells the builder "today is the policy time" (`language_spec.py:129`). So Fix 1 likely needs no new constant. The catch for Fix 1: `created_at` is `2024-05-13T05:37:57` (with `T`). `date()` accepts only `YYYY-MM-DD` or `YYYY-MM-DD HH:MM:SS` (`PC/v5/formula/evaluate.py:103-110`). So `date(r['created_at'])` gives None and blocks. Fix 1 needs `T` parsing (code + formula contract) or the builder must avoid it. Not checked: whether datetime minus datetime is allowed in the language.

## 4. Tests that pin current behavior
| test | pins | hit by |
|---|---|---|
| `PC/tests/v5/test_draft_c.py:147` DRF_94 | subtype null with exception_of → `exception_pair` | A1 (must change) |
| `test_draft_c.py:153` DRF_95, `:159` DRF_96 | pair rule | A1 (DRF_95 stays) |
| `test_draft_c.py:239-251` | `exception_subtype_missing` | A1 (unchanged if subtype set) |
| `test_stage2_rules.py:239-260` STG2_31..34 | broken exception reasons | A1 (34 = non-subtype name; stays) |
| `test_stage1_c.py:94-180` | prompt has PROMPT_VERSION, "one policy constraint" etc. | a, b, c1 prompt edits (phrase checks) |
| `test_window_a.py:55` | `FALLBACK_USER_TURNS == 2`, `SPAN == 8` | c2 |
| `test_window_e.py:113-131` WN_154..158 | fallback = last agent + 2 users | c2 (and Fix 3) |
| `test_window_c.py:164,168` WN_100/101 | unknown-effect tool floor | c2 if transfer window changes by kind |
| `test_questions_*` (B28-B30) | only key_args shown | c3 only |

## 5. Blind test proposals ($0, deterministic)
**a (from 26#4, 26#13), two layers:**
- T-a1, draft layer (`v5.draft` checks): draft for chunk C5 with rule `{id: r4, action: transfer_to_human_agents, condition: segment_used_on_cancel_request, exception_of: "C1.r5", exception_subtype: null, sentences: [S47]}`, earlier rules = [C1.r5]. Expect: no `exception_pair` problem, rule kept. Fails now: `exception_pair`.
- T-a2, stage2 layer (`compile`): rules [C1.r5 `request_outside_agent_scope` S8, C5.r4 exception as above]. Expect rule 5 condition `(request_outside_agent_scope) OR (segment_used_on_cancel_request)`, sentences [S8, S47], `folded` = [C5.r4], S47 disposition `exception` with rule 5 in rule_ids. Fails now: dropped as `broken exception`.
- T-a3, prompt layer: `system_prompt(o)` contains the new "needed or allowed → exception of the earlier rule" line. Fails now: absent. Weak, but the only check of builder guidance.
- Confirm test (green now, keep as guard): fact_eval on a 26#4-like conv fixture (3 reservation outputs, NQNU5R with `landed` flights in fixture DB), code item from §3 on pending transfer → True. Shows the language can do it. Not red.
**b (from 36#3):** only an LLM build can show K2's new wording. Closest: T-b1 prompt layer: `system_prompt(o)` _P10 contains the "no tool can do it is outside scope; policy-forbidden is in scope" lesson. Fails now: absent.
**c (from 26#13):**
- T-c1 prompt layer: _P10/_P8 contains the "free-text-only action → list that arg in key_args" line. Fails now.
- T-c1b questions layer (green now, guard): entry with `key_args: ["summary"]`, pending transfer `summary="…segments already used…"` → rendered `Action: transfer_to_human_agents summary=…`. Already works (`questions.py:108-114`).
- T-c2 window layer: conv with 6+ user/agent msgs; cancel request + "dates have passed" at msgs 1-2; pending transfer (unknown effect, no ids). Expect window reaches msg 1. Fails now: fallback gives last agent + 2 users. Exact expected rule depends on the user's ruling (whole-chat vs N msgs).

## 6. Rulings
User ruling (pipeline matters):
1. A1: allow subtype-free exceptions (pure widening across chunks). Changes draft B21 and stage2 B9/B10. Alternative A2/A3.
2. c2: how far the generic fallback reaches, and whether per-question (schema field) or global. Shared with Fix 3.
3. c3: tool output in windows (reverses window B3). Lead says no; use code facts instead.
Lead picks:
- Prompt wording for a/b/c1, kept general (no airline words). Bump `PROMPT_VERSION`.
- segment_used via `shown_all` + status (or date vs `today`), AND a user-cancel question.
- Tell Fix 1 agent: `today` exists; `T` in `created_at` breaks `date()`.

## 7. Overlap with K3 (Fix 3)
c2 and Fix 3 both edit `window.py:261-270` and `window.md` B49/B50, and both break `test_window_e.py:113-131`. Do them as one window change, one builder. Fix 3 searches agent messages by topic; c2 needs reach for user requests on unknown-effect tools. One rule ("before fallback, search the whole chat after floor") may cover both. Not checked.
