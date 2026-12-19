# draft_checks

Takes one Stage 1 draft (already shape-valid) and runs the check rounds on it: field rules, O merge, field check, args per rule, skips. Each round stubs or drops the failed parts. Rounds repeat until nothing changes.
Files under `predicate_correctness/v5/`: `draft_checks/__init__.py` (rounds, fates, `Outcome`), `draft_checks/field_check.py` (typed field reads).

## Interface

```python
# draft_checks/__init__.py
PartKind = Literal["rule", "code", "question", "subtype", "helper"]

@dataclass(frozen=True)
class PartRef:            # rule: the LOCAL rule id of the draft; others: the item/subtype/helper name
    kind: PartKind
    name: str

@dataclass(frozen=True)
class StubRecord:         # one part turned into a stub
    part: PartRef
    reason: str           # "<code>: <detail>", code from the stub-reason table (B11)

@dataclass(frozen=True)
class DropRecord:         # one part removed from the draft
    part: PartRef
    reason: str           # from the drop-reason table (B10)
    global_id: str | None # rules only: "<chunk_id>.<local id>"
    action: str | None    # rules: the action; other parts: None [A2-X25]
    sentences: list[str]  # rules: the cited sentences; other parts: [] [A2-X25]
    problems: list[str]   # rules: the fault texts; other parts: [] [A2-X25]

@dataclass(frozen=True)
class ClearedSkip:        # a bad skip that was cleared (B40)
    item: str
    skip_value: bool

@dataclass(frozen=True)
class CheckWarning:       # one line for warnings.jsonl (B46)
    kind: str             # derived_from_replaced | name_in_o | name_duplicate | bad_speaker | bad_on_unclear | unchecked_read | skip_cleared | part_stubbed | part_dropped
    part: str             # part name or global rule id
    detail: str
    def to_dict(self, chunk: str) -> dict: """{"stage": "stage1", "chunk", "part", "kind", "detail"} [S38]"""

@dataclass
class Outcome:
    draft: dict                      # the fixed draft: stubs carry broken keys, dropped parts removed
    applied: Applied | None          # draft.apply_draft(outcome.draft, o, rules, chunk_id); None when lost
    stubs: list[StubRecord]
    dropped: list[DropRecord]
    cleared_skips: list[ClearedSkip]
    warnings: list[CheckWarning]     # also the warnings of the pre-round normalize_draft call (same kind, part, detail) [A2-X24]
    unchecked_reads: int             # field-check sites logged as unchecked, after the last round
    rules_reaching_stub: list[str]   # global ids of kept rules whose closure reaches a stub
    rounds: int
    lost: str | None                 # chunk-level fault text, else None (B2)

def check_and_fix(raw: dict, o: O, rules: list[Rule], chunk: Chunk) -> Outcome:
    """[S29] `raw` is the parsed model JSON object. Runs draft.strip_runner_keys, draft.from_dict (DraftFormatError -> Outcome.lost), draft.normalize_draft, then the check rounds to a fixpoint; stub or drop failed parts; never mutate inputs. `rules` are Rule objects (S27)."""

class DraftCheckError(Exception):
    """Internal error: round cap hit, or the fixed draft failed to apply."""

# draft_checks/field_check.py
@dataclass(frozen=True)
class Unchecked:
    shape: Literal["helper_arg", "unknown_loop"]
    site: str                         # the source text of the site

@dataclass(frozen=True)
class FieldResult:
    problems: list[str]               # one text per bad read; [] when fine
    unchecked: list[Unchecked]        # the two logged shapes only (B28)

def field_check(expr: str, o: O, *, item_types: Mapping[str, RecType] | None = None) -> FieldResult:
    """Check every literal key read after db/db_all/shown/shown_all against O's field paths."""

def item_record_type(expr: str, o: O, *, item_types: Mapping[str, RecType] | None = None) -> RecType | None:
    """Type an expression that yields one record by walking it once; None when it does not."""
```

`RecType` = `(type_name: str, path: str)`: a record of `type_name` at field path `path` (`""` = the record itself).

## Behavior

Words used below: a **part** is a rule, code item, question item, subtype or helper of this draft. A **stub** is a part with runner keys `broken: true` and non-empty `broken_reason` (O_format "Broken records"). A **drop** removes the part from the draft. A part's **closure** is the names reached from it: for a rule its condition atoms and its exception subtype (none when the subtype is null; ar_rulings_part4 R2); then `derived_from`, `key_args`, skip names, subtype test items and parents.

### Rounds

| # | Rule | From |
|---|---|---|
| B1 | `check_and_fix` works on a deep copy. `draft`, `o` and `rules` are untouched. | F4.130 |
| B2 | [S29] `DraftFormatError` from `draft.from_dict` → `Outcome.lost` set to its text. The chunk is also lost when the raw draft (before round 1) has empty `rules` and empty `no_rule_reason`, or has a missing `chunk_id`. `Outcome.lost` is set to its text, `applied` None, nothing else run. A draft emptied by drops is not lost `[A2-X15]`. A field-rule problem that belongs to no part (not a part list, unknown top key) is the `DraftFormatError` case. The caller (`stage1`) marks the chunk lost. Which faults count here is decided by `draft`. [1e:4] Lost chunk: not JSON, parts not a list, unknown top key, or no rules with no reason. An empty or missing `second` stubs that one item. | F7.27, G4.7, U10 |
| B3 | One round = phase A then phase B. Phase A runs on the round-start state: (1) field rules (`draft.validate_draft`, rules 1–6 and 8 of the draft format), (2) O merge check, (3) field check, (4) skips, (5) the placeholder and `key_args` tests. Phase A collects every fault before any is applied `[A2-X16]` (test: one draft with two faults gives both in one round). Rounds 1 and up skip part `top` kind `no_rule_reason` `[A2-X15]`. All its faults are collected, then applied: stubs first, then drops of items, subtypes and helpers. Phase B runs on the state after phase A: rule faults, args per rule, binding, respond-names-stub. Its faults are applied as rule drops. | F4.130, F4.146 |
| B4 | Rounds repeat until one round changes nothing (no new stub, drop or cleared skip). The result does not depend on the order of the checks inside a phase. | F4.130, F4.146 |
| B5 | Cap = `3 × parts + 1` rounds `[A2-X18]`. Hitting it raises `DraftCheckError`. A part changes state at most three times (skip cleared, stub, dropped) `[A2-X18]`, so a correct run stops before the cap. `[ref G4.6]` | G4.6, G7.10 |
| B6 | After the fixpoint, `applied = draft.apply_draft(draft.from_dict(outcome.draft), o, rules, chunk.id)` `[A2-X17]`. A `DraftError` here raises `DraftCheckError` (a fixpoint draft must apply) `[S30]`. | F4.130 |
| B7 | The checks see the earlier chunks through `o` and `rules`. A later chunk may reuse an earlier item or helper with no new item. Reuse of a question whose `key_args` belong to another action than the rule's action drops the rule (B37), not the item. | F4.62 |

### Fates

| # | Rule | From |
|---|---|---|
| B8 | Code item, question item or subtype that fails a check → stub, with a reason from this table. | F4.66, F7.9, F0.5 |
| B9 | A stub counts toward the stub rate: every `StubRecord` is a distinct stubbed added part. A part that was stubbed and then dropped leaves `Outcome.stubs` `[A2-X19]`. | F7.8, F7.9 |
| B10 | Drop reasons are a fixed set. Rules: `broken rule`, `args read not on action`, `item of another action`, `respond rule names a stub`. Items, subtypes, helpers: `no usable name`, `broken helper`, `stub still broken in structure`. | G7.8 |
| B11 | Stub reason codes are a fixed set: `expression refused`, `field not in type`, `bad key_args`, `placeholder in question`, `bad skip`, `merge problem`, `cycle`, `draft field rule`, `unknown sentence id`. The text is `<code>: <detail>`. | G7.8 |
| B12 | A part with no usable name is dropped with no stub. Unusable = bad pattern, tool name, reserved word only `[A2-X20]`. Names already in O and duplicates are removed by `draft.normalize_draft` before the rounds (draft B38, B39). Rules that use them keep working `[A2-X20]`. Rules: a bad, duplicate or already-global local id. | F7.24 |
| B13 | A stub that fails a CONTENT check in a later round stays a stub. It is not stubbed again and not dropped. The rules that read it stay. Content checks on a stub are skipped (O_format: `validate` skips them), so this only arises from phase A checks that look at the stub's old text. | F7.26, C7.2 |
| B14 | A stub that still fails a STRUCTURE check (name, parent missing) is dropped with `stub still broken in structure`. A stub with reason `unknown sentence id` keeps its in-chunk ids and stays. It is dropped only when no in-chunk id is left `[A2-X21]`. When a part is stubbed, its `derived_from` is set to `[]` so the stub carries no dangling name. | F7.25, F7.31 |
| B15 | A stub whose fault outlives a round is never silently removed by a later "prune". The stub stays until B14 applies. The rule that needs it is not dropped by the same fault in a later round. | F7.31 |
| B16 | A helper that fails the static check (`helpers.check_helper`), has empty docstring, wrong `params`, or an unusable name is dropped and listed. It is never a stub. | F7.21, F7.22 |
| B17 | An item that calls a dropped helper: in the next round the formula check refuses the unknown function (B24), so the item becomes a stub. The rules reading it stay. Dropping the helper does not by itself add a rule drop. | F7.21, F7.32 |
| B18 | A rule that fails any rule check is dropped with `broken rule` and listed. A rule whose action is not an O tool, whose condition does not parse, or whose atom is not an O name of boolean type is broken. A stub counts as a boolean atom. | F7.19, F0.4, F2.25 |
| B19 | A rule that names a part that was dropped in this draft (B12, B16) is broken: the name no longer exists. | F7.19, F2.25 |
| B20 | A broken exception rule is dropped and listed. Its parent stays in force. An exception whose parent was dropped fails the link check and is dropped too. | F7.23 |
| B21 | A rule whose closure reaches a stub is kept. It is listed in `rules_reaching_stub`. It does not fail the build. | F7.15 |
| B22 | A rule on the `respond` action whose closure reaches a stub (made in this draft or already in O) is dropped with `respond rule names a stub`. Rule drops are listed in `dropped`. | F7.16 |
| B23 | Every name a rule uses must be in O or in the same draft. A rule with a name that is neither is broken (B18). A part with an expression naming something that does not exist is a stub (B8). | F0.4, F2.25 |

### Check 1: O after merge, and the formula

| # | Rule | From |
|---|---|---|
| B24 | [S20] The formula checker `formula.check_expr(expr, scope) -> list[Problem]` (never raises) runs on every code expression, every skip and every subtype `test_expr` of the draft. A refused expression is never evaluated. The item becomes a stub `expression refused`. A refused skip goes to B40. Every `check_expr`, `names_used` and field check here and in the rounds uses `Scope.from_o(merge(...).o)`: base O plus this draft's parts `[A2-X13]`. | F4.65, F4.66 |
| B25 | [S11, S22, S30] The draft is merged with `draft.merge` (unchecked) into a copy of O. `ontology.validate(content_check=formula.content_problems)` runs on base O and on the merged O. Only `OProblem`s the merge adds count (diff by `OProblem`; `.record`, `.field`, `.code` tell a skip problem from an expression problem). Each added problem is attributed to a record added by the draft and handled by that record's fate. Covers expressions, skip names, subtype parents, test items, `derived_from` names, reserved names. | F4.131, F7.9 |
| B26 | Before check 1, a code item's `derived_from` fix-up is done by `draft.normalize_draft` (draft B42) `[A2-X22]`. Same scope rule as B24 `[A2-X13]`. | F4.152, C4.1 |
| B27 | Cycles are searched on the merged graph. Edges: `names_used` of every non-stub code expression, skip and subtype test expression, plus stored `derived_from`, `subtype_of` parents and test items. A cycle through draft parts stubs every draft part on the cycle (`cycle`). Two items whose expressions name each other form a cycle. | F4.132 |
| B28 | A question item whose rendered question or `second` holds a `{placeholder}` is a stub `placeholder in question`. The pattern is `\{[A-Za-z_][A-Za-z0-9_.\[\]]*\}`. | F7.9 |
| B29 | A question item with bad `key_args` is a stub `bad key_args`. It is never defaulted to `[]`. Bad = more than 2, repeats, a name not a `call_arg`/`target_id` item, a name not in O, or items of more than one action. A bare argument name is resolved first by `draft.normalize_draft` (draft B43b) [AR-P4-R8]. Only a name that stays unresolved gets this stub. | F7.8, F6.65 |

### Check 2: field check

| # | Rule | From |
|---|---|---|
| B30 | A literal key read after `db(T, …)`, `db_all(T)`, `shown(T, …)`, `shown_all(T)` (`x['k']`, `x.get('k')`, index, nested) must continue a field path of type `T` in O. The read type walks the path: `x['k']` at path `p` is valid when `p.k` (or `k` at the root) is a field path or the prefix of one. | F4.133 |
| B31 | A loop variable over a typed list of records (`for r in db_all('t')`) keeps the type. A row inside a list display is checked. A code item that holds a row (its expression yields one record) is typed once by `item_record_type` and used by later expressions through `item_types`. [A2-X23] | F4.134, F4.135 |
| B32 | A map keyed by data (path `p` whose children sit under `p[]`): a literal key `k` that is not a field is a data key and passes (`dates['2024-05-01']` ok). The value then has path `p[]`. A literal key `k` on such a map that is a field of the elements (`p[].k`) is a problem (`db('flight', F)['dates'].get('status')` fails). | F4.136 |
| B33 | The field check runs on code expressions, skips and subtype `test_expr`. A failure on a code expression or a subtype test makes that part a stub `field not in type`. A failure on a skip goes to B40. Scope as in B24 `[A2-X13]`. | F4.133, F4.137 |
| B34 | Shapes not checked: (a) a record passed into a helper and (b) a loop over a list of unknown type are logged as `unchecked_read` (INFO) and counted. (c) Values read from `args`, (d) the inside of a free-form data field (a node with no child field paths), (e) helper bodies are not logged. Any other untypeable value is also unchecked and not logged. `unchecked_reads` = distinct logged sites (part, shape, site text) in the kept parts after the last round. | F4.138, F4.139 |
| B35 | No claim beyond "every field the check can type exists in O". A read of a field that the check cannot type produces no problem. | F4.139 |

### Check 3: args and items per rule

| # | Rule | From |
|---|---|---|
| B36 | For each rule (also exception rules), collect every `args['k']` and `args.get('k')` read with a text-constant `k` in the expressions the rule reaches: code items, skips, subtype tests. A read inside an item that is already a stub does not count. A non-constant key is ignored. The read is valid only when the rule's action `A` has an argument whose path equals `k`, whose safe form (O item naming rule) equals `k`, or whose top segment equals `k` (`lines` for `lines[].qty`). A nested path counts by itself or by its top segment. One failing read → the rule is dropped `args read not on action`, listed. | F4.143, F4.144 |
| B37 | Every `call_arg` and `target_id` item in a rule's closure must have `tool == A`. This holds also through `key_args` and through subtype parents. One that does not → the rule is dropped `item of another action`, listed. The item itself stays. | F4.145, F4.62 |
| B38 | Stubs are applied first (phase A), then B36 and B37 drops (phase B). Rules are re-checked next round. | F4.146 |

### Check 4: skips

| # | Rule | From |
|---|---|---|
| B39 | A skip is bad when it names something not in O, uses a function outside the language, does not parse, or fails the field check. A bad skip never loosens a rule. | F4.148, F7.51 |
| B40 | For a bad skip, find the item's blocking value. If `skip_value` equals it, or the blocking value is not known → the whole item becomes a stub `bad skip`. Otherwise the skip is cleared: `skip` null, `derived_from` recomputed, the question is asked every check, a `skip_cleared` warning is written. | F4.149, F7.52 |
| B41 | [S10] The kept value stays in `skip_value`; `skip` becomes null. An item with `skip: null` and `skip_value` not null is valid and means "cleared skip". There is no runner key `cleared_skip_value`. `stage2` reads `skip_value` after it has blocking values over all rules. | F4.151 (context, owned by stage2), F7.53, S10 |
| B42 | [S20] Polarity comes from `formula.polarity(tree)` (`dict` atom → `pos`/`neg`/`both`; an atom not in the tree is not a key). The blocking value of an item is computed from the rules alive at the round start: the earlier rules of `rules` plus this draft's rules, after the exception rewrite `(parent) OR (subtype AND (exc))`, or `(parent) OR (exc)` for a null subtype. An item that is an atom is `False` when it only appears positive, `True` when it only appears negated. Mixed use, no use, or any use outside condition atoms (inside another item's expression, skip, key_args) → not known. An exception subtype's test item counts: it takes the polarity of the subtype atom. | F4.108, F4.149, F4.150 |
| B42a | A null subtype is skipped. `alive_conditions` lists each rule's condition. For an exception with a subtype it also lists `<subtype> AND (<condition>)`. For an exception with a null subtype it adds nothing more, so no `None AND (...)` text is ever built. The closure of such a rule starts from its condition atoms only. Only a record-free action may have a null subtype (draft B21). [ar_rulings_part4 R2] [e4d725e] | F4.108 |

### Holes that stay

| # | Rule | From |
|---|---|---|
| B43 | Keys of argument elements are not checked: `args['lines'][0].get('qty_wrong')` gives no problem and no log line. | F4.142 |
| B44 | A tool name in `events(tool=…)` is not checked at build by this module. A wrong name gives a build with no problem here. (`formula` refuses non-constant or non-action values by its own rule G4.12.) | F4.155, F7.65 |
| B45 | This module adds no build check for the two held rows (argument element keys, `events` names) and no code half of P12-6. `formula` checks one case. An `events()` tool name that is not an O action is a problem (`events_argument`), so the item becomes a stub. An `events()` name that is an O action but the wrong one is not caught. The list is then about the wrong tool. [r9, F6] | F7.65 |

### Output

| # | Rule | From |
|---|---|---|
| B46 | Each stub, drop and cleared skip also adds a `CheckWarning` (`part_stubbed`, `part_dropped`, `skip_cleared`). The caller writes it as `{stage: "stage1", chunk, part, kind, detail}` in `warnings.jsonl`. | G7.6 |
| B47 | A stub keeps `name`, kind, `sentences`, `about` and its old content text; it gets `broken: true`, `broken_reason`, `derived_from: []`. Drops remove the part from its list in `draft`. A rule drop leaves other rules and exception links untouched, except B20. | F7.10, F7.9 |

## Files

No file is read or written. Everything is in memory. Two shapes cross the seam.

**Runner keys on a draft part** (added by this module; `draft.strip_runner_keys` removes them from any model-facing copy; `draft.merge` copies them to the O record [S30]). `cleared_skip_value` is gone: a cleared skip keeps its value in `skip_value` [S10]:

| key | on | type | meaning |
|---|---|---|---|
| `broken` | code_items, question_items, subtypes | bool | stub flag |
| `broken_reason` | same | text | `<code>: <detail>`, non-empty when `broken` |

```json
{"name": "fare_check", "expr": "db('booking', 'B1')['fare_x'] > 3", "value_type": "boolean",
 "derived_from": [], "sentences": ["S3"], "about": null,
 "broken": true, "broken_reason": "field not in type: booking has no field fare_x"}
```

**`CheckWarning` line** as `build` writes it (one per line in `<run>/warnings.jsonl`):

```json
{"stage": "stage1", "chunk": "C2", "part": "fare_check", "kind": "part_stubbed", "detail": "field not in type: booking has no field fare_x"}
```

## Errors and exit codes

| class | raised when | exit |
|---|---|---|
| `DraftCheckError` | round cap reached (B5); the fixed draft fails `apply_draft` (`DraftError` mapped here) (B6) `[S30]` | 2 (`build`, see build B10) `[L1]` |
| none for draft faults | every part fault becomes a stub, a drop or a warning; a chunk-level fault is `Outcome.lost` | `build` decides: rule drops → 6, lost chunk → 6, stub rate → 5 |

`check_and_fix` never raises on a bad draft. A wrong-typed draft raises `DraftFormatError` inside `check_and_fix` (from `draft.from_dict`); it becomes `Outcome.lost` `[S29]`.

## Not in scope

| What | Module |
|---|---|
| Shape, field rules, `validate_draft`, `apply_draft`, `render_question`, `derived_from` fix-up at apply | `draft` |
| Expression language, `check_expr`, `names_used`, condition grammar, polarity | `formula` |
| Helper static check | `helpers` |
| O validation rules and naming rules | `ontology` |
| Calling the model, one call per chunk, never sending a failed part back, lost-chunk handling, status | `stage1` |
| Blocking values over ALL rules, stubbing items whose final blocking value equals a cleared skip's `skip_value` [S10], Stage 2 stubs, `respond rule names a Stage 2 stub` | `stage2` |
| Stub rate, drop gates, exit codes 5 and 6, `summary.json`, `warnings.jsonl` writing | `build` |
| Rewriting `events()` tool names to real names | `stage2` |
| Prompt lines about field names, `args` elements, `events()` | `stage1` (prompt) |

## Seam requests: settled by S10, S11, S20, S27, S28, S30

| to | status |
|---|---|
| ontology / stage2 | settled by S10: kept value stays in `skip_value`, `skip: null`; no `cleared_skip_value` |
| draft | settled by S30: `DraftProblem(part, kind, detail, structural: bool)` from `validate_draft` (rules 1-6, 8 only; this module owns rule 7 merge and rule 9 action match, B25, B37); `draft.merge(draft, o, rules, chunk_id) -> Applied` with no checks, honoring `broken`/`broken_reason`; `Applied(o, rules, warnings: list[DraftWarning])` (S28); `Rule` with field `chunk` (S27) |
| ontology | settled by S11: `validate(..., content_check=...)` returns `list[OProblem(record, field, code, text)]` |
| formula | settled by S20: `check_expr(expr, scope) -> list[Problem]`; `names_used(expr, scope) -> list[str]` (sorted, distinct, O names only); `polarity(tree) -> dict[str, "pos"|"neg"|"both"]`; `atoms(tree)`; `content_problems(o)` (S22) |
| helpers | `check_helper(src, name, params) -> list[str]` (as is) |

## covers

covers: F4.62, F4.65, F4.66, F4.108, F4.130, F4.131, F4.132, F4.133, F4.134, F4.135, F4.136, F4.137, F4.138, F4.139, F4.142, F4.143, F4.144, F4.145, F4.146, F4.148, F4.149, F4.150, F4.152, F4.155, F7.8, F7.9, F7.15, F7.16, F7.19, F7.21, F7.22, F7.23, F7.24, F7.25, F7.26, F7.31, F7.32, F7.51, F7.52, F7.65, F6.65, F0.4, F0.5, F2.25
context only: none.
