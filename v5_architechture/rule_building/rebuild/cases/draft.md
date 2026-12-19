# Cases: draft

Contract: `RB/contracts/draft.md`. Facts: the owned list in the contract `covers:` line plus F4.56-F4.60 (context only); see Trace.
Public names used: `Draft`, `Rule`, `DraftProblem`, `DraftWarning`, `Applied`, `DraftError`, `DraftFormatError`, `schema`, `strip_runner_keys`, `from_dict`, `normalize_draft`, `validate_draft`, `merge`, `apply_draft`, `render_question`; from other modules: `ontology.from_dict`, `ontology.validate`, `splitter.Chunk`, `splitter.Sentence`.

Notation: `D_OK[path=value]` is a deep copy of fixture `D_OK` with that one edit (`rules[0].action='x'` = key `action` of element 0 of `rules`). `D_OK[-code_items[0].expr]` deletes the key. `problems(x)` = set of `(part, kind)` pairs of `validate_draft(x, O_LIB, CH2, R_BASE)` unless the row names other arguments. "clean" = returns `[]`. Detail texts are not fixed by the contract, so cases check part, kind, `structural` only (detail is only checked for "non-empty").

## Fixtures

### O_LIB (a dict; use `ontology.from_dict(O_LIB)` for the `O` object)

```python
O_LIB = {
 "schema_version": 1, "domain": "library", "about": None,
 "types": [
  {"name": "member", "id_field": "member_id",
   "fields": [{"path": "member_id", "value_type": "string"}, {"path": "role", "value_type": "string"}],
   "foreign_keys": {}},
  {"name": "loan", "id_field": "loan_id",
   "fields": [{"path": "loan_id", "value_type": "string"}, {"path": "renewals", "value_type": "integer"},
              {"path": "is_overdue", "value_type": "boolean"}, {"path": "due_date", "value_type": "string"}],
   "foreign_keys": {}}],
 "subtypes": [
  {"name": "premium_member", "parent": "member", "test": {"expr": "member__role == 'premium'"},
   "provenance": "layer0", "sentences": [], "broken": False, "broken_reason": None}],
 "tools": [
  {"name": "respond", "writes": False, "kind": "respond",
   "args": [{"path": "text", "value_type": "string", "owner": False}]},
  {"name": "get_loan", "writes": False, "kind": "read",
   "args": [{"path": "loan_id", "value_type": "string", "refers_to": "loan", "owner": False}]},
  {"name": "renew_loan", "writes": True, "kind": "write",
   "args": [{"path": "loan_id", "value_type": "string", "refers_to": "loan", "owner": True},
            {"path": "new_due_date", "value_type": "string", "owner": False}],
   "effect": "update", "target_type": "loan", "target_arg": "loan_id", "target_source": "foreign_key"},
  {"name": "pay_fine", "writes": True, "kind": "write",
   "args": [{"path": "amount", "value_type": "number", "owner": False},
            {"path": "waived", "value_type": "boolean", "owner": False}],
   "effect": "create", "target_type": "member", "target_arg": None, "target_source": None}],
 "items": [
  {"name": "member__role", "kind": "db_field", "provenance": "layer0", "sentences": [], "derived_from": [], "type": "member", "path": "role"},
  {"name": "loan__renewals", "kind": "db_field", "provenance": "layer0", "sentences": [], "derived_from": [], "type": "loan", "path": "renewals"},
  {"name": "loan__is_overdue", "kind": "db_field", "provenance": "layer0", "sentences": [], "derived_from": [], "type": "loan", "path": "is_overdue"},
  {"name": "loan__due_date", "kind": "db_field", "provenance": "layer0", "sentences": [], "derived_from": [], "type": "loan", "path": "due_date"},
  {"name": "renew_loan__loan_id", "kind": "call_arg", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "renew_loan", "path": "loan_id"},
  {"name": "renew_loan__new_due_date", "kind": "call_arg", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "renew_loan", "path": "new_due_date"},
  {"name": "renew_loan__target", "kind": "target_id", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "renew_loan"},
  {"name": "pay_fine__amount", "kind": "call_arg", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "pay_fine", "path": "amount"},
  {"name": "pay_fine__waived", "kind": "call_arg", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "pay_fine", "path": "waived"},
  {"name": "get_loan__ok_call", "kind": "log_event", "provenance": "layer0", "sentences": [], "derived_from": [], "tool": "get_loan", "arg": None, "ok": None},
  {"name": "fines_within_limit", "kind": "code", "provenance": "added", "sentences": ["S1"], "derived_from": ["pay_fine__amount"],
   "expr": "pay_fine__amount < 50", "value_type": "boolean", "broken": False, "broken_reason": None},
  {"name": "old_broken", "kind": "code", "provenance": "added", "sentences": ["S1"], "derived_from": [],
   "expr": None, "value_type": None, "broken": True, "broken_reason": "unreadable"},
  {"name": "member_verified", "kind": "non_code", "provenance": "added", "sentences": ["S2"], "derived_from": [],
   "question": "Is the member verified?", "second": "Verified?", "quote_from": "user", "key_args": [],
   "skip": None, "skip_value": None, "on_unclear": "block", "broken": False, "broken_reason": None},
  {"name": "days_between", "kind": "helper", "provenance": "added", "sentences": ["S1"], "derived_from": [],
   "params": ["a", "b"], "docstring": "Days from a to b.", "python": "def days_between(a, b):\n    return b - a"}]}
```

`O_LIB` has no content problems: `ontology.validate(o, content_check=formula.content_problems) == []`.
Names in O_LIB: types `member loan`; subtype `premium_member`; items as above; tools `respond get_loan renew_loan pay_fine` (tools are not in the item namespace).

### R_BASE (existing rule list, `list[Rule]`; build with `Rule.from_dict`)

```python
R_BASE = [
 {"id": "C1.r1", "chunk": "C1", "action": "renew_loan", "condition": "loan__is_overdue", "sentences": ["S1"],
  "description": None, "exception_of": None, "exception_subtype": None},
 {"id": "C1.r2", "chunk": "C1", "action": "renew_loan", "condition": "TRUE", "sentences": ["S2"],
  "description": None, "exception_of": "C1.r1", "exception_subtype": "premium_member"},
 {"id": "C1.r3", "chunk": "C1", "action": "pay_fine", "condition": "fines_within_limit", "sentences": ["S3"],
  "description": "Fines are capped.", "exception_of": None, "exception_subtype": None}]
```

### CH2 (a chunk)
`Chunk(index=1, title="Renewals", sentences=(Sentence("S5","A."), Sentence("S6","B."), Sentence("S7","C."), Sentence("S8","D.")))`. `CH2.id == "C2"`.

### Q_OK (a question item)

```python
Q_OK = {"name": "member_agreed", "speaker": "user", "ask": "Does the member agree to the new due date?",
        "definitions": [], "yes_forms": ["yes", "ok"], "no": ["no", "maybe"],
        "default": "Treat unclear answers as no.", "key_args": ["renew_loan__new_due_date"],
        "skip": None, "skip_value": None, "on_unclear": "block", "second": "Agree to the date?",
        "sentences": ["S7"], "about": None}
```
`render_question(Q_OK)` is exactly:
`"Does the member agree to the new due date?\nThe arguments that matter: renew_loan__new_due_date.\nYes, in any words: yes; ok.\nNo: no; maybe.\nDefault: Treat unclear answers as no."`

### D_OK (a raw draft, a dict; `chunk_id` is not in it; apply with `chunk_id="C2"`)

```python
D_OK = {
 "no_rule_reason": None,
 "rules": [
  {"id": "r1", "action": "renew_loan", "condition": "under_limit AND member_agreed", "sentences": ["S5"],
   "description": None, "exception_of": None, "exception_subtype": None},
  {"id": "r2", "action": "renew_loan", "condition": "TRUE", "sentences": ["S6"],
   "description": "Gold members have no limit.", "exception_of": "r1", "exception_subtype": "gold_member"}],
 "code_items": [
  {"name": "under_limit", "expr": "loan__renewals < 2", "value_type": "boolean",
   "derived_from": ["loan__renewals"], "sentences": ["S5"], "about": None}],
 "question_items": [Q_OK],
 "subtypes": [
  {"name": "gold_member", "parent": "member", "test_expr": "member__role == 'gold'", "test_item": None,
   "sentences": ["S6"], "about": None}],
 "helper_items": [
  {"name": "days_over", "params": ["a", "b"], "docstring": "Days from a to b.",
   "python": "def days_over(a, b):\n    return b - a", "sentences": ["S8"], "about": None}]}
```
`validate_draft(D_OK, O, CH2, R_BASE) == []`. `validate_draft(D_OK, O, None, None) == []`.

### D_NONE
`{"no_rule_reason": "The chunk is a preamble.", "rules": [], "code_items": [], "question_items": [], "subtypes": [], "helper_items": []}`. Clean with `CH2`.

### Library example (B34, B52): O_LIBX, D_LIB, D_LIB_NONE, CH_LIB
The real library example lives in `v5_architechture/rule_building/specs/draft_format.md` ("Example 1"). Tests read it from that file at test time: the fenced blocks with info strings `json o-library` (O_LIBX), `json draft-library` (D_LIB, has `"chunk_id": "C2"`), `json draft-library-none` (D_LIB_NONE); `json.loads` each block body. Do not retype them.
`CH_LIB = Chunk(index=1, title="Renewals", sentences=(Sentence("S5",...), Sentence("S6",...), Sentence("S7",...), Sentence("S8",...), Sentence("S9",...), Sentence("S12",...)))`; texts as listed under "Chunk C2" in that file (any text works). `CH_LIB.id == "C2"`.

### Records
"record `x` of `applied.o.to_dict()["items"]`" = the one dict in that list with `name == "x"` (same for `["subtypes"]`).

## Cases

Part ids: `rule:r1`, `code_item:under_limit`, `question_item:member_agreed`, `subtype:gold_member`, `helper_item:days_over`, `top`.

| id | behavior | input | expected | fact |
|---|---|---|---|---|
| DRF-1 | B1 to_dict order | `from_dict(D_OK)`, then `.to_dict()` | `list(keys) == ["no_rule_reason","rules","code_items","question_items","subtypes","helper_items"]`; no `chunk_id` key | F4.17 |
| DRF-2 | B1 chunk_id last | `from_dict({**D_OK, "chunk_id": "C2"}).to_dict()` | keys are the six in order, then `"chunk_id"` last, value `"C2"` | F4.17, F2.15 |
| DRF-3 | B1 Rule.to_dict order | `Rule.from_dict(R_BASE[1]).to_dict()` | equals `R_BASE[1]` and `list(keys) == ["id","chunk","action","condition","sentences","description","exception_of","exception_subtype"]` | F2.15 |
| DRF-4 | B1 Rule round trip | `Rule.from_dict(d).to_dict() == d` for each of the three `R_BASE` dicts | true for all three | F2.15 |
| DRF-5 | B1 Draft round trip | `from_dict(D_OK).to_dict()` | equals `D_OK` (all keys already present) | F4.17 |
| DRF-6 | B2 missing list key = [] | `from_dict({"no_rule_reason": "x"})` | `.rules == [] and .code_items == [] and .question_items == [] and .subtypes == [] and .helper_items == []` | F4.21 |
| DRF-7 | B2 null list = [] | `from_dict({"rules": None, "code_items": None, "question_items": None, "subtypes": None, "helper_items": None})` | all five lists `[]`; `.no_rule_reason is None` | F4.21 |
| DRF-8 | B2 missing no_rule_reason | `from_dict({"rules": []})` | `.no_rule_reason is None` | F4.21 |
| DRF-9 | B2 empty object | `from_dict({})` | a `Draft` with `no_rule_reason None` and five empty lists; `chunk_id None` | F4.21 |
| DRF-10 | B2 rule part gets all keys | `from_dict({"rules": [{"id": "r1", "action": "pay_fine", "condition": "TRUE", "sentences": ["S5"]}]}).rules[0]` | keys exactly `id action condition sentences description exception_of exception_subtype`; the last three are `None` | F4.21 |
| DRF-11 | B2 code item part keys | `from_dict({"code_items": [{"name": "x"}]}).code_items[0]` | keys exactly `name expr value_type derived_from sentences about`; `derived_from == []`, `sentences == []`, `expr`, `value_type`, `about` are `None` | F4.21 |
| DRF-12 | B2 question item part keys | `from_dict({"question_items": [{"name": "x"}]}).question_items[0]` | keys exactly `name speaker ask definitions yes_forms no default key_args skip skip_value on_unclear second sentences about`; `definitions yes_forms no key_args sentences` are `[]`; the rest `None` | F4.21, F4.36 |
| DRF-13 | B2 subtype and helper part keys | `from_dict({"subtypes": [{"name": "x"}], "helper_items": [{"name": "h"}]})` | subtype keys exactly `name parent test_expr test_item sentences about` (`sentences == []`); helper keys exactly `name params docstring python sentences about` (`params == []`, `sentences == []`) | F4.21 |
| DRF-14 | B2/B3 no type check | `from_dict({"rules": [{"id": 5, "action": ["x"], "condition": None, "sentences": "S5"}]})` | returns a `Draft`; no exception (field types are not checked here) | F4.54 |
| DRF-15 | B3 not an object | `from_dict(x)` for `x` in `[], "text", 5, None, True` | each raises `DraftFormatError`; `.problems` is non-empty and each has `part == "top"` | F4.54, G4.7 |
| DRF-16 | B3 unknown top key | `from_dict({**D_OK, "extra": 1})` | `DraftFormatError`; `.problems[0].part == "top"` | F4.54, G4.7 |
| DRF-17 | B3/B4 chunk_id is allowed | `from_dict({**D_OK, "chunk_id": "C2"})` | no error; `.chunk_id == "C2"` | F4.19 |
| DRF-18 | B3 list key not a list | `from_dict({**D_OK, "rules": {"r1": {}}})`; also `"code_items": "x"`; also `"helper_items": 5` | each raises `DraftFormatError` | F4.54 |
| DRF-19 | B3 element not an object | `from_dict({**D_OK, "rules": ["r1"]})`; also `"question_items": [None]`; also `"subtypes": [[]]` | each raises `DraftFormatError`; problems part `top` | F4.54, G4.7 |
| DRF-20 | B4 chunk_id absent | `from_dict(D_OK).chunk_id` | `None` | F4.19 |
| DRF-21 | B4 schema has no chunk_id | `"chunk_id" in schema()["properties"]` | `False` | F4.19 |
| DRF-22 | B5 schema top level | `s = schema()` | `s["properties"]` keys are exactly the six top keys; `set(s["required"]) == set(s["properties"])` | F4.20 |
| DRF-23 | B5 schema parts | for each of the five part lists, the object schema of one item (`s["properties"][k]["items"]`) | `set(required) == set(properties)`; rule properties are exactly `id action condition sentences description exception_of exception_subtype`; helper properties exactly `name params docstring python sentences about`; question properties exactly the 14 keys of DRF-12; code item exactly the 6 of DRF-11; subtype exactly the 6 of DRF-13 | F4.20, F4.36 |
| DRF-24 | B5 schema is JSON | `json.dumps(schema())` | succeeds | F4.20 |
| DRF-25 | B6 strip removes both keys | raw with `code_items[0]` and `question_items[0]` and `subtypes[0]` carrying `broken: True, broken_reason: "x"`; `strip_runner_keys(raw)` | no part dict of any list has `broken` or `broken_reason`; all other keys equal | F4.53 |
| DRF-26 | B6 every list | `broken`/`broken_reason` set on one part in each of `rules`, `code_items`, `question_items`, `subtypes`, `helper_items` | all removed | F4.53, F4.55 |
| DRF-27 | B6 input untouched | same raw as DRF-25, deep copy taken before the call | raw equals its copy after the call; the result is a different object | F4.55 |
| DRF-28 | B6 non-list passthrough | `strip_runner_keys({**D_OK, "rules": "oops", "code_items": None})` | no error; result `rules == "oops"`, `code_items is None` | F4.55 |
| DRF-29 | B7 from_dict keeps broken keys | `from_dict` of `D_OK[code_items[0].broken=True]` plus `broken_reason="r"` | `.code_items[0]["broken"] is True and ["broken_reason"] == "r"` | F4.53 |
| DRF-30 | B7 to_dict keeps them | `from_dict(that).to_dict()["code_items"][0]` | still has `broken` True and `broken_reason "r"` | F4.53 |
| DRF-31 | B8/B9 non-list part: shape only | `validate_draft({**D_OK, "rules": "oops", "code_items": [{"name": "Bad-Name"}]}, O, CH2, R_BASE)` | every problem has `kind == "shape"`; at least one; no `name_bad` | F4.54, F4.52 |
| DRF-32 | B9 non-object draft | `validate_draft(x, O, CH2, R_BASE)` for `x` in `None, [], "s", 5` | no exception; non-empty list; all `kind == "shape"`, `part == "top"` | F4.52 |
| DRF-33 | B9 unknown top key | `validate_draft({**D_OK, "extra": 1}, ...)` | only `shape` problems | F4.52 |
| DRF-34 | B9 wrong-typed field: only shape | `validate_draft(D_OK[rules[0].action=5][question_items[0].speaker='robot'], ...)` | every problem kind is `shape`; no `speaker_bad`, no `action_unknown` | F4.52 |
| DRF-35 | B9 wrong type: list field is text | `D_OK[code_items[0].sentences='S5']` | only `shape` problems, at least one | F4.52 |
| DRF-36 | B9 wrong type: name not text | `D_OK[subtypes[0].name=7]` | only `shape` problems, at least one | F4.52 |
| DRF-37 | B9 element not object | `D_OK[rules=['r1']]` | only `shape` problems; no exception | F4.52, F4.54 |
| DRF-38 | B9a clean draft | `validate_draft(D_OK, O, CH2, R_BASE)` | `[]` | F4.61 |
| DRF-39 | B9a clean no-rule draft | `validate_draft(D_NONE, O, CH2, R_BASE)` | `[]` | F4.15 |
| DRF-40 | B9a every problem has structural bool | `D_OK[code_items[0].name='Bad'][rules[0].action='nope']` | every `DraftProblem.structural` is a `bool`; the `name_bad` problem has `structural is True`; the `action_unknown` problem has `structural is False` (match by kind, not by list order) | S30 |
| DRF-41 | B9a no rule 7 / rule 9 | `D_OK` plus rule `r3` (action `pay_fine`, condition `member_agreed`, S5; the key arg of `member_agreed` belongs to `renew_loan`) plus rule `r4` (a copy of `r1` with id `r4`) | `[]` (no binding or merge check here) | S30 |
| DRF-42 | B10 no rules, no reason | `D_NONE[no_rule_reason=None]` | exactly `[("top","no_rule_reason")]` | F4.18, F4.15 |
| DRF-43 | B10 empty reason | `D_NONE[no_rule_reason='']` | exactly `[("top","no_rule_reason")]` | F4.18 |
| DRF-44 | B10 reason given | `D_NONE` | `[]` | F4.15 |
| DRF-45 | B10 rules present, reason null | `D_OK` (reason null) | no `no_rule_reason` problem | F4.18 |
| DRF-46 | B11 reason with rules: no problem | `validate_draft(D_OK[no_rule_reason='Not needed.'], O, CH2, R_BASE)` | `[]` (a warning only) | F4.18 |
| DRF-47 | B11 warning from normalize | `normalize_draft(from_dict(D_OK[no_rule_reason='Not needed.']), O, R_BASE, "C2")` | warnings contain exactly one with `kind == "reason_with_rules"`, `part == "top"`, `chunk == "C2"` | F4.18 |
| DRF-48 | B12 items with no rule | `D_NONE` plus one valid code item `under_limit` (S5) | `validate_draft` gives `[]`; `apply_draft(..., "C2")` gives O with the new item and `rules` equal to the 3 base rules | F4.15 |
| DRF-49 | B13 rule sentences empty | `D_OK[rules[0].sentences=[]]` | `problems` contains `("rule:r1","sentences_empty")`; that problem has `structural True` | F4.46 |
| DRF-50 | B13 each part kind | `sentences=[]` on `code_items[0]`, `question_items[0]`, `subtypes[0]`, `helper_items[0]` in four separate drafts | each gives `sentences_empty` on `code_item:under_limit`, `question_item:member_agreed`, `subtype:gold_member`, `helper_item:days_over` | F4.46 |
| DRF-51 | B13 format | `D_OK[rules[0].sentences=['s5']]`; also `['5']`; also `['S']`; also `['S5x']`; also `['S5','']` | each gives `("rule:r1","sentence_format")`, `structural True` | F4.46, F2.12 |
| DRF-52 | B13 unknown sentence | `D_OK[rules[0].sentences=['S5','S99']]` with `CH2` | `("rule:r1","sentence_unknown")`, `structural False` | G4.8 |
| DRF-53 | B13 chunk None skips unknown | same as DRF-52 with `chunk=None` | `[]` | G4.8 |
| DRF-54 | B13 sentence of other chunk | `D_OK[rules[0].sentences=['S1']]` with `CH2` | `("rule:r1","sentence_unknown")` | G4.8 |
| DRF-55 | B14 name_bad | `D_OK[code_items[0].name='Bad-Name']`, and `'1abc'`, and `''` (three drafts); the rule still names `under_limit` | each has a `name_bad` problem, `structural True`; `part` is `code_item:Bad-Name`, `code_item:1abc`, `code_item:` or `code_items[0]` (any one of those is allowed for the empty name) | F4.34 |
| DRF-56 | B14 name_bad on all four kinds | `name='Bad'` on question item, subtype, helper (three drafts) | `name_bad` on the matching part | F4.34 |
| DRF-57 | B14 tool name | `D_OK[code_items[0].name='renew_loan']` | `("code_item:renew_loan","name_tool")`, `structural True` | F4.34, F4.47 |
| DRF-58 | B14 tool name for helper | `D_OK[helper_items[0].name='pay_fine']` | `("helper_item:pay_fine","name_tool")` | F4.47 |
| DRF-59 | B14 reserved | `D_OK[code_items[0].name='today']`; also `'db'`; also `'class'` | each gives `name_reserved`, `structural True` | G4.10, C3.1 |
| DRF-60 | B14 name in O | `D_OK[code_items[0].name='loan__renewals']` | `("code_item:loan__renewals","name_in_o")`, `structural False` | F4.34 |
| DRF-61 | B14 name in O: types and subtypes | `D_OK[subtypes[0].name='premium_member']`; and `question_items[0].name='member'` (a type name) | each gives `name_in_o` | F4.34 |
| DRF-62 | B14 duplicate across lists | `D_OK[helper_items[0].name='under_limit']` (same as the code item) | a `name_duplicate` problem, `structural False`; its part is `code_item:under_limit` or `helper_item:under_limit` | F4.47 |
| DRF-63 | B14 duplicate in one list | two question items both named `member_agreed` | a `name_duplicate` problem | F4.47 |
| DRF-64 | B14 duplicate subtype vs question | subtype and question item both named `gold_member` | a `name_duplicate` problem | F4.47 |
| DRF-65 | B14 a rule id is not a name | `D_OK[rules[0].id='under_limit'][rules[1].exception_of='under_limit']` (same text as the code item name) | `[]` | F4.47 |
| DRF-66 | B15 missing required rule key | `D_OK[-rules[0].action]`; also `-condition`; `-sentences`; `-id` (four drafts) | each gives a `field_missing` problem on the rule's part (`rule:r1`, or `rules[0]` for the missing `id`) | F4.22, G4.15 |
| DRF-67 | B15 optional rule keys may be absent | `D_OK[-rules[0].description][-rules[0].exception_of][-rules[0].exception_subtype]` | no `field_missing` | F4.22 |
| DRF-68 | B16 id_bad | `rules[0].id` = `'r.1'`; `''`; `'r 1'`; `'r1!'` (four drafts; `rules[1].exception_of` set to the same value) | each contains an `id_bad` problem with `structural True` (other problems may appear, e.g. `exception_parent_missing`) | F4.23 |
| DRF-69 | B16 id allowed chars | rule id `'R_1-a'` (also change `r2.exception_of` to it) | clean | F4.23 |
| DRF-70 | B16 id_duplicate | `D_OK[rules[1].id='r1']` | `("rule:r1","id_duplicate")` with `structural True` | F4.23 |
| DRF-71 | B16 global_id_taken | `{**D_OK, "chunk_id": "C1"}` with chunk `CH1 = Chunk(index=0, title="Old", sentences=CH2.sentences)` (`CH1.id == "C1"`) and `rules=R_BASE`; `C1.r1` and `C1.r2` exist | contains `("rule:r1","global_id_taken")` and `("rule:r2","global_id_taken")`, each `structural True` | F4.24 |
| DRF-72 | B16 global id free | as DRF-71 but `rules[0].id='r9'`, `rules[1].id='r8'`, `rules[1].exception_of='r9'` | no `global_id_taken` | F4.24 |
| DRF-73 | B16 rules None skips | as DRF-71 with `rules=None` | no `global_id_taken` | F4.24 |
| DRF-74 | B17 action unknown | `D_OK[rules[0].action='nope']` | `("rule:r1","action_unknown")`, `structural False` | F4.25 |
| DRF-75 | B17 upper case | `D_OK[rules[0].action='Renew_Loan']` | `action_unknown` | F4.25 |
| DRF-76 | B17 read tool and respond ok | two drafts with `rules[0].action` = `get_loan`, and `respond`; rule 2 is removed from both | no `action_unknown` in either | F4.25 |
| DRF-77 | B17 action is an item name | `D_OK[rules[0].action='loan__renewals']` | `action_unknown` | F4.25 |
| DRF-78 | B18 refused operators | conditions `'under_limit IMPLIES member_agreed'`; `'ALWAYS under_limit'`; `'EVENTUALLY under_limit'`; `'NEXT under_limit'`; `'under_limit UNTIL member_agreed'` | each gives `("rule:r1","condition_parse")`, `structural False`, non-empty `detail` | F4.28 |
| DRF-79 | B18 comparison, number | `'loan__renewals < 2'`; `'3'`; `'under_limit == member_agreed'` | each gives `condition_parse` | F4.29 |
| DRF-80 | B18 lower-case operators | `'under_limit and member_agreed'`; `'not under_limit'`; `'under_limit or member_agreed'` | each gives `condition_parse` | F4.27 |
| DRF-81 | B18 parens and empty | `'(under_limit AND member_agreed'`; `''`; `'under_limit AND'` | each gives `condition_parse` | F4.27 |
| DRF-82 | B18 valid forms | `'TRUE'`; `'FALSE'`; `'NOT (under_limit OR member_agreed) AND under_limit'`; `'under_limit OR member_agreed AND NOT under_limit'`; `'NOT NOT under_limit'` | each gives no problem on the rule (`rules[1]` kept as D_OK) | F4.27, F4.29 |
| DRF-83 | B18 detail is the formula message | `D_OK[rules[0].condition='a IMPLIES b']` | `detail` contains the text of `str(FormulaSyntaxError)` from `formula.parse_condition('a IMPLIES b')` | F4.28 |
| DRF-84 | B19 atom unknown | `D_OK[rules[0].condition='under_limit AND nope_item']` | `("rule:r1","atom_unknown")` | F4.30 |
| DRF-85 | B19 O boolean items ok | conditions `'loan__is_overdue'` (db_field boolean), `'premium_member'` (O subtype), `'member_verified'` (O question), `'get_loan__ok_call'` (log event), `'fines_within_limit'` (O code), `'pay_fine__waived'` (boolean call_arg) | each: no atom problem | F4.33 |
| DRF-86 | B19 draft items ok | conditions `'gold_member'` (draft subtype), `'member_agreed'` (draft question), `'under_limit'` (draft boolean code) | no atom problem | F4.30 |
| DRF-87 | B19 not boolean | conditions `'loan__renewals'` (integer field); `'renew_loan__new_due_date'` (string arg); `'pay_fine__amount'` (number arg); `'loan__due_date'` | each gives `atom_not_boolean`, `structural False` | F4.33 |
| DRF-88 | B19 non-boolean code item | `D_OK[code_items[0].value_type='integer']` (rule 1 names `under_limit`) | `("rule:r1","atom_not_boolean")` | F4.33 |
| DRF-89 | B19 broken O record counts as boolean | condition `'old_broken'` (a broken code item in O_LIB, with null value_type) | no `atom_not_boolean`, no `atom_unknown` | F4.33 |
| DRF-90 | B19 tool name is not an atom | condition `'renew_loan'` | `atom_unknown` | F4.30 |
| DRF-91 | B19 helper name is not a boolean atom | condition `'days_between'` (an O helper) | an atom problem on `rule:r1`: kind `atom_unknown` or `atom_not_boolean` (B19 does not say which) | F4.30, F4.33 |
| DRF-92 | B20 condition kept verbatim | `apply_draft` of `D_OK[rules[0].condition='under_limit  AND   member_agreed']` | `applied.rules[3].condition == 'under_limit  AND   member_agreed'` (the inner double and triple spaces stay) | F4.31 |
| DRF-93 | B20 no rewrite | apply `D_OK[rules[0].condition='(under_limit) AND (NOT (NOT member_agreed))']` | the stored condition is that exact text | F4.31 |
| DRF-94 | B21 exception pair | `D_OK[rules[1].exception_subtype=None]` | `("rule:r2","exception_pair")` | F4.26 |
| DRF-95 | B21 other half | `D_OK[rules[1].exception_of=None]` | `("rule:r2","exception_pair")` | F4.26, F4.102 |
| DRF-96 | B21 both null | `D_OK[rules[1].exception_of=None][rules[1].exception_subtype=None]` | no `exception_pair` | F4.102 |
| DRF-97 | B22 parent is earlier local | `D_OK` | no `exception_parent_missing` | F4.102 |
| DRF-98 | B22 parent later in list | swap the two rules of `D_OK` (the exception first) | `("rule:r2","exception_parent_missing")` | F4.102 |
| DRF-99 | B22 parent unknown | `D_OK[rules[1].exception_of='zz']` | `exception_parent_missing` | F4.102 |
| DRF-100 | B22 global parent in rules | `D_OK[rules[1].exception_of='C1.r3'][rules[1].action='pay_fine']`, `rules=R_BASE` | no `exception_parent_missing` (parent `C1.r3` is in R_BASE) | F4.103 |
| DRF-101 | B22 global parent not in rules | `D_OK[rules[1].exception_of='C1.r9']`, `rules=R_BASE` | `exception_parent_missing` | F4.103 |
| DRF-102 | B22 rules None: global-looking not checked | `D_OK[rules[1].exception_of='C1.r9']`, `rules=None` | no `exception_parent_missing` | F4.103 |
| DRF-103 | B22 rules None: local still checked | `D_OK[rules[1].exception_of='zz']`, `rules=None` | `exception_parent_missing` | F4.102 |
| DRF-104 | B23 local parent is an exception | add rule `r3` (action `renew_loan`, condition `TRUE`, S5, `exception_of='r2'`, `exception_subtype='gold_member'`) to D_OK | `("rule:r3","exception_parent_is_exception")` | F4.103 |
| DRF-105 | B23 global parent is an exception | `D_OK[rules[1].exception_of='C1.r2']`, `rules=R_BASE` (`C1.r2` is an exception) | `("rule:r2","exception_parent_is_exception")` | F4.103 |
| DRF-106 | B24 action differs | `D_OK[rules[1].action='pay_fine']` | `("rule:r2","exception_action_differs")` | F4.103 |
| DRF-107 | B24 action differs, global parent | `D_OK[rules[1].exception_of='C1.r3']` (C1.r3 is `pay_fine`; child is `renew_loan`) | `exception_action_differs` | F4.103 |
| DRF-108 | B25 subtype missing | `D_OK[rules[1].exception_subtype='nobody']` | `("rule:r2","exception_subtype_missing")` | F4.103 |
| DRF-109 | B25 O subtype ok | `D_OK[rules[1].exception_subtype='premium_member']` | no `exception_subtype_missing` | F4.103 |
| DRF-110 | B25 type name is not a subtype | `D_OK[rules[1].exception_subtype='member']` | `exception_subtype_missing` | F4.103 |
| DRF-111 | B26 exception condition TRUE | `D_OK` (r2 has condition `TRUE`) | no problem on `rule:r2` | F4.104 |
| DRF-112 | B27 value_type bad | `D_OK[code_items[0].value_type='bool']`; also `'Boolean'`; also `''` | each gives `("code_item:under_limit","value_type_bad")` | F4.32 |
| DRF-113 | B27 value types ok | each of `string integer number boolean object list any` as `value_type` (rule 1 then fails B19 for non-boolean; ignore atom problems) | no `value_type_bad` for any | F4.32 |
| DRF-114 | B27 missing code item keys | `D_OK[-code_items[0].expr]`; `-value_type`; `-derived_from`; `-sentences`; `-name` (five drafts) | each gives `field_missing` on the code item (`code_item:under_limit`, or `code_items[0]` when `name` is missing) | F4.32 |
| DRF-115 | B27 about optional | `D_OK[-code_items[0].about]` | no `field_missing` | F4.32 |
| DRF-116 | B28 missing question keys | `-speaker`, `-ask`, `-yes_forms`, `-no`, `-default`, `-second`, `-sentences` on `question_items[0]` (seven drafts) | each gives `field_missing` on `question_item:member_agreed`, except `-second`, which gives `second_empty` (B29) and may also give `field_missing` | F4.36 |
| DRF-117 | B28 optional question keys | `D_OK` minus `definitions`, `key_args`, `skip`, `skip_value`, `on_unclear`, `about` | no `field_missing` | F4.36 |
| DRF-118 | B29 speaker_bad | `D_OK[question_items[0].speaker='customer']`; also `''` | `("question_item:member_agreed","speaker_bad")`, `structural False` | F4.37 |
| DRF-119 | B29 speakers ok | `user`, `agent`, `either` | none gives `speaker_bad` | F4.37 |
| DRF-120 | B29 ask no question mark | `ask='Agree.'`; `ask=''` | `ask_no_question_mark` | F4.38 |
| DRF-121 | B29 ask trimmed | `ask='Agree?  '`; `ask='  Agree? '` | no `ask_no_question_mark` | F4.38 |
| DRF-122 | B29 list_empty | `yes_forms=[]`; `no=[]` (two drafts) | each gives `list_empty` | F4.39 |
| DRF-123 | B29 default_empty | `default=''` | `default_empty` | F4.40 |
| DRF-124 | B29 key_args 0 and 2 ok | `key_args=[]`; `key_args=['renew_loan__new_due_date','renew_loan__loan_id']` | no `key_args_count` | F4.41 |
| DRF-125 | B29 key_args count | `key_args=['renew_loan__new_due_date','renew_loan__loan_id','renew_loan__target']` (three items of one tool) | `key_args_count` | F4.41 |
| DRF-126 | B29 key_args repeat | `key_args=['renew_loan__new_due_date','renew_loan__new_due_date']` | `key_args_repeat` | F4.41 |
| DRF-127 | B29 key_args kind | `key_args=['loan__renewals']` (a db_field); also `['fines_within_limit']` | `key_args_kind` | F4.41 |
| DRF-128 | B29 key_args target_id ok | `key_args=['renew_loan__target']` | no `key_args_kind` | F4.41 |
| DRF-129 | B29 key_args multi tool | `key_args=['renew_loan__new_due_date','pay_fine__amount']` | `key_args_multi_tool` | F4.41 |
| DRF-130 | B29 on_unclear bad | `on_unclear='maybe'` | `on_unclear_bad` | F4.42 |
| DRF-131 | B29 on_unclear ok | `'block'`; `'allow'`; key absent; `None` | none gives `on_unclear_bad` | F4.42 |
| DRF-132 | B29 skip pair: skip set, value not bool | `skip='member_verified'`, `skip_value=None`; also `skip_value='yes'`; also `skip_value=1` | each gives `skip_pair` | F4.37, A2 |
| DRF-133 | B29 skip pair ok | `skip='member_verified'`, `skip_value=False`; and `skip_value=True` | no `skip_pair` | A2 |
| DRF-134 | B29 cleared skip is valid | `skip=None`, `skip_value=True`; and `skip=None`, `skip_value=None` | no `skip_pair` | A2, X.6 |
| DRF-135 | B29 skip_value neither bool nor null | `skip=None`, `skip_value='yes'`; also `skip_value=3` | `skip_pair` | A2, X.6 |
| DRF-136 | B29 second empty | `second=''`; and `-second` | `("question_item:member_agreed","second_empty")`, `structural False` | F4.43, F7.2, U10 |
| DRF-137 | B29 second_empty is item-level, not top | `second=''` | no problem has `part == "top"` | U10 |
| DRF-138 | B30 second_wording is not a problem | `second='Does the member agree to the new due date?'` (same as `ask` only) | `validate_draft` has no problem of kind `second_wording` | F4.43 |
| DRF-139 | B30 second equals render | `second = render_question(Q_OK)`; `normalize_draft(from_dict(D_OK[that]), O, R_BASE, "C2")` | one warning `second_wording`, `part == "question_item:member_agreed"`, `chunk == "C2"`; the item is still in the returned draft | F7.1, C4.2 |
| DRF-140 | B30 equal after lower-casing, white space | `second = render_question(Q_OK).lower().replace("\n", "   ")` | warning `second_wording` | F7.1 |
| DRF-141 | B30 second longer than render | `second` = `render_question(Q_OK) + " Please answer."` | warning `second_wording` | C4.2 |
| DRF-142 | B30 second same length as render | `second` = a different text with `len(second) == len(render_question(Q_OK))` | warning `second_wording` (not shorter) | C4.2 |
| DRF-143 | B30 second shorter and different | `Q_OK` (`second='Agree to the date?'`) | no `second_wording` warning | F7.1 |
| DRF-144 | B31 render, full | `render_question(Q_OK)` | the exact text in Fixtures | F4.49 |
| DRF-145 | B31 no key args | `render_question(Q_OK[key_args=[]])` | `"Does the member agree to the new due date?\nYes, in any words: yes; ok.\nNo: no; maybe.\nDefault: Treat unclear answers as no."` | F4.49 |
| DRF-146 | B31 two key args | `key_args=['renew_loan__new_due_date','renew_loan__loan_id']` | second line is `The arguments that matter: renew_loan__new_due_date, renew_loan__loan_id.` | F4.49 |
| DRF-147 | B31 definitions | `definitions=["'Due date' is the date the loan is due.", "'Renewal' extends a loan."]` | 7 lines; line 3 contains the first definition text, line 4 the second, line 5 starts with `Yes, in any words:` | G4.2 |
| DRF-148 | B31 no trailing newline | any of the renders above | `not text.endswith("\n")`; no line is empty | F4.49 |
| DRF-149 | B31 one yes form, one no form | `yes_forms=['yes']`, `no=['no']` | lines `Yes, in any words: yes.` and `No: no.` | F4.49 |
| DRF-150 | B31 accepts a Mapping | `render_question(types.MappingProxyType(Q_OK))` | same text as DRF-144 | F4.49 |
| DRF-151 | REMOVED: a Mapping with missing keys is not fixed by B31 (from_dict always fills every key); DRF-145 covers empty `key_args`/`definitions` | | | |
| DRF-152 | B32 subtype ok forms | `test_expr='member__role == "gold"', test_item=None`; and `test_expr=None, test_item='member_verified'` | no `test_count` | F4.44 |
| DRF-153 | B32 test_count | both set; both null; `test_expr=''` with `test_item=None`; `test_item=''` with `test_expr=None` (four drafts) | each gives `("subtype:gold_member","test_count")` | F4.44 |
| DRF-154 | B32 parent_unknown | `parent='nobody'` | `("subtype:gold_member","parent_unknown")`, `structural True` | F4.44 |
| DRF-155 | B32 parent: type, O subtype, draft subtype | `parent='loan'`; `parent='premium_member'`; a second draft subtype `vip` with `parent='gold_member'` | no `parent_unknown` for any | F4.44 |
| DRF-156 | B32 parent is an item, not a type | `parent='loan__renewals'` | `parent_unknown` | F4.44 |
| DRF-157 | B32 missing subtype keys | `-parent`, `-sentences`, `-name` | `field_missing` on the part (`subtypes[0]` for `-name`) | F4.44 |
| DRF-158 | B33 helper ok | `D_OK` | no helper problem | F4.45 |
| DRF-159 | B33 docstring empty | `helper_items[0].docstring=''` | `("helper_item:days_over","docstring_empty")` | F4.45 |
| DRF-160 | B33 helper_static | `python="import os\ndef days_over(a, b):\n    return 1"` | at least one `("helper_item:days_over","helper_static")`; count of `helper_static` problems equals `len(helpers.check_helper(python, "days_over", ["a","b"]))` (detail text is not checked) | F4.45, F4.109 |
| DRF-161 | B33 one per problem | `python="def other(a, b):\n    return 1"` (wrong function name) | number of `helper_static` problems equals `len(helpers.check_helper(python, "days_over", ["a","b"]))`, at least 1 | F4.109 |
| DRF-162 | B33 params used for the check | `params=['x','y']` with the python of `D_OK` (`def days_over(a, b)`) | at least one `helper_static` | F4.45 |
| DRF-163 | B33 missing helper keys | `-params`, `-docstring`, `-python`, `-sentences` | each gives `field_missing` on `helper_item:days_over` | F4.45 |
| DRF-164 | Not-checked list | `D_OK` plus code items `cyc_a` (expr `cyc_b`), `cyc_b` (expr `cyc_a`), `odd_call` (expr `nosuchfn(1) and args['x'] == 1`), each `value_type 'boolean'`, `derived_from []`, sentences `["S5"]`, `about None`; and `question_items[0].skip='nosuch_name'`, `skip_value=False` | `[]` (expressions, skip names, cycles, `args` reads and wrong `derived_from` are not checked here) | S30 |
| DRF-165 | B35 no-op on a fine draft | `normalize_draft(from_dict(D_OK), O, R_BASE, "C2")` | returned draft `.to_dict() == from_dict(D_OK).to_dict()`; warnings `[]` | C7.5 |
| DRF-166 | B35 returns a new Draft | same call | the returned draft is not the argument object; the argument is unchanged (`.to_dict()` before equals after) | C7.5 |
| DRF-167 | B35 never raises | `normalize_draft` on a draft with `expr=None`, `derived_from=None` items and a `speaker` of `5`; `rules=None`; `chunk_id=None` | returns a `(Draft, list)` pair, no exception | F7.3 |
| DRF-168 | B35 chunk_id default | `normalize_draft(draft_with_bad_speaker, O, R_BASE)` (no chunk_id) | warning `chunk is None` | C7.5 |
| DRF-169 | B35 chunk_id from Draft | the draft is `from_dict({**D_OK, "chunk_id": "C2", bad speaker})`, call without `chunk_id` arg | warning `chunk` is `"C2"` or `None` (both are allowed; the contract does not say) | C7.5 |
| DRF-170 | B36 warning is not a problem | a draft with `speaker='customer'` goes through `apply_draft(..., "C2")` | no `DraftError`; `applied.warnings` has `bad_speaker` | C7.5 |
| DRF-171 | B38 name in O: dropped | `D_OK` plus a second code item named `fines_within_limit` (S5, expr `pay_fine__amount < 50`, derived_from `[pay_fine__amount]`); `normalize_draft(...)` | returned `code_items` has only `under_limit`; one warning `name_in_o`, `part == "code_item:fines_within_limit"` | F7.6 |
| DRF-172 | B38 name in O: other kinds | a draft question item named `member_verified`; a helper named `days_between`; a subtype named `premium_member` (three drafts) | each is dropped from the returned draft; warning `name_in_o` with part `question_item:member_verified`, `helper_item:days_between`, `subtype:premium_member` | F7.6 |
| DRF-173 | B38 rules still use O's copy | a draft with the dropped duplicate `fines_within_limit` and a rule `r1` (action `pay_fine`, condition `fines_within_limit`); `apply_draft` | rule applied; condition unchanged; O still holds its own `fines_within_limit` with `expr == "pay_fine__amount < 50"`; no `DraftError` | F7.6 |
| DRF-174 | B38 type name as item name | a code item named `loan` (a type of O) | dropped with warning `name_in_o` | F7.6 |
| DRF-175 | B39 duplicate: first kept | two code items named `dup` (exprs `loan__renewals < 2` first, `loan__renewals < 5` second) | returned list has one `dup` with expr `loan__renewals < 2`; one warning `name_duplicate`, part `code_item:dup` | F7.7 |
| DRF-176 | B39 order of kinds | a code item `dup` and a helper `dup` | helper dropped; code item kept; warning `name_duplicate` | F7.7 |
| DRF-177 | B39 order: question vs helper vs subtype | question `dup` and helper `dup` and subtype `dup` | question kept; helper and subtype dropped; two `name_duplicate` warnings | F7.7 |
| DRF-178 | B38 before B39 | `D_OK` plus a code item `fines_within_limit` and a helper `fines_within_limit` (both copies of an O name) | both copies dropped; warnings have kind `name_in_o` for them; no `name_duplicate` warning | F7.6, F7.7 |
| DRF-179 | B40 bad speaker | `speaker='customer'`; `normalize_draft` | returned item `speaker == "user"`; one warning `bad_speaker`, part `question_item:member_agreed` | F7.3, F6.87 |
| DRF-180 | B40 good speakers untouched | `agent`; `either`; `user` | no warning; unchanged | F7.3 |
| DRF-181 | B40 missing speaker | question with `speaker=None` | becomes `user`, warning `bad_speaker` | F7.3 |
| DRF-182 | B41 bad on_unclear | `on_unclear='maybe'` | becomes `block`; one warning `bad_on_unclear` | F7.4 |
| DRF-183 | B41 missing or null: silent | `on_unclear=None`; and the key deleted before `from_dict` | `block`; no warning | F7.5, F4.42 |
| DRF-184 | B41 allow stays | `on_unclear='allow'` | unchanged; no warning | F7.4 |
| DRF-185 | B42 derived_from replaced | `code_items[0].derived_from=['loan__is_overdue']`, expr `loan__renewals < 2` | returned `derived_from == ['loan__renewals']`; one warning `derived_from_replaced`, part `code_item:under_limit` | F4.35, F4.152, C4.1 |
| DRF-186 | B42 same set, other order | expr `loan__renewals < 2 and loan__is_overdue`, with `derived_from=['loan__renewals','loan__is_overdue']` (not sorted) | returned list is sorted (`['loan__is_overdue','loan__renewals']`); no warning (equal as a set) | A2-X12, F4.35 |
| DRF-187 | B42 missing items added | `derived_from=[]`, expr `loan__renewals < 2` | `['loan__renewals']`, warning | F4.35 |
| DRF-188 | B42 helper call and args not names | expr `days_between(args['x'], 1) > 2` with `derived_from=[]` | returned `derived_from == []`; no warning | F4.57, F4.35 |
| DRF-189 | B42 unparseable expr kept | expr `loan__renewals <` with `derived_from=['loan__is_overdue']` | `derived_from` unchanged; no `derived_from_replaced` warning; no exception | F4.35 |
| DRF-190 | B42 broken code item untouched | code item with `broken=True`, `broken_reason='bad'`, expr `loan__renewals < 2`, `derived_from=['loan__is_overdue']` | `derived_from` unchanged; no warning | F4.35 |
| DRF-191 | B42 subtype name counts | expr `premium_member` with `derived_from=[]` | `['premium_member']`, warning | F4.35 |
| DRF-192 | B43 second_wording logged for good items only | broken question item (broken True, reason 'x') with `second` equal to its render | no `second_wording` warning for it | C4.2 |
| DRF-193 | B35 order of fix-ups | `D_OK` with `no_rule_reason='x'`; plus code item `fines_within_limit` (O name); plus two helpers named `dup2` (valid, S8); question `speaker='customer'`, `on_unclear='maybe'`, `second=render_question(Q_OK)+' More.'`; code item `derived_from=['loan__is_overdue']` | the list of warning kinds is exactly `reason_with_rules, name_in_o, name_duplicate, bad_speaker, bad_on_unclear, derived_from_replaced, second_wording` in that order | A2-X11, F7.3 |
| DRF-194 | DraftWarning.to_dict | `DraftWarning("C2","question_item:member_agreed","bad_speaker","speaker 'customer' replaced by 'user'").to_dict()` | `{"stage":"stage1","chunk":"C2","part":"question_item:member_agreed","kind":"bad_speaker","detail":"speaker 'customer' replaced by 'user'"}`; key order `stage chunk part kind detail` | C7.5 |
| DRF-195 | DraftWarning chunk None | `DraftWarning(None,"top","reason_with_rules","x").to_dict()["chunk"]` | `None` | C7.5 |
| DRF-196 | B37(1) chunk_id missing | `apply_draft(from_dict(D_OK), O, R_BASE, chunk_id=None)`; and `chunk_id=""` | each raises `DraftError` | F4.51 |
| DRF-197 | B37 returns Applied | `apply_draft(from_dict(D_OK), O, R_BASE, "C2")` | an `Applied` with `.o`, `.rules`, `.warnings`; `warnings == []`; no `.events` attribute | F4.51, S28 |
| DRF-198 | B44 rule ids | same call | `[r.id for r in applied.rules] == ["C1.r1","C1.r2","C1.r3","C2.r1","C2.r2"]`; all items are `Rule`; `applied.rules[3].chunk == "C2"` | F4.24, F4.51 |
| DRF-199 | B44 exception_of rewrite | same call | `applied.rules[4].exception_of == "C2.r1"` and `.exception_subtype == "gold_member"` | F4.24, F4.61 |
| DRF-200 | B44 global exception_of stays | `D_OK[rules[1].exception_of='C1.r1']` (action `renew_loan`; C1.r1 is not an exception) | `applied.rules[4].exception_of == "C1.r1"` | F4.24 |
| DRF-201 | B44 other rule fields | same call | `applied.rules[3]` equals `Rule(id="C2.r1", chunk="C2", action="renew_loan", condition="under_limit AND member_agreed", sentences=["S5"], description=None, exception_of=None, exception_subtype=None)`; `applied.rules[4].description == "Gold members have no limit."` | F4.51 |
| DRF-202 | B44 existing rules kept | same call | `applied.rules[:3] == R_BASE` objects equal | F4.51 |
| DRF-203 | B45 O record counts | same call | `len(applied.o.items) == len(O.items) + 3` (1 code, 1 non_code, 1 helper); `len(applied.o.subtypes) == len(O.subtypes) + 1` | F4.61 |
| DRF-204 | B45 item order | same call | the three new items are the last three of `applied.o.items`, in order `under_limit` (code), `member_agreed` (non_code), `days_over` (helper) | F4.48 |
| DRF-205 | B45 provenance and sentences | same call | each new record has `provenance == "added"`; sentences `["S5"]`, `["S7"]`, `["S8"]`; the new subtype `gold_member` has `provenance "added"`, `sentences ["S6"]` | F4.50 |
| DRF-206 | B45 about only when set | `D_OK[code_items[0].about='Limit text.']`; `applied.o.to_dict()` | the code item has key `about == "Limit text."`; the other new items have no `about` key | F4.50 |
| DRF-207 | B47 code item record | record `under_limit` of `applied.o.to_dict()["items"]` (DRF-197 call) | `kind "code"`, `expr "loan__renewals < 2"`, `value_type "boolean"`, `derived_from ["loan__renewals"]`, `sentences ["S5"]`, `provenance "added"` | F4.32 |
| DRF-208 | B48 question record | record `member_agreed` of `applied.o.to_dict()["items"]` | `kind "non_code"`; `question == render_question(Q_OK)`; `second "Agree to the date?"`; `quote_from "user"`; `key_args ["renew_loan__new_due_date"]`; `skip None`; `skip_value None`; `on_unclear "block"`; `derived_from []`; `sentences ["S7"]` | F4.48 |
| DRF-209 | B48 skip -> derived_from | `Q_OK[skip='member_verified'][skip_value=False]` | record `skip "member_verified"`, `skip_value False`, `derived_from ["member_verified"]` | F4.152 |
| DRF-210 | B48 derived_from sorted, key args not in it | `skip='member_verified and fines_within_limit'` (expression language, lower-case `and`), `skip_value=False`, `key_args=['renew_loan__new_due_date']` | `derived_from == ["fines_within_limit","member_verified"]`; the key arg is not in it | F4.152, F4.48 |
| DRF-211 | B48 quote_from from speaker | `speaker='either'` and `'agent'` | record `quote_from` is `either` / `agent` | F4.48 |
| DRF-212 | B49 helper record | record `days_over` of `applied.o.to_dict()["items"]` | `kind "helper"`, `params ["a","b"]`, `docstring "Days from a to b."`, `python "def days_over(a, b):\n    return b - a"`, `derived_from []`, `sentences ["S8"]` | F4.50 |
| DRF-213 | B49 helper usable later | `apply_draft` of a second draft, chunk id `C3`, with code item `late_days` (expr `days_over(1, 2) > 0`, `value_type` boolean, `derived_from` `[]`, sentences `["S9"]`), applied to `.o` of DRF-197 | no `DraftError` | F4.50 |
| DRF-214 | B49 wrong arg count refused | code item expr `days_over(1) > 0` applied to the O of DRF-197 | `DraftError` (the content check refuses the call) | F4.50 |
| DRF-215 | B50 subtype record | record `gold_member` of `applied.o.to_dict()["subtypes"]` | `parent "member"`, `test == {"expr": "member__role == 'gold'"}`, `provenance "added"`, `sentences ["S6"]` | F4.44 |
| DRF-216 | B50 subtype with test_item | `test_expr=None`, `test_item='member_agreed'` | `test == {"item": "member_agreed"}` | F4.44 |
| DRF-217 | B37(2)(3) problem -> DraftError | `apply_draft(from_dict(D_OK[rules[0].action='nope']), O, R_BASE, "C2")` | raises `DraftError`; `.problems` contains `("rule:r1","action_unknown")` | F4.51 |
| DRF-218 | B37 all problems carried | a draft with `action_unknown` on `r1` and `name_bad` on the helper | one `DraftError` whose `.problems` has both | F4.51 |
| DRF-219 | B37(3) top no_rule_reason ignored | `from_dict(D_NONE[no_rule_reason=None])`; `apply_draft(..., "C2")` | no error; `applied.rules == R_BASE` as Rule objects; `applied.o.to_dict() == O.to_dict()` | A2-X5 |
| DRF-220 | B37(3) emptied draft applies | a draft with `rules: []`, `no_rule_reason: null` and one valid code item | applies; O gains the item; rules unchanged | A2-X5 |
| DRF-221 | B37(3) sentence check skipped | `D_OK[rules[0].sentences=['S99']]` with `apply_draft` | applies without `DraftError` (apply uses `chunk=None`) | F4.51 |
| DRF-222 | B37(3) global id check uses rules | draft with rule id `r1` applied with chunk id `C1` against `R_BASE` | `DraftError`, problems contain `global_id_taken` | F4.24 |
| DRF-223 | B37(4) content problem from O | `D_OK[code_items[0].expr='nosuchfn(1)'][code_items[0].derived_from=[]]` | `DraftError`; `.problems` is non-empty | F4.51 |
| DRF-224 | B37(4) bad derived_from fixed first | `D_OK[code_items[0].derived_from=['loan__is_overdue']]` | no error; stored `derived_from == ["loan__renewals"]`; `applied.warnings` has one `derived_from_replaced` | F4.35 |
| DRF-225 | B37 base problems ignored | O with an extra added code item `legacy` (expr `loan__renewals < 2`, `derived_from []`, a base content problem); `apply_draft(from_dict(D_OK), that_o, ...)` | no `DraftError` (the base problem is not new) | F4.51 |
| DRF-226 | B37 normalize warnings returned | `D_OK[question_items[0].speaker='customer']` | `applied.warnings` has exactly one, kind `bad_speaker`, `chunk == "C2"` | C7.5 |
| DRF-227 | B37 drops by name_in_o applied | draft with a code item named `fines_within_limit` (dup of O) and a good rule | no error; `applied.o` has one `fines_within_limit`; warnings has `name_in_o` | F7.6 |
| DRF-228 | B37 name_duplicate applied | two code items `dup` | no error; one `dup` in the O; warning `name_duplicate` | F7.7 |
| DRF-229 | B46 broken question stub | `D_OK[question_items[0]={name:'member_agreed', sentences:['S7'], broken:True, broken_reason:'bad second'}]` via `merge(from_dict(that), O, R_BASE, "C2")` | no exception; `applied.o.item("member_agreed")` is a `non_code` with `broken True` and `broken_reason "bad second"`; `provenance "added"`; `sentences ["S7"]` | F4.66, F7.9 |
| DRF-230 | B46 broken code stub | code item `{name:'under_limit', expr:None, value_type:None, derived_from:[], sentences:['S5'], broken:True, broken_reason:'x'}` | O record kind `code`, `broken True`, `broken_reason "x"`, `expr None` | F7.9 |
| DRF-231 | B46 broken subtype stub | subtype `{name:'gold_member', parent:'member', test_expr:None, test_item:None, sentences:['S6'], broken:True, broken_reason:'x'}` | O subtype `broken True`, `broken_reason "x"`; `test` is missing or null | F7.9 |
| DRF-232 | B46 wrong-type content key becomes null | broken question item with `key_args='oops'`, `skip=7`, `second=['x']` | the O record has `key_args None`, `skip None`, `second None` | A2-X14 |
| DRF-233 | B46 apply skips content checks | `apply_draft` of the DRF-230 draft with a rule using `under_limit` | no `DraftError` (no `value_type_bad`, no `field_missing`, no `second_empty`) | S22, S30 |
| DRF-234 | B46 broken rule condition atoms | rule condition `under_limit` where `under_limit` is a broken code item of this draft | no `atom_not_boolean` raised from `apply_draft` | S22 |
| DRF-235 | B46 broken item still faces name checks | broken code item named `renew_loan` | `DraftError` with `name_tool` | S30, B14 |
| DRF-236 | B46 broken with empty reason | `broken=True`, `broken_reason=''` on a code item with `expr='nosuchfn(1)'` | treated as not broken: `DraftError` for the content problem | F4.66 |
| DRF-237 | B46 broken key on helper ignored | `merge` of `D_OK` with `helper_items[0]` carrying `broken=True, broken_reason='x'` | no exception; the O helper record keeps `python` and `params` as given (not a stub) | F7.9 |
| DRF-238 | B46 broken key on rule ignored | `merge` of `D_OK` with `rules[0]` carrying `broken=True, broken_reason='x'` | `applied.rules[3]` is a `Rule` equal to the DRF-201 `C2.r1` | F7.9 |
| DRF-239 | B51 inputs unchanged on success | deep copies of `O.to_dict()`, `[r.to_dict() for r in R_BASE]`, `draft.to_dict()` before; `apply_draft` | all three equal their copies after | F4.51 |
| DRF-240 | B51 inputs unchanged on raise | same with a draft that raises (`action_unknown`) | all three equal their copies after the `DraftError` | F4.51 |
| DRF-241 | B51 result is new objects | after DRF-197 | `applied.o is not O`; `applied.rules is not R_BASE`; mutating `applied.rules` leaves `R_BASE` length 3 | F4.51 |
| DRF-242 | B52 library example | `apply_draft(from_dict(D_LIB), ontology.from_dict(O_LIBX), [], "C2")` | rule ids `C2.r1`..`C2.r6` in order; `C2.r5.exception_of == "C2.r1"`, `exception_subtype == "staff_member"`; O gains 4 `code`, 1 `non_code`, 1 `helper` item and 1 subtype | F4.61 |
| DRF-243 | B54 merge: no checks | `merge(from_dict(D_OK[rules[0].action='nope'][rules[0].condition='a IMPLIES b']), O, R_BASE, "C2")` | no exception; `applied.rules[3].action == "nope"`, `condition == "a IMPLIES b"` | S30 |
| DRF-244 | B54 merge: rules in draft order | `merge(from_dict(D_OK), O, R_BASE, "C2")` | rule ids `C1.r1 C1.r2 C1.r3 C2.r1 C2.r2`; `applied.warnings == []` | F4.51 |
| DRF-245 | B54 merge: grown O loads | `ontology.from_dict(merge(...).o.to_dict())` | no `OntologyFormatError` | S14 |
| DRF-246 | B54 merge: no normalize | `from_dict(D_OK[question_items[0].on_unclear=None])` merged | the O record's `on_unclear` is `"block"` or `None` (either); no warning in `applied.warnings` | S30 |
| DRF-247 | REMOVED: O top-key order is ontology's behavior, not draft's | | | |
| DRF-248 | B54 merge: inputs unchanged | deep copies compare as DRF-239 | unchanged | F4.51 |
| DRF-249 | B55 cleared skip written as given | `merge` of `Q_OK[skip=None][skip_value=True]` | O record `skip None`, `skip_value True` | S10 |
| DRF-250 | B55 cleared skip applies | `apply_draft` of that draft | no `DraftError`; record as in DRF-249 | S10, A2-X8 |
| DRF-251 | B55 no cleared_skip_value key | `"cleared_skip_value" in schema()` text | `"cleared_skip_value" not in json.dumps(schema())` | S10 |
| DRF-252 | B56 structural True | problems for: `name_bad`, `name_tool`, `name_reserved`, `parent_unknown`, `sentences_empty`, `sentence_format`, `id_bad`, `id_duplicate`, `global_id_taken` (cases DRF-55, 57, 59, 154, 49, 51, 68, 70, 71) | every one has `structural is True` | S30 |
| DRF-253 | B56 structural False | problems for: `sentence_unknown`, `name_in_o`, `name_duplicate`, `action_unknown`, `condition_parse`, `atom_unknown`, `atom_not_boolean`, `exception_pair`, `exception_parent_missing`, `speaker_bad`, `second_empty`, `test_count`, `docstring_empty`, `helper_static`, `field_missing`, `value_type_bad`, `shape` | every one has `structural is False` | A2-X6, S30 |
| DRF-254 | B9 never raises | `validate_draft(x, O, CH2, R_BASE)` for `x` = a draft with `rules=[{}]`, `question_items=[{}]`, `code_items=[{}]`, `subtypes=[{}]`, `helper_items=[{}]` | returns a list, no exception; every problem has `part` set | F4.52 |
| DRF-255 | B3/B9 part id fallback | `D_OK[-code_items[0].name]` (no usable name) | the part is `"code_items[0]"` | F4.52 |
| DRF-256 | part id fallback for rule | `D_OK[-rules[0].id]` | part `"rules[0]"` | F4.52 |
| DRF-257 | B9 problems are DraftProblem | any result | each item is a `DraftProblem` with non-empty `part`, `kind`, `detail` | F4.52 |
| DRF-258 | B53 reuse | a rule whose condition is `fines_within_limit` (an O code item) in a draft with no new items | `validate_draft` clean (rule on `pay_fine`) | F4.62 |
| DRF-259 | B34 library drafts validate clean | `validate_draft(D_LIB, O, CH_LIB, [])` and `validate_draft(D_LIB_NONE, O, CH_LIB, [])` with `O = ontology.from_dict(O_LIBX)`; also `rules=None` | each `[]` | F4.15, F4.61 |
| DRF-260 | B2 from_dict does not mutate | `from_dict(d)` on `d = D_OK` copy | `d` equals its copy after | F4.21 |
| DRF-261 | B2 part dicts are copies | mutate `from_dict(d).rules[0]["action"]` | `d` is unchanged | F4.21 |
| DRF-262 | B16 same local id as O rule is fine across chunks | `D_OK` applied with chunk id `C2` while R_BASE has `C1.r1` | no `global_id_taken` | F4.24 |
| DRF-263 | B16 global id taken by an earlier apply | apply `D_OK` as `C2` to get `applied`; apply `D_OK` again as `C2` to `applied.o` and `applied.rules` | `DraftError` with `global_id_taken` (also `name_in_o` is a warning-fix, not an error) | F4.24 |
| DRF-264 | B29 multiple faults in one item | `speaker='x'`, `ask='no mark'`, `yes_forms=[]` | all three of `speaker_bad`, `ask_no_question_mark`, `list_empty` appear for the item | F4.37, F4.38, F4.39 |
| DRF-265 | B13 sentences on every rule in the exception pair | `D_OK[rules[1].sentences=[]]` | `sentences_empty` on `rule:r2` only | F4.46 |
| DRF-266 | merge never raises on an accepted draft | `merge(from_dict({"rules": [{"id": 5, "action": ["x"], "condition": None, "sentences": "S5"}]}), O, R_BASE, "C2")` (the DRF-14 draft) | no exception; returns an `Applied` | S30 |
| DRF-267 | DraftFormatError is a DraftError | the error of DRF-16 | `isinstance(e, DraftError)`; every item of `e.problems` is a `DraftProblem` | F4.54 |
| DRF-268 | B45 subtypes appended | DRF-197 call; `[t["name"] for t in applied.o.to_dict()["subtypes"]]` | `["premium_member", "gold_member"]` | F4.48 |
| DRF-269 | B37(1) checked before anything | `apply_draft(from_dict(D_OK[rules[0].action='nope']), O, R_BASE, chunk_id="")` | raises `DraftError` (missing chunk id or the action problem; either is fine) | F4.51 |

## Not yet covered

- `atom_case` (B19): unreachable, see Questions. No case.
- `derived_from` of a code item that reads another code item of the same draft (B42): not fixed, see Questions. No case.

## Questions

- Q1: B19 `atom_case` cannot happen. Formula B26/B29: an atom must match `^[a-z][a-z0-9_]*$`, and any upper-case word or bad atom is `bad_token`, so `parse_condition` fails first and draft reports `condition_parse` (B18). Amendment request: drop `atom_case` from B19, or say "an upper-case atom is reported as `condition_parse`". Changes nothing the guard blocks or allows; no cost or run-shape change. (blocks: none; no case written)
- Q2: B42 says `derived_from` is "restricted to O items and subtypes", but A2-X13 makes the scope base O plus this draft's parts. A code item whose expr reads another code item of the same draft (or a draft subtype): is that name in `derived_from`? Recommend yes (scope = merged O, so the draft's items are O items after merge; ontology B56 content check compares against names_used on the grown O and would flag the drop). Same question for B48 `skip` naming a draft question. Affects Stage 2 fact order only; not guard blocks, cost or run shape. (blocks: none; no case written)
- Q3: `merge` and `derived_from`: B47 says "derived_from (B42)". Is it recomputed in `merge`, or copied from the (already normalized) draft? Recommend: copied; `normalize_draft` owns B42. Cases only use a correct list, so both pass. (blocks: none)
- Q4: B37(4) mapping `OProblem` -> `DraftProblem` (part, kind, structural) is not fixed. DRF-223, DRF-214 assert only `DraftError` with non-empty problems. Recommend part = `code_item:<record>` etc. by record kind, kind = `OProblem.code`, structural False. Matters to `draft_checks` (what it stubs). (blocks: none now)
- Q5: B46: O `question` value of a broken question stub with no `ask`. Recommend null. Not asserted (DRF-229). (blocks: none)
- Q6: B14: which copy carries `name_duplicate` in raw `validate_draft`. DRF-62 accepts either. Recommend the later copy (matches B39 "first kept"). (blocks: none)
- Q7: B9: a `null` in a required key (e.g. `condition: null`): `field_missing` or `shape`? No case. (blocks: none)
- Q8: B10: whitespace-only `no_rule_reason`: empty or not? No case. Decides whether such a chunk is lost. (blocks: none)

## Trace

F4.15 -> DRF-39, DRF-42, DRF-44, DRF-48, DRF-259
F4.17 -> DRF-1, DRF-2, DRF-5
F4.18 -> DRF-42, DRF-43, DRF-45, DRF-46, DRF-47
F4.19 -> DRF-17, DRF-20, DRF-21
F4.20 -> DRF-22, DRF-23, DRF-24
F4.21 -> DRF-6, DRF-7, DRF-8, DRF-9, DRF-10, DRF-11, DRF-12, DRF-13, DRF-260, DRF-261
F4.22 -> DRF-66, DRF-67
F4.23 -> DRF-68, DRF-69, DRF-70
F4.24 -> DRF-71, DRF-72, DRF-73, DRF-198, DRF-199, DRF-200, DRF-222, DRF-262, DRF-263
F4.25 -> DRF-74, DRF-75, DRF-76, DRF-77
F4.26 -> DRF-94, DRF-95
F4.29 -> DRF-79, DRF-82
F4.30 -> DRF-84, DRF-86, DRF-90, DRF-91
F4.31 -> DRF-92, DRF-93
F4.32 -> DRF-112, DRF-113, DRF-114, DRF-115, DRF-207
F4.33 -> DRF-85, DRF-91, DRF-87, DRF-88, DRF-89
F4.34 -> DRF-55, DRF-56, DRF-57, DRF-60, DRF-61
F4.35 -> DRF-185, DRF-186, DRF-187, DRF-188, DRF-189, DRF-190, DRF-191, DRF-224
F4.36 -> DRF-12, DRF-23, DRF-116, DRF-117
F4.37 -> DRF-118, DRF-119, DRF-132, DRF-264
F4.38 -> DRF-120, DRF-121, DRF-264
F4.39 -> DRF-122, DRF-264
F4.40 -> DRF-123
F4.41 -> DRF-124, DRF-125, DRF-126, DRF-127, DRF-128, DRF-129
F4.42 -> DRF-130, DRF-131, DRF-183
F4.43 -> DRF-136, DRF-138
F4.44 -> DRF-152, DRF-153, DRF-154, DRF-155, DRF-156, DRF-157, DRF-215, DRF-216
F4.45 -> DRF-158, DRF-159, DRF-160, DRF-162, DRF-163
F4.46 -> DRF-49, DRF-50, DRF-51, DRF-265
F4.47 -> DRF-57, DRF-58, DRF-62, DRF-63, DRF-64, DRF-65
F4.48 -> DRF-204, DRF-268, DRF-208, DRF-210, DRF-211
F4.49 -> DRF-144, DRF-145, DRF-146, DRF-148, DRF-149, DRF-150
F4.50 -> DRF-205, DRF-206, DRF-212, DRF-213, DRF-214
F4.51 -> DRF-196, DRF-269, DRF-197, DRF-198, DRF-201, DRF-202, DRF-217, DRF-218, DRF-221, DRF-223, DRF-225, DRF-239, DRF-240, DRF-241, DRF-244, DRF-248
F4.52 -> DRF-31, DRF-32, DRF-33, DRF-34, DRF-35, DRF-36, DRF-37, DRF-254, DRF-255, DRF-256, DRF-257
F4.53 -> DRF-25, DRF-26, DRF-29, DRF-30
F4.54 -> DRF-14, DRF-267, DRF-15, DRF-16, DRF-18, DRF-19, DRF-31, DRF-37
F4.55 -> DRF-26, DRF-27, DRF-28
F4.61 -> DRF-38, DRF-199, DRF-203, DRF-242, DRF-259
F4.102 -> DRF-95, DRF-96, DRF-97, DRF-98, DRF-99, DRF-103
F4.103 -> DRF-100, DRF-101, DRF-102, DRF-104, DRF-105, DRF-106, DRF-107, DRF-108, DRF-109, DRF-110
F4.104 -> DRF-111
F7.1 -> DRF-139, DRF-140, DRF-143
F7.2 -> DRF-136
F7.3 -> DRF-167, DRF-179, DRF-180, DRF-181, DRF-193
F7.4 -> DRF-182, DRF-184
F7.5 -> DRF-183
F7.6 -> DRF-171, DRF-172, DRF-173, DRF-174, DRF-178, DRF-227
F7.7 -> DRF-175, DRF-176, DRF-177, DRF-178, DRF-228
F6.87 -> DRF-179
F2.12 -> DRF-51
F2.15 -> DRF-2, DRF-3, DRF-4
F4.56, F4.57, F4.58, F4.59, F4.60 -> F4.57 used in DRF-188 only; others none: context only (airline example data for formula and draft_checks)
A2 -> DRF-132, DRF-133, DRF-134, DRF-135 (extra id cited by the contract)
A2-X11 -> DRF-193 (extra id cited by the contract)
A2-X12 -> DRF-186 (extra id cited by the contract)
A2-X14 -> DRF-232 (extra id cited by the contract)
A2-X5 -> DRF-219, DRF-220 (extra id cited by the contract)
A2-X6 -> DRF-253 (extra id cited by the contract)
A2-X8 -> DRF-250 (extra id cited by the contract)
B14 -> DRF-235 (extra id cited by the contract)
C3.1 -> DRF-59 (extra id cited by the contract)
C4.1 -> DRF-185 (extra id cited by the contract)
C4.2 -> DRF-139, DRF-141, DRF-142, DRF-192 (extra id cited by the contract)
C7.5 -> DRF-165, DRF-166, DRF-168, DRF-169, DRF-170, DRF-194, DRF-195, DRF-226 (extra id cited by the contract)
F4.109 -> DRF-160, DRF-161 (extra id cited by the contract)
F4.152 -> DRF-185, DRF-209, DRF-210 (extra id cited by the contract)
F4.27 -> DRF-80, DRF-81, DRF-82 (extra id cited by the contract)
F4.28 -> DRF-78, DRF-83 (extra id cited by the contract)
F4.62 -> DRF-258 (extra id cited by the contract)
F4.66 -> DRF-229, DRF-236 (extra id cited by the contract)
F7.9 -> DRF-229, DRF-230, DRF-231, DRF-237, DRF-238 (extra id cited by the contract)
G4.10 -> DRF-59 (extra id cited by the contract)
G4.15 -> DRF-66 (extra id cited by the contract)
G4.2 -> DRF-147 (extra id cited by the contract)
G4.7 -> DRF-15, DRF-16, DRF-19 (extra id cited by the contract)
G4.8 -> DRF-52, DRF-53, DRF-54 (extra id cited by the contract)
S10 -> DRF-249, DRF-250, DRF-251 (extra id cited by the contract)
S14 -> DRF-245 (extra id cited by the contract)
S22 -> DRF-233, DRF-234 (extra id cited by the contract)
S28 -> DRF-197 (extra id cited by the contract)
S30 -> DRF-40, DRF-266, DRF-41, DRF-164, DRF-233, DRF-235, DRF-243, DRF-246, DRF-252, DRF-253 (extra id cited by the contract)
U10 -> DRF-136, DRF-137 (extra id cited by the contract)
X.6 -> DRF-134, DRF-135 (extra id cited by the contract)

## Review (Opus)

Counts: fixed 21, added 4 (DRF-266..269), removed 2 (DRF-151, DRF-247). Fixtures added: library example (read from specs at test time), record lookup notation.
- DRF-40: match structural by kind, not list order.
- DRF-41: exact fixture for the rule-9 / merge-like rules.
- DRF-65: exact draft (rename r1 and its exception link).
- DRF-68: "no other problem" removed; `exception_of` follows the id.
- DRF-71: exact chunk `CH1`; both `C1.r1` and `C1.r2` are taken, so both rules get `global_id_taken`.
- DRF-72: ids moved off `r1`/`r2` so neither is taken.
- DRF-91: a helper is an O item, so the problem may be `atom_unknown` or `atom_not_boolean`.
- DRF-147: definition line text only "contains"; line format beyond B31 not fixed.
- DRF-151: removed (missing keys in a Mapping are not fixed).
- DRF-160: detail text assertion dropped (helpers codes are in the text, but draft's detail is not fixed).
- DRF-164: exact draft; expected exactly `[]`.
- DRF-178: rewritten so B38 vs B39 order is actually tested.
- DRF-193: exact triggers for all seven kinds; exact order.
- DRF-207, 208, 212, 215: read records from `o.to_dict()`, not an assumed record `.to_dict()`.
- DRF-210: `skip` is an expression; `AND` -> `and`.
- DRF-237, 238: through `merge`, no claim on a `broken` key on helpers.
- DRF-242, 259: real library fixtures from `specs/draft_format.md` replace the stand-ins.
- DRF-247: removed (ontology key order).
- DRF-266..269: merge never raises; DraftFormatError subclass; subtype order; empty chunk id.
Open gaps: Q1 (`atom_case` unreachable, amendment request), Q2 (same-draft names in `derived_from`), Q4 (OProblem mapping). Risk: `o-library` tools lack `kind` and top `about`; if `ontology.from_dict` refuses that, DRF-242/259 fail for an ontology/spec reason, not a draft one.

Writer slices (cut at fixture seams):
- W1: DRF-1..DRF-91 (from_dict, schema, strip, shape, top, sentences, names, rule ids, action, condition, atoms). Fixtures O_LIB, R_BASE, CH2, CH1, D_OK, D_NONE.
- W2: DRF-92..DRF-180 (exceptions, items, questions, render, subtypes, helpers, not-checked list, normalize B35-B39). 89 ids.
- W3: DRF-181..DRF-269 (B40-B43 fix-ups, warnings, apply, merge, stubs, records, library example, structural lists, extras). 89 ids, 2 removed.

## Session C additions (tests in `test_draft_sc_ar.py`)
| id | rule | input | expected | fact |
|---|---|---|---|---|
| DRF-sc-T6 | B19, B18 | rule condition `Is_member` | a `condition_parse` problem on `rule:r1`; no `atom_case` kind | S30 |
| DRF-sc-T7a | Errors (merge) | `merge` on a draft whose subtype `parent` is a list | raises `ontology.OntologyFormatError` | S30 |
| DRF-sc-T7b | Errors (merge), B37 | `apply_draft` on the same draft | raises `DraftError` | S30 |
