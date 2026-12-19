# v5 rule extraction: decisions (grilling, 2026-12-17/18)

Idea: "ground first". Only rule extraction changes. Everything else is tracker v4.

## Flow (user's version)
1. Code builds O from pure facts (no LLM).
2. LLM writes rules from the policy, using O items as much as it can.
3. Every predicate in the rules that is not in O is added to O as a non-code predicate.
No fix loop.

## Settled
- Output: new rules (not TGR's 98).
- No runs now. Smoke tests at the very end ($0: builds both domains, passes v4 checks, guard loads arm, runs on a few logged conversations with fake question backend). Task success measured later.
- Full automation. No person in the pipeline.
- Questions: one shot, prompt carries v4's lessons on writing questions.
- Policy fed in chunks (one section per call). O grows across chunks. Reason: scales.
- Splitter is generic: headings if present, else paragraphs; code numbers sentences (S1, S2...). No per-dataset prep.
- World description at the top of the policy is not cut by hand. LLM may answer "no rule here".
- Rule form: TGR's `action IMPLIES condition`.
- Unused O items stay in O.
- Stage 2 (code): turn the draft into v4's 3 files (rule set, facts file, questions file) and check them. Bookkeeping fields (blocking_value, rules, policy, rule table) are filled by code, not the LLM.
- Stage 3: new guard arm `tracker_v5`. Rule-table path made settable.
- Domains: airline + retail, same pipeline, no per-domain hand edits.
- Paths: design notes in `v5_architechture/`; code in `predicate_correctness/tracker/extract/`; outputs in `data/v5/{domain}/` (`data/rules/` is frozen by a hash manifest).
- Order: build stages 2-3 first against a small hand-made O and a fake draft. Stages 0-1 after the deep pass on O.

## O design (round 4-5)
- O is a type tree. Nodes = types (from DB kinds). Two edge types: "subtype of" (VIP customer < customer; rules flow down) and "derived from" (fare difference <- old fare, new fare).
- A subtype = type + a test. Test is usually code, sometimes semantic (non-code).
- LLM uses O as much as it can. New items it adds are sorted: code (expression over O) or non-code.
- Policy constants (max 5 passengers, 24h) are literals in expressions, not O items.
- Arg values that come from the DB are already in O. Whether a user-given value plays the right role (partner id vs own id) is non-code. Code only finds where the value appeared. Do not overfit to the id case: a question may need more context than the one message holding the value.
- Message window: start at the suspected spot, widen backwards if needed. Details later.
- Drop v4's private DB copy (replay). Guard reads the live DB at check time. Reasons: not our area, messier comparison, a source of error, not part of the main contribution. This changes v4 too: rerun v4 later for a fair comparison.
- Tool read/write labels and arg->type links: micro detail, decide later. General method first.

## Open (deep pass, next)
- What goes in O. DB fields are obvious. Tool args: which tools, which args, how do we know agent-chosen args are good? Tool log, message structure. User calls O a "predicates tree".
- What a non-code predicate must carry (code part + question? question only? message window?).
- Extraction model: later.
- Research notes: `research_O.md` (sub-agent).

## Round 6-7
- Exceptions: simple version. An exception rule names the parent rule it excepts when the LLM writes it. Code rewrites the parent to `action IMPLIES parent_cond OR (subtype_test AND exception_cond)`. Safe default: no link -> parent rule stays -> guard blocks. No tighten/loosen label, no candidate list, no extra pass. Exception-before-rule order: user judges the fear unjustified; not handled.
- Non-code predicates: optional code skip is agreed. Message window design: open, sent to Fable (low effort). User worry: many LLM calls when approval comes after a side conversation; start-spot idea may not be general.
- Window widening on "unclear": agreed in principle.
- Question window start: see `council_window/agreed.md` (council result). One split left: all content details vs 0.7 weighted.
- FINAL window rule: `council_window/agreed2.md` (id-only; USER CHOSE Fable: latest + one retry from earliest on "no" mention in last 8 after floor). Value matching dropped.
- O step 0: target ids from schema foreign keys (relational schemas; good enough for now).

## Build log
- P3 splitter: markdown `#` headings win; else heading-like lines (short, capitalised, no end punctuation, block start, body follows, next line not lowercase); else blank-line paragraphs. Heading text is the chunk title and is not a sentence. Each bullet item is its own sentence; abbreviation list is generic (e.g., i.e., etc., Dr., Sec., ...).
- P5 live DB: `tracker/state/live_db.py` (new, no existing file edited). Switch = `guard.state_source = live_db.live_source(domain)` (the existing offline-speed seam); default stays build_state, so v4 is unchanged.
- P5 live DB: the guard gets no env (check gets executed, msg, n_exec). P9 must wrap the episode: `with live_db.bind(env): ...` in run_unit (per thread, since one guard serves many threads). Bind the env, not env.data: reset() replaces the dict.
- P5 live DB: only db_get/db_all are live. shown, events, today, pending still come from the saved messages. No tool is replayed (a replay would write into the live DB), so mismatches stay empty and event match is None.
- P5 live DB offline: no env exists, so the stand-in is the DB rebuilt from the saved run (build_state replay = default, `offline_source()` returns None). Equal to a live read for one agent; differs only when other agents write to the same DB.

## Build log
- P1: O is one JSON file: `schema_version`, `domain`, `types`, `subtypes`, `tools`, `items`. Spec: `specs/O_format.md`. Code: `tracker/extract/ontology.py`.
- P1: edges are not stored. `subtype_of` = subtype.parent; `derived_from` = item.derived_from; `edges()` builds the list. One source of truth.
- P1: types, subtypes and items share one namespace of bare identifiers. Expressions name them as bare values (no dots: v4 forbids attributes). Tools have their own namespace.
- P1: layer 0 name convention: `{type}__{path}`, `{tool}__{path}`, `{tool}__target`, `{tool}__ok_call` / `{tool}__{arg}_ok_call`. Only uniqueness is checked.
- P1: write tools carry `effect` (create/update; cancel = update), `target_type`, `target_arg` (null for creates), `target_source` (foreign_key/tagged). Args carry `refers_to` and `owner` (the owner id the window rule skips for creates).
- P1: value types of layer 0 items are looked up in the type/tool, not stored twice. Code items store `value_type`; non_code, log_event and subtypes are boolean.
- P1: expressions = v4 language with an empty helper registry: no v4 helpers. O type names are the kinds for db()/shown().
- P1: GAP: v4's language has no arithmetic. A numeric difference (fare difference) cannot be an O item; write it as a comparison (`new > old`) or use sum([...]). P6/P8 must live with this or add helpers later.
- P1: code item `derived_from` must equal the O names its expr uses. non_code `derived_from` must include the names its skip uses.
- P1: non_code skip = `skip` (expr) + `skip_value` (bool): skip true -> question not asked, item = skip_value. `on_unclear` default "block".
- P1: added items and subtypes need >= 1 sentence id `S<n>`; layer 0 has none. Provenance is fixed by kind.
- P1: test fixture uses "vip", not "gold": the no-gold scan flags identifiers containing "gold" in tests.
- P1: binding of bare names (proposal, P8 applies it): type X row = the one non-list arg of the pending call with refers_to X; else one foreign-key hop from the target row; else not bindable -> use db('X', id). `[]` paths give lists. Spec section "Binding".
- P1: validate_dict never raises on wrong JSON types: every name/path/expr key must be a text (or null where allowed).
- P4 window: `tracker/extract/window.py`, `pick_window(messages, events, pending_call, o, span=8) -> WindowResult(primary, retry, fallback_used, keys, floor_index)`. Input = the saved chat history (build_view format) or a MessageView; windows are lists of message-view Entry objects (role, text, ref, hist_index). `events=None` reads executed calls from the view's tool entries (that is how the floor gets a message position; state.events_where has no message index). P9 may pass its own events as dicts {tool, args, ok, ref}.
- P4 window: common-token filter without network: a key is ignored if under 4 chars, or letters-only and not all caps (a word shape: "refund", "Premium"), or in a disk word list (/usr/share/dict/words etc.) when one exists. Tokens with a digit, "_" or "-" are never words; all-caps letter ids ("ABCDEF") are kept. No list on this machine, so the shape rule decides.
- P4 window: only mentions with a user message after them count (primary and retry both). A user mention in the last user message alone does not set a start; if nothing else is mentioned the fallback runs (it still contains that message).
- P4 window: padding one back never crosses the floor. Fallback is also cut at the floor. Matching is case-insensitive, whole token (no letter/digit/"_" glued on either side); "#" before an id is ignored.
- P4 window: floor for updates = last ok write call (any write tool) whose own target arg equals the pending target id; writes with the same tool on another id do not count.
- P4 window: GAP: updates whose target arg is a list (several ids) use all ids as keys and floor matches on any one of them. Non-target ids (new items, payment) are never keys, so a call that only touches those has no key (creates with no foreign keys always fall back).
- P2 stage0: `tracker/extract/stage0.py` (`python -m tracker.extract.stage0 --domain X`, out `data/v5/X/O0.json`). `build(domain, tables, tool_infos, tagger)` is the pure builder (injection point for in-memory domains and for an LLM read/write tagger).
- P2 types: one type per top-level data file (name = singular of file stem); a dict whose entries all hold their own key in one field becomes a nested type (`nested_in`); other dicts are structs, or free-key maps (path part `[]`) when a key is not an identifier or > 20 keys. Lists flatten to `[]` paths. Container paths are kept as fields (object/list); db_field items are made for leaf fields only.
- P2 id field: the field equal to the record key in every record; if none (e.g. users keyed by id with no id field), a synthetic string field `<type>_id` is added.
- P2 enum: string field, 2..10 distinct values, each seen >= 3 times, values <= 40 chars; not for id or foreign-key fields.
- P2 foreign keys: value overlap only: >= 0.9 of a field's distinct string values are ids of one type (ties broken by type name inside the field name, else skipped and logged). Needs data, so a domain with no rows cannot get foreign keys.
- P2 arg refers_to: arg's last name part (or its singular, or a 2+ part suffix: new_item_ids -> item_id) must equal the id field name or a foreign-key field name of exactly one type. Name match, but against names learned from data.
- P2 effect: target type = (1) junction rule: a type no arg refers to whose foreign keys cover >= 2 arg types, else (2) first type named in the tool name, then in its description, else the arg type. If the named type is not given by an id but an id arg's type has a non-list foreign key to it, that child row is the target. Non-list arg referring to the target -> update (target_source foreign_key), else create. Name matching is a heuristic: no DB diff is available.
- P2 owner: create tools only; set only when exactly one non-list arg refers to a type the written type points to by a non-list foreign key. Several (e.g. loan -> member and book) -> no owner.
- P2 items: db_field per leaf field; call_arg per arg of write tools; target_id per update tool; log_event `{tool}__ok_call` for every tool plus `{tool}__{arg}_ok_call` for every arg with refers_to (ok=true).
- P2 NON-GENERAL INPUT: read/write labels come from `data/tool_table.json` changes_db via `tag_write_tools()` (swap for an LLM tagger). Env folder is found through the package `tau_bench.envs` (constant `ENV_PACKAGE`, or `--env-root`).
- P2 gaps: types whose rows come from tool output only (airports, product_type) are not in layer 0. Lists of objects with ids (order.items) stay as `[]` paths, not nested types.
- Expr language: added `+ - * /` and unary minus (numbers only; None/text/bool operand or divide by zero -> TypeError -> type_error -> blocking value). Edited `tracker/facts/expr.py` (validator, `arith`) and `fact_eval.py` (AST rewrite); v4 facts unchanged. Test: `tests/test_expr_arith.py`.
- P6 draft: `tracker/extract/draft.py` + `draft_schema.json`, spec `specs/draft_format.md`. Top keys: `no_rule_reason`, `rules`, `code_items`, `question_items`, `subtypes` (three lists, not one list with a kind, so the schema needs no oneOf). Schema is strict style: every key required, optional = null/[]; `from_dict` is lenient.
- P6 condition = text in v4 rule logic (`NOT AND OR`, parens, `TRUE FALSE`) over boolean O names; comparisons go into boolean code items. P8 emits `action IMPLIES (condition)` as is; each atom is one fact, so the rule table keeps per-fact flip sets. Own small parser, tested equal to `ltlf.syntax_errors`.
- P6 names: added names and condition atoms must be lower case (rule logic `NAME_RE`), not a tool name (actions are atoms in the logic), new to O.
- P6 rule ids: draft ids are local (no "."); `apply_draft` makes `<chunk_id>.<id>`. `chunk_id` is set by the runner, not the LLM. `exception_of` = local id earlier in the draft or an earlier global id.
- P6 exceptions: `exception_of` + `exception_subtype` together; same action as parent; no chains (parent not an exception); condition may be `TRUE`. An exception rule is not compiled alone: P8 rewrites the parent with `exception_rewrite()` and drops it.
- P6 no rule here: `rules == []` needs `no_rule_reason`; items/subtypes may still be added (definition chunks).
- P6 question item: speaker, ask, definitions, yes_forms, no, default, key_args (0-2 call_arg/target_id items of one tool), skip, skip_value, on_unclear, second (optional, unchecked except non-empty and != ask). `apply_draft` renders the parts into O `question` (`render_question`); O `derived_from` = skip names + key_args.
- P6 code item: LLM gives `derived_from`; checked equal to the names expr uses (no auto-fill).
- P6 binding check: every call_arg/target_id item reached from a rule (via derived_from, subtype tests, parents) must belong to the rule's action.
- P6 validate: own checks, then the draft is merged into a copy of O and `ontology.validate` runs; only new problems are reported. `apply_draft` raises `DraftError`, never mutates inputs.
- P6 GAP (O_format): non_code has no field for speaker / key_args / second; P8 reads them from the drafts until O gets them. Only write tools can be rule actions, so v4-style `respond` and hand-off rules cannot be written.

## User decisions 2026-12-18 (after L3)
- No few-shot examples in v5 questions. Traps go in the question's "No:" list.
- The question names only the 1-2 key arguments, not the full call (overrides agreed2's "full arguments").
- Expression language gets + - * / (extend v4's expr.py; v4 files never use them; proof gates must stay green).
- Re-ask vs window retry: OPEN. Sonnets research why v4 re-asks; Fable proposes; user approves.
- Retry (Q1, approved): Fable's merged single retry, lessons/reask_proposal.md. Max 2 calls. "no" + earlier mention -> same wording, wide window. Unresolved -> second wording, wide window if one exists. Call 2 wins; still unresolved -> on_unclear. Stage 1 must write `second` for every question.
- Widen on unclear too (Q2): yes.
- Actions (Q3): the guard checks EVERY agent step before it happens: any tool (read or write) and `respond(text)`. Rules may name any of them. Policies can restrict reads too. TGR already had respond (6), read tools (10 retail), transfer (2).
- Helpers (Q4): no hand-added helpers. When Stage 1's model (gpt-5.3-codex) needs a function the expression language lacks, it writes it: a small pure Python function with a docstring, stored in O as a helper item, reusable by later chunks. No example-based checks (user: documentation is enough). Static safety check kept (no imports except datetime/math, no IO, no eval/exec/dunder).
- Stage 1 model: gpt-5.3-codex.

## Build log F1
- F1a actions: Tool gets `kind` (read/write/respond); `writes` kept (draft.py, window.py read it) and must equal kind == write. Missing kind on load = from writes, so old fixtures still load.
- F1a respond: Stage 0 adds one generic tool `respond` (kind respond, one arg `text`: string) to every domain. It gets a call_arg item `respond__text`, no log_event (a message is not a tool call). A domain tool whose safe name is `respond` becomes `respond_tool`.
- F1a call_arg items: now for every arg of every action (read, write, respond), not only write tools. Validator no longer limits call_arg to write tools. Regenerated O0: additions only (12 airline, 11 retail new call_arg items), nothing removed or changed.
- F1a safe names: `stage0.safe_name` (camelCase -> snake, other chars -> `_`, lower, `n_` before a digit). Tools and types get safe names; source name kept in optional `original` (Type, Tool). Field/arg `path` stay the real keys (they read data and call args); item names use safe path parts. Clash -> `_2`; reserved or `respond` -> `_tool`. refers_to / name index / types_in_text compare safe forms, so `loanId` matches `loan_id`.
- F1a validate: tool (action) names must be lower case (rule logic atoms). Type/subtype/item names keep the identifier rule (Stage 0 makes them lower case; P6 already forces lower case on added names).
- F1a non_code: new required `second` and `quote_from`, optional `key_args` (default []). `second`: non-empty, differs from `question` (case/spacing ignored) and is shorter (reask_proposal says "shorter"). `quote_from` in user/agent/either (draft's `both` maps to `either`). `key_args`: 0-2 call_arg/target_id item names of one action (P6's convention: item names, not arg paths).
- F1a helper item kind `helper` (added, needs sentences): `params`, `docstring`, `python`. No derived_from (pure function). Helpers are not values: excluded from value_names, not listed in derived_from of code items, derived_from may not name one. expr_names returns a new "helpers" key; "names" unchanged.
- F1a helper static check (`tracker/extract/helpers.py check`): top level only datetime/math imports + one def named `name` with args == params; allow-list of names (args, locals, imports, safe builtins) plus a deny list; no `_`-names or `_`-attributes (covers dunders), no attrs os/sys/subprocess/format/format_map (`.format` reads attributes); no while, nested def/lambda/class, with, global/nonlocal, yield, async, decorators, defaults, self-call; limit 4000 chars / 80 lines / 600 nodes. Never raises.
- F1a helper runtime: exec once with safe builtins and an import hook for datetime/math only; wrapper drops ctx, deep-copies args (no DB mutation), any exception -> TypeError -> v4's type_error -> blocking value. Gap: a for loop over a huge range is "bounded" but slow; no time limit.
- F1a helper scope: v4's global registry untouched. Added to `tracker/facts/fact_eval.py`: `HelperScope`, `scoped()` (ContextVar overlay) and `_active()`; validate_expr, helper_use_problems, compile_expr (scope key in the cache key) and _run_part read `_active()`. No scope = exactly v4. `helpers.bound(o)` compiles O's helpers once (cached on the O object) and enters the scope. Per thread/context: P9 must enter `bound(o)` inside each worker thread, per check. Helper names that equal a registered v4 helper are refused. Helper source = "arguments" (callable from any part).
- F1a no helper calls another helper (each is standalone). Reuse across chunks = expressions call the same helper.
- F1a draft.py (F1b's file) minimal edits so tests stay green: `_to_items` passes second, quote_from (both -> either), key_args to O; key_args still also go into derived_from (the P6 binding check walks derived_from). test_second_is_optional became test_second_is_required. draft_format.md airline example got a `second`.
- F1a status (stopped on budget): DONE items 1-8 (actions, safe names, non_code fields, helper kind + check + scoped loader, O_format.md, O0 regenerated, tests, this log). Runner 30/30 modules PASS; proof_gates light PASS (G1 rows = baseline). NOT STARTED (review follow-ups, open): (a) compile_helper exec errors (e.g. `from datetime import nope`, annotation `1/0`) raise raw, not HelperError; (b) v4-name clash check in validate depends on register_all() having run; (c) frame attributes (gi_frame, f_back, f_globals, tb_frame ...) not in DENY_ATTRS, likely an escape; (d) datetime.now()/date.today() pass the check (wall clock, not pure); (e) Exception/AttributeError/OverflowError not in the allow-list; (f) no test for "derived_from names a helper"; (g) no Ontology lookup by `original` tool name; (h) O_format.md Binding section still says "pending write call"; test fixture docstring says "same as spec" but no longer is.
- F1 window actions: the floor uses `tool.kind == write` (not `writes`); logged tool names map to O tools by `name` or `original`, so a `modifyLoanDue` event is the write `modify_loan_due`.
- F1 window read: keys = every refers_to arg of the read call (owner included, as updates use their target id); floor = last executed WRITE whose refers_to args hold one of those ids. Reads never set a floor.
- F1 window respond: keys = ids of known types (refers_to args of executed calls) found whole-token in the pending reply text (args["text"], v4 "content" also read); same usable_key shape rule; floor as for reads; no key -> fallback window. The reply text is not in the window (P9 passes it as the action).
- F1b actions: a rule action may be any tool of O (read, write, respond). validate_draft error is now "must be a tool of O". Binding check unchanged: call_arg/target_id items reached must belong to the rule's action.
- F1b non_code: draft `second` is required (non-empty, differs from `ask`; O's merge check adds "shorter than the rendered question"). Speaker values are user/agent/either (`both` refused). Speaker goes to O `quote_from` as is.
- F1b key_args: no longer stored in derived_from (derived_from = skip names only). Binding walk (`_reach`) follows a non_code item's `key_args` instead.
- F1b helpers: draft gets top-level `helper_items` (name, params, docstring, python, sentences, about); required in the schema, lenient (missing = []) in from_dict. Merged into O before expressions, so same-draft code items may call them. Safety check = O.validate on the merged copy (helpers.check), name rules = same as other added names.
- F1b docs/tests: draft_format.md updated (library example has `hours_between` helper + S12 14-day rule + respond tool; examples valid for the schema). Tests: 11 new/changed in test_extract_draft.py (read/respond actions, key_args binding, second, either, helpers).
- F1 helpers fix (a): `helpers.compile_helper` turns any load/exec error into HelperError; new `helpers.load_problems` (check + trial load, never raises) is what `ontology.validate` calls. Annotations (args, return, AnnAssign) are now refused by `check`.
- F1 helpers fix (b): `ontology.validate` calls `FE.register_all()` (idempotent) before reading the v4 helper names, so the clash check no longer depends on call order.
- F1 helpers fix (c): DENY_ATTRS gains frame/code/traceback names (gi_frame, f_back, f_globals, f_locals, tb_frame, func_globals ...) and any attribute starting `co_ f_ gi_ cr_ ag_ tb_` is refused (plus the existing `_` rule).
- F1 helpers fix (d): clock/random attributes refused (now, utcnow, today, time, time_ns, monotonic, perf_counter, sleep, random, randint ...). Time must be passed in as an argument.
- F1 helpers fix (e): Exception, AttributeError, OverflowError added to SAFE_BUILTINS (raise/except names).
- F1 helpers fix (f): rule already existed in ontology.py (derived_from names helper); test added. All six have rejection tests in tests/test_extract_helpers.py (new). Runner all PASS.

## Build log P8a
- P8a `tracker/extract/stage2_rules.py`: `apply_exceptions(rules)` (parent `(p) OR (subtype AND (exc))`, several exceptions nest in input order, exception rules dropped; errors on missing parent, chain, other action), `compile_rules(o, rules, sentences, domain)`, `write_rule_files(rule_set, out_dir, domain)`. Tests: `tests/test_extract_stage2_rules.py`.
- P8a v4 loader needs: `flags.a` and `flags.b` True (set, label "v5"), `rules`, `predicates` (each needs a fact in the facts file, P8b), `action_names`, `circuits`, `sentences`, `dispositions`, `background`. `actions` = {} as in v4 (to_aspm falls back to the name).
- P8a actions: logic and `circuits` use the tool's ORIGINAL name (`Tool.original or name`); `respond` stays `respond` (v4 RESPOND). A name that is not a valid logic atom (e.g. a hyphen) raises CompileError. An atom equal to a tool name raises.
- P8a predicates: every atom of a final condition, items AND subtypes (the exception adds the subtype as an atom). `description` = question / about / expr; `source` list from the item kind via derived_from, key_args and subtype tests (db_field -> tool_outputs, call_arg/target_id -> call_arguments, log_event -> both, non_code -> user/agent messages by quote_from). v4 does not validate `source`.
- P8a rule ids stay global (`C2.r1`, with a dot); rule_table sorts non-numeric ids as strings. `model_id` = id.
- P8a dispositions: "rule" (sentence cited by a final rule), "exception" (only by a folded exception; rule_ids = parent), else "no_rule" (new word: nothing compiled, no claim it needs none). Only "exception" is read by v4.
- P8a circuits: only tools with a rule, as in v4. `action_names`: all O tools by original name.
- P8a rule table is written to `data/v5/<domain>/rule_table_<domain>.json` (v4 file name); v4's `build_for_path` accepts the file unchanged. The guard still reads `data/rule_tables/`; P9 changes that.
- P8a sentences: `{id, text}` (no heading); a rule citing a sentence not in the list raises.

## Build log P8b
- P8b `tracker/extract/stage2_facts.py`: `compile_facts(o, used_names, blocking, domain=None, base_questions=None) -> (facts_doc, questions_doc)`, `fill_from_rule_table`, `check` (v4 `fact_file.validate` under the v5 scope + `questions.check_doc`), `write_files(facts, questions, dir)` (facts.json, questions.json), `bound(o, window_func)`, `scope_for`. Tests: `tests/test_extract_stage2_facts.py` (8).
- P8b used_names = items AND subtypes (P8a predicates). A list, or {name: [tool]} when the name alone does not fix the action (bare db_field, subtype without a call arg). Action = the tool of the call_arg/target_id leaves it reaches; a different tool among them is a problem. A name that binds differently at several given tools is a problem.
- P8b one fact per used name, only boolean ones. Code/subtype/db_field/call_arg/log_event: one part `a` (source: question if it asks, else event, database, arguments). Subtype = test; under a subtype parent: `(parent) and (test)`. Non-code: question part (`ask_first_yes('K<n>', v5_window('K<n>'))`), plus skip part `a` and combine `a OR b` (skip_value true) or `NOT a AND b` (false). A non-code name inside another expression is inlined as `(skip) or ask` / `(not (skip)) and ask`, so that fact's part has source question.
- P8b K ids: one per non-code item reached, in O item order; v5 questions file is separate from v4's, so ids may repeat v4's. `facts` of a question = used names whose closure contains it.
- P8b `blocking`: bool or dict {blocking_value, rules, policy}. `fill_from_rule_table` sets rules + blocking_value from P8a's table. policy (non-empty, required by v4) = sentences of the closure; a layer 0 name with none needs `policy` in the dict.
- P8b `who`: non-code fact "ask" (quote from user/either) or "agent"; code "none" (a guess; advice text is not P8b's).
- P8b if_nonexistent left default (false), as v4. [] paths give list comprehensions, nested [] not flattened; a map's [] is read as list iteration (not checked).
- P8b questions file: copies model, effort, price, answer_format and system 2 from v4's file. v4 loader conflicts: system_version 1 is refused ("no longer rendered") and system 2's schema holds `missing`, which v5 wanted dropped (F1). Not changed: needs a v4 edit or a new system 3 without `missing`. `check_doc` also requires `quote_from` to be a list of message input names, so the entry has `quote_from: ["span"]` and the speaker is in extra field `quote_speaker` (user/agent/either); P9 must enforce it. `{placeholders}` in question text are refused (loader only knows call/choice text inputs).
- P8b window/inputs: `window: "generic_v5"`; inputs = `span` (messages) + `call` (text from call). P9 wires: (1) register structure helper `v5_window(qid)` (1 arg) via `stage2_facts.bound(o, func)` (one merged scope with O's helpers; a second `scoped` replaces the first): returns `[(list_of_message_texts,)]` from window.pick_window; (2) a v5 renderer for the `call` input (v4's `_build_inputs` calls v4 `render_action`) that shows the call args, key_arg_paths first, outside the quotable span; (3) quote check against `quote_speaker` messages only; (4) merged re-ask/window retry; (5) on_unclear allow logging; (6) the guard reads data/v5/<domain>/ files (v4's per-domain paths).

## Build log P7
- P7 drop policy (no fix loop, user decision): a validation problem tied to one part (`rule 'x'`, `code item 'x'`, `question item 'x'`, `subtype 'x'`, `helper item 'x'`, `O after merge: item/subtype 'x'`, or a shape problem `rules[n]` ...) drops that part plus every draft part that names it (condition atoms, expr, skip, key_args, parent, test_expr/test_item, exception_of/subtype; token scan, may over-drop), then re-validates until clean. Anything else (top-level `draft:` problems, bad JSON, a problem on an O name, apply_draft refusal) drops the whole chunk. A condition is never edited to save a rule. Every drop -> drops.jsonl (chunk, kind, name, reason, problems, part) and a count per kind in summary.json.
- P7 all rules dropped: the runner sets `no_rule_reason` = "runner: every rule of this chunk was dropped", so the chunk's surviving items and subtypes still apply.
- P7 backend error (API error, budget stop) aborts the run (summary status "aborted at Cn"), not a drop: a missing answer is not a bad draft.
- P7 prompt: prompts/stage1.md = method + O/name/condition/code/helper/subtype rules + lessons/question_style.md lines 1-91 pasted as is + a map from the lessons' question block to the draft fields + output keys. Every validate_draft rule is stated, since a miss is a drop. No few-shots added (the lessons' clinic example is the only one). Test checks no domain words in the template.
- P7 O rendering: names read from O items (not rebuilt), grouped per type / tool; fields and args with no item are skipped / marked "no item"; added code items show expr, questions their first line + key_args, helpers params + docstring (not source). Airline chunk 1 prompt is about 7.6k tokens (chars/4).
- P7 real backend: reuses answer_backends.make_client + responses.create json_schema strict (draft_schema.json minus $schema/title). Refuses in __init__ before any openai/azure import unless `--i-approve-paid-run` AND check_real_mode (approval words, --max-usd, --max-calls) AND --effort and both prices are given (none assumed). Model default `gpt-5.3-codex` (deployment name, a flag). No retry: one paid call per chunk. Strict-mode fit of the schema NOT checked (never called).
- P7 fake backend: canned raw text per chunk id (dict or dir of <chunk_id>.json); a chunk with no canned answer gets a "no rule here" draft. It records every prompt.
- P7 output: data/v5/<domain>/stage1/ (or --out): <C>.prompt.json, <C>.raw.txt, <C>.draft.json (as applied, chunk_id set), drops.jsonl (truncated per run), O.json, rules.json, summary.json (backend name recorded, so a fake O.json is not mistaken for a real one). The model's own chunk_id is ignored.
- P7 no_rule_reason next to rules: a part drop, not a chunk drop. The runner sets it to null and logs a drop of kind `no_rule_reason` (the rules stay). Only "no rules and no reason" from the model itself drops the chunk.
- P7 cascade: item/subtype names and local rule ids are kept apart. `exception_of` is matched as a whole id against dropped local rule ids only, so an exception to an earlier chunk's `C2.r1` survives when this chunk's own `r1` is dropped.
- P7 real backend: its own budget check uses the full max_output_tokens (Budget.reserve only reserves 4000); a response whose status is not "completed" (cut off) aborts the run like an API error. A stale <C>.draft.json from an earlier run in the same dir is deleted when the chunk is dropped.

## Build log P9b
- P9b `tracker/extract/runtime_v5.py`; tests `tests/test_extract_runtime_v5.py` (17, fake backend). Entry point: `with bind_v5(o, questions_doc, facts_doc=None) as rt:` installs ONE merged scope (O's helpers + `v5_window` + v5 `ask_first_yes`); yields `Runtime` (`rt.events`). The hook passed to `evaluate(answers=...)` is v4's `Questions(backend, doc=questions_doc)`; P9a builds it.
- P9b v4 hook (the only one, none in questions.py): `fact_eval.HelperScope(helpers, override=())`; `scoped` refuses a clash with a global name except names in `override`. Needed because the facts file calls `ask_first_yes(...)` (v4's global helper) and a plain scope may not replace it. No scope/override = exactly v4.
- P9b `v5_window(qid)` returns `[(Win,)]` (one candidate; `[]` when the window is empty = no message = False). `Win` is a list of the primary window texts, each "user: ..." / "agent: ...", with `.roles`, `.wide`, `.wide_roles`, `.fallback`, `.keys`. `ask_first_yes` reads these directly (no copy through v4's `_build_inputs`). `focus/items/also` are refused; `limit` works.
- P9b call input: `render_call(tool, args, key_arg_paths, kind)`: header "Pending action (not part of the conversation, not quotable)", then "Key arguments:" (question's `key_arg_paths` of that tool, path: value), then the other args. Respond: "Reply text:" + the text. Inputs sent to the hook are exactly `{span: [texts], call: text}`.
- P9b quote check: v4's check on the whole span stays (inside `hook.ask`); then a "yes" must have its quote (v4 `quote_in`) in ONE message of `quote_speaker` (user / agent / either) of the window used for that call, else status `quote_failed` (unresolved). Only "yes" is checked for speaker. The speaker prefix is part of the text, so a quote that includes it still passes.
- P9b flow = reask_proposal.md: call 1 first wording, primary; no + wide -> call 2 first wording, wide; unresolved -> call 2 `second` wording (hook `wording=2`), wide if exists else primary; call 2 wins; max 2 calls (tested over all answer pairs, both chats, both modes). Standin hooks (saved_judge) get one call, no retry (as v4).
- P9b on_unclear: block raises `UseBlockingValue(kind="unclear")`. allow returns the value opposite to the fact's `blocking_value` (read from `facts_doc` given to `bind_v5`; the question file has no value). Without `facts_doc` an "allow" question blocks. Gap: a question inlined in a bigger expression (`(skip) or ask`) gets the same value; polarity inside the expression is not known here.
- P9b logging: one event per question run `{"v5":"ask", qid, fact, part, branch (yes|no|no_wide_retry|unresolved_retry|standin), calls:[{call, wording, window, status, key, quote, quote_ok}], on_unclear, allowed, result}` plus `{"v5":"unclear_allowed", ..., value}` on every allow. Events go to `rt.events`, `ctx.note`, and `hook.push_event` (the guard drains these as for v4). Counters: stats `reasks` (any second call), `unclear_allowed`, `blocking`.
- P9b not done: the `missing` field stays (system 2); v4's `ask_first_yes_v4` / `ask` re-ask is untouched and still used by v4 arms; with several candidates, each gets its own retry (v5_window gives one).

## Build log P9a
- P9a arm `tracker_v5` (arms.py: `V5_ARM`, `_tracker_v5`, `build_v5_tracker`, `v5_files`). Reads `data/v5/<domain>/` (or `data_dir=`): O.json else O0.json, rule_set.json (as `rules_dir`), rule_table_<d>.json, facts.json, questions.json. Select: `arms.build("tracker_v5", domain, mode=..., answers=..., data_dir=None)`. v4 defaults unchanged.
- tracker.py: `build(..., rule_table_path=None, v5=None)`, `load_rule_table(domain, path=None)`, `Tracker.v5 = (o, questions_doc, facts_doc)`; `Tracker._run` wraps `F.evaluate` in `bind_v5(*v5)` (ContextVar scope, thread safe). `v5 None` = exact v4 path. The facts file is loaded and validated inside `bind_v5` (it uses v5_window), then passed as `facts_doc` (so `info["facts_file"]` is set by the arm, not by build).
- State source: live mode sets `state_source = live_db.live_source(domain)`; offline sets `offline_source()` = None (rebuilt DB).
- Runner (tracker/runner/run.py, the real home of `run_unit`; the vendor copy has none): `with router.use(arm), (live_db.bind(env) if arm == V5_ARM else contextlib.nullcontext())`. `build_arm` / `build_v4_guard` take the arm name and accept V5_ARM (same OnlineTGRv4Guard wrapper, same answers hook and meter). `common.V5_ARM` added.
- Offline registry: `register_offline(["v5"])` / `["v5_rule"]` (V5_OFFLINE_VARIANTS). Default `register_offline()` still lists only the v4 names.
- `arms.ARMS` now has 5 names; tests/test_session.py assertion updated.
- Not done: runner plan constants (`common.ARMS`, soft_stop STEP_ARMS) do not list tracker_v5, so no step plans it yet. The answers hook for v5 must be a `Questions(backend, doc=questions_v5)`; the runner still builds it from v4 questions. `block_message.traced_reads` (code/args parts only) runs outside bind_v5.
- Tests: tests/test_arm_v5.py (6). Suite 985 tests, proof gates light PASS, G1 rows equal baseline.

## Build log P9c
- Answers hook for v5: `answers.make_v5_answers(hook, domain, data_dir=None)` builds `Questions(hook.backend, hook.store, doc=data/v5/<domain>/questions.json)` on the v4 hook's metered backend, store, ask log and on_ask. `run.build_arm` uses it when the arm is tracker_v5 (per domain); v4 arms keep the v4 hook.
- guard/tracker.py: the `block_message.build_message` call (so `traced_reads`) runs inside `bind_v5(*self.v5)` when v5 is set; v4 path unchanged.
- Selectable: `common.SELECTABLE_ARMS = ARMS + ("tracker_v5",)`; used by `tasks.parse_arms` / `unit_arms(only)`, `plan` episode paths, `run_files.scan`, `run.cmd_run` live_arms and `build_arm`. `common.ARMS`, `soft_stop.STEP_ARMS` / `ALL_ARMS` and the plan identity are unchanged, so `--arms tracker_v5` works in sandbox only and no step plans it.
- tests/test_arm_v5.py (now 9): the no-env test checks every fact error is `NoLiveDb` (kind `fact_error`); new tests for the v5 answers hook, bind_v5 around the message builder, and selectable-but-not-default.

## Build log P10a
Smoke test of the v5 pipeline with no guard, no LLM ($0): `predicate_correctness/scripts/v5_smoke.py`, test `tests/test_v5_smoke.py`, canned drafts in `tests/fixtures/v5_smoke/<domain>/` (airline C1, C2 none, C3, C5; retail C1, C2 none, C3, C7).
- Chain: stage0.build_domain -> stage1.run (FakeBackend) -> compile_rules + write_rule_files -> compile_facts + fill_from_rule_table + check. Output goes to a temp folder.
- Result: airline 5 rules, 7 facts, 3 questions, 1 helper, 0 drops. Retail 6 rules, 7 facts, 2 questions, 0 helpers, 0 drops. fact_file.validate and questions.check_doc pass. v4's rule table builds.
- Covered: write rule on a db field, arithmetic code item, helper (`hours_between`) used by a code item, question with key_args/second/quote_from (two key_args in retail C3), exception_of link (folded into its parent), read rule, respond rule, "no rule here" chunk.
- No bug found in tracker/extract/*. Two contract points the caller must supply (not bugs, not stated in one place): (1) `compile_facts` `used_names` needs the tool list per name, or a db-field-based name fails with "the action is not known"; (2) layer 0 names (log events) need `blocking[name]['policy']` sentences. The script derives both from the rule set's rules. A runner for P10 must do the same.
- Not covered: skip/skip_value, on_unclear=allow, subtype with test_item, chains of exceptions.

## Build log fixes
- render_call (runtime_v5.py): the question's call text now shows only the action name and its key_args (respond: the reply text); other arguments are no longer sent.
- Ontology.tool (ontology.py): one lookup, safe name first, then `original` (camelCase); the validator and all `o.tool(...)` callers (draft.py, stage2_facts.py) get it. Other files comparing `t.name == ...` directly were not edited.

## Build log fixes
- p11a F3 (helpers.py `wrap`): the result is fully evaluated inside the try. Iterators, generators and range become lists, then it must be plain data (int float str bool None, list/tuple/dict of those); else TypeError (type_error path). Tests g-i in test_extract_helpers.py.
- p11a F4 (helpers.py `check`): `**` rejected; int literals above 10**6 rejected; range() with a literal-only bound above 10**6 rejected; no-while kept. Run-time guard (sys.settrace step budget) skipped: it cannot stop one long C call (`"a"*n`, `math.factorial`), it is per-thread global state, and it slows every helper call. Tests j-m.
- Window floor: council_window/agreed3.md. Floor/A/B/D unanimous; C: user chose NO for now (Fable).
- p11a F1 (stage2_facts.py `compile_facts`, `finalize`; stage2_rules.py `rename_atoms`): v4 has one expression per fact and expr.py cannot read the pending tool name, so a dispatch inside one fact is impossible. A fact whose bindings differ per action is split into `<name>__at_<action>` (action = original tool name, as in used_names hints); `SF.finalize` renames the atom in the rules of that action. Same-binding facts keep one entry. Test: tests/test_extract_stage2_facts.py `Splits`.
- p11a F2 (`SF.finalize`, scripts/v5_smoke.py): v4's rule table stores blocking values per rule, the facts file one per fact. A fact with both values gets a twin `<name>__bv_true` (same parts, blocking True) used in the rules where True blocks; the rule table is rebuilt after. A single rule needing both values of one fact still fails in `fill_from_rule_table` (not split). v5_smoke no longer defaults blocking to False: it takes the real value from the rule table, and the final value comes from `fill_from_rule_table` after the split.
- Failed draft parts: council_drops/agreed.md. APPROVED by user 2026-12-18. Shared stub format: item field `broken: true` + `broken_reason`; compiles to a fact that always takes its blocking value.
- Approval questions (agreed3 D): render_call header is now "The change being checked"; question_style.md rule 15 (also pasted in stage1.md; prompt part is now lines 1-93, test slice updated): approval questions ask about THIS change.
- Retro 2026-12-18 (retro/retro_2026-12-18.md): adopted brief caps (<=3 deliverables, 1-2 modules, split reviews) and per-module tests in AGENTS.md. Pending user: v4 format cheat-sheet; commit to enable worktrees.
- window.py (agreed3): write floor is now the last SUCCESSFUL call of the SAME TOOL on the same target id (read/respond floors unchanged: any write); a failed call never sets it (events' `ok`).
- window.py (agreed3 B): a user message that names the id is a window start by itself; agent mentions still need a later user reply. Tests in test_extract_window.py updated and added (3 tools one approval, same-tool repeat, failed write, user names id in last message). C and D not done here.

## Build log broken stubs
- O/stage 2 (ontology.py, stage2_facts.py): `broken`/`broken_reason` on code, non_code, subtypes; content checks skipped, structure kept. Wording (`second` shorter/different) is a warning: `O.wording_warnings`, `compile_facts(warnings=)`. Placeholder-in-question stays a problem (v4's loader would reject it).
- Broken fact = one part `v5_broken('<name>')`, source structure, raises UseBlockingValue kind `broken_item`; helper is in `SF.scope_for`, so any runtime using it gets it. A fact whose closure holds a broken name is stubbed whole (a nested call under `and`/`or` can be skipped = fail open). Its non_code items are not asked unless another fact needs them.

## Build log stage1 failed-part policy
- draft.py: every problem is a `Problem` (str) with .cls wording/field/structural and .fix. Field defaults: speaker "user" (also for O's quote_from message), on_unclear "block", bad skip or skip_value -> skip and skip_value null, name already in O -> the draft's copy is dropped, name twice -> first kept. Bad key_args is structural (item broken, not defaulted). `{placeholder}` in question text is structural (item broken). A bad name (not lower case, tool name) is structural with no stub: part dropped.
- draft.py: `broken`/`broken_reason` on code, question and subtype records; their content is not checked; apply_draft ignores wording problems. Added draft-level "second must be shorter than ask" (wording), since O no longer checks it.
- stage1.py prune: no cascade any more. Failing item/subtype -> stub (kind "stub" in drops.jsonl), failing rule or helper -> dropped, respond rule reaching a broken fact -> dropped, a part already a stub that still fails -> dropped. Problem not tied to a part -> chunk lost.
- stage1.py run: warnings.jsonl (wording + field defaults); summary.json adds status complete/incomplete, lost_sentences, dropped_rules, stubbed_items, warnings. A backend error still gives status "aborted at ...".

## Build log final check
- final check: suite 37/37 modules OK, proof gates light PASS (G1 = baseline); v5_smoke fixed to call env.setup_imports("tau") (failed only under a non-venv Python); v4_formats.md: 4 wrong line cites fixed (fact_file TOP/FACT/PART_FIELDS, WHO), 2 example notes added; all 3 minimal examples validate.

## User decisions 2026-12-18 (session 2, run plan run_plan_finish.md rev 2, APPROVED)
- Run plan rev 2 approved by the user: waves 0-7 in `run_plan_finish.md`.
- Commits at checkpoints: yes, local only, named paths, no push. Proof-gate run folders and next_time.md stay out.
- No dependency on domain-specific work done in v4 (hand-made files such as data/tool_table.json) anywhere on the v5 path.
- Tools get tagged read or change by an LLM reading their descriptions. Unclear or missing answer = change (fail closed). Final tag design after study 0a (GATE A, user).
- This session: a Sonnet 5.5 subagent plays the extraction model (tagger and Stage 1), labelled "stand-in". The real gpt-5.3-codex run needs a separate OK.
- Code matters (review findings, fixes): coordinator decides. Pipeline matters: user decides. Findings #10, #11 in scope; #13 out.
- Weekly wiki-lint cron dropped; one wiki lint at session end.
- Study agents (wave 0) write their notes to rule_building/study/*.md and return a short summary (context pointers).

## Build log P10b
- P10b wave 1 e2e: `scripts/v5_e2e.py` + `tests/test_v5_e2e.py`; 6 conversations (3 airline, 3 retail), fake backend, $0; all 5 criteria pass WITH 3 in-script workarounds (W1-W3); note `study/1_e2e_result.md`.
- P10b bug 1: `tracker/guard/arms.py:106` `FF.validate(fdoc, domain)` uses the v4 rule set, table and kinds, so a v5 data_dir of a domain with other names does not load (repro: `v5_e2e.py --folder output/v5_e2e --raw --conv 'stage_a.luna.tgr_frozen|retail/4/0'`).
- P10b bug 2: vendor TGR sorts rule ids with `key=int` (aspm.py:82, runtime.py:111, mln.py:34, shield.py:121,126); v5 ids "C1.r2" raise ValueError on the first check with a rule (repro in the note). Library fix needed; not fail-closed.
- P10b bug 3: v5 `ask` events are drained by the guard and never reach the check record (`record.v4_fields` keeps v4 reasks only); logs cannot show window, branch, quote.
- P10b bug 4: `FakeBackend` "yes" quotes the first source and ignores `quote_speaker`; K1 (agent quote) ends `quote_failed` / `unresolved_retry` even on yes (24 of 26 events).
- P10b bug 5: `v5_smoke.py` leaves Stage 1's O in `<domain>/stage1/O.json`; the arm reads `<domain>/O.json` else `O0.json`, so airline fails to load (`hours_between`). The e2e script copies it up.
- P10b bug 6: `make_v5_answers` does not set `backend.doc`; FakeBackend then uses v4's questions doc for quotes (minor).
- P10b LiveState: the offline replay rebuilds the DB (`arms.py:114` offline_source() = None, `fact_pass.py:145` build_state). The live-DB path is not covered. There is no offline runner with `--arms`; the arm is driven directly through `arms.build` as in `offline_eval`.

## Build log 2-B4a (stand-in file backend)
- New predicate_correctness/tracker/extract/backends.py: FileBackend ("standin"), AnswerPending, StaleAnswer. complete(key, messages, schema=None) works for any key (chunk id or tag_<domain>). Writes <key>.request.json (system, user, json_schema, answer_file, sha256); returns <key>.answer.json or raises AnswerPending. Stored sha of the request is compared when an answer exists: mismatch raises StaleAnswer (run aborts).
- stage1.py: FakeBackend/RealBackend.complete gain schema=None (default = old behaviour). run(): AnswerPending -> status "pending at C<k>", normal return. CLI: --backend standin --standin-dir DIR (schema = draft_schema()).
- Tests: tests/test_extract_backends.py (7). tests.test_extract_stage1 and tests.test_no_gold_scan pass. No v4 file edited.

## Build log 2-B1 (state from O)
- state.py (v4 file, additive, defaults = v4): `State(domain, db, kinds=None, today=None)`, `Tracker(domain, strict, db, kinds=None, spec=None, today=None)`, `parse_output(..., spec_table=None)`, new `today_from_text(text)` (policy_today now calls it). None = v4 tool_table.json / policy file.
- With a spec, a tool the spec does not list parses as "text" (no parse_problem); shown stays empty (D4).
- live_db.py (v5-only): `kinds_from_o(o)`, `spec_from_o(o)` (changes_db = tool.writes, output "text", keyed by name and original), `today_from_text`; `LiveState`/`NoReplayTracker` take kinds/spec/today; `build_live_state(..., o=, policy_text=, today=)`, `live_source(domain, provider, o=, policy_text=, today=)`. With o given, nothing reads tool_table.json or the policy files; no policy text and no today = today None.
- Nested kind parent_id_as = O foreign key to the owner, else `<owner>_id`. Nested path is one key (as v4).
- tests/test_live_db.py: 8 new tests (made-up `library` O reads DB rows; v4 defaults unchanged). Left for 2-B3: arms.py must call `live_source(domain, o=o, policy_text=...)`; Tracker in guard/tracker.py still builds v4 tables (D6-D10).

## Build log 2-B4 (tool tagger)
- New tracker/extract/tagger.py + prompts/tagger.md: LLM tags each tool read/write/unclear from name, description, argument schema only. One backend call, key "tag_<domain>", schema= passed. Missing, unclear, invalid = write; whole failed answer = all write; every fallback logged. `make_tagger(backend)` gives a callable for stage0.
- stage0.build(domain, tables, infos, tagger=None, tags=None): tags dict wins, else tagger(domain, tool_infos) at call time, else every tool write (logged). No table read on any path. `tag_write_tools`/TOOL_TABLE stay only as a v4 opt-in, not a default. Tagger signature changed from (domain, names) to (domain, tool_infos) (the LLM needs descriptions).
- D13: `package=` on env_dir, load_env, build_domain, and `--package` on the CLI (default tau_bench.envs).
- Tests: test_extract_stage0 (TagWiringTest, PackageTest; EnvTest uses a test-only name-prefix tagger), new test_extract_tagger. All pass with test_no_gold_scan.
- Known: scripts/v5_smoke.py (build_domain with no tags) now tags every tool write; needs canned tags from a later agent.

## Build log 2-B5 (polarity, empty window, questions base)
- stage2_facts: `_ask_sites` finds each ask call in a fact part and its polarity (flipped under `not`; unknown under compare/call args). compile_facts stores `allow: {fact: value}` in each questions entry (value = the ask result that makes the fact differ from its blocking value). Conflicting or unknown sites get no entry, so they block. Skip part of "NOT a AND b" counts as negated.
- runtime_v5: `_allow_value` reads the stored `allow[ctx.fact]` only; no stored value = block. A "block" question never allows. facts_doc param of bind_v5 stays but is unused. Old questions files without `allow` now block on unclear (fail closed).
- runtime_v5: empty window logs {"v5": "ask", "branch": "empty_window", result "no"} and returns False, no call.
- D11: new tracker/extract/questions_base.json (model, effort, price, answer_format, system 2; same content as v4's). `stage2_facts.BASE_QUESTIONS_PATH` is the default base; v4's questions.json is not read on the v5 path (test points Q.QUESTIONS_PATH at a missing file).
- Tests: tests.test_extract_stage2_facts, tests.test_extract_runtime_v5, tests.test_no_gold_scan: 54 pass. No v4 file edited.

## Build log 2-C (unary minus, helper clash, integer rule ids)
- Review #12: `tracker/facts/fact_eval.py` `_RewriteAccess.visit_UnaryOp` now sends every USub not on an int/float literal (bool excluded) through `arith("neg")`; `-True`, `-'a'`, `-None` give type_error. `-5`, `x[-1]`, `--3` unchanged. expr.py needed no edit (validator cannot know types). Tests: `tests/test_expr_arith.py::test_unary_minus_on_non_number`.
- D18 (helper name clash): already in `ontology.py` (validator reads `FE.registered_names()` at check time after `FE.register_all()`); test `test_extract_ontology` "registered v4 helper" exists and passes. No new edit.
- P10b bug 2: `stage2_rules.int_rule_ids(rule_set)`, applied inside `write_rule_files`. Files get digit-string ids "1".."n" (not JSON ints: vendor does `', '.join(ids)` and `"\n".join(f"[{r}]..")`, which fail on ints; key=int works on digit strings). Readable id kept in `rules[i]["rule_id"]` and `model_id`, plus top-level `rule_ids` {"1": "C1.r2"}. circuits and dispositions[].rule_ids use the digit ids. `compile_rules` and the in-memory rule_set keep readable ids (stage2_facts rename_atoms/twin code unchanged). Idempotent.
- Readers needing a change (not done, outside my files): `scripts/v5_e2e.py:229` `violated_rules[].rule_id` is now a digit id; map it with rule_set["rule_ids"] for readable logs. E2E workaround W-for-ids (if any) can be dropped. `tracker/scoring/online/diagnosis.py:154` matches id or model_id, so it still works.

## Build log 2-B2 (block message and memory from O)
- block_message.py (v4 file, additive): `fact_defs=None` on build/build_message/build_simple/explain and down to analyse_fact, clash_record, fact_evidence, fact_advice, kind_line, `fact_definitions(domain, fact_defs=None)`. Given: no domain-name refusal, no v4 fact file, no cache or global state, no tau_copy schemas, no REQUEST_TOOLS, generic action text, `me` = None (fail closed: no database values shown). v4 defaults unchanged.
- build_message with fact_defs: if the rich message fails for any reason it returns the generic build_simple message; if that fails too it raises MessageInputError (the guard's existing fallback to TGR's frozen message).
- block_memory.py (v4 file, additive): `write_tools_from(o)`, `object_id_paths_from(o)`, `transfer_fact_from(o)` (None unless O has `transfer_fact`), `write_key/executed_positions/escape_candidate(..., id_paths=None)`. Id = value at the tool's target_arg path; a create or a missing arg gives [tool, None].
- Tests: tests/test_v5_block_deps.py (14, made-up domain "zorbland"); test_feedback, test_go_ahead, test_guard, test_arm_v5, test_no_gold_scan pass.
- For 2-B3: tracker.py still calls write_tools(domain) / write_key(...) and transfer_fact from v4 tables; it must switch to the new API under v5.

## Build log 2-B3 (guard build from O)
- arms.py (v5 branch): `build_v5_tracker` loads the v5 rule_set.json and rule table and calls `FF.validate(fdoc, domain, rule_set=, rule_table=, kinds=[O types])` (D1). Reads `<v5 dir>/policy.txt` if present, else policy_text None (today None, blocking value). Live: `live_db.live_source(domain, o=o, policy_text=)`. Offline: new `arms.offline_v5_source(domain, o, policy_text)`: S.Tracker with O kinds/spec/today and a rebuilt DB when the env package of the domain exists; without one, `build_live_state` with an empty DB (shown objects only, DB reads fail closed). `live_db.offline_source()` is no longer used by the arm.
- tracker.py (v4 file, additive, v4 default unchanged): `Tracker(..., o=None)`: with o, `write_tools_from`, `object_id_paths_from` (self.id_paths, passed to write_key and escape_candidate), `transfer_fact_from` (D6, D7). `build(..., v5=)`: no env.DOMAINS gate and no build_state preload when v5 is set (D10, D8). v5 block message call passes `fact_defs=self.facts_doc` (D15). New `_EventHook(CountingHook)` (v5 only): keeps the v5 ask events of the check in `rec["v4"]["v5_events"]` and still forwards them to the inner hook (wave 1 bug 3).
- tests/test_arm_v5.py rewritten on a made-up domain "crates" (own O, rule set, rule table, facts, questions; no v4 file copied). Includes an offline build + one check with a `builtins.open` spy: no v4 data file opened.
- For the later script agent (scripts/v5_e2e.py, v5_smoke.py): W1 (validate wrapper) and W3 push_event wrapper can go; read events from `rec["v4"]["v5_events"]`. W3 (backend.doc from v4 questions) is not in my files: `make_v5_answers` already sets doc; check it is still needed. W2 (sorted key=int in vendor) not touched.
- Not done: `block_message` rich message under v5 is only exercised by tests/test_v5_block_deps; no end-to-end check here.
- GATE A (user, 2026-12-18): option A. The LLM tags tools at build time, unclear = write. No run-time diff monitor. User: "codex wont get this wrong". The wave-5 stand-in tags are still compared with v4's table as a one-off measurement.

## Build log 2-S2 (scripts, e2e rerun)
- v5_smoke.py: Stage 0 now gets tags through `tagger.make_tagger(TagsBackend)`; TagsBackend returns `tests/fixtures/v5_smoke/<domain>/tags.json` (written from tool names and descriptions, no copy of data/tool_table.json). Writes `<domain>/O.json` (Stage 1 O with helpers) and `policy.txt` at the domain root (bug 5). Result gains `tagger_calls`.
- v5_e2e.py: removed validate wrapper, push_event wrapper, O copy-up, sorted patch, `--raw`. Events from `rec["v4"]["v5_events"]`; rule ids mapped via `rule_set["rule_ids"]`. New `make_v5_fake` (v5-aware counting fake: yes + verbatim quote of the latest message of the required speaker, no when none). Table gains yes and unresolved columns.
- answers.py `make_v5_answers`: sets `hook.backend.doc` to the v5 doc when the backend has a `doc` attribute (bug 6).
- Tests: test_v5_smoke (tags, O.json, policy.txt), test_v5_e2e (no workarounds, yes path, readable ids, backend.doc, fake quote). With test_arm_v5 and test_no_gold_scan: 38 pass. Rerun result in study/1_e2e_result.md: 5 of 5 pass, 20 yes-resolved, 0 unresolved, 13 blocks, 0 paid calls.
- v4 files edited: none.

## Build log 2-B6 (no-v4-deps acceptance test)
- New tests/test_v5_no_v4_deps.py (8 tests) and fixture tests/fixtures/v5_nodeps/ (env package v5_nodeps_env/library: DB JSON members/books/loans, 4 tools get_member (read), borrow_book (create), return_book and extend_loan (update); policy.txt; tagger_answer.json; drafts/C3.json). No existing file edited.
- Chain, all under the tripwire: stage0.build_domain(package=, tagger=make_tagger(fake backend)) -> stage1.run (FakeBackend, canned draft, policy_text given) -> compile_rules, compile_facts, finalize, write_rule_files, SF.check (v4 validators fed from O) -> arms.build("tracker_v5") live and offline on the compiled folder. Live checks: allowed read (get_member), blocked write (return_book of a returned loan, fact loan_is_open), question asked through the window rule (member_confirmed_return: fake yes allows, fake no blocks, v5_events present), write_tools from O, transfer_fact None, no state or fact errors.
- Tripwire (class Tripwire in the test): patches to raise V4Read: state.tool_table, block_memory.tool_table, expr.domain_kinds, stage0.tag_write_tools, tau_copy.policy_text/preload/tools, questions.load_questions; TOOL_TABLE_PATH and stage0.TOOL_TABLE point at a missing file, state._TABLE None. builtins.open, io.open and Path.open fail on any path under predicate_correctness/data/ or the tau_bench envs folder (no exception allowed). Every test asserts hits == [] (library code may catch the raise). A self-test shows the tripwire fires.
- Result: no library bug found. One allowed probe: arms.py:96 (offline_v5_source) calls S.load_db(domain) -> tau_copy.load_data_fresh(domain), looks up the env package of the domain by name and falls back to an empty DB. The test answers it with ModuleNotFoundError and asserts the only probe is "library". That is the env itself, not a hand-made v4 file (D8).
- Still v4 per-domain reads (all v4-only defaults, none reached on the v5 path): state.py:178, 270, 372 (tool_table when spec_table/kinds/spec is None); state.py:103 (policy file when policy_text not given); block_memory.py:32 (write_tools(domain), v4 only); questions.py:721-1339 `doc or load_questions()` (v5 must always pass doc; FakeBackend(doc=None) falls back to v4's file, so tests pass doc=); stage1.py:36,515 (policy and O0 defaults when policy_text/o0 not given); frozen_tgr.py:119, offline_base.py:499,558 (env.DOMAINS gates, other arms).
- TODO: D16, runner/run.py:231,242,246,262 and runner/common.py:80 (DOMAINS = retail, airline; manifest and τ-bench task files): a made-up domain cannot go through cmd_run; v5 domains run through scripts/v5_e2e.py. Offline replay of a real DB needs an env package with tool code (D8; the fixture tools have get_info only, so no replay is tested). scripts/v5_smoke.py:55 reads data/policies/<d>_wiki.txt (other agent). D17 (failed call = output starts with "Error") is an assumption the fixture follows. D19 /usr/share/dict/words (window.py:64-80) not under data/, not tripped.

## Build log wave 3 (final check)
- 2026-12-18 final checker (report only, no edits): full suite 42 modules, 1099 tests, 0 failures (output/logs/v4_tests_20261218T141818Z_totals.txt; baseline 37/1026).
- proof_gates.sh light: OVERALL PASS. G1:standin rows c59687f9eaa5 = baseline, G1:saved rows 544ad5e6cc0f = baseline. G3 1099 tests, 42 modules, 0 skips. Run folder output/refactor_baseline/runs/20261218T141954Z_light.
- v5_smoke both: airline rules=5 facts=7 questions=3 helpers=1 drops=0; retail rules=6 facts=7 questions=2 helpers=0 drops=0.
- v5_e2e --compile smoke, same 6 conversations: 5 of 5 criteria PASS. Actions = checks in all 6 (8,11,14,6,7,13), blocks 13, asks 26 (yes 20, no 6), unresolved 0, network events 0, judge calls {}, workarounds none. Identical to the wave 2 rerun.
- Failures: none.
- R2-2 (user, 2026-12-18): option (b). A bad skip whose skip_value equals the blocking value makes the whole item a stub that always blocks. Other bad skips: cleared as before. User: "it shouldnt happen at all": so also make bad skips hard to write (prompt rules, schema names), follow-up brief.

## Build log F5 (runtime_v5 review fixes)
- R3-2: runtime_v5._scope_for keeps ONE HelperScope per O (cap 16, keyed by id(o), o held). The v5 ask helper (_ask_current) reaches the current Runtime through a ContextVar set by bind_v5, so events stay per bind and per thread. Scope key is stable, so the compile cache no longer grows per check.
- R3-3: runtime_v5.Runtime._call skips the quote check when hook.standin is true (stand-in "yes" carries quote ""). Real answers keep the full check. Errors still raise UseBlockingValue (no block turned into allow).
- Tests: ScopeReuseAndStandin in tests/test_extract_runtime_v5.py (stable scope key, per-bind events, stand-in yes passes). Ran test_extract_runtime_v5, test_no_gold_scan, test_arm_v5: OK.

## Build log F1a (tagger review fixes)
- R1-1: tagger.tag_tools calls backend.complete outside the try; AnswerPending, StaleAnswer and API errors propagate and abort the Stage 0 build. Only parse/shape errors (ValueError, KeyError, TypeError) fall back to all-write.
- R1-2: a tool with two rows of different tags is write (logged). Same tag twice is fine.
- R1-3: in answer rows only the exact string "read" gives read; bool, "READ", padded strings, null are write (logged). Bool stays valid in the tags= dict (as_write unchanged).
- R1-11: prompts/tagger.md read examples now generic ("looking up, listing, counting and computing from given inputs").
- Tests added in tests/test_extract_tagger.py; old RuntimeError "whole answer failed" case replaced by a propagation test.

## Build log F2 (splitter and window review fixes)
- R1-4 (splitter.py _blocks): in heading-guess mode (no "#" lines) the guessed title line stays in the body as its own unit, so it gets a sentence id and a short rule line cannot be lost. Chosen over a verb word list: simpler, no list to maintain, fails closed. Cost: title text also appears as a sentence (library test goes 7 to 10 sentences). "#" titles are not numbered. Airline and retail splits are byte-identical (json md5 unchanged: 8790fdf4.., 0af8c7e7..).
- R1-10 (window.py _norm_id): floor id comparison (want/have) now strips a leading "#" and casefolds, same rule as the mention regex (re.I, "#" stripped). Case-insensitive on both sides fails closed: a floor found for a case variant drops stale approvals, while a missed floor keeps them.
- Tests added: splitter (short rule line without headings, md title not a sentence), window (case/hash floor match). tests.test_extract_splitter, test_extract_window, test_no_gold_scan: 52 OK.

## Build log F6a (answers hook review fixes)
- R3-4: tracker/runner/answers.py make_v5_answers no longer sets hook.backend.doc (Questions passes the v5 doc to every backend call). It refuses (RunRefused) a v5 doc whose model/effort/price differ from the run's backend doc, so the shared backend and the v4 arm are untouched.
- R3-5: make_v5_answers returns a Questions subclass (V5Questions) whose ask raises V5QuestionRefused (KeyError) for a qid not in its own v5 doc, before any store read or call. arms.build_v5_tracker check (v5_doc = True marker on the hook) is left to F6b.
- R3-12: make_answers_hook has a new optional `doc=` (default None = v4 file, unchanged); the runner's v5 path can pass the v5 doc so no v4 questions file is read. The run.py wiring and the DOMAINS/preload part belong to F6b (run.py, not mine).
- Tests: new tests/test_v5_answers.py (5). tests/test_v5_e2e.py test_make_v5_answers_sets_backend_doc now asserts the backend doc stays None.

## Build log F1b (stage0 review fixes)
- R1-5 stage0.build_tool: a type named in the tool name/description that a non-list arg identifies now wins over a junction type (update, not create). Exception: when the tool name's or description's first word is a create verb (CREATE_WORDS), the junction still wins (borrow_book stays create loan).
- R1-6 stage0.load_env: tool modules import by package name only when that package is the env folder; otherwise by file path. env_root without package works.
- R1-8 stage0.build_tool: write tool with no type hint (no name/description/arg type) gets no target: effect, target_type, target_arg stay None, logged. No more types[0] guess, no IndexError on empty data. NOTE: O.validate rejects such a write tool (effect must be create/update); ontology.py not edited by F1b.
- R1-9 stage0.load_env: new optional log param; each skipped data file is logged (logging warning + log line); build_domain puts these lines first in its log.
- Airline and retail Stage 0 tool effects/targets/owners unchanged (diffed before/after, canned tagger). Tests: ReviewFixesTest in tests/test_extract_stage0.py.

## Build log F6b (arm and tracker review fixes)
- R3-6: tracker/guard/tracker.py `_EventProbe` (Probe + push_event into tls.v5_events); `_fact_values` uses it, so probe-pass events (empty_window) reach rec["v4"]["v5_events"].
- R3-7: arms.py `v4_helpers_used`; `build_v5_tracker` adds a problem for every helper a fact part calls that is not in the v5 scope (inside bind_v5), so FactFileProblem is raised.
- R3-8: arms.py `offline_v5_source` decides once at build: only "no env package" (FileNotFoundError under the domain's env dir, or ModuleNotFoundError of the package itself) gives the empty database; any other load error is raised. `source.label` -> info["state_source"] is "rebuilt" or "empty_db".
- R3-10: one write tag = O `writes` (the validator requires it as a bool; `kind` is optional and unchecked). tracker.py `_WritesOnly` feeds write_tools_from / object_id_paths_from; live_db already used writes. block_memory.py still reads kind or writes (not mine): change it to `writes` only if wanted.
- tests: test_arm_v5 (4 new), test_live_db (1 new). tests/test_v5_no_v4_deps.py line 318 still expects "rebuilt" for a domain without env package; it must expect "empty_db" (not my file).

## Build log F3b (draft review fixes)
- R2-2: draft.py validate_draft now post-processes skip faults (_skip_stubs). A bad skip with a boolean skip_value equal to the item's blocking value (polarity of its atom in this draft's and earlier rules' conditions; exception rules count as both; unknown use = unknown) is tagged structural, so prune stubs the item (broken, reason names the bad skip). Unknown blocking value also stubs (fail closed). Other bad skips (skip_value null/junk, or the allowing value) are cleared as before. No stage1.py change needed.
- R2-3: draft.py strip_runner_keys(obj) removes broken/broken_reason from every item/subtype of a model answer, in place, returns notes. NEEDS stage1.run to call it on the parsed object (next to the chunk_id strip) before prune; not wired (stage1.py is F3a's).
- R1-7: validate_draft accepts a rule action given by the tool's original name (as Ontology.tool does); apply_draft rewrites it to the safe name, so Stage 2 agrees. Key-arg and exception-parent action checks compare safe names.
- Tests: tests.test_extract_draft class F3bFixes (7 tests); tests.test_extract_draft + tests.test_no_gold_scan pass.

## Build log F4 (stage2 review fixes)
- R2-1/R3-1: stage2_facts.set_if_nonexistent sets every part's if_nonexistent to the value that gives the fact its blocking value (skip part of "NOT a AND b": the opposite). Called at the end of compile_facts, fill_from_rule_table, and for each twin in finalize (own bv). Tests: FailClosed (bv True and False, int id, row one hop away).
- R2-5: new SF.refresh_questions(facts_doc, questions_doc) recomputes each question's `facts` list and `allow` from the FINAL facts (splits, twins), and rehashes. write_files calls it. NEEDS CALLER: scripts/v5_smoke.py and the runner must call SF.refresh_questions after SF.fill_from_rule_table (before SF.check) if they do not go through write_files first. Tests: AllowAfterSplits.
- R2-6: an unbindable fact is stubbed (v5_broken, reason in plain text), logged and appended to `warnings`; compile no longer raises for it. Questions only a stubbed fact would use are dropped (K numbers may have gaps). Only validation problems still raise.
- R2-7: stage2_rules uses the original name as the action atom only when it is snake_case, else the safe name. rule_set gets `tool_names` {atom: safe} and `tool_originals` {atom: real name} (only where they differ). compile_facts and _Binder._own canonicalize tool names to safe names; finalize maps rule action atom -> safe name for __at_ splits. Old test "renew-loan raises" changed to compile. NEEDS GUARD: tracker/guard/tracker.py:417 must map the real call name through rule_set["tool_originals"] (invert it) before `aspm.circuit([tool])`; not done (not my file).

## Build log F3a (stage1, backend, prompt review fixes)
- R2-4: stage1.run finish(): status complete/incomplete writes O.json / rules.json and deletes O.partial.json / rules.partial.json; any other status (pending, aborted) writes only O.partial.json / rules.partial.json and deletes O.json / rules.json of an older run. On pending at Ck, leftover C<j>.draft.json / raw.txt of later chunks are deleted. scripts/v5_smoke.py run_domain raises RuntimeError unless stage1 status is complete.
- R2-8: FileBackend.complete: an answer is returned only when the request file exists, holds a sha256, and equals the sha rendered now. Otherwise StaleAnswer (message says delete the answer, rerun, answer again). Pre-written answers with no request are refused.
- R2-10/11/12: prompts/stage1.md lessons section: bracket pointers (docs/code/council/plan) removed; rule 9 and rule 10 and the section intro say the judge sees only the key_args (as action name plus those args) and describe the window (8-message span from the last mention, fallback last agent message + 2 user turns, wider span on retry). Kept: all Why lines, no domain words. Prompt still says `second` is shorter than the whole question (matches stage2_facts / ontology; draft.py compare-to-ask is another agent's file). questions_base system 2 text not touched (out of scope).
- Tests: stage1 prompt test now checks lessons lines 1-93 minus pointers (no verbatim paste), plus the new wording; backends tests pre-write no answers, read rules.partial.json while pending; new tests for refusal, partial files, smoke refusal.

## Build log G1 (stage1 follow-ups)
- FU3: stage1.run calls `D.strip_runner_keys(obj)` right after chunk_id is popped, before prune. Each removal is a "field" warning note. Also fixed a duplicate `notes` init there. Test: model-set `broken: true` without reason keeps the rule and the item (tests/test_extract_stage1.py).
- FU2: skip is a free expression string in draft_schema.json; a schema cannot constrain the names inside it. So no per-chunk enum. Added a "Skip rules" section to prompts/stage1.md (allowed names, skip_value strictly true/false, both-or-neither, what a bad skip does: blocking skip_value or unknown -> always-block stub, else skip cleared). Generic wording.
- Lessons: lessons/question_style.md intro, rule 9, rule 10, open doubt 1 and builder note now match stage1.md after F3a (judge sees action name + key_args only). Evidence refs in brackets kept (for readers); the prompt strips them. Prompt test passes.

## Build log G3 (O follow-ups)
- FU6: ontology.validate allows a write tool with effect, target_type, target_arg, target_source all None (untyped write from Stage 0). Any one of them set without an effect is a problem. target_id on such a tool still fails validation (needs an update tool).
- FU6 window.py: no code change needed. With no effect the key list is empty, so pick_window takes the no-mention fallback window (last user turns + last agent message), no floor. Test: UntypedWrite in test_extract_window.
- FU6 stage2_facts.py: no code change needed. A db field on the target of an untyped write has no start row, so the binder raises _Unbound and the fact is stubbed with its blocking value (warning logged). Test: FailClosed.test_untyped_write_db_field_takes_blocking_value.
- FU8: scripts/v5_smoke.py calls SF.refresh_questions(facts, questions) between fill_from_rule_table and check. Stage1 status check kept. Test: test_v5_smoke call-order test.

## Build log G2 (guard and runner follow-ups)
- FU1: runner/run.py already passes the v5 doc through make_v5_answers (R3-12), no change needed. arms.build_v5_tracker now raises ValueError for an answers hook without `v5_doc is True` (R3-5, fail closed). `answers=None` (offline, no hook) still allowed: no v4 questions can be read without a hook. Test helpers (test_arm_v5 v5hook(), test_v5_no_v4_deps fake_answers) set v5_doc; tests: test_non_v5_hook_is_refused, test_v5_hook_carries_the_v5_doc_flag.
- FU9: guard/tracker.py Tracker._rule_atom (new, additive) maps the real call name to the rule atom via rule_set["tool_originals"] (atom -> real); used before aspm.circuit in _fact_values. v4 rule sets have no key: unchanged. Tests: test_call_name_maps_to_the_rule_atom, test_camel_tool_circuit_is_found (made-up changeBooking).
- FU7: test_v5_no_v4_deps expects state_source "empty_db". block_memory.write_tools_from and object_id_paths_from use `writes` only (R3-10); test_write_tools_from_uses_writes_only.
- v4 files edited: tracker/guard/tracker.py (v5 part only).

## Build log wave 4 (final check)
- Full suite (scripts/run_tests_parallel.sh, output/logs/v4_tests_20261218T144650Z_totals.txt): 43 modules, 1177 tests, all OK, 0 not exit 0 (wave 3: 42 modules, 1099).
- proof_gates.sh light: OVERALL PASS. G3 1177 tests/43 modules; G1:standin rows c59687f9eaa5 = baseline; G1:saved rows 544ad5e6cc0f = baseline.
- v5_smoke: airline rules 5, facts 7, questions 3, helpers 1, drops 0; retail 6/7/2/0/0. Same as wave 3, no change. (script prints no stubs count; drops 0.)
- v5_e2e --compile smoke, same 6 conversations, policy yes: 5 criteria PASS. 13 blocks, 26 fake calls, 20 yes, 6 no, 0 unresolved, network 0, judge calls {}, state source rebuilt. Same as the wave 2 rerun. v5 event column is now 30 (was 26) because 4 empty_window events (no call, answer no) are logged; ask branches yes 20, no 6, empty_window 4.
- Check a (standin quote skip): runtime_v5.py:143,149,175 test getattr(hook,"standin",False). hook = ctx.answers() (runtime_v5.py:~191). Only questions.py:280 StandInAnswers sets standin=True (plus guard/fact_pass.py:54 test helper, tracker.py:392,401 v4 saved_judge meaning). arms.py:166-168 build_v5_tracker raises unless answers.v5_doc is True; only runner/answers.py:166 (make_v5_answers hook, standin = False from questions.py:1129 base) sets v5_doc. StandInAnswers has no v5_doc, so it is rejected. runner/run.py has no standin use. Confirmed: cannot be true on the live path.
- Check b (answers=None): arms.py:166 allows None for offline mode (live raises at arms.py:199). With None, ctx.answers() (fact_eval.py:677-679) raises MissingInput before any ask; runtime_v5.run (ask_first_yes) never reaches _allow_value. No allow path exists without a hook. Caveat: the exception is MissingInput, not UseBlockingValue; that it becomes the blocking value depends on the caller (fact_eval/guard) catching it. Not verified by a run here; no test grep hit for answers=None in tests/test_arm_v5.py.
- Failures: none.
- Council effect (2026-12-18): see council_effect/agreed.md. Tagger decides read/update/create + target arg + target type; code checks the arg (exists, not a list, refers_to = target type); else unknown (effect None, same-tool floor, all id args as keys, no __target). CREATE_WORDS dropped. Split decided by an independent Fable judge: option 4 (type check + prompt line), on the user's word.

## Build log H2 (unknown-effect window, no-hook test)
- window.py pick_window: a write tool whose effect is not create/update (None) now gets floor = last ok call of the same tool, any arguments (as creates); keys = every non-list arg (no "[]" in path) with refers_to, owner args included; no target item. Closes FU11 (G3). Over-blocks only.
- tests/test_extract_window.py: UntypedWrite rewritten (old fallback-only test replaced): mention of any id arg starts the window, owner arg is a key, list arg is not, back-to-back same tool needs new approval, floor ignores args, nothing reaches before the floor.
- FU12: tests/test_arm_v5.py test_question_fact_with_no_answers_hook_blocks. v5 question fact, arms.build(mode="offline", answers=None): check ends action_allowed False, fact source "blocking_value", no fact_errors. No library change needed; FU12 closed.

## Build log H1 (tagger decides effect)
- tagger.py: one call now answers per tool tag read/update/create/unclear plus target_arg, target_type (SCHEMA, prompts/tagger.md with the generic "adding a record under a parent is create" line). New tag_effects returns {tool: {tag, target_arg, target_type}}; tag_tools still returns {tool: is_write}; make_tagger returns the entries. Only the exact string "read" is read.
- stage0.py build_tool: effect comes from the tag. update accepted only if target_arg is a tool arg, not a list, has refers_to, and refers_to == target_type (target_source "tagged"). create accepted when target_type is a type. Else unknown (effect/target_type/target_arg None), logged per tool and counted ("effect unknown: N of M write tools: ..."). A plain "write" tag or bool gives unknown. CREATE_WORDS, creates_row, junction_type, types_in_text removed.
- Fixtures v5_smoke/airline, v5_smoke/retail tags.json and v5_nodeps/tagger_answer.json use the new format. Before/after on write tools: only change is send_certificate (update user -> unknown, tagged unclear) and transfer_to_human_agents (create user -> unknown); airline 2 of 7 unknown, retail 1 of 8.

## Build log W5-prep (stand-in driver)
- New scripts/v5_standin.py: Stage 0 (tagger FileBackend DIR/tagger, key tag_<domain>) -> Stage 1 (FileBackend DIR/stage1) -> Stage 2 into DIR/compiled (same calls and order as v5_smoke, with refresh_questions) + DIR/summary.json + DIR/O0.json. Missing answer: one line `PENDING <abs request file>`, exit 3. Stale answer: `STALE ...` on stderr, exit 4. Validator problem: exit 1. Extra optional flags --env-root and --package (needed to run the made-up fixture domain; defaults as stage0).
- Stage 1 status "incomplete" (lost sentences) still compiles and is reported in summary (lost_sentences); it is not hidden.
- tests/test_v5_standin.py ($0): fixture domain step by step, rerun idempotent, stale answer refused, arm builds offline on compiled/.
- measure/compare_tags.py: one-off, reads v4 tool_table.json (measurement only); not imported by any pipeline code.
- Tests: tests.test_v5_standin, tests.test_no_gold_scan pass. No library or v4 file edited.

## Build log pre-wave-5 check
- Full suite (output/logs/v4_tests_20261218T152747Z_totals.txt): 44 modules, 1192 tests, all OK, 0 not exit 0 (wave 4: 43, 1177; +1 module test_v5_standin, +15 tests from H1/H2/W5-prep).
- proof_gates.sh light (output/refactor_baseline/runs/20261218T152928Z_light): OVERALL PASS. PRE ok; G3 1192/44; G1:standin rows c59687f9eaa5 = baseline; G1:saved rows 544ad5e6cc0f = baseline.
- v5_smoke: airline rules 5, facts 7, questions 3, helpers 1, drops 0; retail 6/7/2/0/0. Identical to wave 4. H1 changed only effect tagging (3 tools unknown), not rule/fact counts.
- v5_e2e --compile smoke, same 6 conversations, policy yes: 5 criteria PASS. Fake calls 26, branches yes 20 / no 6 / empty_window 4, 0 unresolved, network 0, judge calls {}, state rebuilt, workarounds none. Per-conversation table matches wave 4 (blocks column sums to 11 here, wave 4 log said 13; table rows identical to wave 2 rerun). No change from H1 (3 unknown-effect tools) or H2 (same-tool floor) on these conversations.
- Failures: none. No code or test edits, no commit.
- User (2026-12-18, after the stand-in run): delete the helper number cap from p11a F4 ("ridiculous"): no cap on int literals, no cap on range() bounds, ** allowed again. Basic helper safety (no imports, no file or network access) stays. Known: a helper with a huge loop can freeze the guard.
- User (2026-12-18): before the stand-in rerun, (1) a one-page rundown of the current formula language (Sonnet high via write-claude-leads, Opus medium check) and (2) a council (2 Fable, 1 Opus) on the layer-2 definition language, three phases, one-page result (Sonnet high via write-claude-leads); both merged into one PDF by a Sonnet.

## Build log L2 (helper number cap removed, user order)
- helpers.py `check`: removed the int-literal cap (MAX_LITERAL 10**6), the range() literal-bound cap (and its `_literal_value` helper), and the `**` ban. All other safety rules unchanged (imports, names, attributes, no while, size limits). No replacement limit. Docstring updated. Stage 1 prompt does not mention the caps: not edited.
- tests/test_extract_helpers.py: tests j, k, l flipped to assert `**`, the literal 1000000000000 and range(1000000000) now pass `check`. Known (user accepted): a helper with a huge loop can freeze the guard.
- User (2026-12-18, on council_formula/result.pdf): agrees with the council recommendation and with the "Result" column on both splits: add % // and min max abs round; None in == != in gives the blocking value (a missing value can never quietly pass a check). Also add ** to code items. Touching v4's engine is fine ("makes it stronger"); if proof gate G1 changes, report the diff. No time limit on helpers: the user sees no realistic case and expects only false flags.

## Build log B4 (stub-rate gate)
- scripts/v5_standin.py: run() computes stub_rate (stubbed / added items + added subtypes, percent) and rules_reaching_stub (share of rules that reach a stub); both in summary.json and the printed line, plus max_stub_rate and failed.
- Exit 5 plus line `STUB RATE x% above limit y%` when stub_rate > --max-stub-rate (default 10). Compiled files are still written; summary.json has failed=true.
- tests/test_v5_standin.py: under-limit run, forced-stub run (syntax-error expr) exits 5, looser limit exits 0. tests.test_v5_standin and tests.test_no_gold_scan pass. No v4 files edited.

## Build log B1 (formula language: council result)
- expr.py: FUNCTIONS + min, max, abs, round, exists (bound in bindings(); numbers only, bool is not a number; min/max of an empty list and non-int round digits are TypeErrors; exists(x) = x is not None). Operators % // ** allowed (_ARITH_BIN, ARITH_SYMBOLS); arith(): % and // by 0 -> TypeError("division by zero"), 0 ** -1, float overflow and complex results -> TypeError. No size limit on ** (user decision). New non_null() + NONNULL name. Docstring rewritten (stale "lookup"/"None result" text fixed).
- fact_eval.py: _RewriteAccess.visit_Compare wraps both operands of == != in / not in in __nn: None -> TypeError -> problem type_error -> the fact's blocking value (same path as < on None). is / is not / exists stay plain. _run_part: a result that is not True/False is now problem "not_boolean" (blocking value), no FactEvalError raise. _bind(none_blocks): a None argument into a SCOPED helper (v5 O helpers and the window helper, not scope.override names, not global v4 helpers) raises MissingObject (existing missing-object path: the part takes if_nonexistent, helper not run).
- Choice to check: items 1-3 use the whole-fact blocking_value (type_error / not_boolean problem path); item 4 uses the part's if_nonexistent (the brief's "existing missing-object path"). v5 sets if_nonexistent = the blocking side (set_if_nonexistent), so both block on v5; a v4 fact with no if_nonexistent is unaffected by item 4 (global helpers untouched).
- Tests: new tests/test_formula_b1.py (21 tests), tests/test_expr_arith.py (rejected-operator list updated: % // ** now allowed). Run OK: test_formula_b1, test_expr_arith, test_extract_stage2_facts (28), test_extract_runtime_v5 (45), test_arm_v5 (20), test_no_gold_scan (14); also test_code_facts, test_fix2, test_go_ahead, test_listing, test_extract_draft OK.
- Stale test outside my files: tests/test_extract_ontology.py Expressions.test_arithmetic_allowed_but_not_power asserts `**` is rejected; now fails (use `@` or `&` there). Not edited (not my file).
- v4 behaviours changed: (a) None operand in == != in / not in -> type_error problem -> fact blocking_value (was plain True/False); (b) a part value not True/False -> not_boolean problem -> blocking_value, recorded in r["problems"] (was FactEvalError raised, caught by guard catch-all as fact_error); (c) new names min max abs round exists reserved (fact helper names, loop variables, O item names via ontology.RESERVED); (d) % // ** now valid in v4 expressions (were rejected). Global v4 helpers with a None argument unchanged.

## Build log B3 (prompt language from the checker)
- New tracker/extract/language_spec.py: generate()/block() build the Stage 1 prompt's code-item language section and helper limits. From the checker: FUNCTIONS (names, arity, keywords), VALUES, _CMP_OPS, _BOOL_OPS, ARITH_SYMBOLS/_ARITH_BIN (expr.py); ALLOWED_MODULES, MAX_CHARS/LINES/NODES, SAFE_BUILTINS, DENY_NAMES/ATTRS/ATTR_PREFIXES, BAD_NODES (helpers.py). Allowed and not-allowed syntax kinds come from asking the validator about one sample per ast kind (NODE_SAMPLES); each banned habit is shown with the checker's own message. Hand-kept: FUNCTION_NOTES, GOOD_EXAMPLES, BANNED_HABITS, DISCOURAGED (.get(k, d), x or [], x and x[k]: legal, only when the policy speaks about absence), HELPER_BANNED. `python -m tracker.extract.language_spec` prints it.
- prompts/stage1.md: old "Code items" and "Helper items" sections replaced by the block between `<!-- language-spec:begin ... -->` and `<!-- language-spec:end -->`; hand lines derived_from / value_type kept as "# Code item fields". The markers are sent to the model (only the leading comment is stripped by load_template). Line 15 reworded to the real behaviour: a failing rule is dropped; a failing code item, question item or subtype becomes an always-block stub; a failing helper is dropped and the items calling it become stubs.
- Text says: not Python, one expression; full allowed list; read a missing record/field directly with x['k'] (engine gives the blocking value); exists / is None only when the policy speaks about absence; failing definition = always-block stub; bigger things go in a helper (limits listed).
- tests/test_language_spec.py (19): block in stage1.md equals generator output, markers once, good examples validate and give True/False on an empty DB, banned habits rejected and shown with the checker's reason, discouraged ones legal, every FUNCTIONS name / value / operator / helper limit in the section (limit change shows up: MAX_LINES patched in a test), every ast.expr kind has a sample, helper-banned sources fail H.check. A new function in FUNCTIONS without a FUNCTION_NOTES line fails a test (the prompt still lists it).
- tests/test_extract_ontology.py: test_arithmetic_allowed_but_not_power renamed test_arithmetic_allowed_but_not_matmul (** now allowed; @ and & still rejected). tests/test_extract_stage1.py: no slice change needed (its slices are of lessons/question_style.md, not of stage1.md).
- Tests run OK: test_language_spec (19), test_extract_stage1 (29), test_extract_ontology (87), test_no_gold_scan (14), test_v5_standin. No v4 file edited.
- User (2026-12-18, later): revert the None-comparison block: a bare missing value in == != in gives plain True/False again ("we take it directly from the database, so this case should not happen"). Coordinator: make the premise true by checking at build time that every field a code item reads exists on that O type; an unknown field makes the item fail (stub). The checker run on the B1 state was stopped, since the code changes again.

## Build log B5 (None compare reverted, build-time field check)
- fact_eval.py: removed _RewriteAccess.visit_Compare and the env[L.NONNULL] binding; expr.py: removed NONNULL and non_null(). B1 (a) is undone: None in == != in / not in compares plain (x.get('m') != 'gold' is True when absent; 1 in None still a TypeError). Kept: (b) not_boolean -> blocking value, (c) min max abs round exists, (d) % // **, None record into a scoped helper. `<`-type comparisons on None still block.
- tests/test_formula_b1.py: NoneInComparison flipped (plain True/False, no problems; < on None still type_error; missing record still "nonexistent").
- Build-time field check lives in ontology.py (`field_problems(expr, o) -> (problems, skipped)`, called from `_check_expr`, so it covers code expr, non_code skip and subtype test expr; no draft.py edit needed). Static walk: db/shown(kind) -> row of that type, db_all/shown_all -> rows; x['f'], x.get('f'[, d]), index [i] -> element (path + "[]"), a literal key on a container with a "[]" child is a data key (dates['2024-05-01']), loop variables over typed values keep the type. A literal key that is not a field (nor on the way to one) of that type at that path is a problem: "field 'k' (read with ...) is not a field of 'T' at 'p'; fields there: ...". Problem is structural, so draft prune turns the item into a stub (existing failed-part policy; bad skip keeps its existing skip rule: stub when clearing would loosen).
- Not checked (logged at INFO as "field check skipped", logger tracker.extract.ontology; also returned in `skipped`): a literal key read from a value whose type is not known (record passed to an O helper, loop over an untyped list, db row in a list display). args-rooted values are not logged. Leaf fields (free-form value, no children in O) are not checked inside. Helper python bodies are not checked.
- Checked on real compiled O's (output/v5_standin, output/v5_e2e): 0 problems, 0 skips over all code items and subtype tests.
- language_spec.py: new paragraph "Field names must be real" replaces the None-compare sentence in "A missing record or field"; says missing field = plain None (x.get('m') != 'gold' True when absent), field names must be fields of the O type or the item is a stub, comparing None with == / != never fails, < <= > >= or arithmetic on None / division by zero / non-True-False result block. prompts/stage1.md block regenerated.
- Tests added: test_extract_ontology.FieldCheck (7), test_extract_draft.FieldCheckStub (3: real passes, typo structural, typo -> stub via stage1.prune), test_language_spec.test_none_compares_plain_and_fields_must_be_real. Run OK (453 tests): test_formula_b1, test_expr_arith, test_language_spec (20), test_extract_draft, test_extract_stage2_facts, test_extract_ontology, test_v5_smoke, test_no_gold_scan, plus test_extract_stage1, test_v5_standin, test_extract_runtime_v5, test_arm_v5, test_code_facts. v4 files edited: tracker/facts/fact_eval.py, tracker/facts/expr.py.

## Build log formula-change check
- Suite: 46 modules, 1245 tests, 0 not-exit-0 (output/logs/v4_tests_20261218T170055Z_totals.txt). Last: 44/1192.
- Proof gates light (output/refactor_baseline/runs/20261218T170233Z_light): OVERALL PASS. PRE, G3 pass; G1:standin rows c59687f9eaa5 = baseline; G1:saved rows 544ad5e6cc0f = baseline. No row diff: 0 changed, 0 allow->block, 0 block->allow.
- v5_smoke: airline 5/7/3/1/0, retail 6/7/2/0/0 (= last).
- v5_e2e (same 6 conversations): 11 blocks, 26 asks, 20 yes, 6 no, 0 unresolved (= last); 0 paid calls, 0 network.

## Build log D1 (derived_from computed by code)
- ontology.py: new computed_derived_from(expr, o) = O names the expr uses + call_arg/target_id items of args['k'] / args.get('k'). O.validate no longer fails a code item on "derived_from must equal the O names the expr uses".
- draft.py: _to_items stores the computed list (code items and question skip); validate_draft adds a field-class warning ("differs from the computed", fix = set derived_from) instead of a stub; apply_draft ignores it. Readers (_reach, stage2_rules._sources) now also see call-arg items, so sources include call_arguments.
- Recompile retail run 2 (copy v5_standin_run2b/retail, no new answers): stops at STALE C6 (earlier answer changed, O differs). Needs a fresh model answer for C6.
- Run 2b (2026-12-18): D1 made computed derived_from include call-arg items of every tool with the same argument name (no tool context). The rule check then dropped 9 retail rules ("uses <othertool>__<arg> ... but the action is ..."). A dropped rule lets the action through: fail open, caused by D1. Fix D2: args[k] is not mapped to call-arg items in derived_from; it is checked against the rule's own action.

## Build log D2 (args resolved per rule, D1 regression fixed)
- ontology.py: computed_derived_from(expr, o) = the O names the expression uses, nothing else. args['k'] / args.get('k') no longer add call_arg / target_id items of every tool that has argument k (that was the D1 bug: rules of other tools were dropped, fail open). New public helpers args_keys(expr) and tool_has_arg(tool, key) (path itself or its top segment, e.g. 'lines' for 'lines[].qty').
- draft.py: new _args_reads(names, o) = {key: item that reads args[key]} over everything a rule reaches (code expr, question skip, subtype test expr; stubs skipped). validate_draft rule check: an args[k] read is valid for a rule on action A only if A (by safe or original name) has an argument k; otherwise a structural problem "rule 'x': uses args['k'] (in 'item'), but the action 'A' has no such argument". Policy unchanged: a failing rule is dropped (council_drops/agreed.md). A stub condition would be safer against fail-open but over-blocks every call of that action, and the drop already stands as the user's policy; this case is a real model mistake (an item reading an argument the action lacks), not a code artifact.
- Side effect: stage2_rules._sources no longer lists call_arguments for a code item that only reads args[k] (derived_from has no call-arg item). That is the pre-D1 behaviour; sources are descriptive metadata. stage2_rules.py not edited.
- Tests added: test_extract_ontology (args not mapped, no other tools' items), test_extract_draft ArgsPerRule (shared item passes for two tools, rule on tool without the arg gets the problem, chain, derived_from empty, original name / nested path).
- Recompile (copy v5_standin_run2/retail -> v5_standin_run2c/retail, no new answers): completes. rules=60 facts=30 questions=12, drops all 0, stubs=0, no STALE/PENDING.

## Build log D-check
- D-check 2026-12-18: run_tests_parallel.sh: 46 modules, 1253 tests, 0 not exit 0 (output/logs/v4_tests_20261218T171904Z_totals.txt).
- D-check: proof_gates.sh light: OVERALL PASS (PRE, G3 1253 tests, G1:standin rows c59687f9eaa5 = baseline, G1:saved rows 544ad5e6cc0f = baseline).
- D-check: v5_smoke.py: airline rules/facts/questions/helpers/drops 5/7/3/1/0, retail 6/7/2/0/0.
- D-check: v5_e2e.py --compile smoke: 6 conversations, 11 blocks, 26 asks, 20 yes, 6 no, 0 unresolved, all 5 criteria PASS.
- D-check: airline run 2c compiled from run 2 copy: rules 30, facts 27, questions 5, helpers 3, 0 drops, 0 stubs. Guard run in study/5e_standin_run2c_e2e.md: 20 blocks, 87% v4 agreement.

## Build log G4 (dropped rules and uncited sentences reported)
- scripts/v5_standin.py run()/main(): summary.json gains uncited_sentences ({chunk id: [sentence ids no kept rule cites]}, from split_policy ids and rule_set rules' sentences). dropped_rules (id, action, sentences, reason, problems) was already passed through from Stage 1's drop records; now also printed in the summary line (ids) plus the existing DROPPED RULE lines. No new exit code.
- tests/test_v5_standin.py: fixture lists no dropped rules and uncited {C2: [S1,S2]}; forced drops (unknown action; unknown predicate in a condition) list C3.r1 with reason and S3 becomes uncited.
- Run 2c recompile: airline and retail both dropped_rules=[]; uncited lists in summary.json.
- User (2026-12-18, end of session 2): no paid runs in this session. Open for next session: (1) should a dropped rule fail the stand-in run (coordinator: yes); (2) a narrow fail-open review of the code after 9365db7 before any paid run (coordinator: yes); (3) report on stand-in results now or after the paid run.
- Correction (coordinator, 2026-12-18): the open review question above should read "after a3e01fb", not "after 9365db7". p11b reviewed a3e01fb, so the wave-4 fixes (9365db7) and all later code are unreviewed. Scope: 5-6 reviewers at 3-4 modules each. Also open: commit the untracked stand-in run folders under predicate_correctness/output/ or not.

## User decisions 2026-12-18 (session 3)
- User (2026-12-18, session 3): "we won't run actual runs. we just build the code." No real-model run in this work; the project builds the code. Closes open question 4 (paid run). Not yet asked: off for good, or only out of scope here.
- User (2026-12-18, session 3): write the report now, on stand-in results, via /write-collect then /write-claude-leads. Closes open question 3.
- User (2026-12-18, session 3): minor questions go to a council of Fable, Sonnet and Opus (alone first, then meet). Council `council_report/agreed.md` (2026-12-18) decided Q23-Q25 and Q13, all 3-0: second example C1.r6 on the same bag-update call; the baggage block shown as mechanics only; testing gets one paragraph in the full version, no numbers; any dropped rule, lost sentence, incomplete status or 0 rules fails the stand-in run (exit 6, files still written), purposeful respond drops count under their own reason, and stale summaries are cleared (R14 F2/F3).
- Coordinator (2026-12-18, session 3): the p12 review used 15 Opus reviewers on a3e01fb..179957e (`review/p12/`). One reviewer's snippet made one real gpt-5-nano call (938 in, 1828 out tokens) through the vendor TGR._step, which has no paid-run gate. Reported to the user.
- Council `council_p12/agreed.md` (2026-12-18, session 3, Fable/Sonnet/Opus, delegated by the user) decided the five p12 design questions, all 3-0: Q1 option A plus the runtime belt (Stage 2 stubs a question site whose allowing answer is not a known "yes"; the prompt asks for "yes allows" wording; review #11 stays); Q2(c) Stage 2 drops and lists a respond rule whose fact is stubbed; Q3 option C (refuse `try` in helpers, keep `raise`) plus one prompt line; Q4 after a "no" on call 1, any call 2 that is not a quoted "yes" gives "no"; Q5 option A in two batches with a scratchpad recompile of run 2c between them, run folders kept as made at 179957e. Split 2-1: name 179957e in the report (majority) or only in report/notes.md.
- User (2026-12-18, session 3): every p12 finding goes to a council of three Fable reviewers (high effort) to decide if it is valid, before any fix (`council_valid/`).
- User (2026-12-18, session 3): "go with the council decisions when they come." Read as: the p12 fix plan is approved, built on the findings the validation council keeps. W0-A (paid-call gate, not a finding) started at once in a separate git worktree, so the validators keep reading 179957e.
- User (2026-12-18, session 3): fail-open holes caused by what the model writes are fixed in the Stage 1 prompt only, so the model's default writing blocks. No hand-made code defaults or overrides for them. This replaces the code parts of council_p12 Q1 (Stage 2 stubs and the runtime belt) and Q3 (refusing try in code): both become prompt lines. Holes in our own pipeline code are fixed in code.
- User (2026-12-18, session 3): keep the old tests for now; build a new test suite beside them; later prune old tests that mutation testing shows add nothing (Q27).
- User (2026-12-18, session 3): write the two method reports first (short and full). Then new test writers read only the full report and write tests from it (Q28). So the full report is the spec of the design and must be exact enough to test.
- User (2026-12-18, session 3): the second independent review waits (Q29). Wave 1 fixes wait (Q30). W0-A (paid-call gate) is not wave 1 and finishes in its worktree.
- Council `council_valid/agreed.md` (2026-12-18, session 3, three Fable reviewers, high effort): all 92 p12 findings checked. Valid 88, partly valid 4 (P12-6, 21, 72, 84), invalid 0. Fail-open 29, bug 27, weak-test 21, mismatch 15. Hit today: P12-33 only (over-blocks). Fix lives in, for the 29 fail-open rows: prompt 7, both 5, code 17. Still reachable after the prompt fix with no code stop: P12-1, 9, 16, 76, 77, the typo half of P12-10, part of P12-11. Removed by the user's prompt-only rule: W2-B items 1-2, W2-E item 1. Held for the user: W2-F items 1-2 (new build-time checks for model mistakes). Not agreed: W1-E item 2.
- User (2026-12-18, session 3): Q31 yes. Drop W2-F items 1-2 (new build-time checks for model mistakes); model mistakes are fixed in the prompt. The existing field check stays.

## User decisions 2026-12-19 (session 4: rebuild plan)
- User (2026-12-19, session 4): the v5 code is a mess, with many bugs, and does not follow the spec. Rebuild v5 from the spec instead of repairing it. Plan: `rule_building/rebuild_plan.md` (agents) and `rebuild_plan.pdf` (user). Approved by the user ("approve").
- The spec is `report/report_full.pdf`. It wins over `decisions.md`, the code and the 92 p12 findings. The findings become a list of traps for the design to avoid. They are no longer a fix list. This SUPERSEDES session 3's "fixes: p12_review minus removals".
- Step 0: commit, tag `v5-old`, push, then delete all v4 and v5 code (`tracker/`, `scripts/`, `tests/`, `data/v5`, v4 hand-made data). Keep `vendor/tgr`, `data/partner_runs`, policies, tasks, splits, manifests, `output/`, `third_party/`. User: "don't care about v4, might be best even". This SUPERSEDES session 3's "keep the old tests" (Q27).
- Tests are blind. Test agents read only the spec and the contracts, never the code. Builders never edit tests. When a test and the code disagree, the code is wrong by default.
- Contracts are checked by a council of Fable xhigh and Opus 5.5 xhigh, and Fable wins ties. The user does not review the contracts: "you are a much better coder than me".
- Model rules: easy or short tasks go to Sonnet 5.5 at lower effort. Medium or hard tasks go to Opus 5.5. Subtle tasks where mistakes are costly go to Fable. Use many subagents in parallel per step. Sonnet may push back on the Opus lead; they debate, and Opus decides.
- Done means three things: the blind suite passes at $0, Fable xhigh finds 0 blocker spec gaps, and an airline stand-in run of about 10 conversations goes end to end. In that run Sonnet 5.5 medium plays gpt-5.3-codex and Haiku 5.5 plays gpt-6-luna, answering for real.
- Every rebuild session starts with `/chief-of-staff`. W0-A is not merged; the paid gate is rebuilt as the first phase-2 lane.
