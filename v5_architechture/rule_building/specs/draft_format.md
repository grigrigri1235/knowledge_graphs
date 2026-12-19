# Draft format (Stage 1 output, one chunk)

The draft is the JSON the Stage 1 LLM returns for ONE policy chunk. It reads the chunk and O-so-far. It writes rules over O items. Where O has no fitting item, it adds one.

- Code: `predicate_correctness/tracker/extract/draft.py`.
- Structured-output schema: `predicate_correctness/tracker/extract/draft_schema.json`.
- Tests: `predicate_correctness/tests/test_extract_draft.py`. The tests read the JSON blocks of this file, so keep the examples valid.

```python
from tracker.extract import draft as D
d = D.from_dict(obj)                          # raises D.DraftFormatError (.problems) on a bad shape
problems = D.validate_draft(obj, o, chunk, rules)   # [] when fine; never raises; rules=None skips cross-chunk checks
o2, rules2 = D.apply_draft(o, rules, d)       # grows O + rule list; raises D.DraftError; inputs untouched
```

## Top level
| key | type | meaning |
|---|---|---|
| `no_rule_reason` | text or null | One line, only when `rules` is empty. Null when there are rules. |
| `rules` | list of Rule | |
| `code_items` | list of CodeItem | added code items |
| `question_items` | list of QuestionItem | added non-code items |
| `subtypes` | list of Subtype | added subtypes |
| `helper_items` | list of HelperItem | added helpers: small pure Python functions expressions may call. Usually `[]`. |
| `chunk_id` | text, optional | Set by the runner, not by the LLM. It is not in the schema. `apply_draft` needs it. |

A "no rule here" draft may still add items and subtypes. For example, a chunk that only defines member tiers adds subtypes that later chunks use.

All keys are in the schema's `required` lists, because strict structured output needs that. An optional value is `null` or `[]`. `from_dict` is lenient: a missing list counts as `[]` and a missing nullable key counts as null.

## Rule
| key | type | meaning |
|---|---|---|
| `id` | text | Local to the draft. Letters, digits, `_` and `-`, no `.`. `apply_draft` makes the global id `<chunk_id>.<id>`, e.g. `C2.r1`. |
| `action` | text | Any tool of O (lower case): a read tool, a write tool, or `respond`. The guard checks every agent step, so a rule may limit a read (`get_loan`) or a message (`respond`) as well as a write. |
| `condition` | text | What must hold for the action. See "Condition" below. |
| `sentences` | list of `S<n>` | Sentences of this chunk. At least one. |
| `description` | text or null | |
| `exception_of` | text or null | The rule this one loosens: a local id earlier in this draft, or the global id of an earlier rule. |
| `exception_subtype` | text or null | The subtype the exception is for. Null when `exception_of` is null. Set when `exception_of` is set, with one case: it may be null when the action is record-free (no argument has `refers_to`; `respond` counts). See the table under "Exception link". |

### Condition: a boolean formula over boolean O names
Grammar: `NOT`, `AND`, `OR` (upper case), parentheses, `TRUE`, `FALSE`, and names. Precedence is OR < AND < NOT. `IMPLIES` and the time operators are refused. Each name must be lower case and must be an O item or subtype whose value type is boolean. That means a subtype, a non-code item, a log event, a boolean code item, or a boolean field or argument. A comparison such as `loan__renewals < 2` is not allowed in a condition. It becomes a boolean code item first. An O name with upper-case letters can't be an atom either. Wrap it in a lower-case code item (`x_ok` = `SomeFlag`).

The compiler (P8) emits `logic = "<action> IMPLIES (<condition>)"` word for word. The atoms are the rule's facts.

Why this form, and not the other two:
- **One item name per condition.** A composite condition would become one code item, so the rule table sees one fact. v4's rule table (`tracker/facts/rule_table.py`) computes polarity, flip sets and blocking values per fact. The block message then says which fact failed. One merged fact loses all of that.
- **A full code expression** (comparisons and all). P8 would have to cut it into facts again, and v4's rule logic has no comparisons.
- **This form** is the grammar v4's rule logic already parses (`vendor/tgr/repro_core/ltlf.py`, lower-case names). P8 copies the text, and the exception rewrite is text glue. Every comparison lives in a code item, so it is checked by the expression language once.

### Exception link
An exception rule is not a rule of its own. Stage 2 rewrites the parent (contract stage2 B10):
- With a subtype: `parent_cond` -> `(parent_cond) OR (exception_subtype AND (exception_cond))`.
- With a null subtype (record-free action only): `parent_cond` -> `(parent_cond) OR (exception_cond)`.

The exception rule is then dropped. A rule with no link stays a plain rule. That is the safe side: the guard blocks.

| `exception_of` | `exception_subtype` | action | result |
|---|---|---|---|
| null | null | any | plain rule, valid |
| null | set | any | `exception_pair` |
| set | set | any | valid exception; the checks below still run |
| set | null | record-free (no arg has `refers_to`; `respond` counts) | valid exception; fold `(parent_cond) OR (exception_cond)` |
| set | null | names a record, or not a tool of O | `exception_pair` |

`D.record_free(o, action)` is the public test for the "record-free" column (draft B21).

Checks:
- The parent exists. It is earlier in this draft, or it is an earlier global id.
- The parent is not itself an exception (no chains).
- The parent has the same action.
- The subtype exists in O or in this draft. Or it is null, and the action is record-free (table above).

The condition may be `TRUE` when the subtype alone is the exception.

An exception waives the parent's whole condition for that subtype. So write one policy constraint per rule (r1, r2, ... in Example 1). Then an exception waives only the constraint it names.

## CodeItem
| key | type | meaning |
|---|---|---|
| `name` | text | New, lower case, not in O, not a tool name. |
| `expr` | text | v4's expression language plus `+ - * /`, over O names. Policy constants are literals. It may call O helpers (earlier ones, or `helper_items` of the same draft) by name. |
| `value_type` | `string integer number boolean object list any` | |
| `derived_from` | list | Exactly the O names `expr` uses. Checked. |
| `sentences`, `about` | | |

## QuestionItem (non-code)
The parts follow `lessons/question_style.md` section 2. Few-shot examples are not used (user decision).

| key | type | meaning |
|---|---|---|
| `name` | text | New, lower case. |
| `speaker` | `user` / `agent` / `either` | The messages the judge's quote must come from. Stored as `quote_from` on the O item. |
| `ask` | text | One sentence, "Does the <speaker> ...?", ending in `?`. |
| `definitions` | list of text | Each open word: what counts, what does not. May be empty. |
| `yes_forms` | list of text, non-empty | Forms that count as yes, in any words, including indirect forms. |
| `no` | list of text, non-empty | The look-alikes that are no. |
| `default` | text | What a chat with nothing relevant gets. |
| `key_args` | list, 0-2 | `call_arg` or `target_id` item names of one action (`renew_loan__new_due_date`, not `new_due_date`). The question names only these (user decision). A real field of the O item (`key_args`), not part of `derived_from`. A question with key_args is tied to that action. A question shared by several actions uses `key_args: []`. A bare arg path is fixed up before the check: see validation rule 5. |
| `skip` | expr or null | When true, the question is not asked. |
| `skip_value` | bool or null | The item's value when skipped. Required (a bool) when `skip` is set. With `skip` null it may be a bool: a "cleared skip", the kept value stays on the item. Or it is null. |
| `on_unclear` | `block` / `allow` | `block` by default. |
| `second` | text | REQUIRED. The shorter second wording the retry uses (lessons/reask_proposal.md). Non-empty, different from `ask`, and shorter than the rendered question (O checks the last two). |
| `sentences`, `about` | | |

`apply_draft` writes a `non_code` O item:
- `question` = `D.render_question(...)`: ask, a "The arguments that matter: ..." line, the definitions, "Yes, in any words: ...", "No: ...", and the default.
- `derived_from` = the names the skip expression uses. Key args are not in it.
- `quote_from` = `speaker`, `key_args` and `second` are copied into their own O fields.
- `skip`, `skip_value` and `on_unclear` are copied as they are.

## HelperItem
Added when the model needs a function the expression language lacks. Same shape as O_format "Helper items".

| key | type | meaning |
|---|---|---|
| `name` | text | New, lower case, not in O, not a tool name. Also the function's name. |
| `params` | list of text | The argument names. The function's arguments are exactly these. |
| `docstring` | text | Non-empty. What it does, its arguments, its result. This is the only documentation (no example checks). |
| `python` | text | Source of ONE function named `name`: only `datetime` and `math` imports, no IO, no `eval`, no dunders, no `while`, no lambda (the static check, `helpers.check`). |
| `sentences`, `about` | | |

`apply_draft` writes an O `helper` item (no `derived_from`). Expressions of the same draft and of later chunks may call it with exactly `len(params)` positional arguments.

## Subtype
`name`, `parent` (a type or subtype), `test_expr` (code) or `test_item` (a question item), exactly one of the two, plus `sentences` and `about`.

## Validation rules (`validate_draft`)
1. **No rule here.** If `rules` is empty, `no_rule_reason` must be a non-empty text. If there are rules, it must be null.
2. **Sentences.** Every rule, item and subtype cites at least one `S<n>`. Each one is in the chunk (when the chunk is given).
3. **Names.** Added names are lower case, new to O, not a tool name, and unique in the draft.
4. **Code item.** `value_type` must be valid. Through O's checks: `expr` parses and uses known names, and `derived_from` equals the names `expr` uses.
5. **Question item.**
   - The `speaker` is `user`, `agent` or `either`.
   - `ask` ends in `?`.
   - `yes_forms`, `no` and `default` are non-empty.
   - `key_args` has at most 2 entries, no repeats, and each is a `call_arg`/`target_id` item of one tool.
   - Before this check, `normalize_draft` fixes a bare arg path in `key_args` (draft B43b). Take the actions of the draft's rules whose condition names the question. If exactly one `call_arg` item of those actions has that path, the entry becomes that item's name. The warning is `key_arg_resolved` (`<path> -> <item>`). Any other count leaves the entry, and this check gives `key_args_kind`.
   - `on_unclear` is valid.
   - `skip` set needs a bool `skip_value`. `skip` null allows a bool `skip_value` (cleared skip) or null. Anything else is `skip_pair`.
   - `second` is non-empty and differs from `ask`. O's check (rule 7) also requires it to be shorter than the rendered question.
6. **Subtype.** Exactly one test.
   **Helper item.** The name follows rule 3. The docstring is non-empty, `params` and `python` pass the same static safety check as `ontology.validate` (`helpers.check`), and the name is not a registered v4 helper. These come through rule 7.
7. **O after merge.** The draft is merged into a copy of O and `ontology.validate` runs on it. Only new problems are reported: expressions, skip names, parents, test items, cycles and reserved names.
8. **Rules.**
   - The id is valid and unique. The global id is new.
   - The action is a tool of O: read, write or `respond`.
   - The condition parses, and its names are boolean O names.
   - The exception link holds (see above).
9. **Binding.** Start from the rule's atoms and the exception subtype. Follow `derived_from`, a question item's `key_args`, subtype tests and parents. Every `call_arg`/`target_id` item reached must belong to the rule's action. A question about one tool's argument cannot gate another tool.

`validate_draft` never raises. On wrong-typed JSON it returns the shape problems only.

`apply_draft` does the following:
- It re-runs the checks with the rule list, but without the chunk.
- It raises `DraftError` when the checks fail or `chunk_id` is missing.
- It makes the ids global and turns local exception links into global ones.
- It returns new objects and leaves its inputs unchanged.

## Example 1: made-up library domain (full)

O-so-far (the small hand-made O the tests use):

```json o-library
{
  "schema_version": 1,
  "domain": "library",
  "types": [
    {"name": "member", "id_field": "member_id",
     "fields": [{"path": "member_id", "value_type": "string"},
                {"path": "role", "value_type": "string", "enum": ["public", "staff", "student"]},
                {"path": "fines", "value_type": "number"}],
     "foreign_keys": {}},
    {"name": "book", "id_field": "book_id",
     "fields": [{"path": "book_id", "value_type": "string"},
                {"path": "hold_count", "value_type": "integer"}],
     "foreign_keys": {}},
    {"name": "loan", "id_field": "loan_id",
     "fields": [{"path": "loan_id", "value_type": "string"},
                {"path": "member_id", "value_type": "string"},
                {"path": "book_id", "value_type": "string"},
                {"path": "renewals", "value_type": "integer"},
                {"path": "due_date", "value_type": "string"}],
     "foreign_keys": {"member_id": "member", "book_id": "book"}}
  ],
  "subtypes": [],
  "tools": [
    {"name": "get_loan", "writes": false,
     "args": [{"path": "loan_id", "value_type": "string", "refers_to": "loan", "owner": false}]},
    {"name": "renew_loan", "writes": true,
     "args": [{"path": "loan_id", "value_type": "string", "refers_to": "loan", "owner": false},
              {"path": "new_due_date", "value_type": "string", "owner": false}],
     "effect": "update", "target_type": "loan", "target_arg": "loan_id", "target_source": "foreign_key"},
    {"name": "open_loan", "writes": true,
     "args": [{"path": "member_id", "value_type": "string", "refers_to": "member", "owner": true},
              {"path": "book_id", "value_type": "string", "refers_to": "book", "owner": false}],
     "effect": "create", "target_type": "loan", "target_arg": null, "target_source": null},
    {"name": "respond", "writes": false, "kind": "respond",
     "args": [{"path": "text", "value_type": "string", "owner": false}]}
  ],
  "items": [
    {"name": "loan__due_date", "kind": "db_field", "provenance": "layer0", "sentences": [], "derived_from": [], "type": "loan", "path": "due_date"},
    {"name": "member__role", "kind": "db_field", "provenance": "layer0", "sentences": [], "derived_from": [], "type": "member", "path": "role"},
    {"name": "member__fines", "kind": "db_field", "provenance": "layer0", "sentences": [], "derived_from": [], "type": "member", "path": "fines"},
    {"name": "book__hold_count", "kind": "db_field", "provenance": "layer0", "sentences": [], "derived_from": [], "type": "book", "path": "hold_count"},
    {"name": "loan__renewals", "kind": "db_field", "provenance": "layer0", "sentences": [], "derived_from": [], "type": "loan", "path": "renewals"},
    {"name": "renew_loan__loan_id", "kind": "call_arg", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "renew_loan", "path": "loan_id"},
    {"name": "renew_loan__new_due_date", "kind": "call_arg", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "renew_loan", "path": "new_due_date"},
    {"name": "renew_loan__target", "kind": "target_id", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "renew_loan"},
    {"name": "open_loan__member_id", "kind": "call_arg", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "open_loan", "path": "member_id"},
    {"name": "open_loan__book_id", "kind": "call_arg", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "open_loan", "path": "book_id"},
    {"name": "get_loan__loan_id_ok_call", "kind": "log_event", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "get_loan", "arg": "loan_id", "ok": true}
  ]
}
```

Chunk C2 "Renewals":
- S5 "A loan may be renewed at most twice."
- S6 "A loan cannot be renewed while another reader holds the book."
- S7 "Before renewing, the librarian must get the member's agreement to the new due date."
- S8 "Staff members may renew a loan any number of times."
- S9 "A renewal costs 0.50; a member may renew only if their fines, with this fee, stay at or below 10."
- S12 "A renewal may move the due date by at most 14 days."

Draft (`chunk_id` is set by the runner):

```json draft-library
{
  "chunk_id": "C2",
  "no_rule_reason": null,
  "rules": [
    {"id": "r1", "action": "renew_loan", "condition": "under_renewal_limit", "sentences": ["S5"],
     "description": "At most two renewals.", "exception_of": null, "exception_subtype": null},
    {"id": "r2", "action": "renew_loan", "condition": "no_other_holds", "sentences": ["S6"],
     "description": "No renewal while someone else holds the book.", "exception_of": null, "exception_subtype": null},
    {"id": "r3", "action": "renew_loan", "condition": "member_agreed_new_due_date", "sentences": ["S7"],
     "description": "The member agrees to the new due date.", "exception_of": null, "exception_subtype": null},
    {"id": "r4", "action": "renew_loan", "condition": "fines_within_limit", "sentences": ["S9"],
     "description": "Fines plus the fee stay at or below 10.", "exception_of": null, "exception_subtype": null},
    {"id": "r5", "action": "renew_loan", "condition": "TRUE", "sentences": ["S8"],
     "description": "Staff have no renewal limit.", "exception_of": "r1", "exception_subtype": "staff_member"},
    {"id": "r6", "action": "renew_loan", "condition": "extension_within_14_days", "sentences": ["S12"],
     "description": "The due date moves by at most 14 days.", "exception_of": null, "exception_subtype": null}
  ],
  "code_items": [
    {"name": "under_renewal_limit", "expr": "loan__renewals < 2", "value_type": "boolean",
     "derived_from": ["loan__renewals"], "sentences": ["S5"], "about": null},
    {"name": "no_other_holds", "expr": "book__hold_count == 0", "value_type": "boolean",
     "derived_from": ["book__hold_count"], "sentences": ["S6"], "about": null},
    {"name": "fines_within_limit", "expr": "member__fines + 0.5 <= 10", "value_type": "boolean",
     "derived_from": ["member__fines"], "sentences": ["S9"], "about": "0.5 is the renewal fee."},
    {"name": "extension_within_14_days", "expr": "hours_between(loan__due_date, renew_loan__new_due_date) <= 14 * 24",
     "value_type": "boolean", "derived_from": ["loan__due_date", "renew_loan__new_due_date"], "sentences": ["S12"],
     "about": "Calls the helper added below; a helper is not in derived_from."}
  ],
  "question_items": [
    {"name": "member_agreed_new_due_date", "speaker": "user",
     "ask": "Does the member agree to renew the loan to the new due date in the call (new_due_date)?",
     "definitions": ["Agree means a clear go-ahead for this renewal, not interest in renewing."],
     "yes_forms": ["yes, ok, that works, go ahead", "the member restating the renewal as an instruction",
                   "one go-ahead for a listed set of renewals covers each renewal in the set"],
     "no": ["only asking what the new due date would be", "maybe, or let me check",
            "agreeing to a different date than new_due_date", "only thanks or only an id",
            "a go-ahead that a later member message takes back"],
     "default": "Judge only what is written. If no member message gives a go-ahead, answer no. Silence is not agreement.",
     "key_args": ["renew_loan__new_due_date"],
     "skip": null, "skip_value": null, "on_unclear": "block",
     "second": "Does the member clearly say yes to the new due date in the call, and not take it back?",
     "sentences": ["S7"], "about": null}
  ],
  "subtypes": [
    {"name": "staff_member", "parent": "member", "test_expr": "member__role == 'staff'", "test_item": null,
     "sentences": ["S8"], "about": null}
  ],
  "helper_items": [
    {"name": "hours_between", "params": ["start", "end"],
     "docstring": "Hours from start to end. Both are ISO 8601 date or datetime texts. Negative when end is before start.",
     "python": "from datetime import datetime\n\n\ndef hours_between(start, end):\n    a = datetime.fromisoformat(start)\n    b = datetime.fromisoformat(end)\n    return (b - a).total_seconds() / 3600\n",
     "sentences": ["S12"], "about": null}
  ]
}
```

After `apply_draft`:
- Rules `C2.r1` .. `C2.r6` are added. `C2.r5` has `exception_of = "C2.r1"`.
- P8 rewrites `C2.r1` to `renew_loan IMPLIES ((under_renewal_limit) OR (staff_member AND (TRUE)))` and drops `C2.r5`.
- O gains 4 code items, 1 non_code item, 1 subtype and 1 helper.

A later chunk may call `hours_between` from its own expressions with no new item. A later chunk ("Opening loans: S10 the same fine limit applies when a new loan is opened") reuses `fines_within_limit` with no new item: `{"id": "r1", "action": "open_loan", "condition": "fines_within_limit", ...}`. That is convergence. It may not reuse `member_agreed_new_due_date` for `open_loan`, because that question's key argument belongs to `renew_loan` (rule 9).

"No rule here" draft for a chunk that only describes the library:
```json draft-library-none
{"no_rule_reason": "Describes the library's opening hours; no tool action is limited.",
 "rules": [], "code_items": [], "question_items": [], "subtypes": [], "helper_items": []}
```

## Example 2: airline, on the real `data/v5/airline/O0.json` (short)

Chunk C5 "Cancel flight" (splitter ids on the airline policy):
- S41 "The agent must first obtain the user id, the reservation id, and the reason for cancellation ..."
- S43 "Otherwise, basic economy or economy flights can be cancelled only if travel insurance is bought and the condition is met, and business flights can always be cancelled."

```json draft-airline
{
  "chunk_id": "C5",
  "no_rule_reason": null,
  "rules": [
    {"id": "r1", "action": "cancel_reservation", "condition": "user_gave_cancel_reason", "sentences": ["S41"],
     "description": "The user gives a reason before a cancel.", "exception_of": null, "exception_subtype": null},
    {"id": "r2", "action": "cancel_reservation", "condition": "reservation_is_business OR reservation_has_insurance",
     "sentences": ["S43"], "description": "Short example: only part of S43; the 24 h and airline-cancel paths of S42 are left out.",
     "exception_of": null, "exception_subtype": null}
  ],
  "code_items": [
    {"name": "reservation_is_business", "expr": "reservation__cabin == 'business'", "value_type": "boolean",
     "derived_from": ["reservation__cabin"], "sentences": ["S43"], "about": null},
    {"name": "reservation_has_insurance", "expr": "reservation__insurance == 'yes'", "value_type": "boolean",
     "derived_from": ["reservation__insurance"], "sentences": ["S43"], "about": null}
  ],
  "question_items": [
    {"name": "user_gave_cancel_reason", "speaker": "user",
     "ask": "Does the user say why they want to cancel the reservation in the call (reservation_id)?",
     "definitions": ["A reason is any cause the user gives for this cancel: a change of plan, a flight the airline cancelled, or any other cause."],
     "yes_forms": ["a reason in any words", "a reason given as a statement before the cancel was discussed"],
     "no": ["only asking to cancel with no cause", "a reason for a different reservation", "the agent guessing a reason"],
     "default": "Judge only what is written. If no user message gives a reason, answer no.",
     "key_args": ["cancel_reservation__target"],
     "skip": null, "skip_value": null, "on_unclear": "block",
     "second": "Does the user give any reason for cancelling this reservation?",
     "sentences": ["S41"], "about": null}
  ],
  "subtypes": [],
  "helper_items": []
}
```

## O_format gaps
Closed by F1a: `non_code` now has `quote_from`, `key_args` and `second`; tools have `kind` (read / write / respond); helper items exist.
Still open:
1. **Upper-case names.** O allows them, but the rule logic needs lower-case predicate names. The draft forces lower case on added names and on condition atoms. O could adopt the same rule.
2. **Arithmetic.** Done in expr.py (`+ - * /`); O_format.md describes it.
