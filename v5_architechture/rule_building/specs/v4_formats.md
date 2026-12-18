# v4 file formats written by v5 Stage 2 (format facts only)

Paths: C = predicate_correctness/tracker. D = v5_architechture/rule_building/decisions.md (line numbers, build log).
Writers: stage2_rules.py (SR) and stage2_facts.py (SF), both in C/extract/. Output dir: data/v5/<domain>/.
Keys marked (R) are required by the check named. "opt" = allowed, not required.

## 1. rule_set.json
Loader: C/guard/tracker.py `build()` 531-562 reads it with `load_rule_set` (vendor/tgr/method_tgr/runtime.py:158, plain json.load).
Checks: tracker.py:544 needs `flags.a is True` and `flags.b is True`. tracker.py:123 needs every key of `predicates` to be a fact in facts.json.
`to_aspm` (vendor/tgr/method_tgr/rules.py:251) reads `action_names`, `predicates`, `actions`, `rules`, `circuits`.
rule_table.py:234 `build_table` also reads `sentences`, `dispositions`.

| key | type | who reads it |
|---|---|---|
| flags (R) | {a: true, b: true, label: str} | tracker.py:544 |
| rules (R) | list of rule entries (below) | to_aspm, rule_table |
| predicates (R) | {name: {name, description (R, str), source: [str]}} | to_aspm reads `description`; `source` is not validated |
| action_names (R) | [str] tool names as the guard sees them | to_aspm |
| actions (opt) | {action: description}; may be {} (falls back to the name) | to_aspm |
| circuits (R) | {action: [rule id]} | to_aspm; only tools with a rule |
| sentences | [{id "S<n>", text}] | rule_table (cited_sentences), fact_file.validate (policy ids) |
| dispositions | [{sentence, disposition, rule_ids, reason, model_rule_ids}] | rule_table; only `"exception"` is counted |
| background | [] | printed to the judge by v4 |
| source, domain, policy_numbered, validation, usage, prompt_hashes | bookkeeping, not validated | none |

Rule entry: `id` (R, str, unique), `description` (R, str), `logic` (R, text parsed by `ltlf.parse`: `<action> IMPLIES (<condition>)`),
plus free fields `action, condition, sentences [S ids], actions [str], model_id`. A rule with a temporal operator is skipped by the rule table (rule_table.py:240).
Atoms of `logic` that are not in `action_names` are facts and must be keys of `predicates`.
`disposition` values: "rule" | "exception" | "no_rule".

Minimal example:
```json
{"flags":{"a":true,"b":true,"label":"v5"},"sentences":[{"id":"S1","text":"..."}],
 "rules":[{"id":"C1.r1","description":"","sentences":["S1"],"logic":"cancel IMPLIES (is_pending)","action":"cancel","condition":"is_pending","actions":["cancel"],"model_id":"C1.r1"}],
 "predicates":{"is_pending":{"name":"is_pending","description":"order is pending","source":["tool_outputs"]}},
 "actions":{},"action_names":["cancel","respond"],"circuits":{"cancel":["C1.r1"]},
 "dispositions":[{"sentence":"S1","disposition":"rule","rule_ids":["C1.r1"],"reason":"","model_rule_ids":[]}],"background":[]}
```
v5 fills it: `SR.compile_rules` (stage2_rules.py:123). Flags and `source:"v5"` at :173-175. Exceptions folded by `apply_exceptions` (:50).
Tool names in logic and circuits are the ORIGINAL names (D:146). `respond` stays `respond`. Rule ids stay global with a dot (D:148).
Predicates cover items AND subtypes (D:147). Dispositions D:149. After `SF.finalize` (stage2_facts.py:613) atoms may be renamed by `SR.rename_atoms` (:193):
`<name>__at_<action>` (action split, D:221) and `<name>__bv_true` (blocking-value twin, D:222).

## 2. rule_table_<domain>.json
Writer: `RT.build_for_path` + `RT.render` (C/facts/rule_table.py:257, :265). Name from `TABLE_FILE` "rule_table_{}.json" (:70). Derived from rule_set.json; not hand-written.
Readers: C/facts/fact_file.py `fact_rules` (:72) and `validate`; tracker.py `load_rule_table` (:504, json.load, no check).
Top: `version` (int 1), `row_order` (str), `rules` (list), `skipped` ([{id, reason}]), `counts` (dict), `source` {path, sha256} (set by build_for_path).
Rule entry (rule_entry, :141): `id, rule (the rule_set entry), facts [sorted atoms minus action names], n_facts, actions, n_combinations, n_rows,
cited_sentences [sentence records], missing_sentence_ids, dispositions [{sentence, disposition}], polarity {fact: positive|negative|both},
blocking_values {fact: [bool]}, cannot_hold [action], rows`. Row: `{action, values {fact: bool}, holds, flip_sets [[fact]], tipping_facts [fact]}`.
fact_file uses only `rules[].id`, `rules[].facts`, `rules[].blocking_values[fact]` (fact_rules, :72). One blocking value per fact is required across rules (fact_file.py:262).
Minimal: `{"version":1,"row_order":"...","rules":[{"id":"C1.r1","facts":["is_pending"],"blocking_values":{"is_pending":[false]},"actions":["cancel"],"rows":[]}],"skipped":[],"counts":{}}` (reduced to what fact_file reads).
v5 fills it: `SR.write_rule_files` (stage2_rules.py:215) writes rule_set.json and this file together to data/v5/<domain>/ (D:151). The guard still defaults to data/rule_tables/ (D:151, P9).

## 3. facts.json
Validator: C/facts/fact_file.py `validate(doc, domain, rule_set=, rule_table=, kinds=, partial=)` (:289), `validate_entry` (:147), `validate_part` (:88). Evaluator: C/facts/fact_eval.py.
Loaded by tracker.py `load_checked_facts` (:513): 0 problems, else FactFileProblem.

Top (fact_file.py:33 TOP_FIELDS): `_about` (R, non-empty text), `domain` (R, must equal the domain), `schema_version` (R, int 1), `facts` (R, object, one entry per rule_set predicate, no extras), `part` (opt, ignored).

Fact entry. All of these are required (fact_file.py:35 FACT_FIELDS); unknown fields are refused:
| field | type / allowed |
|---|---|
| sources | non-empty list, values in SOURCES = database, event, arguments, structure, question (fact_eval.py:88); no repeats; each must be used by some part |
| parts | non-empty object {part id: part}; id matches `[A-Za-z0-9_]+`, not AND/OR/NOT |
| combine | text over part ids with AND, OR, NOT, parentheses (`parse_combine`, fact_eval.py:543); every part used, every id declared |
| start | must be `false` |
| update, evidence, missing, reason, v2 | non-empty text each |
| who | agent / ask / user_only / none (WHO, fact_file.py:31) |
| policy | non-empty list of sentence ids `S<n>`, all in rule_set sentences, no repeats |
| rules | list of rule ids (text); must equal the set of rules that use the fact in the rule table |
| blocking_value | bool; must equal the single value the rule table gives for the fact |
| reading | null, or {q in Q4/Q6/Q7, default text, other text} |
| fixed | list of non-empty texts |
| for_each (opt) | {arg: dotted path, if_empty: bool}; at least one part must read `item` |

Part (PART_FIELDS, fact_file.py:38, all required): `source` (in SOURCES, and in the fact's `sources`), `plain` (non-empty text), `expr` (null or non-empty text in the v4 lookup format,
checked by `validate_expr`; helpers checked by `helper_use_problems`: a question part must call a question helper), `question` (null, or `K<n>`; required exactly when source = question), `about` (null or text).
Part opt: `if_nonexistent` (null/bool, default false), `who` (null or WHO value, overrides the fact's).
Value rules (fact_eval.py docstring): value is always True/False. A problem (missing arg, type error, unclear answer) gives the fact its `blocking_value`.

Minimal example (checked: `validate(doc, "d", rule_set=, rule_table=, kinds=["order"])` gives 0 problems; pass `kinds` for a domain not in the kinds file):
```json
{"_about":"...","domain":"d","schema_version":1,"facts":{"is_pending":{
 "sources":["database"],"parts":{"a":{"source":"database","plain":"order is pending","expr":"db('order', args['order_id'])['status'] == 'pending'","question":null,"about":null}},
 "combine":"a","start":false,"update":"Read at each check.","who":"none","evidence":"order status","policy":["S1"],"rules":["C1.r1"],
 "blocking_value":false,"missing":"Missing input: the blocking value.","reading":null,"fixed":["x"],"reason":"r","v2":"none"}}}
```
v5 fills it: `SF.compile_facts` (stage2_facts.py:453) returns facts_doc; `fill_from_rule_table` (:596) sets `rules` and `blocking_value`; `finalize` (:613); `check` (:640); `write_files` (:655).
One fact per used name, boolean only (D:157). Source kinds: code/subtype/db_field/call_arg/log_event items use one part `a` (source question if it asks, else event, database, arguments); non-code items add a question part
with `ask_first_yes('K<n>', v5_window('K<n>'))` plus an optional skip part and combine `a OR b` or `NOT a AND b` (D:157). `who`: non-code "ask" or "agent", code "none" (D:160). `if_nonexistent` left default (D:161).
`policy` = sentences of the closure; a layer-0 name needs `blocking[name]['policy']` (D:159, D:208). Broken items: one structure part `v5_broken('<name>')`, always the blocking value (D:223).
v5-only names: `v5_window`, `v5_broken` (stage2_facts.py:56-60); fact names `<name>__at_<action>` (D:221) and `<name>__bv_true` (D:222).

## 4. questions.json
Loader: `load_questions` (C/questions/questions.py:705, `normalize_doc` then `check_doc`, raises QuestionsFileError). Check: `check_doc` (:569-697). `question_hash` (:119), `system_entry_hash` (:508).

Top (R): `_about`, `domain_texts` (object), `effort` ("low"), `model` ("gpt-6-luna"), `price` {input_per_m, output_per_m, ...}, `questions` {K<n>: entry}, `systems` {"<int>=1": system}.
`answer_format` is carried but not checked. A file with top-level `system*` fields is converted by `normalize_doc` (:530).
System entry (R): `system` (text), `schema` (JSON schema), `schema_name`, `system_sha256` (must equal `system_entry_hash`). Key 1 is refused for questions (:693, "no longer rendered").
System >=2 schema: `properties` must be exactly {answer, quote, missing} (check_doc :598); `answer` gets its enum per question (`question_schema`, :757); example:
`{"type":"object","additionalProperties":false,"properties":{"answer":{"type":"string","enum":["yes","no","unclear"]},"quote":{"type":"string"},"missing":{"type":"string"}},"required":["answer","quote","missing"]}`, schema_name `tiny_answer_v2`.
`missing` is a required string: for a no, a few words on what is missing; else empty (MISSING_LINE, :498).

Question entry. Required (check_doc :606): `id` (= key, `K<n>`), `facts` (object), `inputs`, `question` (text), `quote_from`, `text_sha256`, `version` (int >= 1), `system_version` (a key of systems), `on_unclear` ("block" | "allow"), `second`.
- `second`: {question: non-empty text, version: int >= 1}; opt `id` must be `<qid>b`; opt `text_sha256` must equal `question_hash(second)`.
- `answers` or `accepted_answers` (opt): >= 3 distinct, include "unclear"; default yes/no/unclear. `quote_needed` (opt): answers other than unclear; default ["yes"].
- `text_sha256` = sha256 of the canonical JSON of the entry without that field. It must be recomputed after any change.
- `few_shot` (opt): list of {inputs, answer, quote}; inputs are message/choice inputs; the quote must lie in the example message.
- `quote_from`: non-empty list of names of message/messages inputs. The quote must be a substring (`quote_form` normalization) of those inputs; a yes needs a quote (module doc, :1-40).
- Placeholders `{name}` in `question` / `second.question` may name only choice or text inputs (:677).
Input spec: `name` (unique), `type` (message | messages | text | choice), `label` (R), opt `optional`, `who`, `about`, `from` ("call" | "domain"; domain needs `domain_texts[name]`),
`render` (listing_lines | action_line; only on a text from call), `values` (R for choice), `follows` {input, map}. At most one choice input without `follows`.
Hashes: cache key = sha256(question id, version, model, effort, normalized inputs) (`cache_key`, :239); stored `system_sha256` and `text_sha256` as above.

Minimal example (the fact it serves is in `facts`). Checked: with the two hashes recomputed (`system_entry_hash`, `question_hash`) and `{...as above...}` filled, `check_doc` gives 0 problems; the `<...>` placeholders alone give two hash problems:
```json
{"_about":"...","domain_texts":{},"effort":"low","model":"gpt-6-luna","price":{"input_per_m":0.1,"output_per_m":0.5},
 "systems":{"2":{"system":"...","schema_name":"tiny_answer_v2","schema":{...as above...},"system_sha256":"<system_entry_hash>"}},
 "questions":{"K1":{"id":"K1","facts":{"d":["user_confirmed"]},"inputs":[{"name":"span","type":"messages","label":"window"}],
   "question":"Did the user ...?","second":{"question":"...?","version":1},"on_unclear":"block","quote_from":["span"],
   "version":1,"system_version":2,"text_sha256":"<question_hash>"}}}
```
v5 fills it: `SF._question_entry` (stage2_facts.py:393) and `SF._questions_doc` (:433). Model, effort, price, answer_format and system 2 are copied from v4's file (D:162).
`system_version` 2 (SYSTEM_VERSION, :63); one question per non-code item, ids K1.. in O item order (D:158).
v5-only extra fields on the entry: `item`, `quote_speaker` (user/agent/either, because `quote_from` must be a message input name, so it holds ["span"]; D:162), `key_args`, `key_arg_paths`, `window` "generic_v5" (WINDOW_NAME, :62), `window_note`.
`inputs` = `span` (messages) + `call` (text, from call, `about` is a note); `second` = {id, question, version 1, text_sha256}; `few_shot` []; `domain_texts` {} (D:163).
`{placeholders}` in the question text are refused by the loader (D:162). Not yet wired (P9, D:163): the `v5_window` helper, a v5 renderer for `call`, quote check on `quote_speaker`.
Fixes: render_call shows only the action name and key_args (D:214 "Build log fixes").
