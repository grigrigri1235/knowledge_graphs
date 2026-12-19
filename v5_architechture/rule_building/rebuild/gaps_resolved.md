# Gaps, contradictions and sheet block: resolutions (step 1b part 1)

One line per id. `resolved:` = the lead decided, with source. `user:` = goes to the 1e batch.
Sources: F ids (facts files), `inv a/b` (v4 inventories), `[ref v4_formats]`, `tau data` (tau-bench v1 env package `envs/<domain>/`, `data/partner_runs`), `lead` (design choice, no spec source; naming or layout).

## A. User batch (22 items; ids U1–U10 plus X.1–X.12)

### Guard behavior
- U1 (G6.1, G6.2, G9.1, C9.1, inv a 5.3) user: how does the guard decide and what hosts it? recommend: v5's own guard object (no TGR subclass); a step is blocked when any selected rule's condition is false, because F1.5/F6.10 say so, and it removes TGR's three paid paths and `mln` epsilon.
- U2 (inv a 1.6, 7) user: what text does the agent get on a block? recommend: fixed `BLOCKED by policy guardrail: rule <ids> (<sentence ids>).`, because the spec names none and offline runs never show it.
- U3 (G6.5, inv a 1.3) user: ask a question when the step already blocks by code facts? recommend: yes, ask every question the selected rules reach, because the spec example (F6.15) asks K2 at a blocked check and the log stays complete; cost is more calls.
- U4 (G6.29) user: a pending call whose real name is not an O tool? recommend: block and log `unknown_tool`, because F1.9 says fail closed and P12-20 was exactly this fail-open.
- U5 (G6.7, G6.6, C6.4) user: how exact is the quote check? recommend: case-insensitive, whitespace collapsed, curly quotes and markdown emphasis unified, nothing else; one message only; no v4 whole-span pre-check, because the report says "word for word inside one message" and is silent on the sheet's v4 check.
- U6 (G6.25) user: does the fallback window respect the floor? recommend: yes, messages before the floor never enter any window, because F6.38 says one yes must never approve two calls.

### Run-time backend and the stand-in run
- U7 (G6.9) user: run-time question backend error or pending file answer? recommend: `AnswerPending`/`StaleAnswer` mark the check `pending` (no decision) and `replay` exits 3 with a count; any other backend error gives the blocking value and is logged, because D:449 says errors block and the stand-in needs rounds.
- U8 (inv b §5.2, plan Q2) user: shape of the phase-3 stand-in run? recommend: offline replay of about 10 saved airline conversations from `data/partner_runs` via `replay`; port only the guard-protocol seam of the online runner, because the online runner always needs paid agent and user-sim calls.
- U9 (plan "refuses unless approved") user: does the paid gate have an approval path in this rebuild? recommend: no; `RealBackend` always refuses, because every run in the plan is $0 and an approval path is a paid-run feature to add later in its own step.

### Build-time faults
- U10 (G7.1, G4.7) user: which draft faults lose the whole chunk, and what does an empty `second` do? recommend: lost chunk for not-JSON, a part list not a list, an unknown top key, and `rules` empty with empty `no_rule_reason`; a reason given with rules is a warning; an empty or missing `second` stubs that question item, because each fails closed and F7.27/F7.9 already set the two fates.

### Sheet block "Outline blocks the sources contradict" (DS:494-505)
- X.1 (with C0.1) user: dropped rule. recommend: build fails with exit 6 (CR Q13a), because the report and sheet both decided it.
- X.2 user: example sentence count. recommend: three sentences S22–S24, because report and sheet agree.
- X.3 user: imports in helpers. recommend: `datetime` and `math` allowed (F4.110).
- X.4 (with C6.8, G6.30) user: empty DB. recommend: only a missing env package gives the empty DB; other load errors stop; on the empty DB every `db`/`db_all` read, absence tests included, takes the blocking value, because "no record" there means "unknown", and `is None` would otherwise pass (fail open).
- X.5 user: "every field named exists in O". recommend: say "every field the check can type exists in O" (F4.139).
- X.6 user: key arguments. recommend: 0 to 2 (F4.40).
- X.7 user: "every failure takes the blocking value". recommend: drop the claim; build to the lists in section 7.
- X.8 user: unknown-effect window. recommend: same-tool floor rule of F7.46, not "strictest window"; a failed build exits 6 as decided.
- X.9 user: "the one open door". recommend: say "the one open door code can see", plus the seven prompt-only holes.
- X.10 user: unknown-effect window as safeguard. recommend: describe it as over-blocking only when yes allows (F7.47).
- X.11 user: guard engine unchanged. recommend: say the formula language is v4's with the listed additions; under U1 the decision code is new.
- X.12 user: undefined terms. recommend: define "skip" (F6.21) and "lost chunk" (F7.27) in the report glossary; no code effect.

## B. Section 3
- G3.1 resolved: input = tau-bench v1 env package `envs/<domain>/data/<stem>.json`, each a JSON object `{key: record}`; tool schemas = each tool's `get_info()` dict `{type: function, function: {name, description, parameters}}`, read from files (tau data; inv a 3.3). "Map whose entries carry their own key" = an object whose values are all objects (lead).
- G3.2 resolved: singular rule: `ies`→`y`; `sses`→`ss`; `xes|ches|shes`→drop `es`; ends `ss|us|is` unchanged; else drop one trailing `s` (lead).
- G3.3 resolved: a key "is a name" when it matches `^[A-Za-z_][A-Za-z0-9_]*$` (lead).
- G3.4 resolved: ids of a type = its record keys (top-level) or its `id_field` values (nested); only string values count; need at least 1 distinct value; a tie at ≥90% between two types gives no FK; self references allowed (lead).
- G3.5 resolved: `value_type` from non-null values: all bool→boolean, all int→integer, int/float mix→number, all str→string, dict→object, list→list, else or null-only→any; `enum` never emitted by Stage 0 for DB fields, kept from schema `enum` for args (lead).
- G3.6 resolved: Stage 0 always writes `target_source: "tagged"`; `foreign_key` stays a legal value it never produces (lead; F3.56 needs a tag).
- G3.7 resolved: types in file-stem order then nested; tools in schema order (respond last); fields and args in source order; items: per tool target_id, log events, then call_args, then all db_fields by type; file order is that order (lead, F3.92).
- G3.8 resolved: the tool earlier in schema order keeps the plain name (lead).
- G3.9 resolved: plain log_event `ok: true` (TEX:122 "a successful call").
- G3.10 resolved: prefix join with `_`: `<parent>_<name>` or `t_<name>` (lead; TEX:100).
- G3.11 resolved: the same `safe_name` applies to types (before singular) and to every item path part, `n_` rule included (OF:76, OF:80).
- G3.12 resolved: table = `--tags FILE` JSON `{real tool name: entry}`; tagger through `Backend.complete("tag_<domain>", request)` (lead).
- G3.13 resolved: the `tagger` drafter writes the prompt from F3.63–F3.65, F3.80–F3.82; schema = F3.65 (lead).
- G3.14 resolved: no `required` key = nothing required, so check (5) fails; a dotted path that crosses `[]` fails (5) (lead; fail closed to unknown effect).
- G3.15 resolved: `refers_to` only for string or integer args, list elements included (`[]` path); enum args too (lead).
- G3.16 resolved: owner is set only for accepted creates (F3.60).
- G3.17 resolved: `<run>/O.json`, `<run>/stage0.log`; `domain` = domain name; `about` = null (lead).
- G3.18 resolved: reserved real names first, then reserved-word `_tool` suffix, then clash `_2` in schema order (lead, F3.33–F3.35).
- G3.19 resolved: log lines are plain text `stage0: <event>: <tool>: <detail>`; drafter fixes the event list (lead).
- G3.20 resolved: `db_field` items are made for `any` and null-only fields too (lead; F3.85 excludes only object and list).
- C3.1 resolved: lower case `^[a-z][a-z0-9_]*$` for items, types, subtypes; report wins (precedence 1).
- C3.2 resolved: O file uses `test: {expr}|{item}` (OF); draft uses `test_expr`/`test_item` (F4.44). Both hold.
- C3.3 resolved: no log event for `respond` (TEX, OF).
- C3.4 resolved: the new tagger prompt contains all three lines (TEX).
- C3.5 resolved: `anyOf` or `oneOf` (TEX wins).
- C3.6 resolved: each object on the dotted path must be required too (TEX wins).
- C3.7 resolved: wording only; TEX behavior.
- C3.8 resolved: TEX:100 rule (see G3.10).
- C3.9 resolved: see G3.6.
- C3.10 resolved: exact `read` only (DNB F3.54).

## C. Section 4
- G4.1 resolved: a chunk with zero sentences gets no model call and is not lost; zero sentences overall → 0 rules → exit 6 (F7.70).
- G4.2 resolved: `render_question` = lines joined by `\n`: ask; `The arguments that matter: a, b.` (omitted when key_args empty); each definition; `Yes, in any words: x; y.`; `No: x; y.`; `Default: <default>` (lead).
- G4.3 resolved: the evaluator supports a generator inside `min`/`max`/`sum`/`any`/`all` at run time, because F4.79 accepts it at build.
- G4.4 resolved: the `stage1` drafter writes the prompt: system part = rules and generated language section; user part = chunk text with sentence ids, O as JSON, earlier rules as JSON (lead).
- G4.5 resolved: summary keys fixed in the `build` contract (see G7.7); "incomplete" = at least one lost chunk and no abort/pending.
- G4.6 resolved: rounds repeat to a fixpoint; cap = number of parts + 1, hitting it is an internal error (exit 1) (lead).
- G4.7 user: see U10.
- G4.8 resolved: a sentence id not of this chunk fails F4.46: a rule is dropped (F7.19), an item stubbed (F7.9).
- G4.9 resolved: helper module = imports, then one `def`, optional docstring; inside: no nested import, no `del`, recursion refused (F4.127); `assert`, `for…else` allowed. Drop the v4 registered-name check (F4.128 void).
- G4.10 resolved: added names avoid F3.23 reserved list.
- G4.11 resolved: a helper name used as a bare value is refused (OF:146).
- G4.12 resolved: `events(tool=…)` takes a text constant naming an O action; `ok` a True/False constant; else refused at build (lead).
- G4.13 resolved: `date(non-text)` gives None; `db()` with a non-constant type is refused at build (lead; T:264).
- G4.14 resolved: `#`–`######` all start chunks; list markers `-`, `*`, `+`, `\d+.`, `\d+)`; abbreviations fixed list (`e.g. i.e. etc. vs. Mr. Mrs. Ms. Dr. No. St.`) plus single-capital initials (lead).
- G4.15 resolved: `description` may be null; an exception link on a "no rule" draft is moot (no rules).
- G4.16 resolved: the build never evaluates expressions, so `today` is not needed at build (lead).
- C4.1 resolved: code replaces `derived_from`; a differing model list is a warning (TEX, sheet P12-91).
- C4.2 resolved: warning only (TEX:122, OF), compared with the rendered question (TEX:106, DF, OF).
- C4.3 resolved: run-time blocking value (TEX:302 wins).
- C4.4 resolved: the eight classes TEX:356 lists.
- C4.5 resolved: six keys; grouping only.
- C4.6 resolved: deep copies at run time (OF:170); both hold.
- C4.7 resolved: 0–2.
- C4.8 resolved: imports allowed (see X.3).
- C4.9 resolved: condition atoms lower case (DF).
- C4.10 resolved: example is not a complete draft; tests must not use it as one.

## D. Section 5
- G5.1 resolved: `rule_set.json` keeps the vendor shape `[ref v4_formats]` §1 (flags a/b true, rules, predicates, action_names, circuits, sentences, dispositions); `facts.json`, `questions.json`, rule table get a v5-own schema written by the `stage2` drafter from `[ref v4_formats]` §2–4 minus v4-only fields (inv a 2.3).
- G5.2 resolved: question ids `K1..` in O item order; entry holds `id, item, fact, question, second, quote_from, key_args, on_unclear, skip, skip_value, allow, text_sha256` `[ref v4_formats]` §4; no `system`/`price` (run-time prompt lives in `questions`).
- G5.3 resolved: ids `"1".."n"` in chunk order then draft order, after folding and drops, no gaps (lead).
- G5.4 resolved: `if_nonexistent` is a part-level field equal to the fact's blocking value (F5.26, F5.24 example).
- G5.5 resolved: `policy` = the item's own sentences; for layer-0 items, the sentences of the rules that use them `[ref v4_formats]` D:159.
- G5.6 resolved: after folding, the parent rule id is in `rules` of every fact the exception used; the parent cites the exception's sentences too (lead).
- G5.7 resolved: polarity per atom from `formula.polarity`; blocking value = value that makes the rule false; a fact needing both values gets a twin `<name>__bv_true` `[ref v4_formats]` D:222.
- G5.8 resolved: unbindable name → stub and listed in summary `problems` (see C5.2).
- G5.9 resolved: S99 citation on an exception = exception dropped with reason `unknown sentence id`, counts as a rule drop (exit 6) (lead; F5.16, F7.23).
- G5.10 resolved: `stage2.check` problems → files still written, exit 1 (F7.67, F7.77).
- G5.11 resolved: `O.json` = final O; `policy.txt` = `splitter.numbered`; descriptions = rule `description` or empty (lead).
- G5.12 resolved: one part `a` per fact: source `database|arguments|event|structure|question` by item kind; question item: question part plus optional skip part, combine `b OR a` (skip true → skip_value path) `[ref v4_formats]` D:157; drafter fixes the exact combine.
- G5.13 resolved: `allow: {fact: value}` on the question entry; polarity from the rule table (F5.39).
- G5.14 resolved: `dispositions` per sentence (`rule|exception|no_rule`), `circuits {action: [ids]}`, `action_names` = O action names `[ref v4_formats]` §1.
- G5.15 resolved: code items cannot ask (no ask function in the language), so only question items get question ids; F5.40 holds by construction.
- G5.16 resolved: sorted keys, indent 2, trailing newline for every file (lead, as F3.10).
- G5.17 resolved: no per-action split; only the blocking-value twin (G5.7).
- G5.18 resolved: `TRUE`/`FALSE`-only conditions allowed; a `FALSE` rule always blocks (lead).
- G5.19 resolved: no testable behavior.
- C5.1 resolved: four guard files plus `O.json`, `policy.txt`.
- C5.2 resolved: stub (sheet [built]) and listed as a problem in the summary; never blocks the build by itself.
- C5.3 resolved: see G5.15.
- C5.4 resolved: see G5.5.

## E. Section 6
- G6.1 user: see U1. Check result = `CheckRecord{decision, failing_rules, facts, questions, message}`.
- G6.2 resolved: `logic` parsed by `formula.parse_condition` after `IMPLIES`; facts looked up by atom name, twins by `__bv_true` (lead, G5.7).
- G6.3 resolved: parts in id order, combine by `formula.eval_condition`; skip part first, question asked only if skip not true (OF:115).
- G6.4 resolved: the language is section 4 (`formula`).
- G6.5 user: see U3.
- G6.6 user: see U5.
- G6.7 user: see U5.
- G6.8 resolved: answer JSON `{answer: yes|no|unclear, quote, missing}`; bad JSON, other keys, or an answer outside the set = not valid `[ref v4_formats]` §4.
- G6.9 user: see U7.
- G6.10 resolved: the `questions` drafter writes the system prompt; window rendered as `user: …` / `agent: …` lines; action line = O action name + key-arg values (lead, F6.61).
- G6.11 resolved: answers cached per run by sha256 of (question id, wording, rendered request) (inv b 2.1).
- G6.12 resolved: yes/no/unclear only; yes/no map to the fact value through the `allow` map.
- G6.13 resolved: see G5.13.
- G6.14 resolved: guard loads `compiled/` (4 files + `O.json` + `policy.txt`); any missing file or `stage2.check` problem → `GuardLoadError`.
- G6.15 resolved: OpenAI chat messages as saved in `data/partner_runs` episodes (`role` user/assistant/tool, `tool_calls`, `tool_call_id`); a user turn = one user message (tau data).
- G6.16 resolved: executed calls = calls that ran (saved `executed`/tool outputs); blocked calls never ran and are excluded.
- G6.17 resolved: rebuilt DB at check k = start data + replay of executed calls before k, in order, cached incrementally per conversation; a replayed call that raises stops that conversation with an error row (F6.98 spirit).
- G6.18 resolved: guard reads env data through a read-only view; helpers get deep copies (F6.18).
- G6.19 resolved: usable target value = non-empty string or integer (lead).
- G6.20 resolved: list-valued type args are expanded element by element for read and reply (lead).
- G6.21 resolved: known ids come only from executed call args that refer to a type (report, C6.1); the F6.47–F6.49 filter applies.
- G6.22 resolved: word list = first existing of `/usr/share/dict/words`, `american-english`, `british-english`; lookup lower-cased; tests inject `words=` (lead).
- G6.23 resolved: the padding message may lie outside the 8-message span, never before the floor (lead).
- G6.24 resolved: "differs" = different start index.
- G6.25 user: see U6. Rest resolved: last agent message + last 2 user messages, conversation order; fewer exist → take what exists.
- G6.26 resolved: the pending reply is shown as a separate `pending reply:` block and counts as an agent message for the quote (F6.85).
- G6.27 resolved: questions run one after another in rule then atom order (lead).
- G6.28 resolved: one JSON line per check in `<out>/checks.jsonl`: step, action, decision, rules, facts, questions (branch, calls, answer, quote, window kind), db label, allows, errors (lead).
- G6.29 user: see U4.
- G6.30 user: see X.4.
- G6.31 resolved: an action with no rules is allowed (F1.5: only a false condition blocks).
- G6.32 resolved: one step per tool call in message order; an assistant message with content and no tool calls is a `respond` step (vendor `make_step`, inv a 5.4).
- G6.33 resolved: call 2 is sent as is, even when `second` equals `ask`.
- G6.34 resolved: log_event true when an executed call has real name = item's tool, ok matches, and (if `arg`) its `args[arg]` equals the pending call's `args[arg]`.
- C6.1 resolved: report wins (known ids from earlier call args).
- C6.2 resolved: report wins (successful, refers to a type).
- C6.3 resolved: wording 1 = the rendered `question`, wording 2 = `second` (F4.48, F5.30).
- C6.4 user: see U5.
- C6.5 resolved: report wins (DB, args, messages via `shown`/`events`).
- C6.6 resolved: one question per fact, so the allow value sits on the question entry keyed by fact.
- C6.7 resolved: 0–2.
- C6.8 user: see X.4.
- C6.9 resolved: skip branch runs before call 1.
- C6.10 resolved: report (unknown speaker → every quote fails).
- C6.11 resolved: same window; ends at the last message before the pending step.

## F. Section 7
- G7.1 user: see U10.
- G7.2 resolved: aborted build → exit 2, `failed: true`, reason `aborted at <chunk>`; pending → exit 3, `failed: false`, `pending: true` (lead).
- G7.3 resolved: a non-finite or non-numeric `--max-stub-rate` is refused at argument parsing, exit 2, no files touched (lead).
- G7.4 resolved: numerator = distinct stubbed added parts (Stage 1 or Stage 2); denominator 0 → rate 0 (lead).
- G7.5 resolved: dropped helpers go in `dropped_helpers`, not `dropped_rules`; no exit 6 by themselves (TEX:131).
- G7.6 resolved: `<run>/warnings.jsonl`, one JSON line `{stage, chunk, part, kind, detail}` per fix-up or warning (lead).
- G7.7 resolved: summary keys: `exit_code, failed, pending, reasons, stage1_status, rules, dropped_rules, dropped_helpers, lost_sentences, stubs, stub_rate, max_stub_rate, rules_reaching_stub, uncited_sentences, unknown_effect_tools, unchecked_reads, stage0_fallback_lines, problems` (lead).
- G7.8 resolved: reason strings are a fixed enum in the `draft_checks`/`stage2` contracts (e.g. `broken rule`, `args read not on action`, `respond rule names a stub`, `respond rule names a Stage 2 stub`) (lead).
- G7.9 resolved: accept list not built; F7.81 is conditional on a real model dropping often.
- G7.10 resolved: see G4.6.
- G7.11 resolved: unknown effect has no `<tool>__target` item; a name to it fails check 1 and stubs → blocks (F3.58).
- G7.12 resolved: four statuses of F4.157.
- G7.13 resolved: done in `stage2`; the chunk is not marked incomplete.
- G7.14 resolved: drafters of `tagger` and `stage1` write prompt text from the intent facts.
- C7.1 resolved: TEX wins; helper drop is not a rule drop.
- C7.2 resolved: TEX wins; a stub that fails again stays a stub.
- C7.3 resolved: TEX wins; `unchecked_reads` reported.
- C7.4 resolved: TEX wins; delete old O, rule list, compiled files, summary.
- C7.5 resolved: fix-ups run in `apply_draft` before validation and are warnings, not problems (TEX).
- C7.6 resolved: minor, no code effect.
- C7.7 resolved: same trigger.
- C7.8 resolved: compare exact; print with 2 decimals (lead).
- C7.9 (lead, found here: F7.34 vs F4.90/F4.91) resolved: DNB F4.90/F4.91 win; a non-bool under `not/and/or` and a NaN give the blocking value.

## G. Sections 0, 1, 2, 8, 9
- G2.6 resolved: see G5.1; files go to `<run>/compiled/`.
- G2.7 resolved: guard reads `<run>/compiled/` given by path.
- G2.10 resolved: `stage2.check` = cross-file consistency (every atom a fact, fact rules = rule-table rules, blocking values match, question ids exist, sentence ids exist); problems → exit 1.
- G2.12 resolved: `logic` and `circuits` use O action names; the guard maps real → O name (F3.31 wins over `[ref v4_formats]` D:146); rule ids digit strings (F5.5).
- G0.1 resolved: owned by section 7 facts.
- G1.1 resolved: see G6.31.
- G1.2 resolved: `respond(text)`, F3.25/F3.27.
- G2.1 resolved: run folder layout in the `build` contract (`O.json`, `stage0.log`, `tagger/`, `stage1/`, `compiled/`, `build.log`, `warnings.jsonl`, `summary.json`).
- G2.2 resolved: in order, each sees O as grown (F4.13).
- G2.3 resolved: F7.6/F7.7.
- G2.4 resolved: section 4 facts F4.1–F4.11.
- G2.5 resolved: section 3 facts F3.63–F3.75.
- G2.8 resolved: see G7.7, G3.19.
- G2.9 resolved: `Backend.complete(key, request) -> str`; chosen by `--backend`; file adapter = offline mode.
- G2.11 resolved: exit 0, 1, 2 (aborted / bad args), 3 (pending), 5, 6; higher wins (F7.77).
- G8.1 resolved: e2e lane writers produce canned drafts (plan).
- G8.2 resolved: blind test writers (plan).
- G8.3 resolved: keep a cheap tripwire in `paid_gate` (`forbid_reads` = `data/facts`, `data/rule_tables`, `data/rules`, `data/questions`, `data/tool_table.json`).
- G8.4 resolved: e2e lane designs the library domain (plan).
- G9.1 user: see U1.
- G9.2 resolved: section 4 facts.
- G9.3 resolved: `state` (section 6 facts + tau data).
- C0.1 user: see X.1.
- C1.1 resolved: S1:41 defines fail open.
- C2.1 resolved: the tagger string is `unclear`; "unknown effect" is the outcome.
- C2.2 resolved: void; replaced by `stage2.check` (G2.10).
- C2.3 resolved: example id only; no code effect.
- C8.1 resolved: proof gates void; the new suite is this rebuild.
- C8.2 resolved: no code effect.
- C9.1 user: see U1 and X.11.
- C9.2 resolved: void.
