# stage2

Stage 2 is code only. It turns the applied rules plus final O into the guard's files: folds exceptions, compiles each rule atom to a fact, compiles question items to question entries, fills blocking values, and checks its own files.
Files under `predicate_correctness/v5/stage2/`: `rules.py`, `facts.py`, `questions_file.py`, `rule_table.py`, `files.py`, `__init__.py` (re-exports the interface). It owns every format in `compiled/`.

## Interface

```python
@dataclass(frozen=True)
class Drop:            # a rule Stage 2 removed
    rule_id: str       # readable id, e.g. "C3.r5"
    chunk: str         # "C3"
    reason: str        # one of REASONS below

@dataclass(frozen=True)
class Stub:            # a fact Stage 2 compiled as a stub that O does not already mark broken
    name: str          # O item or subtype name
    reason: str        # free text, first words are a fixed kind: "unbound name", "reaches broken <n>", "skip reads a question", "kept skip value is blocking", "unknown name", "reaches stub <n>", "reaches several questions"
    counts_in_rate: bool   # True when the O record is an added item/subtype (not layer 0)

@dataclass
class Compiled:
    o: O                       # final O (unchanged)
    policy_text: str           # splitter.numbered(chunks)
    rule_set: dict             # file rule_set.json
    facts: dict                # file facts.json
    questions: dict            # file questions.json
    rule_table: dict           # file rule_table_<domain>.json
    drops: list[Drop]
    stubs: list[Stub]
    warnings: list[dict]       # {stage:"stage2", chunk, part, kind, detail}, same shape as warnings.jsonl

REASONS = ("unknown sentence id", "broken exception", "unknown action",
           "respond rule names a Stage 2 stub", "respond rule names a stub")

def compile(o: O, rules: list[Rule], chunks: list[Chunk], *, warnings: list[dict] | None = None) -> Compiled:
    """Fold, drop, compile, fill bookkeeping. Never evaluates, never calls a model. Raises Stage2Error on an internal fault."""
def check(c: Compiled) -> list[str]:
    """Cross-file consistency problems; [] when fine. Never raises."""
def write(c: Compiled, out_dir: Path) -> list[Path]:
    """Write the six files (also when check() has problems). Does not delete other files."""
def load(out_dir: Path) -> Compiled:
    """Read the six files into a Compiled (drops/stubs/warnings empty). Raises CompiledFormatError."""
def bind_sources(o: O, action: str, type_name: str) -> list[Bind]:
    """The rows a bare db_field/subtype of type_name can bind to at action: [] none, 1 ok, 2+ ambiguous."""
@dataclass(frozen=True)
class Bind:
    via: str           # "arg" | "fk"
    arg: str           # arg path of the action that holds the id (via "arg"), or its target_arg (via "fk"); the same key as `Pending.args`
    field: str | None  # foreign-key field path of the target type (via "fk"), else None
```

Input shapes (settled by S27): `Rule` is `draft.Rule`, passed as objects, not dicts [S27]; from `draft.apply_draft`: `id` (global `<chunk_id>.<local>`), `chunk` [S27], `action` (O action name), `condition`, `sentences`, `description`, `exception_of` (global id or None), `exception_subtype`. `Chunk`: `id`, `sentences` (each `.id` `"S<n>"`, `.text`).

## Behavior

Order of work in `compile`: (1) sentence-id check, (2) exception checks and fold, (3) compile atoms to facts, (4) polarity and blocking values, (5) Stage 2 stubs and respond drops, repeated to a fixpoint, (6) number rules, (7) twins, allow, question ids, tables, files content. [A2-X50: numbering moved after the respond-drop fixpoint; steps renumbered]

### Rules, ids, logic
- B1. Each kept rule gets `logic = "<action> IMPLIES (<condition>)"`; the condition is the folded condition text word for word, except atom renames of B30. `compile` does not reformat it. (F5.3, F9.7)
- B2. Each name in a condition is one boolean fact. `TRUE` and `FALSE` are not names. A condition with no names (`TRUE`/`FALSE` only) is allowed; `FALSE` always blocks. (F5.4, G5.18)
- B3. Rule ids are digit strings `"1".."n"`, never JSON ints. They are numbered after folding and drops, in input order (chunk order, then draft order), no gaps. (F5.5, G5.3)
- B4. Each rule entry keeps its readable id in `rule_id` and `model_id`. `rule_ids` maps `"<n>"` → readable id. (F5.6, F5.7, F5.9)
- B5. A rule whose `action` is not an O tool is dropped, reason `unknown action`. (F5.9, G5.8; defensive, Stage 1 already refuses it)
- B6. `circuits` maps each O action name that has at least one kept rule to its rule ids in rule order. `action_names` = all O tool names in O order, `respond` included. Names in `logic` and `circuits` are O action names, never real names. (G5.14, G2.12)
- B7. Rule `description` = the draft rule's `description`, or `""` when null. (G5.11)

### Sentence ids and exceptions
- B8. Before any folding, every cited sentence id of every rule, exceptions included, must be a sentence of `chunks`. A rule with an unknown id is dropped, reason `unknown sentence id`. An exception citing S99 is dropped the same way, so the parent stays in force. Every such drop is a rule drop for the build (exit 6). (F5.16, F4.106, G5.9)
- B9. An exception is checked again: parent kept and earlier, parent is not itself an exception, same action, `exception_subtype` is an O subtype, or null when the action is record-free (no tool argument has `refers_to`; `respond` counts; ar_rulings_part4 R2). A null subtype on any other action fails. A failed check drops the exception with reason `broken exception`. The parent stays in force. A parent dropped by B8 or B5 also drops its exceptions, reason `broken exception`. (F5.15, F4.107, F5.14)
- B10. Fold: for each valid exception E of parent P, in input order, `cond(P) := "(" cond(P) ") OR (" subtype " AND (" cond(E) "))"`. A subtype-free exception (null subtype) folds as `cond(P) := "(" cond(P) ") OR (" cond(E) ")"` (ar_rulings_part4 R2). Two exceptions on one parent nest left to right. The exception rule is not a rule of its own: it gets no id and is not in `rules`. `TRUE` as exception condition is kept as text. (F4.105, F5.10, F5.11, F5.12, F5.13, F5.17)
- B11. A rule with no `exception_of` stays a plain rule. (F5.14, F4.107)
- B12. After a fold, the parent's `sentences` = its own sentences then the exception's, unique, in numeric S order. The parent's `folded` lists the readable ids of the exceptions folded into it. The subtype and the exception's atoms become atoms of the parent, so the parent id is in `rules` of every fact the exception used. (G5.6)
- B13. Dispositions: per policy sentence, in order. `rule` if some kept plain rule cites it in its own draft citations; else `exception` if only a folded exception cites it; else `no_rule`. `rule_ids` = ids of the kept rules that carry it; `model_rule_ids` = readable ids of the draft rules that cited it; `reason` = `""`, or `"rule dropped: <reason>"` when every citing rule was dropped. (G5.14, G5.6)

### Facts
- B14. A fact is the compiled form of one item or subtype used as an atom (after folding, with twins). Only atoms get facts. Names an expression reaches but no rule uses get no fact. The evaluator reads them from O. (F5.18, F5.19, F5.20)
- B15. Parts. One part `a` for every kind except those below. `source` by item kind: `db_field` → `database`; `call_arg`, `target_id` → `arguments`; `log_event` → `event`; `code` and `subtype` by what the expression reaches, first match of `question` (reaches a non_code item), `event` (`events(` or a log_event item), `database` (`db`, `db_all`, `shown`, `shown_all` or a db_field item), `arguments` (`args` or call_arg/target_id item), else `structure`. Layer-0 parts have `expr: null`; the item itself is evaluated. (F5.18, F5.20, G5.12)
- B16. A code item's part holds the item's `expr`. A subtype with a `test.expr` holds that text. A subtype with a `test.item` holds the item's bare name as `expr`. Its source and `question` come from B15 and B19 like any other part. A `test.item` always names a `non_code` item (ontology B49), so that part gets the K id of that item. A subtype whose parent is another subtype adds part `p` (`expr` = parent subtype name, source by B15) and `combine = "p AND a"`. When `p` is the question part (B19), `combine = "a AND p"`, because a question part is the last atom (fact_eval B21). A subtype of a type has only `a`. All question-part rules in one place: B31a. (F5.18, F5.41, F4.151 context; A2-X51, S2-10, AR-C2-R2)
- B17. A non_code item's fact has part `a` (source `question`, `question` = its K id, `expr: null`). With a `skip`, part `b` (`expr` = skip text, source by B15, `question: null`, `if_nonexistent: false`) and `combine = "b OR a"` when `skip_value` is true, `"NOT b AND a"` when false. The skip runs first. Without skip, `combine = "a"`. Reason `b.if_nonexistent` is false: a missing row must mean "not skipped", never "skipped". (F5.19, F5.41, F6.81 context, G5.12)
- B18. A `skip` that reaches a non_code item is refused: the item is a Stage 2 stub (`skip reads a question`). (F5.40, C5.3)
- B19. Each code or subtype part gets its source and `question` from the closure of its own `expr` only (B15 reach: names in that `expr`, through code items, subtypes, parent subtypes and `test.item`). Part `a` of a subtype uses `test.expr` or `test.item`. Part `p` uses the parent subtype. A part that reaches exactly one non_code item gets that item's K id in `question`. A part that reaches none has a source other than `question` and `question: null`. A part that reaches two or more non_code items makes the whole fact a Stage 2 stub (`reaches several questions`). A fact where two parts each reach a non_code item is the same stub. Such a fact is compiled as B32 with `by: "stage2"` (B34, B39). So every part with source `question` has a K id. A fact has at most one question part. At run time such a part runs its own `expr`, with the non_code item's name read as its answer (fact_eval B19a). All question-part rules in one place: B31a. (F5.40, G5.15; AR-C2-R2, AR-C3-R6)
- B20. (deleted, A2-X52) No rewrite of `events(tool=)`. `events(tool=)` keeps the O action name in every part `expr` and question `skip`. state B23 matches the O name on `tool`. [A2-X52, L6] (F4.153)
- B21. Every part has `if_nonexistent` = the fact's blocking value, except the skip part (B17). (F5.26, F5.27, G5.4)
- B22. `policy` of a fact = the item's own `sentences` (unique, numeric order). For a layer-0 item, the sentences of the kept rules that use it. For a twin, the same as its base. (F5.21, F5.22, G5.5)
- B23. `rules` of a fact = ids of kept rules whose logic atoms include it. Code fills `blocking_value`, `rules`, `policy`, `missing`; nothing is read from a model. (F5.21, F5.22, F2.20)
- B24. `missing` = `"A missing or failed part takes the blocking value (<true|false>)."` with the fact's blocking value. (F5.28)
- B25. Wording faults (`second` equal to or not shorter than `question`) come from `ontology.wording_warnings(o)`, a `list[OProblem]` (`field="second"`); the warning `detail` names the item from `OProblem.record` [S11]. They are appended to `Compiled.warnings` (and to the `warnings=` list when given), kind `wording`. The question stays. (F5.29)

### Blocking values, polarity, twins, allow
- B26. Per rule, per atom, polarity from `formula.polarity(tree)` on the folded condition (tree from `formula.parse_condition`). It returns `"pos"|"neg"|"both"`; Stage 2 maps these to the file words `positive|negative|both` [S20]. `positive` (only under even NOT), `negative`, or `both`. Blocking value is the value that makes the rule false: positive → `false`, negative → `true`. An atom with `both` is split per occurrence by B29/B30, so no `both` and no `[false, true]` reach the rule table. [A2-X53] (F5.23, G5.7, F5.25)
- B27. Per fact name across all kept rules: if every use needs the same single blocking value, the fact has that `blocking_value`. If uses disagree, the base fact `x` gets `false` and every rule that needs `true` reads the twin `x__bv_true` (blocking `true`). (F5.21, F5.26, G5.7)
- B28. A twin is a full copy of the base fact (same parts, same `policy`, `item`, `kind`) with its own `blocking_value`, `if_nonexistent`, `missing` and `rules`. It is its own entry in `facts` and `predicates`. (G5.7, G5.17)
- B29. In a rule where an atom is used both plain and under NOT (polarity `both`), only the occurrences under an odd number of NOT (via `formula.rename_negated`, [L13]) are renamed to `<atom>__bv_true` (blocking value true). The base keeps blocking value false. Neither fact gets an `allow` entry. The `both_polarity` warning stays: Stage 2 adds one `Compiled.warnings` line per (rule, atom): `stage "stage2"`, `chunk` = rule's chunk, `part` = rule's readable id, `kind "both_polarity"`, `detail` = `atom <a> is used both plain and under NOT in rule <readable id>`. Warn only. [S2-1, S2-3] No `both` and no `[false,true]` reach the rule table. [A2-X53] (G5.7, F5.39)
- B30. In `logic`, every occurrence of the atom that needs blocking value true (under an odd number of NOT) is renamed `x__bv_true` by `formula.rename_negated` [L13]; occurrences that need false keep the base name. In a rule where the atom is used both ways, this is B29. `condition` keeps the original text. [A2-X53] A twin name that collides with an O name is a `check` problem. (G5.7)
- B31. Each question entry stores `allow: {fact: bool}` = `not blocking_value` for every non-stub fact of that item. A fact of that item is a fact whose `item` is that item. The exception is a fact (base or twin) from an atom that a rule uses both ways (B29): it gets no entry. A code or subtype fact that reaches the item is not a fact of that item. It gets no `allow` entry, so an unclear answer blocks it (fact_eval B19a). A fact with unknown polarity gets no entry. A question item that no rule atom names gets no entry. All question-part rules in one place: B31a. (F5.39, G5.13, C6.6; AR-C3-R6)

### Question parts

- B31a. Question parts are one merged rule set (base + R2 + R6 + R12). This row gives the final rules in one place. B15-B19, B31, B45 and B54(i) give the detail. A question part is a part with source `question`. It always has a K id in `question`. A fact has at most one question part. It is the last atom of the fact's `combine` (fact_eval B21). Stub causes include "part reaches several questions" (reason `reaches several questions`). A code part runs its own expression with q. It is not "read from the database". Here q is the one non_code item the part reaches. Its value inside the expression is q's answer (fact_eval B19a). Only facts whose `item` is q get an `allow` entry in q's question entry (B31). So an unclear answer always blocks a code or subtype fact. `key_args` in `questions.json` stay O item names. fact_eval maps them to arg paths before it asks (fact_eval B19b). (AR-C2-R2, AR-C3-R6, AR-C4-R12, a3d7f59)

| part kind | how it is evaluated | when it stubs |
|---|---|---|
| non_code item, part `a` (B17): source `question`, `expr: null`, `question` = its K id | The question is asked (fact_eval B16-B20). The item's own facts get an `allow` entry (B31). | O record broken (B32, `by: "stage1"`). Kept skip value is blocking (B38). |
| non_code item, skip part `b` (B17): source by B15, `question: null`, `if_nonexistent: false` | Runs first. `combine` is `b OR a` when `skip_value` is true, `NOT b AND a` when false. | The skip reaches a non_code item: the whole item stubs, `skip reads a question` (B18). |
| code item, part `a` that reaches one non_code item q: source `question`, `expr` = the item's `expr`, `question` = q's K id | Runs its own `expr` with q read as its answer (fact_eval B19a). No `allow` entry, so unclear blocks. | The part reaches two or more non_code items: `reaches several questions` (B19). |
| subtype, part `a` (`test.expr` or `test.item`) that reaches one q | Same as the code part. With `test.item`, `expr` is q's bare name. | The part reaches two or more non_code items: `reaches several questions`. |
| subtype, part `p` (parent subtype) that reaches one q | Same as the code part. `combine = "a AND p"`, so `p` runs last (B16). | `a` and `p` each reach a non_code item: `reaches several questions`. |
| code or subtype part that reaches no non_code item | Not a question part. Source by B15, `question: null`. Runs as code. | Not a question-part cause. |

Every row also stubs when its fact reaches a broken name (`reaches broken <n>`, B33) or another Stage 2 stub (`reaches stub <n>`, B33a).

### Stubs
- B32. An item or subtype whose O record is `broken: true` compiles to one part `a` with `source: "structure"`, `expr: "v5_broken('<name>')"`, `question: null`, `combine: "a"`, `sources: ["structure"]`, and `stub = {reason, by: "stage1"}`. The part always takes the blocking value (kind `broken_item` at run time). (F5.32, F7.12)
- B33. Any fact whose closure reaches a broken name at any depth (names in `expr`, `skip`, `key_args`, parent subtype, `test.item`) compiles as a whole stub with the same part. It is a Stage 2 stub (`reaches broken <n>`). Helpers and layer-0 items are never broken. (F5.33, F5.34, F7.13)
- B33a. A stub spreads. Once the other reasons are set, any atom whose closure reaches a Stage 2 stub (any reason) is itself a Stage 2 stub, reason `reaches stub <n>`. `<n>` is the first such name in sorted order. This repeats until no atom changes. An atom that already has a reason keeps it. An unknown name or an O-broken name is not stubbed again. Each atom gets one reason, the first that applies, in this order: `unknown name` (B37); `reaches broken <n>` (B33); `skip reads a question` (B18); `reaches stub <n>` for an atom that reaches a non_code item whose skip reads a question; `reaches several questions` (B19); `unbound name` (B35); `kept skip value is blocking` (B38); then the spread. The B41 fixpoint runs all of this again each round. (a3d7f59)
- B34. A stub fact has no question entry and asks no question. A stubbed question item gets no K id. (F7.14, F5.31)
- B35. Unbindable name: for each kept rule, each bare `db_field` or subtype of type X (and a `log_event` with `arg`, by the arg's `refers_to`) in the closure of an atom must have exactly one `bind_sources(o, rule.action, X)`. Else the atom's fact is a Stage 2 stub (`unbound name`). The stub is global, one fact for all rules. It does not fail the build by itself; the build lists it in `problems`. (F5.31, G5.8, C5.2)
- B36. `bind_sources`: rule 1, each non-list arg of the action with `refers_to == X` gives a `Bind(via="arg")`. If none, rule 2, only for a write action with `effect: update`: each foreign-key field of the target type that points to X gives a `Bind(via="fk")`. A read action uses rule 1 only. `respond` binds nothing. (OF binding, G5.8)
- B37. An atom name that is not an O item or subtype is compiled as a Stage 2 stub, reason `unknown name`. Its fact has `item` = the name, `kind: "code"`, and `policy` as for a layer-0 item (B22). [A2-X54] (F5.31)
- B38. Kept skip value: for a non_code item with `skip == null` and `skip_value != null` (a cleared skip), once blocking values over all kept rules are known, if any of its facts (twins too) has `blocking_value == skip_value`, the whole item becomes a Stage 2 stub (`kept skip value is blocking`). (F4.151, F7.53)
- B39. A kept rule that reads a stub stays and blocks. Not a drop. (F5.35, F7.15)
- B40. A kept respond rule whose closure reaches a Stage 2 stub is dropped, reason `respond rule names a Stage 2 stub`. One that reaches a stub O already marks broken is dropped, reason `respond rule names a stub`. Both are rule drops. Exceptions folded into a dropped rule go with it. (F5.36, F7.17, G7.13)
- B41. Stubbing, B38 and B40 change blocking values and the rule list. They repeat to a fixpoint. The cap is `len(items) + len(rules) + 1` rounds; hitting it raises `Stage2Error`. The result does not depend on rule order inside a round. (G7.13, F7.53)
- B42. `Compiled.stubs` lists only Stage 2 stubs, once per name. `counts_in_rate` is true when the O record is an added item or subtype. The chunk is not marked incomplete by a Stage 2 drop. (F5.37 context, G7.4, G7.13)
- B43. No "no allows" stub: a question site with an empty window is not stubbed and the guard adds no belt. (F5.38)

### Questions
- B44. Only non_code items that are in the closure of a kept rule and are not stubs get a question entry. Ids `K1..Kn` in O item order, no gaps. (F5.19, G5.2)
- B45. Entry `question` = the O item's rendered `question` (the text `draft.render_question` made). `second`, `quote_from`, `key_args`, `on_unclear`, `skip` are copied from O. `skip_value` = O's value when `skip` is set, else null. [A2-X55, A2-X52] `facts` = names of its non-stub facts, twins included, sorted. (F5.30, F5.41, G5.2)
- B46. `text_sha256` = sha256 hex of the canonical JSON (`sort_keys`, separators `(",",":")`, `ensure_ascii=False`, UTF-8) of the entry without that key. (G5.2)
- B47. `derived_from` of a question item is not read here; key args are not part of any fact part. (F5.41)

### Tables and files
- B48. Rule table, per kept rule: `id`, `rule_id`, `action`, `facts` (sorted logic atoms), `polarity`, `blocking_values`, `cited_sentences` (ids of the rule's `sentences`). Top-level `facts` repeats per fact the `blocking_value`, `rules`, `sentences` (= `policy`). The same three values appear in `facts.json`. (F5.21, F5.25)
- B49. `rule_set.predicates`: one entry per fact name (twins too): `name`, `description` (the item's `about` or `""`), `source` (the fact's `sources`). (G5.1)
- B50. `rule_set.flags` = `{"a": true, "b": true, "label": "v5"}`. `rule_set.sentences` = every policy sentence `{id, text}` in order. (G5.1, G5.14)
- B51. `write` creates `out_dir`, writes six files: `rule_set.json`, `facts.json`, `questions.json`, `rule_table_<domain>.json`, `O.json` (`ontology.save(o, path)`), `policy.txt` (`policy_text`). JSON: sorted keys, indent 2, trailing newline, `ensure_ascii=False`. Lists keep their order. Writing the same `Compiled` twice gives identical bytes. (F5.1, C5.1, G5.16, G5.11)
- B52. `write` writes even when `check(c)` is not empty. The build decides the exit code (exit 1). (G5.10)
- B53. `load` reads `O.json` first, then the other files. A missing file, bad JSON, or a wrong top-level shape raises `CompiledFormatError`. `load` does not run `check`. (G6.14)
- B53a. `load` also raises `CompiledFormatError` in three more cases. A JSON file that exists but cannot be read (for example, a folder with that name) gives the problem `cannot read <name>: <error>`. A `policy.txt` that cannot be read or is not UTF-8 gives `bad policy.txt: <error>`. A `policy.txt` that is not a plain file gives `missing file policy.txt`. `.problems` holds that one message. (a3d7f59)
- B54. `check(c)` returns one string per problem, nothing else, never raises. It replaces the old v4 validators. It tests: (a) exact key sets and types of every file as in Files; (b) every logic atom is a key of `facts` and of `predicates`, and `predicates` = `facts` keys; (c) `logic` is `<action> IMPLIES (<cond>)` with the action in `action_names` and the condition parses with `formula.parse_condition`; (d) rule ids `"1".."n"` unique, `rule_ids` and `circuits` match `rules`; (e) every fact's `rules` = rules of the rule table whose `facts` contain it, `blocking_value` equals the table's, `policy` non-empty and all ids in `sentences`; (f) a fact never needs two blocking values in the table (twins are split); (g) every rule sentence, disposition sentence and `policy` id exists in `sentences`, and every sentence has one disposition; (h) `combine` uses only declared part ids, every declared part is used, every part `source` is in `sources`; (i) every part `question` exists in `questions`, every part with source `question` has a non-null `question`, and a fact has at most one question part, and it is the last atom of its combine (B31a; AR-C2-R2), and every question entry's `facts` exist and its `allow` keys are among them; (j) no fact name equals an action name or lower-case violation; (k) every `text_sha256` matches; (l) entry `skip` text equals the fact's skip part (no rewrite, A2-X52). (G2.10, F5.2, C2.2)
- B54a. `check` also tests these (O9-2, O9-3; a3d7f59). (m) A rule's `sentences`, `folded` and `actions` are lists of text. A rule that fails (m) skips the (g) sentence test and the table-row tests (o). (n) A rule's `actions` equals `[action]`. (o) Each rule-table row has the same `rule_id`, `action` and `cited_sentences` as its rule. `cited_sentences` must equal the rule's `sentences`. (p) A row's `facts` is sorted. Its `polarity` and `blocking_values` keys equal its `facts`. (q) A row's `blocking_values` agree with its `polarity`: `[true]` for `negative`, `[false]` for `positive`. (r) A fact's `sources` has no repeats. (s) A non_code fact with a skip has `combine` `b OR a` when `skip_value` is true, and `NOT b AND a` when it is false (B17).
- B55. `compile` and `check` do not validate O; draft B37 and build B37 do. [A2-X56, L5]

## Files

Written to `<run>/compiled/`. All JSON: sorted keys, indent 2, trailing newline. `S<n>` = sentence id text. `bool` is JSON true/false. Unknown keys are a `check` problem in every file.

### `rule_set.json`
| key | type | notes |
|---|---|---|
| `flags` | object `{a: true, b: true, label: "v5"}` | fixed |
| `domain` | text | `o.domain` |
| `rules` | list of Rule entry | id order |
| `rule_ids` | object text→text | `"17"` → `"C3.r5"` |
| `predicates` | object name→`{name: text, description: text, source: [text]}` | one per fact |
| `action_names` | list of text | O tool names, O order |
| `circuits` | object action→list of rule ids | only actions with a rule |
| `sentences` | list of `{id: "S<n>", text: text}` | policy order |
| `dispositions` | list of `{sentence: "S<n>", disposition: "rule"\|"exception"\|"no_rule", rule_ids: [text], reason: text, model_rule_ids: [text]}` | one per sentence |

Rule entry keys, all required: `id` (digit text), `rule_id` (text), `model_id` (text, same as `rule_id`), `chunk` (text), `description` (text), `action` (text), `condition` (text), `logic` (text), `sentences` (list of `S<n>`), `actions` (`[action]`), `folded` (list of readable ids).

```json
{"flags":{"a":true,"b":true,"label":"v5"},"domain":"library",
 "rules":[{"id":"1","rule_id":"C2.r1","model_id":"C2.r1","chunk":"C2","description":"","action":"renew_loan",
   "condition":"(under_renewal_limit) OR (staff_member AND (TRUE))",
   "logic":"renew_loan IMPLIES ((under_renewal_limit) OR (staff_member AND (TRUE)))",
   "sentences":["S5","S9"],"actions":["renew_loan"],"folded":["C2.r5"]}],
 "rule_ids":{"1":"C2.r1"},
 "predicates":{"under_renewal_limit":{"name":"under_renewal_limit","description":"","source":["database"]},
               "staff_member":{"name":"staff_member","description":"","source":["database"]}},
 "action_names":["get_loan","renew_loan","open_loan","respond"],
 "circuits":{"renew_loan":["1"]},
 "sentences":[{"id":"S5","text":"A loan may be renewed twice."},{"id":"S9","text":"Staff may renew without limit."}],
 "dispositions":[{"sentence":"S5","disposition":"rule","rule_ids":["1"],"reason":"","model_rule_ids":["C2.r1"]},
                 {"sentence":"S9","disposition":"exception","rule_ids":["1"],"reason":"","model_rule_ids":["C2.r5"]}]}
```

### `facts.json`
Top: `schema_version` (int 1), `domain` (text), `facts` (object name → Fact). One entry per fact (atoms and twins), no extras.

| Fact key | type | notes |
|---|---|---|
| `item` | text | O item or subtype name (a twin keeps the base name) |
| `kind` | `db_field\|call_arg\|target_id\|log_event\|code\|non_code\|subtype` | O kind |
| `sources` | list of text, non-empty | from `database, event, arguments, structure, question`; sorted, no repeats; each used by some part |
| `parts` | object id→Part, non-empty | ids `a`, `b`, `p` |
| `combine` | text | over part ids with `AND OR NOT ( )`: `a`, `p AND a`, `b OR a`, `NOT b AND a` |
| `blocking_value` | bool | the value that makes a rule false |
| `rules` | list of rule id text | sorted by int |
| `policy` | list of `S<n>` | numeric order, non-empty |
| `missing` | text | see B24 |
| `stub` | null or `{reason: text, by: "stage1"\|"stage2"}` | |

Part keys, all required: `source` (text), `expr` (text or null), `question` (`K<n>` or null), `if_nonexistent` (bool), `about` (text or null; stub reason on a stub part), `log_event` (`{tool, arg, ok}` or null) [S42]. An event part has `expr: null`; `log_event.tool` is the O action name, never the real name [S42]. This shape is the single owner shape: `fact_eval` points here [S42]. Every example part below carries `"log_event": null`. [A2-X56]

```json
{"schema_version":1,"domain":"library","facts":{
 "under_renewal_limit":{"item":"under_renewal_limit","kind":"code","sources":["database"],
   "parts":{"a":{"source":"database","expr":"loan__renewals < 2","question":null,"if_nonexistent":false,"about":null,"log_event":null}},
   "combine":"a","blocking_value":false,"rules":["1"],"policy":["S5"],
   "missing":"A missing or failed part takes the blocking value (false).","stub":null},
 "staff_member":{"item":"staff_member","kind":"subtype","sources":["database"],
   "parts":{"a":{"source":"database","expr":"member__role == 'staff'","question":null,"if_nonexistent":false,"about":null,"log_event":null}},
   "combine":"a","blocking_value":false,"rules":["1"],"policy":["S9"],
   "missing":"A missing or failed part takes the blocking value (false).","stub":null},
 "user_asked_renew":{"item":"user_asked_renew","kind":"non_code","sources":["database","question"],
   "parts":{"a":{"source":"question","expr":null,"question":"K1","if_nonexistent":false,"about":null,"log_event":null},
            "b":{"source":"database","expr":"loan__renewals == 0","question":null,"if_nonexistent":false,"about":null,"log_event":null}},
   "combine":"b OR a","blocking_value":false,"rules":["2"],"policy":["S6"],
   "missing":"A missing or failed part takes the blocking value (false).","stub":null}}}
```

### `questions.json`
Top: `schema_version` (int 1), `domain` (text), `questions` (object `K<n>` → Entry).

| Entry key | type | notes |
|---|---|---|
| `id` | text | equals the object key |
| `item` | text | O non_code item |
| `facts` | list of text | non-stub facts of the item, sorted |
| `question` | text | wording 1 |
| `second` | text | wording 2, sent as is |
| `quote_from` | `user\|agent\|either` | |
| `key_args` | list of text (0 to 2) | O names. fact_eval maps them to arg paths at run time (fact_eval B19b) [AR-C4-R12] |
| `on_unclear` | `block\|allow` | |
| `skip` | text or null | copied from O, not rewritten (A2-X52) |
| `skip_value` | bool or null | null iff `skip` null (a cleared skip keeps its value only on O, B38) |
| `allow` | object fact→bool | B31; may be `{}` |
| `text_sha256` | text, 64 hex | B46 |

```json
{"schema_version":1,"domain":"library","questions":{"K1":{"id":"K1","item":"user_asked_renew",
 "facts":["user_asked_renew"],"question":"Did the user ask to renew the loan?\nYes, in any words: renew; extend.\nNo: asked about fines.\nDefault: no",
 "second":"Did the user ask for a renewal?","quote_from":"user","key_args":["renew_loan__loan_id"],
 "on_unclear":"block","skip":"loan__renewals == 0","skip_value":true,"allow":{"user_asked_renew":true},
 "text_sha256":"<64 hex chars>"}}}
```

### `rule_table_<domain>.json`
Top: `version` (int 1), `domain` (text), `rules` (list), `facts` (object name→`{blocking_value: bool, rules: [text], sentences: [S<n>]}`), `counts` (`{rules: int, facts: int, twins: int, stubs: int}`).
Rule row keys, all required: `id` (text), `rule_id` (text), `action` (text), `facts` (sorted list of atom names as in `logic`), `polarity` (object atom→`"positive"|"negative"`, atoms as named in `logic`; no `both`, A2-X53), `blocking_values` (object atom→list of bool: `[false]` or `[true]`; no `[false,true]`, A2-X53), `cited_sentences` (list of `S<n>`).

```json
{"version":1,"domain":"library","rules":[{"id":"1","rule_id":"C2.r1","action":"renew_loan",
  "facts":["staff_member","under_renewal_limit"],
  "polarity":{"staff_member":"positive","under_renewal_limit":"positive"},
  "blocking_values":{"staff_member":[false],"under_renewal_limit":[false]},"cited_sentences":["S5","S9"]}],
 "facts":{"staff_member":{"blocking_value":false,"rules":["1"],"sentences":["S9"]},
          "under_renewal_limit":{"blocking_value":false,"rules":["1"],"sentences":["S5"]}},
 "counts":{"rules":1,"facts":2,"twins":0,"stubs":0}}
```

### `O.json`, `policy.txt`
`O.json` is the final O as `ontology.save(o, path)` writes it ([contract `ontology`]). `policy.txt` is `splitter.numbered(chunks)` with a trailing newline. Neither is checked by `check` beyond existing.

## Errors and exit codes

| class | raised by | when | exit (set by `build`) |
|---|---|---|---|
| `Stage2Error(Exception)` | `compile` | fixpoint cap hit (B41); input broken beyond a drop (e.g. a rule list that is not a list of `Rule`) | 2, reason `internal error: Stage2Error`, see build B10 [L1] |
| `CompiledFormatError(Exception)` | `load` | missing file, bad JSON, wrong top shape, a file that cannot be read, `policy.txt` not UTF-8 (B53, B53a). `.problems: list[str]` | the guard wraps it in `GuardLoadError` |

`compile` returns drops and stubs as data and never exits. Build maps: any `Compiled.drops` → exit 6 (rule drop); `check(c)` non-empty → exit 1 and files still written (cross-file problem); Stage 2 stubs → stub rate (exit 5 over the limit). `check` problems on `load`ed files are the guard's `GuardLoadError`.

## Not in scope

| behavior | owner |
|---|---|
| Rule, item and subtype validity, field checks, args-per-rule drops, stub decisions of Stage 1, the first skip check | `draft`, `draft_checks` |
| Expression evaluation, fault rules, condition grammar, `polarity` | `formula` |
| Evaluating parts, `combine`, asking questions, fault → blocking value, missing-row handling | `fact_eval`, `questions` |
| Reading `logic`, real name → O action, deciding block/allow, `GuardLoadError` | `guard` |
| Run folder, clearing old files, exit codes, summary keys, copying Stage 2 stubs into `problems`, the stub rate | `build` |
| Run-time prompt, answer schema, window | `questions`, `window` |
| Sentence splitting and numbering | `splitter` |

## Seam requests: settled by S11, S20, S21, S27, S35, S36

Nothing open. Settled points: `wording_warnings` returns `list[OProblem]` (S11); `formula.atoms(tree)`, `polarity(tree)`, `names_used` exist (`rewrite_events_tools` unused, A2-X52) (S20, S21); `Rule.chunk` (S27); `Compiled` fields and `bind_sources`/`Bind` public, `fact_eval` binds at run time (S35, S36).
Note for `build` (not a request): a `Drop` is a rule drop (exit 6); Stage 2 stubs with an `unbound name` reason go to summary `problems`; `warnings.jsonl` comes from `Compiled.warnings`.

covers: F4.105, F4.106, F4.107, F4.151, F4.153, F5.1, F5.2, F5.3, F5.4, F5.5, F5.6, F5.7, F5.9, F5.10, F5.11, F5.12, F5.13, F5.14, F5.15, F5.16, F5.17, F5.18, F5.19, F5.20, F5.21, F5.22, F5.23, F5.25, F5.26, F5.27, F5.28, F5.29, F5.30, F5.31, F5.32, F5.33, F5.34, F5.35, F5.36, F5.38, F5.39, F5.40, F5.41, F7.12, F7.13, F7.14, F7.17, F7.53, F2.20, F9.7; context only: F2.16 (statement that Stage 2 is code), F5.8 (example shown in Files), F5.24 (example covered by B15/B22/B23/B27) [A2-X57]
