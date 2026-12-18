# P11a review: v5 extraction code (read-only)

Scope: `tracker/extract/*` (ontology, stage0, splitter, window, draft, helpers, stage1, stage2_rules, stage2_facts,
runtime_v5, prompts/stage1.md), v4 hooks in `tracker/facts/expr.py`, `tracker/facts/fact_eval.py`,
`tracker/state/live_db.py`. Arms, tracker.py and the runner are left out (another agent is editing them).
Measured against plan.md and decisions.md (newest line wins). Counts: 2 bug, 6 risk, 4 generality, 2 mismatch.

## Findings, most severe first

### 1. bug: a fact used by rules on two actions cannot compile
- Where: `tracker/extract/stage2_facts.py:468` (`binds differently ... give it one action`), with `_Binder.row_id` at 121-145.
- Scenario (run, not a guess): an added code item `gold_member = user__membership == 'gold'` used by a rule on
  `book_reservation` and by a rule on `update_reservation_baggages`. At book it binds to `db('user', args['user_id'])`.
  At the update it binds to `db('user', db('reservation', args['reservation_id'])['user_id'])`. `compile_facts`
  raises CompileError, so Stage 2 stops for the whole domain. Any subtype or db_field fact shared across actions hits
  this (membership, order status, ...). Stage 1's `validate_draft` does not check it, so the draft passes and Stage 2
  fails later.
- Fix: emit one fact per (name, action) when the bindings differ (e.g. `gold_member__at_book_reservation`) and rename
  the atom in that rule's logic. Or bind through the pending tool name (a dispatch expression). Add a test with one
  name on two actions.

### 2. bug (likely): a fact with both polarities stops Stage 2
- Where: `stage2_facts.py:551-554` (`fill_from_rule_table`), and `scripts/v5_smoke.py:52-58` (the smoke script hides it
  by defaulting the blocking value to False first).
- Scenario: a subtype is an exception atom (`(p) OR (vip AND exc)`, blocking value False) and also appears negated in
  another rule (`NOT vip OR y`, blocking value True). The rule table gives `[False, True]`, a problem is returned, and
  `check` fails. Policies often loosen and limit by the same kind of member. v4 has one blocking value per fact too,
  but TGR's rules were hand-checked for it. v5 has no person in the loop.
- Fix: split the fact per polarity (two fact entries, same expression, each with its own blocking value), or per rule.

### 3. risk: a helper's lazy result escapes the error wrapper
- Where: `tracker/extract/helpers.py:226-234` (`wrap`).
- Scenario (run): `def h(x): return map(int, x)` passes `check`. The error happens later, when the v4 expression
  consumes the map (`sum(h(x))`). The raw ValueError is raised outside `wrap`. `_run_part` catches only KeyError,
  IndexError, TypeError, so it goes up to the tracker's catch-all (`tracker.py:314`): the whole fact takes its
  blocking value. Fail-closed, but it is a crash path, not the planned `type_error` path, and it blocks parts that
  were fine.
- Fix: in `wrap`, turn the result into plain data inside the try (`list()` any iterator or generator; refuse
  non-JSON-like results with TypeError).

### 4. risk: helpers have no time or memory limit
- Where: `helpers.py:109-175` (`check`), `helpers.py:228-230`.
- Scenario (run): `return 10**10**9`, `return "a"*(10**12)` and `math.factorial(10**8)` all pass `check`. The first
  hangs the guard thread. The decisions log names only big `for` loops as the gap. Power, repeat and factorial are
  worse.
- Fix: refuse `**` with a non-constant or large exponent, and sequence `*` by a non-constant. Refuse
  `math.factorial`/`math.comb`/`math.perm`. Better: run helpers under a time limit (a worker with a timeout, or
  `sys.setrecursionlimit` plus a trace-based step counter). On timeout, raise TypeError so the blocking value applies.

### 5. risk: a text-style problem in a question drops the safety rule that uses it
- Where: `tracker/extract/stage1.py:378-420` (`prune`), plus the O merge check "second shorter than the rendered
  question" (F1a).
- Scenario: Stage 1 writes a good rule `cancel IMPLIES user_confirmed`. Its question's `second` is a little longer
  than the rendered first wording. The question item is dropped, the cascade drops the rule, and the guard now allows
  every cancel. The only trace is a line in drops.jsonl and a count. No fix loop is the user's decision. But a
  wording check that removes a block makes the guard weaker without anyone seeing it.
- Fix: keep the no-fix-loop rule, but (a) make pure text checks (length of `second`) warnings, not drops, and
  (b) print dropped rules as a loud list in summary.json (rule id, action, sentence), so a run report shows lost
  restrictions.

### 6. generality: guard DB reads resolve types through tool_table.json, not O
- Where: `tracker/state/state.py:259` (`self._kinds = tool_table()["domains"][domain]["kinds"]`), used by
  `live_db.LiveState` (inherits `db_get`/`db_all`).
- Scenario: for a new domain, the O type names from Stage 0 (`loan`, `member`) are not in tool_table.json.
  `db('loan', id)` raises KeyError("unknown kind"), which becomes `missing_field`, so the blocking value applies on
  every check. It works for τ-bench only because Stage 0's names happen to equal the hand-written kinds (and
  `payment_method`/`variant` nesting is also hand-written there).
- Fix: build the kind map for the v5 arm from O (`type.name`, file/table, `id_field`, `nested_in`) and pass it to
  `LiveState`. Leave v4's path as is.

### 7. generality + risk: an unknown tool is tagged "read"
- Where: `tracker/extract/stage0.py:321-324` (`table.get(n, {}).get("changes_db", False)`).
- Scenario: a domain tool not listed in tool_table.json becomes a read tool, with no effect or target. Its executed
  calls never set a window floor, so an approval given before an earlier write on the same row still counts
  (a stale approval). Its db_field facts bind as a read. Nothing warns.
- Fix: raise (or log as an error) when a tool is not in the table, until the LLM tagger exists.

### 8. generality: tools are looked up by safe name only
- Where: `tracker/extract/ontology.py:206` (`Ontology.tool`). Callers get original names:
  `stage2_rules.py:137` writes the original name into rules, `v5_smoke.py:50-52` builds `used_names` hints from it,
  and `stage2_facts._Binder` calls `o.tool(hint)`.
- Scenario: a camelCase tool `modifyLoanDue` (safe name `modify_loan_due`). `_Binder.T` is None, so every db_field
  fact on it fails with "action is not known", and `_own` reports a different action. Not hit on τ-bench, since its
  names are already snake_case. Open item (g) in the F1a log.
- Fix: let `Ontology.tool` match `original` too (as `window._tool` already does), or pass safe names in hints.

### 9. mismatch: the question gets the full call, not only the key arguments
- Where: `tracker/extract/runtime_v5.py:109-112` (`render_call`, "Other arguments").
- decisions.md, user decisions 2026-12-18: "The question names only the 1-2 key arguments, not the full call
  (overrides agreed2's 'full arguments')". `render_call` lists key args first, then every other arg.
- Fix: send only the key args (and the reply text for respond). Or log in decisions.md that the decision covers the
  question text only, not the call input.

### 10. risk (over-block only): on_unclear "allow" has the wrong polarity under `not`
- Where: `runtime_v5.py:131-134` (`_allow_value` = not the fact's blocking_value).
- Scenario: a code item `x = not user_objected` (blocking value of x False). `user_objected` has on_unclear allow.
  It gets `not False = True`, so x = False and the guard blocks. The author asked for allow. Logged as a gap in P9b.
  I checked the other direction. It cannot turn a "block" question into an allow (block raises UseBlockingValue).
- Fix: compute the allow value per question at compile time (in `_Binder`, track the polarity of the inline site)
  and store it in the questions entry.

### 11. risk (low): an empty window returns False without on_unclear
- Where: `runtime_v5.py:74-75` (`return []`). `ask_first_yes` then returns False and asks nothing.
- Scenario: there is no message after the floor (two writes on the same row back to back). For a question where
  "yes" blocks ("did the user withdraw?"), False allows. That is likely correct, but it skips on_unclear and is not
  logged as an event.
- Fix: log an `{"v5": "ask", "branch": "empty_window"}` event. Decide whether it should go through on_unclear.

### 12. risk (low, v4 change): unary minus now accepts any operand
- Where: `tracker/facts/expr.py:119-121`, `fact_eval.py` `visit_UnaryOp`.
- The validator used to accept `-` only before an int/float constant. Now `-True` and `-'a'` validate too. A constant
  operand is not rewritten to `arith`, so `-True` evaluates to -1 with no TypeError. v4 files do not use this. The only
  v4 change is that the validator now accepts more. Proof gates are reported green (not rerun here).
- Fix: in the rewrite, send every USub that is not on an int/float constant through `arith("neg")`.

### 13. mismatch (logged gap): system 2's `missing` field stays
- Where: `stage2_facts._questions_doc` copies v4's system 2. F1 wanted `missing` dropped. It is open in the P8b and
  P9b logs. Listed here so it is not lost.

### 14. generality (logged): τ-bench defaults in paths
- `stage0.py:50` `ENV_PACKAGE = "tau_bench.envs"`, `stage1.py:433` `<domain>_wiki.txt`. Both can be overridden by
  flags. Logged as non-general. No action needed beyond the tagger.

## Checked and found fine
- Exception rewrite (`draft.exception_rewrite`, `stage2_rules.apply_exceptions`): parentheses are right, the action
  must be the same, no chains, an unlinked exception keeps the parent (safe). Cross-chunk parents are checked against
  accepted rules only.
- Skip combine: `a OR b` for skip_value true, `NOT a AND b` for false. The inline forms `(s) or ask` and
  `(not (s)) and ask` match.
- Retry flow: at most 2 hook calls per candidate. "no" + wide gives first wording, wide. Unresolved gives `second`,
  wide if there is one. Call 2 wins. Standin hooks make one call. `v5_window` gives one candidate, so 2 calls in
  total.
- Quote speaker: a "yes" needs every quote piece in ONE message of the speaker's role (`Q.quote_in` over that role's
  texts only).
- Window: the floor is set by ok writes only (same target for updates, same tool for creates). Padding never crosses
  the floor. A mention counts only with a user message after it. Keys use whole-token, case-insensitive matching.
  This follows agreed2 and the F1 read/respond lines.
- Helper sandbox: no escape found. I tried attribute and name bypasses (dunders, frames via `gi_`, `.format`,
  f-strings, import aliases, `from datetime import ...`, exception objects, self-call). datetime and math hold no
  module attributes. The main gaps are findings 3 and 4.
- live_db: opt-in, binds per thread, never replays (no writes into the live DB), and v4's default is unchanged.
- arith: numbers only (bool excluded). Division by zero and wrong types raise TypeError, which gives the blocking
  value.

## Not checked
- ontology.py validator in detail (name rules, merge checks), splitter edge cases, Stage 0 foreign-key and effect
  heuristics beyond the airline/retail O0 output.
- The real Stage 1 backend and strict-schema fit. Prompt text checked for domain words only, not against
  lessons/question_style.md.
- arms.py, tracker.py, runner (excluded). So the wiring of `bind_v5`, `live_db.bind` and the v5 answers hook is not
  reviewed.
- Tests and proof gates were not run. Findings 1, 3 and 4 were run as small scripts. Finding 2 is reasoned from the
  code, not run.
