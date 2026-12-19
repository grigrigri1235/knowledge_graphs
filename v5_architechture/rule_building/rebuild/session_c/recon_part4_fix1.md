# Recon part 4, fix 1: cancel_within_24h from the DB (rule 21, K5)

Read-only. Paths relative to `/home/azureuser/code_projects`. PC = `predicate_correctness`, RB = `v5_architechture/rule_building/rebuild`.
OUT = `PC/output/v5_rebuild_standin/airline_build`.

## 1. Where rule 21 / K5 came from

- The Stage 1 stand-in answer made it. `OUT/stage1/stage1_C5.answer.json`: rule `r2` condition
  `cancel_within_24h OR airline_cancelled_flight OR fare_allows_cancel` (S42-S44). `cancel_within_24h` sits in
  `question_items` with `speaker: "user"`. The same answer's `yes_forms` say "the agent or user states ...". So the item contradicts itself.
- The other two facts in the rule are code (`airline_cancelled_flight`, `fare_allows_cancel`). So the builder chose code where the language made it easy.
- Stage 2 copies the choice and adds nothing. `OUT/compiled/facts.json` → `cancel_within_24h` is `kind: non_code`, part `a` has `source: question`, `question: K5`.
  `OUT/compiled/questions.json` → K5, `quote_from: user`, `on_unclear: block`. The compilers are `PC/v5/stage2/facts.py` and `PC/v5/stage2/questions_file.py`.
- The prompt the builder saw is `PC/v5/stage1/prompt.py`:
  - :94 Rule 1, "If code can know it, do not ask. ... dates ... come from O." The builder broke this rule.
  - :68 / :184 Known limits and the hole list. They only warn that `date(x) == today` is always False.
  - :74-78 `_P9` Helpers: "Add a helper only when the language lacks the function. Usually `helper_items` is `[]`." It does not say which modules a helper may import.
  - :15 `PROMPT_VERSION = "s1-3"`.
  - The language section comes from `PC/v5/formula/language_spec.py:124-129` and `check.py:80-86` (FUNCTIONS).
- Contracts: `RB/contracts/stage1.md:109` (P7 Known limits), `RB/contracts/formula.md:146` (T24), `:186` (T58 `[lead]`: "date math belongs in a helper"), `:225`.

## 2. A "now" constant already exists: `today`

- `PC/v5/state.py:23` `_TIME_RE = "The current time is (YYYY-MM-DD HH:MM:SS)"`. `:33` `_parse_today`. `:69` sets it from `inputs.policy_text`. `:162-166` puts it on the DbView.
  Contract: `RB/contracts/state.md:69` B25.
- Airline policy line 2: `[S1] The current time is 2024-05-15 15:00:00 EST.` This parses to a naive datetime 2024-05-15 15:00 (test `PC/tests/v5/test_state_b.py:408`).
- `PC/v5/fact_eval.py:559` passes `today=ctx.db.today` into `formula.Env`. `PC/v5/formula/evaluate.py:214` resolves the bare name `today`.
- The builder is told about it: "Values: args, today. ... today is the policy time, or None."
- So nothing new is needed for "now". It is domain data parsed by code, and it already flows to every code fact. Do not add a constant.
- The C5 chunk does not hold S1. So the builder never sees the time value. It does not need the value, only the name `today`.

## 3. Why the builder asked a question

The expression language cannot do "within 24 hours". Three gaps:
1. `date()` (`evaluate.py:103-110`) accepts only `YYYY-MM-DD` or `YYYY-MM-DD HH:MM:SS`. The DB has `created_at = '2024-05-14T16:03:16'` (with a `T`), so `date(created_at)` gives None.
   Test `PC/tests/v5/test_formula_eval_access_b.py:66` (row 196) pins this.
2. There is no date-time arithmetic. `binop` (`evaluate.py:317-319`) allows numbers only. Contract T58 says this is on purpose, and tests F343/F344 (`test_formula_eval_math.py:175-176`) pin it.
   The prompt's language section lists "arithmetic: + - * /" and never says it refuses date-times.
3. Order compares on two date-times do work (`evaluate.py:268-269`). But you cannot shift `today` by 24 h. So there is no `today - 24h` to compare against.
4. A helper does work today. I checked it by running it ($0). This helper passes `check_helper`:
   `import datetime` / `def within_hours(start, now, limit): t = datetime.datetime.strptime(start, "%Y-%m-%dT%H:%M:%S"); return (now - t).total_seconds() <= limit*3600`.
   `formula.evaluate("within_hours('2024-05-14T16:03:16', today, 24)")` with today = 2024-05-15 15:00 gives True. With 14:03 it gives False.
   But the prompt steers away from helpers ("Usually []"). It does not say that `import datetime` must sit at the top level (a nested import is refused). It does not show the `created_at` format, only `value_type: string`.
So the cause: no built-in for time windows, plus prompt text that hides the helper route. It is not the schema. The schema allows a code item.

## 4. What the fix changes (two options)

**Option A, built-in (recommended).** Add one formula function, e.g. `hours_since(text)`. It gives the hours from a stored time to `today`. It accepts `YYYY-MM-DD`, `YYYY-MM-DD HH:MM:SS` and `YYYY-MM-DDTHH:MM:SS`. It blocks when `today` is None or the text does not parse.
- Code: `PC/v5/formula/check.py:80` FUNCTIONS (+ FunctionSpec note, which goes into the language section). `evaluate.py` adds a call branch near :406.
  `PC/v5/ontology/names.py:8` RESERVED adds the name. `language_spec.py` gets a PROMPT_CLAIMS / RUNTIME_CLAIMS row (formula B41/B41a requires one per printed claim).
- Prompt: in `stage1/prompt.py`, add to Rule 1 or P7: "A time window (within N hours of booking) is code: `hours_since(x) < N`." Bump `PROMPT_VERSION` to `s1-4`.
- Contracts: `RB/contracts/formula.md` (new function, T58 note, new T row). `RB/contracts/stage1.md:109` (P7 text). `RB/contracts/ontology.md` (reserved names, if listed there).
- Tests that pin the current behavior and must be updated, not broken:
  `test_formula_check.py:225` (exact FUNCTIONS set). `test_formula_cond_spec.py:42-51` (every function has a note and claims).
  `test_stage1_c.py:229` (P7 strings, only if P7 text changes). Rows 196 and F343/F344 stay as they are (date() and arithmetic do not change).
  `known_failures.txt` / `new_failures.sh` decide when it is done.

**Option B, prompt only.** Keep the language. In P9, say that time math needs a helper, that `import datetime` must be at the top level, and give the `created_at` shape. The catch: the result depends on the builder's one shot. It also has no deterministic failing test (only a text pin), and the helper route already passes.

Both options re-key every Stage 1 request (version bump). So all 6 chunks need new stand-in answers. Fix 2 needs that anyway.

## 5. Blind test proposal (for Option A)

Layer: fact_eval (the seam that turned 8#9 / 8#12 into blocks). Add one formula-unit row next to it.
- Inputs: the real airline DB (rebuilt state, the same as replay), policy text with S1, pending call `cancel_reservation(reservation_id="K1NW8N")`.
  The reservation has `created_at '2024-05-14T16:03:16'`, `cabin basic_economy`, `insurance no`, so the other two facts are False.
  The fact `cancel_within_24h` is `kind: code`, `source: database`,
  `expr: "hours_since(db('reservation', args['reservation_id'])['created_at']) < 24"`.
- Expected: the fact is True and not blocked. Rule 21 allows. No question is asked (the question backend fake records 0 calls).
- Pair: the same reservation with `created_at '2024-05-14T14:59:00'` (24 h 1 min old) gives False, and rule 21 blocks. This proves the time is computed, not a constant.
- Unit row (formula): `hours_since('2024-05-14T16:03:16') < 24` with today = 2024-05-15 15:00 gives True. With `today` None it is blocked.
- On current code it fails for a behavior reason: `hours_since` is an unknown function. So the fact blocks, takes the blocking value False, and rule 21 blocks K1NW8N. That is the 8#9 false block.
  It is $0 and deterministic (no model, no network).
- It does not test that the builder picks the new function. That is only checked by the stand-in rebuild (look at C5's answer).

## 6. Rulings

User ruling (pipeline matter):
- R1. Option A (new language function, reverses the T58 lead note) or Option B (prompt only). I recommend A, because B leaves the fix to one shot of the model with no test.

Lead picks:
- The name and shape: `hours_since(x)`, or `hours_between(a, b)` with `today` as an argument. `hours_since` is simpler and blocks on a None `today`.
- The boundary: "within 24 hours" → `< 24` or `<= 24`. Not material for K1NW8N (22.9 h).
- Time zones: the policy says EST and the DB has no zone. Compare both as naive times. This is already how `today` works.
- Keep the §5 fallback (if it stays a question, use `quote_from` agent/either). There is no `tool` speaker; the allowed speakers are user, agent, either (`prompt.py` schema).
  A possible extra check: flag a question item whose `yes_forms` name a speaker other than `speaker`. Not scoped here.
- Do not hand-edit compiled facts. The rebuild must make the change.
