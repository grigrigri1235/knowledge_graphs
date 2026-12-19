# Facts: section 4 (Stage 1, the model writes rules)

Source keys: `T` = `report/full/sec_4.tex`, `S` = `report/design_sheet.md`, `D` = `specs/draft_format.md`, `O` = `specs/O_format.md`.
Tags: `[built]` is in the sheet as built. `[decided, not built]` is spec too. `[prompt]` = the hole is fixed in the Stage 1 prompt only, no code default. `[report only]` = in the report, not on the sheet.

## 4.1 Splitter and the per-chunk call
- F4.1 Chunks are cut at markdown `#` headings. [built] T:5-6, S:172
- F4.2 With no headings, chunks are cut at heading-like lines. [built] T:7, S:172
- F4.3 With neither, chunks are cut at blank-line paragraphs. [built] T:8, S:172
- F4.4 A line is heading-like when it has at most 10 words (`_MAX_HEADING_WORDS = 10`). The full test is not given. [built] T:15, S:173
- F4.5 Sentence ids are S1, S2, ... counted across the whole policy, not per chunk. [built] T:9, S:174
- F4.6 Each bullet or list item is its own unit. Each unit is then cut at sentence ends. [built] T:17-18, S:174
- F4.7 No cut after an abbreviation, after an initial, or inside a decimal number. [built] T:19, S:174
- F4.8 Heading lines become chunk titles, not sentences. [built] T:16, S:175
- F4.9 Nothing is cut out of the policy. [built] T:20, S:175
- F4.10 A list item that runs over two lines keeps all its words ("may refund at most" + line "50." keeps "50"). [decided, not built: P12-27, W1-L] T:21, S:176
- F4.11 "The answer is no. Cancel only with consent." on one line gives two sentence ids. [decided, not built: P12-47, W1-L] T:22, S:177
- F4.12 For each chunk the model sees: the chunk, O so far, the rules made from earlier chunks. [built] T:25, S:178
- F4.13 Code applies each draft to O before the next chunk is shown. A later chunk can reuse items an earlier chunk added. [built] T:26-28, S:179
- F4.14 The prompt has no example draft (no few-shot). It carries v4's question-writing lessons, with one made-up question item as an example. [built] T:64-66, S:181
- F4.15 The model may answer "no rule here": `rules` empty and a one-line `no_rule_reason`. It may still add items and subtypes in that draft. [built] T:67-68, S:180, D:25-28

## 4.2 Draft shape
- F4.17 A draft has six top keys: `no_rule_reason`, `rules`, `code_items`, `question_items`, `subtypes`, `helper_items`. [built] T:72-73, S:184, D:10-15
- F4.18 `no_rule_reason` is a one-line text when `rules` is empty. It is null when there are rules. If `rules` is empty, the reason must be non-empty text. T:74-75, D:131 (rule 1)
- F4.19 `chunk_id` is set by the runner. It is not in the schema and not written by the model. `apply_draft` needs it. D:16
- F4.20 All keys are in the schema's `required` lists (strict structured output). An optional value is `null` or `[]`. D:20 [report only: not in T]
- F4.21 `from_dict` is lenient: a missing list counts as `[]`, a missing nullable key counts as null. D:20
- F4.22 Rule required fields: `id`, `action`, `sentences`, `condition`. Optional: `description`, `exception_of`, `exception_subtype`. [built] T:82-88, S:185
- F4.23 Rule `id` is local and unique in the draft. Characters: letters, digits, `_`, `-`. No `.`. T:83, D:25 (Rule table)
- F4.24 The global rule id is `<chunk_id>.<local id>`, e.g. `C3.r5`. [built] T:83, S:185
- F4.25 Rule `action` is a tool of O: a read tool, a write tool, or `respond`. Lower case. [built] T:84, S:185, D:40
- F4.26 `exception_of` and `exception_subtype` are both set or both null. T:88, D:44
- F4.27 Condition grammar: `NOT`, `AND`, `OR` (upper case), parentheses, `TRUE`, `FALSE`, names. Precedence OR < AND < NOT. [built] T:86, S:186, D:50
- F4.28 `IMPLIES`, `ALWAYS`, `EVENTUALLY`, `NEXT`, `UNTIL` are refused in a condition. [built] T:86, S:186, D:50
- F4.29 A condition has no comparison and no number. Every test on data is in an item. T:37-39, D:50
- F4.30 Each condition name is a boolean O name: a subtype, a question item, a log event, a boolean code item, or a boolean field or argument. Condition names must be lower case; an O name with upper-case letters cannot be an atom. T:86, D:50 [report only for lower case]
- F4.31 The compiler emits `logic = "<action> IMPLIES (<condition>)"` word for word. Condition atoms are the rule's facts. D:52
- F4.32 Code item required: `name`, `expr`, `value_type`, `derived_from`, `sentences`. Optional: `about`. [built] T:89-93, S:187
- F4.33 `value_type` is one of: string, integer, number, boolean, object, list, any. A code item named in a condition must be boolean. [built] T:91, S:187
- F4.34 Code item `name`: new, lower case, not in O, not a tool name. D:68
- F4.35 `derived_from` of a code item is replaced by code's own list. A model list that differs gives a warning only (see C4.1). [built] T:92, T:449, S:270
- F4.36 Question item required: `name`, `ask`, `yes_forms`, `no`, `default`, `second`, `sentences`, `speaker`. Optional: `definitions`, `key_args`, `skip`, `skip_value`, `on_unclear`, `about`. [built] T:94-109, S:188
- F4.37 `speaker` is user, agent or either. It is stored as `quote_from` on the O item and used by the quote check. T:96, D:92 (QuestionItem), D:100
- F4.38 `ask` is one sentence ending in `?`. T:97, D:136
- F4.39 `yes_forms`, `no` and `default` are non-empty. `definitions` may be empty. T:105, D:131-139 (rule 5)
- F4.40 `key_args`: 0 to 2 names, no repeats, each a call-argument or target-id item, all of one tool. A question with key_args is tied to that action. `key_args: []` for a question shared by several actions. T:99, D:92-99, S:499
- F4.41 `skip` and `skip_value` are both set or both null. `skip_value` is true or false. T:107, D:133-135
- F4.42 `on_unclear` is `block` or `allow`. Default `block`. T:108, D:98
- F4.43 `second` is required and non-empty. A `second` equal to `ask` or not shorter is a wording warning only; the part is kept (see C4.2). [built] T:106, S:189
- F4.44 Subtype: `name`, `parent` (a type or subtype), `sentences`, exactly one of `test_expr` and `test_item` (the other is null). Optional `about`. T:110-113, D:62, S:(not on sheet)
- F4.45 Helper required: `name`, `params`, `docstring` (non-empty), `python`, `sentences`. Optional `about`. [built] T:114-117, S:190
- F4.46 A part's `sentences` list is non-empty. Every sentence id is of this chunk. [built] T:121, S:191, D:128 (rule 2)
- F4.47 Added names are new to O, not a tool name, unique in the draft (added once only), and follow the section 3 naming rule. T:122-124, D:131-132 (rule 3)
- F4.48 `apply_draft` writes a `non_code` O item with: `question` = `render_question(...)`, `derived_from` = names used by the skip expr (key args NOT in it), `quote_from`, `key_args`, `second`, `skip`, `skip_value`, `on_unclear` copied. D:106-112, T:447
- F4.49 `render_question` builds: the ask, a "The arguments that matter: ..." line, the definitions, "Yes, in any words: ...", "No: ...", and the default. D:107 (exact text: see G4.2)
- F4.50 `apply_draft` writes a `helper` O item with no `derived_from`. Later expressions call it with exactly `len(params)` positional arguments. D:120-122
- F4.51 `apply_draft` re-runs the checks (with the rule list, without the chunk), raises `DraftError` when they fail or `chunk_id` is missing, makes ids global, makes local exception links global, returns new objects and leaves inputs unchanged. D:150-155
- F4.52 `validate_draft` never raises. On wrong-typed JSON it returns the shape problems only. D:148
- F4.53 The model cannot set `broken`. If a part arrives with `broken`, code removes the key before any check. [built] T:125-127, S:192
- F4.54 When a part list is not a list, code removes nothing from it, and the whole draft is dropped (section 7). The fault is tied to no single part. T:128-130
- F4.55 `strip_runner_keys` skips a value that is not a list (does not raise). [decided, not built: P12-35, W1-E item 3] S:193

## 4.3 Example (as run, stand-in run 2c)
- F4.56 Rule C3.r5: action `update_reservation_baggages`, condition `baggage_update_count_correct`, sentences S22 S23 S24 (chunk C3). [built] T:152-156, S:196
- F4.57 Code item `baggage_update_count_correct`, boolean, expr: `args['nonfree_baggages'] == max(0, args['total_baggages'] - len(db('reservation', args['reservation_id'])['passengers']) * free_bags_per_passenger(db('user', db('reservation', args['reservation_id'])['user_id'])['membership'], db('reservation', args['reservation_id'])['cabin']))`. Its derived_from list is empty. [built] T:159-169, T:448, S:197
- F4.58 Helper `free_bags_per_passenger(membership, cabin)` returns free bags per passenger. Rows regular/silver/gold, columns basic_economy/economy/business: regular 0 1 2; silver 1 2 3; gold 2 3 3. [built] T:175-187, S:198
- F4.59 Rule C1.r6: action `update_reservation_baggages`, condition `user_confirmed_listed_action`, sentence S3, chunk C1. [built] T:191-195, S:199
- F4.60 Question item `user_confirmed_listed_action`: speaker user; ask "Does the user explicitly confirm with a yes that the agent should go ahead with the action the agent just listed?"; default "If no user message gives a clear go-ahead to the listed action, answer no. Silence is not agreement. Judge only what is written; do not guess."; key_args none; skip none; on_unclear block. [built] T:197-210, S:199
- F4.61 Library example (D, "Example 1") after `apply_draft`: C2.r1..C2.r6 added; C2.r5 has `exception_of = "C2.r1"`; the compiler rewrites C2.r1 to `renew_loan IMPLIES ((under_renewal_limit) OR (staff_member AND (TRUE)))` and drops C2.r5; O gains 4 code items, 1 non_code item, 1 subtype, 1 helper. D:262-266
- F4.62 A later chunk may reuse an earlier item (`fines_within_limit`, `hours_between`) with no new item. It may NOT reuse a question whose key arg belongs to another action (rule 9). D:268
- F4.63 One policy constraint per rule (r1, r2, ...), so an exception waives only the constraint it names. D:61-62 [prompt: how to write rules]

## 4.4 Formula language
- F4.64 A code item's expr is one expression in the formula language (a small whitelisted language, not Python). T:133-137, S:203
- F4.65 The formula checker runs on every expression in every draft. It tests an expression against the language. An expression it refuses is never run. T:215-219
- F4.66 A refused expression makes the item a stub (an always-blocking placeholder), not dropped. So a rule that reads a stub blocks its action. [built] T:217-220, S:204
- F4.67 The language is not widened to full Python; `{}` stays out. [built] S:205

## 4.5 Formula language in full
- F4.68 Values: `args` (a dict: the pending call's arguments), `today` (policy's current time, or None when the domain has none), O names as bare values, text, numbers, True, False, None. Any other bare name is refused. [built] T:233-237, S:208
- F4.69 Function arg counts: `db` 2; `db_all` 1; `shown` 2; `shown_all` 1; `events` 0-1 plus keywords `tool`, `ok`; `date` 1; `len` 1; `sum` 1; `any` 1; `all` 1; `min` 1-2; `max` 1-2; `abs` 1; `round` 1-2; `exists` 1. [built] T:264-276, S:209
- F4.70 O helpers are callable with exactly their parameter count. Any other function (e.g. `str(x)`) is refused. [built] T:240-242, S:209
- F4.71 `db(type, id)`: the record or None. The type is a text constant. `db_all(type)`: list of all records. T:264-265
- F4.72 `shown`, `shown_all`: like `db`/`db_all` but the versions shown to the user before this step, or None. T:266-267
- F4.73 `events(...)`: earlier executed tool calls as a list of dicts, filtered by tool name and success (True/False). T:268
- F4.74 `date(text)`: a `'YYYY-MM-DD'` or `'YYYY-MM-DD HH:MM:SS'` text as a date-time, None when it does not parse. A date alone gives midnight. T:269
- F4.75 `len` of a list or text; `sum` of a list of numbers; `any`/`all` over a list; `min`/`max` of `(a, b)` or over a list or generator; `abs`; `round(x)` or `round(x, digits)`; `exists(x)` true when x is not None. T:270-276
- F4.76 Accepted comparisons: `==` `!=` `<` `<=` `>` `>=` `in` `not in` `is` `is not`. Logic `and` `or` `not`. [built] T:244-245, S:210
- F4.77 Accepted arithmetic: `+ - * / % // **` and unary minus. [built] T:248, S:210
- F4.78 Refused operators: `@` `&` `|` `^` `<<` `>>` `~` and unary plus. [built] T:249, S:212
- F4.79 Accepted access/forms: `x[key]`, `x[index]`, `x[-1]`, `x.get(key)`, `x.get(key, default)`, list display, tuple display, list comprehension, generator expression inside a call. [built] T:251, T:254, S:211
- F4.80 Refused forms: attribute access `x.name`, methods other than `.get` (e.g. `.lower()`), `a if c else b`, slices, `*x`, dict display, set display, set/dict comprehension, `lambda`, `:=`, f-strings. [built] T:242, T:246, T:252, T:255, S:213
- F4.81 `**` has no size limit, so `10 ** 10 ** 8` can freeze the guard. [built] T:308, S:214
- F4.82 `==` and `!=` with a None operand give a plain True/False (`x.get('m') != 'gold'` is True when `m` is absent). [built] T:293, S:215
- F4.83 `in` / `not in` with None on the right side (`1 in None`) gives the blocking value. T:295 [report only]
- F4.84 `x is None`, `x is not None`, `exists(x)` give a plain True/False, also when x is a missing record. T:297 [report only]
- F4.85 Blocking value is given for: `<` `<=` `>` `>=` with a None operand; arithmetic with an operand that is None, text, list, dict or bool; unary minus on a non-number; division, `%`, `//` by zero; `0 ** -1`; float overflow; a complex result; a final value that is not True/False; a missing record read from; a missing field read as `x['k']`. [built] T:288-304, S:216, S:218
- F4.86 A missing field read as `x.get('k')` gives None, no block. T:292
- F4.87 `<` `<=` `>` `>=` on two texts compare letter by letter: `'1000' <= '90'` is True. Specified limit, do not fix. T:299
- F4.88 `min`, `max`, `abs`, `round` take numbers only; a bool is not a number there; a non-number gives the blocking value. `min`/`max` of an empty list gives the blocking value. [built] T:304-305, S:217
- F4.89 `sum` counts True as 1 and False as 0. T:306
- F4.90 The operand of `not`, an operand of `and`/`or`, a comprehension's `if`, an element given to `any`/`all` that is not True/False gives the blocking value. [decided, not built: P12-17, W1-P item 1] T:289, S:222
- F4.91 A number that is not finite (NaN, infinity), as operand or result, gives the blocking value. [decided, not built: P12-18, W1-D] T:302, S:219 (see C4.3)
- F4.92 A number too big for a float (`10 ** 400 / 3`), or a huge whole number as final value, gives the blocking value and never raises out of `evaluate()`. [decided, not built: P12-41, W1-D, W1-P] T:303, S:221
- F4.93 `min(r['price'] for r in rows)` must give the same outcome at build and at run. Today the build passes and the run gives type_error at every check. The fix makes both agree. [decided, not built: P12-40, W1-D] S:220 (see G4.3)
- F4.94 A None inside a list argument given to a helper gives the blocking value. [decided, not built: P12-26, W1-P] T:366, S:223
- F4.95 The prompt tells the model: read a field with `x['k']`; use `.get`, `exists` or `is None` only when the policy sentence speaks about absence. [prompt, in PROMPT at 179957e] T:312-315, S:266
- F4.96 Prompt correction: tell the model `<` on two texts compares letters and a bool counts 1/0 in `sum`. PROMPT at 179957e says "A bool is not a number". [prompt only] S:224
- F4.97 Prompt line: `date()` gives a date-time at midnight and `today` has a clock time, so `date(x) == today` is always False. [prompt only] S:225

## 4.6 Prompt language section
- F4.98 The prompt's language section is generated by code (`language_spec.py`) from the checker's own tables: functions with notes, accepted and refused forms, refused operators. Never written by hand. It sits between BEGIN and END marker lines in the prompt. [built] T:318-320, S:228
- F4.99 A test fails if the prompt section differs from the generator output, or a FUNCTIONS name has no note line (20 tests today). [built] S:229
- F4.100 The "Not allowed" operator line is built from REFUSED_OPERATORS. NODE_SAMPLES holds several samples per label. A table of (prompt claim, expression, expected problem) is run through the checker. [decided, not built: P12-73/74, W2-J item 3] S:230
- F4.101 Stale prompt lines are fixed: `derived_from` no longer "lists exactly" (code computes it), the generator label, no loop-variable rule, a DISCOURAGED example that does block. [decided, not built: P12-91, W2-J] S:231 (prompt only)

## 4.7 Exceptions
- F4.102 An exception rule sets `exception_of` (parent: a local id earlier in this draft, or the global id of an earlier rule) and `exception_subtype`. [built] T:327-328, S:235
- F4.103 Four checks: parent exists; parent is not itself an exception (no chains); parent has the same action; subtype exists in O or in this draft. T:330-334, D:44-48
- F4.104 The exception condition may be `TRUE`. D:50 (Exception link), S:236
- F4.105 Stage 2 rewrites the parent to `parent_cond OR (exception_subtype AND exception_cond)` and drops the exception rule. [built] T:336, S:236, D:41
- F4.106 An exception citing a sentence id that does not exist (S99) is an error (today the citation is lost silently). [decided, not built: P12-46, W1-L] S:237
- F4.107 A rule with no link stays a plain rule and blocks. A broken exception is dropped and the parent stays in force. [built] S:238, D:42
- F4.108 The blocking-value check (skip check) must see an exception subtype's test item. [decided, not built: P12-19, W1-E item 1] T:439, S:239

## 4.8 Helpers
- F4.109 Exactly one function, named like the item; arguments exactly `params` (no defaults, no `*args`, no `**kwargs`, no keyword-only). [built] T:349, S:242, O:155-157
- F4.110 Imports: only `datetime` and `math`, at the top. A `from` import may not name a refused name, a refused attribute or a module. [built] T:350, S:243
- F4.111 No file or network access, no clock, no randomness. Time comes in as an argument. [built] T:351, S:243
- F4.112 Refused syntax: class, global, lambda, nested def, nonlocal, while (only `for` loops), with, async for/def/with, await, yield, yield from, decorators, annotations. [built] T:352, S:244
- F4.113 In a `match` pattern, attribute names are checked like other attributes. [decided, not built: P12-29, W1-C] T:352, S:253
- F4.114 Refused names (exact list): `__import__ breakpoint builtins compile delattr dir eval exec exit getattr globals help id importlib input locals memoryview object open os print quit setattr subprocess super sys type vars`. [built] T:353, S:245
- F4.115 Refused attributes: any starting with `_`, `co_`, `f_`, `gi_`, `cr_`, `ag_`, `tb_`; plus `.choice .choices .ctime .format .format_map .func_closure .func_code .func_globals .getrandbits .gmtime .localtime .monotonic .mro .now .os .perf_counter .process_time .randint .random .randrange .shuffle .sleep .strftime_now .subprocess .sys .time .time_ns .today .uniform .urandom .utcnow .with_traceback`. [built] T:355, S:245
- F4.116 Assigning to or deleting a module attribute (`math.pi = 0`, `datetime.datetime = datetime.date`) is refused. [decided, not built: P12-30, W1-C] T:355, S:254
- F4.117 `from datetime import sys as s` is refused. [decided, not built: P12-31, W1-C] T:350, S:255
- F4.118 Allowed builtins only: `abs all any bool dict divmod enumerate filter float int isinstance len list map max min range reversed round set sorted str sum tuple zip` and exception classes `Exception ValueError TypeError KeyError IndexError AttributeError OverflowError ZeroDivisionError`. [built] T:356, S:246 (see C4.4)
- F4.119 Size: at most 80 lines, 4000 characters, 600 syntax nodes. Lines are counted by `splitlines()` (every line break, a lone `\r` included). [built; line count decided, not built: P12-52, W2-E item 3] T:357, S:247, S:252
- F4.120 No number cap: big literals, large `range()` bounds, `**` allowed. A huge loop can freeze the guard. No time limit. Specified limit. [built] T:358, S:248
- F4.121 A helper that raises gives the blocking value. A helper given a missing record (None) is not run and gives the blocking value. [built] T:362-365, S:249
- F4.122 `raise` and `try` are both allowed. [built] T:363, S:250
- F4.123 A helper returns a plain value: number, text, True/False, None, or a list or dict of those. A NaN or infinite number anywhere in the value gives the blocking value (raises at any depth). [decided, not built: P12-18, W2-E item 2] T:367-368, S:251
- F4.124 Prompt: do not change a helper's arguments. T:369
- F4.125 Prompt: every path of a helper used as a test returns True or False. [prompt only, not in PROMPT at 179957e: P12-17] T:370-371, S:257
- F4.126 Prompt: do not catch errors in a helper; a raised error already blocks. [prompt only, not in PROMPT at 179957e: P12-16] S:256
- F4.127 Helper static check also forbids a helper that calls itself. O:161 [O only; not in T]
- F4.128 Helper names that are also registered v4 helpers are refused. O:177, D:134 [dead if v4 is deleted, see G4.9]
- F4.129 At run time a helper gets deep copies of its arguments (cannot change a DB row) and any exception becomes `TypeError`, then the fact's blocking value. O:168-172

## 4.9 Checks on each draft
- F4.130 Order: draft field rules first, then four meaning checks. After one pass of all checks, code stubs or drops the failed parts, then runs the checks again. One pass is a round. Code stops when a round finds no fault. T:375-381
- F4.131 Check 1, O after merge: draft is merged into a copy of O; O's own checks run; only problems the draft adds count. Covers expressions, skip names, subtype parents, test items, cycles, reserved names. T:383-387, D:143-144 (rule 7)
- F4.132 Cycles are found from the names each expression uses, as well as the stored `derived_from`. Two items whose expressions name each other form a cycle. [decided, not built: P12-45, W2-F item 3] T:388-389, S:274
- F4.133 Check 2, field check: every literal key read after `db`, `db_all`, `shown`, `shown_all` (via `x['k']`, `.get('k')`, index, nested fields) must be a field of that record's O type at that path. Failure makes the item a stub. [built] T:391-401, S:260
- F4.134 A loop variable over typed records keeps their type. T:394
- F4.135 A row inside a list display is checked; a code item that holds a row is typed by walking its expression once. [decided, not built: P12-8, W1-O item 2; must give no new problem on run 2c O files] T:395-396, S:264
- F4.136 On a map keyed by data (a flight's `dates`), a literal key is a data key: `dates['2024-05-01']` passes. A literal key on such a map that is a field of the map's elements is a problem (`db('flight', F)['dates'].get('status')` fails). [decided, not built: P12-7, W1-O] T:397-399, S:263
- F4.137 The field check runs on code expressions, skips, and subtype tests. T:400, S:260
- F4.138 The field check skips five shapes. Two are logged as unchecked at INFO and counted in the build summary: a record passed into a helper, a loop over a list of unknown type. Three are not logged: values read from `args`, the inside of a free-form data field, helper bodies. [built; count in summary.json decided, not built: P12-55, W1-O, W3-B item 2] T:403-407, S:261, S:265
- F4.139 Say "every field the check can type exists in O". Claim nothing for the rest. T:408-409, S:262
- F4.140 Prompt: field names are checked only in the shapes the check covers. [prompt only: P12-8, W2-J item 1] T:410, S:267
- F4.141 Prompt: the same `x['k']` rule applies to argument elements. [prompt only, not in PROMPT at 179957e: P12-9] S:268
- F4.142 Hole that stays: keys of argument elements (`qty` in `args['lines']`) are not checked; an argument element read with `.get` and a wrong key is always False. A build check (W2-F item 1) is held for the user. [prompt only] T:412, S:269
- F4.143 Check 3, args per rule: collect every `args['k']` read the rule reaches (through condition items, skips, subtype tests). A read inside an item that is already a stub does not count. [built] T:414-418, S:271
- F4.144 A read is valid for a rule on action A only if A has argument k, under its O name or its real name. A nested path counts by itself or by its top segment (`lines` for `lines[].qty`). T:419-420, S:271
- F4.145 The same holds for call-argument and target-id items the rule reaches, also through key args and through subtype parents: each belongs to the rule's action. When a read fails, code drops the rule and the build summary lists it. T:421-425, D:140-141 (rule 9)
- F4.146 Stubs are applied first, then the args-read drop; rules are checked again next round. The result does not depend on check order. [decided, not built: P12-80, W1-F] T:426-428, S:272
- F4.147 Prompt: an item that reads `args['k']` serves only actions with argument k. [prompt only: P12-78; PROMPT line 261 at 179957e says less] T:429, S:273
- F4.148 Check 4, skips: a skip is bad when it names something that does not exist, uses a function outside the language, does not parse, or fails the field check. T:431-433
- F4.149 When a skip is bad: compare `skip_value` with the item's blocking value. If equal, or the blocking value is not known, the whole item becomes a stub. Otherwise code clears the skip (question asked every check). T:434-438
- F4.150 The blocking value there counts every use of the item, also as the test of an exception subtype. [decided, not built: P12-19, W1-E item 1] T:439
- F4.151 A cleared skip's `skip_value` stays on the item. After Stage 2 has blocking values over all rules, any item whose final blocking value equals that kept value becomes a stub. T:440-442
- F4.152 `derived_from` read of `args['k']` adds no call-arg item to the list; a question's key args are not listed. A differing model list gives a logged warning. [built] T:445-449, S:270
- F4.153 Inside `events()`, code rewrites an O tool (safe) name to the real name. [decided, not built: P12-10, W3-A item 3] T:450, S:275
- F4.154 Prompt: use the O `log_event` item; a raw name in `events()` must be an O action name. [prompt only, not in PROMPT at 179957e: P12-10] S:276
- F4.155 Hole that stays: a wrong tool name in `events()` gives an always-empty list. Build check (W2-F item 2) held for the user. [prompt only] T:451, S:277

## 4.10 One pass, status, backend errors
- F4.156 One call per chunk. A part that fails a check is never sent back to the model. No fix loop. [built] T:454-455, S:280
- F4.157 Stage 1 ends with a status in the build summary: "complete", "incomplete", "aborted at <chunk>", or "pending at <chunk>". T:459 (see G4.5)
- F4.158 A backend or network error stops the build with status "aborted at" the chunk. It is not a dropped part. [built] T:460-462, S:281
- F4.159 With stand-in file answers, an empty or blank answer counts as not written yet: build stops with "pending at" the chunk. [decided, not built: P12-2, W1-G] T:463-464, S:282
- F4.160 With a real backend, an empty answer, a refusal, or a reply not marked "completed" is a backend error. [decided, not built: P12-2 real half, W2-C item 2] T:465, S:283
- F4.161 An abort writes "aborted" to the build summary and re-raises. [decided, not built: P12-35/P12-61, W2-C item 1] T:466, S:284
- F4.162 A rerun into a finished folder first clears the old `O.json`, `rules.json`, `summary.json`. [decided, not built: P12-35/P12-61, W2-C item 1] S:284 [sheet only]

## Gaps
- G4.1 No rule for a chunk that has a heading but zero sentences, or a policy with zero chunks/sentences. T:5-9
- G4.2 Exact text of `render_question`: separators, the "The arguments that matter:" line when key_args is empty (omitted?), how definitions/yes_forms/no lists are joined, order of the default. D:107 gives labels only.
- G4.3 P12-40: which side changes (reject at build, or return a value at run)? S:220 says "the fix makes build and run agree" without choosing. Also whether such an item counts as a stub.
- G4.4 The Stage 1 prompt layout is not specified: system vs user part, how chunk, O so far and earlier rules are serialized, and what the prompt contains besides the generated language section (question lessons, skip rules, helper rules, exception rules, naming rules). Only theme-level facts exist (F4.14, F4.95-97, F4.101, F4.124-126, F4.140-141, F4.147, F4.154). A rebuild must write the prompt from these; the old PROMPT line numbers cannot be read.
- G4.5 Status "incomplete": no definition (when it is written vs "aborted at"/"pending at"). Summary.json fields for status, stub list, dropped rules list, field-check skip count are not specified (location and keys).
- G4.6 Max round count of the check loop (T:380-381). Does the loop always terminate? Not stated.
- G4.7 Which draft-level faults drop the whole chunk ("lost chunk"). Only "a part list that is not a list" is stated here (T:128-130). Draft with wrong `no_rule_reason` (rule 1), unknown top key, or missing `chunk_id` is not assigned a fate. Section 7 may say.
- G4.8 Sentence-id check: a rule citing S ids outside its chunk or nonexistent is "error" for exceptions (F4.106) but the fate of an ordinary part (stub, drop, chunk loss) is not stated here.
- G4.9 Helper static check items not in T/S: top-level statements other than imports and the one function (constants?), `assert`, `del`, `for ... else`, `import` inside the function, helper recursion (F4.127 says refused only in O). Also v4 "registered helper" name clash (F4.128) has no meaning once v4 is deleted.
- G4.10 Reserved names list that added names must avoid (O:179: `args today db ... get self this`, Python keywords, `AND OR NOT`) is not in T:122-124, which says only "naming rule of section 3".
- G4.11 What the formula checker does with a name that is an O helper used as a bare value (O:146 refuses it). T:240 does not say.
- G4.12 Behavior for `events(tool=X)` keyword value shape (text constant? O name?) and `ok` values (True/False/None) are not given. T:268
- G4.13 `date()` argument that is not text; `db()` with a non-constant type argument (T:264 says the type is a text constant, but the failure is not stated). Is a non-constant type a build refusal or a run-time block?
- G4.14 Splitter details missing: how headings of different levels nest (is `##` a chunk start?), what is a "list item" marker set (`-`, `*`, `1.`), what abbreviations count, blank-line paragraphs within a heading chunk.
- G4.15 Whether a "no rule here" draft with `rules` empty but a rule-linked exception field is a problem; also whether `description` is required to be non-null. Minor.
- G4.16 Unit/time of the Stage 1 `today` value inside expressions at build time (is the field check or any build step evaluating `today`?). Not needed unless build evaluates expressions.

## Contradictions
- C4.1 `derived_from` mismatch. T:92, T:449 and S:270 say code replaces the list and a differing model list is a warning only. D:67 ("Exactly the O names expr uses. Checked.") and O:184 (rule 5: "`derived_from` equals exactly the O names the expr uses") make a difference a problem. S:231 and S:270 favor the report (sheet P12-91: prompt no longer "lists exactly").
- C4.2 `second` wording check. S:189 says "not shorter than `ask`, or not different" is a warning. D:112 and D:136-137 say shorter than the *rendered question*, "different" ... "(O checks the last two)", and list it under validation rule 5 as required. O:111 and O:129 say a warning (case and spacing ignored). T:106 says "shorter than the whole question". Compared against `ask` (S) or the rendered question (D, T, O)? Warning (S, O) or problem (D)?
- C4.3 Non-finite numbers. S:219 says NaN/infinity "is refused in expressions" (build-time wording). T:302 says it gives the blocking value at run time, "as an operand or a result".
- C4.4 Builtins count. S:246 says "nine exception classes". T:356 lists eight (`Exception ValueError TypeError KeyError IndexError AttributeError OverflowError ZeroDivisionError`).
- C4.5 Part kinds. T:32 says a draft holds "four kinds of parts: rules, new items, subtypes and helpers"; T:72-73 and S:184 say six keys (items split in two). Not a conflict of behavior; the count differs by grouping.
- C4.6 Helper arguments. T:369 says the prompt only "asks" the model not to change arguments. O:170 says the runtime passes deep copies, so a change cannot reach a DB row. Both can hold, but the report implies no code protection.
- C4.7 Key-arg count. S:499 (sheet:499): the outline says "1-2 key arguments"; the code allows 0 to 2 (T:99, D:92). Spec value is 0-2.
- C4.8 Imports. S:496 ("4.8 no imports" is false): `datetime` and `math` are allowed. T:350 agrees. Listed here so the outline line is not rebuilt.
- C4.9 Condition atoms. T:86 says "Each name is a boolean O name". D:50 adds that names must be lower case and an upper-case O name cannot be an atom. T and S do not state it.
- C4.10 Example numbers. S:196-198 and T:152-187 agree on C3.r5 and the 3x3 table. The sheet cites `second` and `definitions` as left out of the example (T:149), so the example is not a full question item; do not use it as a complete valid draft.
