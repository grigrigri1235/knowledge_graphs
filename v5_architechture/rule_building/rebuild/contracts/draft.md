# draft

Reads the JSON a Stage 1 model returns for one chunk, reports field problems, and applies a good draft to O and the rule list.
Files under `predicate_correctness/v5/`: `draft.py`. Depends on `ontology`, `formula`, `helpers`. It reads and writes no file.

## Interface

```python
@dataclass(frozen=True)
class Draft:                       # lenient, normalized view of one draft; parts are plain dicts with every key present
    chunk_id: str | None
    no_rule_reason: str | None
    rules: list[dict]; code_items: list[dict]; question_items: list[dict]
    subtypes: list[dict]; helper_items: list[dict]
    def to_dict(self) -> dict: """JSON form, top keys in the order of B1."""

@dataclass(frozen=True)
class Rule:                        # one entry of the global rule list
    # field is `chunk`, not `chunk_id`; stage1, draft_checks, stage2 pass Rule objects, not dicts [S27]
    id: str; chunk: str; action: str; condition: str; sentences: list[str]  # [A2-X4]
    description: str | None; exception_of: str | None; exception_subtype: str | None
    def to_dict(self) -> dict: ...
    @classmethod
    def from_dict(cls, d: dict) -> "Rule": ...

@dataclass(frozen=True)
class DraftProblem:                # part is "top", "rule:r1", "code_item:x", "question_item:x", "subtype:x", "helper_item:x",
    part: str; kind: str; detail: str   # or "<list>[<i>]" when the part has no usable id/name
    structural: bool                    # [S30] True for a structure fault (name, parent, sentence id), False for a content fault

@dataclass(frozen=True)
class DraftWarning:
    chunk: str | None; part: str; kind: str; detail: str
    def to_dict(self) -> dict: """{"stage": "stage1", "chunk", "part", "kind", "detail"} (a warnings.jsonl line)."""

@dataclass(frozen=True)
class Applied:                     # [S28] no `.events`; stage1 turns warnings into event dicts with DraftWarning.to_dict()
    o: "O"; rules: list[Rule]; warnings: list[DraftWarning]

class DraftError(Exception): problems: list[DraftProblem]
class DraftFormatError(DraftError): """Bad shape: the whole chunk is lost."""

def schema() -> dict: """The strict structured-output JSON schema of a draft (no chunk_id, every key required)."""
def strip_runner_keys(d: dict) -> dict: """Copy of a raw draft with `broken` and `broken_reason` removed from every part."""
def from_dict(obj: Any) -> Draft: """Lenient read; raises DraftFormatError on a bad shape."""
def normalize_draft(draft: Draft, o: "O", rules: list[Rule] | None, chunk_id: str | None = None) -> tuple[Draft, list[DraftWarning]]:
    """The logged fix-ups of B38-B45. Never raises."""
def validate_draft(obj: Any, o: "O", chunk: "Chunk | None", rules: list[Rule] | None) -> list[DraftProblem]:
    """Field problems of a raw draft: draft-format rules 1-6 and 8 only [S30]; [] when fine; never raises; rules=None skips cross-chunk checks."""
def merge(draft: Draft, o: "O", rules: list[Rule], chunk_id: str) -> Applied:
    """[S30] No checks. Grown copy of O and the rule list; writes the O stub record for a part with broken/broken_reason. Builds the grown O through o.to_dict() then ontology.from_dict [S14]."""
def apply_draft(draft: Draft, o: "O", rules: list[Rule], chunk_id: str) -> Applied:
    """[S30] normalize, validate, merge, ontology.validate; a new problem -> DraftError. Inputs are left unchanged. [A2-X7]"""
def render_question(item: Mapping) -> str: """The question text of a question item (B31)."""
```

Not here: the check rounds, stubbing, dropping (`draft_checks`), the exception rewrite and the compile (`stage2`).

## Behavior

Shape and reading.

| id | rule | source |
|---|---|---|
| B1 | A draft has six top keys, in this order: `no_rule_reason`, `rules`, `code_items`, `question_items`, `subtypes`, `helper_items`. `Draft.to_dict()` writes them in that order, then `chunk_id` last when it is set. The report counts four part kinds (rules, new items, subtypes, helpers). New items sit in two keys, `code_items` and `question_items`. The count differs by grouping only, not by behavior. [C4.5, `RB/gaps_resolved.md`:91] | F4.17, F2.15 |
| B2 | `from_dict` accepts a JSON object. A missing list key or a `null` list counts as `[]`. A missing `no_rule_reason` counts as null. Every part dict is returned with all keys of its kind present (missing optional key → null, missing list → `[]`) | F4.21 |
| B3 | `from_dict` raises `DraftFormatError` (with `.problems`, part `top`) when: the value is not an object; it has a key outside the six and `chunk_id`; a part list is present and is not a list; a list element is not an object [1e:4]. It does not check field types or values | F4.54, G4.7, U10 |
| B4 | `chunk_id` is set by the runner, not by the model, and is absent from `schema()`. `from_dict` keeps it when present. `apply_draft` needs it | F4.19 |
| B5 | `schema()` marks every key of every part and of the top level (except `chunk_id`, which is absent) as required. An optional value is `null` or `[]` | F4.20 |
| B6 | `strip_runner_keys(d)` returns a copy with `broken` and `broken_reason` removed from every part dict, in every part list. A top-level value that is not a list is passed through untouched, with no error. It does not change `d` | F4.53, F4.55 |
| B7 | `from_dict` keeps `broken`/`broken_reason` keys on parts when present; only `strip_runner_keys` removes them. The model cannot set them: the caller strips them first (call order, S29). Code sets them on a `Draft` part in the check rounds, and rounds re-read their own fixed draft `[S31]` | F4.53, S31 |
| B8 | A part list that is not a list: nothing is removed from it, and the whole draft is dropped (B3). The fault is tied to no single part | F4.54 |
| B9 | `validate_draft` never raises. On wrong-typed JSON (a field of the wrong JSON type, or a shape fault of B3) it returns only the shape problems (kind `shape`) and runs no other check | F4.52 |
| B9a | `validate_draft` runs draft-format rules 1-6 and 8 only. Rule 7 (merge check) and rule 9 (action match) belong to `draft_checks`. Each `DraftProblem` carries `structural: bool` `[S30]` | S30 |

Top level and sentences.

| id | rule | source |
|---|---|---|
| B10 | `rules` empty → `no_rule_reason` must be non-empty text, else problem `no_rule_reason` on part `top` (the chunk is lost). The `no_rule_reason` rule is tested once, on the raw draft, before round 1 `[A2-X5]` [1e:4] (lost chunk: empty `rules` with no reason; not JSON, a non-list part and an unknown top key are lost too) | F4.18, F4.15, U10 |
| B11 | `rules` non-empty and `no_rule_reason` set → warning `reason_with_rules` (not a problem; only a warning) [1e:4] | F4.18, U10 |
| B12 | A "no rule here" draft may still carry items, subtypes and helpers. They are applied like any other | F4.15 |
| B13 | Every rule, code item, question item, subtype and helper cites at least one sentence. Each id matches `^S[0-9]+$` (problems `sentences_empty`, `sentence_format`). When a chunk is given, each id must be a sentence of that chunk (`sentence_unknown`) | F4.46, F2.12, G4.8 |

Names.

| id | rule | source |
|---|---|---|
| B14 | An added name (code item, question item, subtype, helper) matches `^[a-z][a-z0-9_]*$`, else `name_bad`. It is not a tool name (`name_tool`), not in the reserved list of `ontology.names.RESERVED` (`name_reserved`), not already a name in O (`name_in_o`), and appears once in the draft across all four lists (`name_duplicate`). Raw `validate_draft` reports these; `apply_draft` removes `name_in_o` and `name_duplicate` copies first (B38, B39) | F4.34, F4.47, G4.10, C3.1 |

Rules.

| id | rule | source |
|---|---|---|
| B15 | A rule needs `id`, `action`, `condition`, `sentences`. `description`, `exception_of`, `exception_subtype` are optional (null). A missing required key → problem `field_missing` | F4.22, G4.15 |
| B16 | The local `id` matches `^[A-Za-z0-9_-]+$` (no `.`, not empty), else `id_bad`. It is unique in the draft (`id_duplicate`). When `chunk_id` is known and `rules` is given, `<chunk_id>.<id>` is not already an id in `rules` (`global_id_taken`) | F4.23, F4.24 |
| B17 | `action` is the name of a tool of O, lower case, of kind read, write or `respond`, else `action_unknown` | F4.25 |
| B18 | `condition` is parsed by `formula.parse_condition`. A parse failure (`IMPLIES`, `ALWAYS`, `EVENTUALLY`, `NEXT`, `UNTIL`, a comparison, a number, a lower-case `and`) → `condition_parse` with the formula's message. `TRUE` and `FALSE` alone are valid. `NOT AND OR`, parentheses, precedence OR < AND < NOT are the grammar | F4.27, F4.28, F4.29 |
| B19 | Every atom of the condition (from `formula.atoms`) names an O item or subtype or an item of this draft (`atom_unknown`), and has value type boolean (`atom_not_boolean`). An atom that is not lower case never reaches this check: formula B29 gives `bad_token`, reported as `condition_parse` (B18). [AR-draft-1] Boolean means: a subtype, a question item, a log event, a boolean code item, or a boolean field or argument. A name of a broken record counts as boolean (Stage 2 compiles it to its blocking value) | F4.30, F4.33 |
| B20 | `Rule.condition` keeps the model's text word for word (no trimming of inner text, no rewrite). Stage 2 builds `logic` from it | F4.31 |
| B21 | `exception_of` null and `exception_subtype` set → `exception_pair`. `exception_of` set and `exception_subtype` null → `exception_pair`, unless the action is **record-free**: a tool of O with no argument that has `refers_to` (`respond` counts). `record_free(o, action)` is the public test. (ar_rulings_part4 R2) | F4.26, F4.102 |
| B22 | The parent in `exception_of` is a local id of an earlier rule in this draft (list order) or the global id of a rule in `rules`; else `exception_parent_missing`. With `rules=None` a global-looking id (contains `.`) is not checked | F4.102, F4.103 |
| B23 | The parent is not itself an exception (its `exception_of` is null), else `exception_parent_is_exception`. This covers a global parent through `rules` | F4.103 |
| B24 | The parent has the same action as the child, else `exception_action_differs` | F4.103 |
| B25 | `exception_subtype` is a subtype of O or of this draft, else `exception_subtype_missing` | F4.103 |
| B26 | The exception condition may be `TRUE` | F4.104 |

Items, subtypes, helpers.

| id | rule | source |
|---|---|---|
| B27 | Code item needs `name`, `expr`, `value_type`, `derived_from`, `sentences`; `about` is optional. `value_type` is one of `string integer number boolean object list any`, else `value_type_bad`. A code item named in a condition must be boolean (B19) | F4.32, F4.33 |
| B28 | Question item needs `name`, `speaker`, `ask`, `yes_forms`, `no`, `default`, `second`, `sentences`. Optional: `definitions` (default `[]`), `key_args` (default `[]`), `skip`, `skip_value`, `on_unclear`, `about` | F4.36 |
| B29 | Question field rules (problem kinds): `speaker_bad` (not `user`/`agent`/`either`); `ask_no_question_mark` (`ask`, trimmed, does not end in `?`); `list_empty` for empty `yes_forms` or `no`; `default_empty`; `key_args_count` (more than 2; allowed 0 to 2) [1e:7]; `key_args_repeat`; `key_args_kind` (an entry is not a `call_arg` or `target_id` item of O; a bare argument name is resolved first by B43b [AR-P4-R8]); `key_args_multi_tool` (entries from more than one tool); `on_unclear_bad` (not `block`/`allow`); `skip_pair` (`skip` is set and `skip_value` is not a bool, or `skip_value` is neither a bool nor null). `skip` null with a bool `skip_value` is valid: it is a cleared skip (A2) `[A2-X8]`; `second_empty` (missing or empty `second`; the item is stubbed by `draft_checks`; only that one item, not the chunk) [1e:4] | F4.37, F4.38, F4.39, F4.40, F4.41, F4.42, F4.43, A2, F7.2, X.6, U10 |
| B30 | `second_wording` is a warning, never a problem, and the item is kept: `second` equals the rendered question after lower-casing and collapsing white space, or `len(second)` is not shorter than `len(render_question(item))` | F4.43, F7.1, C4.2 |
| B31 | `render_question(item)` joins these lines with `\n`: the `ask`; `The arguments that matter: a, b.` (key args joined by `, `; the line is left out when `key_args` is empty); one line per definition (none when empty); `Yes, in any words: x; y.`; `No: x; y.`; `Default: <default>`. No trailing newline | F4.49, G4.2 |
| B32 | Subtype needs `name`, `parent`, `sentences`, and exactly one of `test_expr` (non-empty text) and `test_item` (non-empty text); the other is null. Problems: `test_count`, `parent_unknown` (parent is not a type or subtype of O or of this draft). `about` is optional | F4.44 |
| B33 | Helper item needs `name`, `params`, `docstring`, `python`, `sentences`; `about` is optional. `docstring` non-empty (`docstring_empty`). `helpers.check_helper(python, name, params)` problems are returned as `helper_static`, one per problem | F4.45, F4.109 |
| B34 | `validate_draft` on the library example (draft-library, O library) with its chunk C2 returns `[]`, and on draft-library-none returns `[]`. A test fixture, not a second rule | F4.61, C4.10 |

Not checked in `validate_draft` (owned by `draft_checks`): expressions, skip names, cycles, reserved names after merge, the field check, `args[…]` reads, and rule 9 binding (call-arg and target-id items must belong to the rule's action).

Fix-ups and apply.

| id | rule | source |
|---|---|---|
| B35 | `normalize_draft` runs in this order: B11, B38, B39, B40, B41, B42, B43 `[A2-X11]` (B43b runs before B42). It returns a new `Draft` and the warnings. It never raises. It does nothing to a part that is already fine | C7.5, F7.3-F7.7 |
| B36 | A fix-up is a warning (`DraftWarning`), not a problem, and does not fail the build | C7.5 |
| B37 | `apply_draft` order: (1) `chunk_id` missing or empty → `DraftError`; (2) `normalize_draft`; (3) `validate_draft` on `draft.to_dict()` with `chunk=None` and the given `rules`, ignoring part `top` kind `no_rule_reason` (a draft emptied by drops applies with `rules: []` and is not lost) `[A2-X5]`; (4) `merge` into a copy of O, then `ontology.validate(content_check=formula.content_problems)` on it, diffed by `OProblem` against base O; (5) build the result. Any problem in (3) or (4) that the draft adds → `DraftError` carrying all of them. Broken parts (B46) skip the content checks of B27-B33 and B18-B19 `[S22, S30]` | F4.51, S22, S30 |
| B38 | A name of an added item, subtype or helper that is already in O: log `name_in_o`; the draft's copy is dropped; O's copy stays; rules and expressions that use the name use O's copy | F7.6 |
| B39 | A name given twice in one draft, over the order code items, question items, helper items, subtypes: log `name_duplicate`; the first copy is kept | F7.7 |
| B40 | A question `speaker` that is not `user`/`agent`/`either`: log `bad_speaker`; it becomes `user` | F7.3, F6.87 |
| B41 | A question `on_unclear` that is not `block`/`allow`: log `bad_on_unclear`; it becomes `block`. A missing or null `on_unclear` becomes `block` with no log | F7.4, F7.5, F4.42 |
| B42 | For a code item that is not broken: `derived_from` is replaced by the names `formula.names_used(expr, scope)` returns, restricted to O items and subtypes. `derived_from` is the list `formula.names_used(...)` returns (sorted) `[A2-X12]`. Every `check_expr`, `names_used` and field check inside `normalize_draft` and the rounds uses `Scope.from_o(merge(...).o)`: base O plus this draft's parts `[A2-X13]`. Helpers called and `args[…]` reads are not names. If the model's list differs as a set, log `derived_from_replaced`. If `names_used` cannot read the expression, the model's list is kept and nothing is logged (a later check refuses it) | F4.35, F4.152, C4.1 |
| B43b [AR-P4-R8] | For a question item that is not broken and each string `a` in its `key_args`: if `o.item(a)` is a `call_arg` or `target_id` item, keep it. Else ACTIONS = the `action` of every rule of this draft whose `condition` names the question (whole-name match; an unparsable condition counts as no use). HITS = O `call_arg` items with `tool` in ACTIONS and `path == a`. Exactly one hit: replace `a` by the item name and log `key_arg_resolved`, detail `<a> -> <item>`. Any other count: leave `a`; B29 then gives `key_args_kind`. Non-string entries are skipped. Never raises | R8 |
| B43 | For a question item that is not broken: `second_wording` is logged when B30 holds | F7.1, C4.2 |
| B44 | `apply_draft` writes each rule to the list as `Rule` with `id = "<chunk_id>.<local id>"` and `chunk = chunk_id`, in draft order after the existing rules. A local `exception_of` becomes `<chunk_id>.<local id>`; a global one stays | F4.24, F4.51 |
| B45 | `apply_draft` adds O records in this order: code items, question items, helper items (draft order inside each kind), and subtypes to the subtype list. All have `provenance: "added"` and the draft's `sentences`; `about` is written only when non-null | F4.48, F4.50, F4.61 |
| B46 | A part with `broken: true` and a non-empty `broken_reason` (set by `draft_checks`) is written as a stub: the O record keeps `broken` and `broken_reason`, and every content key may be missing or null. A helper or a rule cannot be broken. When a stub is written, a content key whose value has the wrong JSON type is written as null `[A2-X14]` | F4.66, F7.9 |
| B47 | Code item → O `{kind: "code", name, expr, value_type, derived_from (B42), sentences, about}` | F4.32 |
| B48 | Question item → O `{kind: "non_code", name, question: render_question(item), second, quote_from: speaker, key_args, skip, skip_value, on_unclear, derived_from, sentences, about}`. `derived_from` = the list `formula.names_used(skip, scope)` returns (sorted; empty when `skip` is null) `[A2-X12]`; same scope rule as B42 `[A2-X13]`; key args are not in it | F4.48, F4.152 |
| B49 | Helper item → O `{kind: "helper", name, params, docstring, python, derived_from: [], sentences, about}`. Expressions of the same draft and of later chunks may call it with exactly `len(params)` positional arguments | F4.50 |
| B50 | Subtype → O subtype `{name, parent, test: {"expr": test_expr} or {"item": test_item}, provenance: "added", sentences, about}` | F4.44 |
| B51 | `apply_draft` returns new objects. `o`, `rules`, and `draft` are unchanged after the call, also when it raises | F4.51 |
| B52 | The library example gives, after `apply_draft` with `chunk_id` C2: rules `C2.r1`..`C2.r6`; `C2.r5` has `exception_of == "C2.r1"` and `exception_subtype == "staff_member"`; O gains 4 code items, 1 non_code item, 1 subtype and 1 helper | F4.61 |
| B53 | Reusing an earlier item (`fines_within_limit`, `hours_between`) needs no new item: a rule whose condition names it passes B19 | F4.62 (owned by `draft_checks`; shown only to name the reuse case) |
| B54 | `merge(draft, o, rules, chunk_id) -> Applied` does steps B44-B50 with no check of any kind. It honors `broken`/`broken_reason` on parts (B46). The grown O is built through `o.to_dict()` then `ontology.from_dict` (no `O.with_added`); `from_dict` accepts any key order `[S14, S30]` | S14, S30 |
| B55 | No runner key `cleared_skip_value` exists. A cleared skip is an item with `skip: null` and `skip_value` not null; `merge` writes both as given `[S10]` | S10 |
| B56 | `structural` is True for `name_bad`, `name_tool`, `name_reserved`, `parent_unknown`, `sentences_empty`, `sentence_format`, `id_bad`, `id_duplicate`, `global_id_taken`. It is False for every other kind, `sentence_unknown` included `[A2-X6]` | S30 |

## Files

`draft` reads and writes no file. Its JSON shapes:

Draft (model output, also `Draft.to_dict()`; one part of each list shown):

```json
{"chunk_id": "C2", "no_rule_reason": null,
 "rules": [{"id": "r5", "action": "renew_loan", "condition": "TRUE", "sentences": ["S8"],
            "description": "Staff have no renewal limit.", "exception_of": "r1", "exception_subtype": "staff_member"}],
 "code_items": [{"name": "under_renewal_limit", "expr": "loan__renewals < 2", "value_type": "boolean",
                 "derived_from": ["loan__renewals"], "sentences": ["S5"], "about": null}],
 "question_items": [{"name": "member_agreed_new_due_date", "speaker": "user", "ask": "Does the member agree …?",
                     "definitions": [], "yes_forms": ["yes"], "no": ["maybe"], "default": "…",
                     "key_args": ["renew_loan__new_due_date"], "skip": null, "skip_value": null,
                     "on_unclear": "block", "second": "…", "sentences": ["S7"], "about": null}],
 "subtypes": [{"name": "staff_member", "parent": "member", "test_expr": "member__role == 'staff'",
               "test_item": null, "sentences": ["S8"], "about": null}],
 "helper_items": [{"name": "hours_between", "params": ["start", "end"], "docstring": "…", "python": "…",
                   "sentences": ["S12"], "about": null}]}
```

Rule list entry (`Rule.to_dict()`, keys in this order; who writes the list file is `stage1`/`build`):

```json
{"id": "C2.r5", "chunk": "C2", "action": "renew_loan", "condition": "TRUE", "sentences": ["S8"],
 "description": "Staff have no renewal limit.", "exception_of": "C2.r1", "exception_subtype": "staff_member"}
```

Warning line (`DraftWarning.to_dict()`, one line of `warnings.jsonl`):

```json
{"stage": "stage1", "chunk": "C2", "part": "question_item:member_agreed_new_due_date", "kind": "bad_speaker", "detail": "speaker 'customer' replaced by 'user'"}
```

Warning kinds written here: `name_in_o`, `name_duplicate`, `bad_speaker`, `bad_on_unclear`, `derived_from_replaced`, `second_wording`, `reason_with_rules`.

## Errors and exit codes

| class | raised by | when |
|---|---|---|
| `DraftFormatError(DraftError)` | `from_dict` | B3 |
| `DraftError` | `apply_draft` | missing `chunk_id`, any problem of B37; `.problems` lists them. `draft_checks` maps it to `DraftCheckError` `[S30]` |
| `ontology.OntologyFormatError` | `merge` | when a part's name, parent or a field type cannot form an O record (B54 goes through `ontology.from_dict`). Otherwise never raises on a draft that `from_dict` accepted. `apply_draft` catches it and raises `DraftError`; `draft_checks` rounds catch it too. Other callers validate first or catch it `[S30, AR-draft-2]` |
| none | `validate_draft`, `normalize_draft`, `strip_runner_keys`, `render_question`, `schema` | never raise (B9, B35) |

No exit codes. Meaning for callers: a `DraftFormatError`, or a problem on part `top` with kind `no_rule_reason`, loses the whole chunk (F7.27, stage 1 decides); every other problem is tied to one part (`draft_checks` stubs or drops it).

## Not in scope

| behavior | module |
|---|---|
| check rounds to a fixpoint, stubbing items, dropping rules, O after merge as a check, field check, `args[…]` reads, rule 9 binding, skip check | `draft_checks` |
| the `{placeholder}` test on question text | `draft_checks` |
| exception rewrite `(parent) OR (subtype AND (cond))`, dropping the exception rule, building `logic` | `stage2` |
| formula language, expression and condition parsing | `formula` |
| helper static check and run | `helpers` |
| the Stage 1 prompt, the chunk loop, lost-chunk status, writing `warnings.jsonl` | `stage1`, `build` |
| O load, save, validation | `ontology` |

## Seam requests: settled by S11, S14, S16, S20, S23, S27, S29, S30

| to | status |
|---|---|
| `draft_checks` / `stage1` | settled by S29: stage1 parses JSON, then calls `draft_checks.check_and_fix(raw, o, rules, chunk)`. Inside: `strip_runner_keys` → `from_dict` (`DraftFormatError` → lost chunk) → `normalize_draft` → rounds (each calls `validate_draft`; merge check through `draft.merge` + `ontology.validate`) → `apply_draft`. Owner: `draft_checks` |
| `formula` | settled by S16 (`FormulaSyntaxError`), S20 (`atoms(tree)`, `names_used(expr, scope) -> list[str]`, `check_expr -> list[Problem]`), S23 (`Scope.from_o(o)`) |
| `splitter` | `Chunk` exposes `id` and `sentence_ids` (S26, in splitter) |
| `ontology` | settled by S11 (`validate` returns `list[OProblem]`), S14 (no `with_added`; use `to_dict` then `from_dict`); `o.tool`, `o.kind`, `o.value_type` as in ontology |
| `stage2` | consumes `Rule` from here, not a dict (S27) |

covers: F4.15, F4.17, F4.18, F4.19, F4.20, F4.21, F4.22, F4.23, F4.24, F4.25, F4.26, F4.29, F4.30, F4.31, F4.32, F4.33, F4.34, F4.35, F4.36, F4.37, F4.38, F4.39, F4.40, F4.41, F4.42, F4.43, F4.44, F4.45, F4.46, F4.47, F4.48, F4.49, F4.50, F4.51, F4.52, F4.53, F4.54, F4.55, F4.61, F4.102, F4.103, F4.104, F7.1, F7.2, F7.3, F7.4, F7.5, F7.6, F7.7, F6.87, F2.12, F2.15; context only: F4.56, F4.57, F4.58, F4.59, F4.60 (concrete airline example rules and items: data for tests of `formula` and `draft_checks`, no new draft rule).
