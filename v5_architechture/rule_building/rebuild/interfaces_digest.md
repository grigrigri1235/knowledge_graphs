# Interface digest (generated 2026-12-19 from contracts/*.md: Interface + Seam requests sections)


=== contracts/backends.md ===
## Interface

```python
class BackendError(Exception): ...
class AnswerPending(BackendError):  key: str; request_path: Path   # no answer file yet
class StaleAnswer(BackendError):    key: str; answer_path: Path    # answer file does not match the request

class Backend(Protocol):
    def complete(self, key: str, request: Mapping[str, Any]) -> str: ...  # return the model text for this call

class FileBackend:
    def __init__(self, dir: Path, *, write_requests: bool = True): ...
    def complete(self, key: str, request: Mapping[str, Any]) -> str: ...
    def pending(self) -> list[str]: ...        # keys that raised AnswerPending in this object

class FakeBackend:
    def __init__(self, answers: Mapping[str, str | Sequence[str] | Callable[[Mapping[str, Any]], str]], *, default: str | None = None): ...
    def complete(self, key: str, request: Mapping[str, Any]) -> str: ...
    calls: list[tuple[str, Mapping[str, Any]]]

class CannedDraftBackend:
    def __init__(self, drafts: Mapping[str, str | Sequence[str]]): ...
    def complete(self, key: str, request: Mapping[str, Any]) -> str: ...

class RealBackend:
    def __init__(self, *args: Any, **kwargs: Any): ...   # always accepts and ignores arguments
    def complete(self, key: str, request: Mapping[str, Any]) -> str: ...   # always refuses

def request_hash(request: Mapping[str, Any]) -> str: ...  # sha256 hex of canonical JSON of the request
def make_backend(name: str, *, dir: Path | None = None, **kw: Any) -> Backend: ...  # "file" | "fake" | "canned" | "real"
```

## Seam requests

none. (Callers must pass `key` values with only `[A-Za-z0-9_.-]`; `tagger` uses `tag_<domain>`.)

covers: F2.24 (B2, B3), F2.26 (B1, B3), F2.27 (B12–B15). Context only: G2.9, U7, U9, G8.1, G3.12, G2.11 (cited in B lines); inventory b 2.2, 2.3, P7 (sources of B4–B10, B18–B19).


=== contracts/build.md ===
## Interface

```python
@dataclass(frozen=True)
class BuildConfig:
    domain: str                      # domain name, e.g. "airline"
    out_dir: Path                    # run folder
    policy_path: Path | None = None  # passed to envload.load_domain
    env_root: Path | None = None     # passed to envload.load_domain
    tags_path: Path | None = None    # tag table JSON; None = ask the tagger
    backend: str = "file"            # "file" | "canned" | "real"
    drafts_dir: Path | None = None   # canned backend: <chunk_id>.json drafts, tags.json
    max_stub_rate: float = 10.0      # percent
    smoke: bool = False

@dataclass(frozen=True)
class BuildResult:
    exit_code: int                   # 0, 1, 2, 3, 5 or 6
    summary: dict                    # same content as <out_dir>/summary.json

def run_build(cfg: BuildConfig) -> BuildResult:
    """Run the whole build; never raises for build faults, returns the exit code."""

def parse_args(argv: Sequence[str]) -> BuildConfig:
    """Parse and check flags; raise BuildArgError on any bad value."""

def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry: parse_args, run_build, print the report lines, return the exit code."""

class BuildArgError(ValueError): ...
```

Calls used from other modules (seams, not changed here): `paid_gate.install`, `envload.load_domain`, `tagger.get_tags`, `stage0.build_o`, `ontology.O.save`, `splitter.split`, `stage1.run_stage1`, `stage2.compile/check/write`, `backends.FileBackend/CannedDraftBackend/RealBackend`.

## Seam requests

| to | request |
|---|---|
| `stage1` | `Stage1Result` exposes: `status` (B33 strings), `lost_chunks: list[LostChunk(id, sentence_ids)]`, `dropped_rules: list[obj]` (keys of B23, for all chunks incl. lost ones), `dropped_helpers`, `stubs`, `added_parts: int` (denominator part), `kept_rules` (each with `sentences`, incl. exception rules), `unchecked_reads: int`, `warnings: list[dict]` (warnings.jsonl keys). |
| `stage2` | `Compiled` exposes: `rule_count`, `stubs`, `stub_parts_total`, `rules_with_stub`, `unchecked_reads`, `warnings`; `check(c) -> list[str]` problems; `compile(..., warnings=)` per F5.37. |
| `stage0` | export `FALLBACK_EVENTS: frozenset[str]`; `build_o` returns log lines in the format of G3.19. |
| `ontology` | `O.unknown_effect_tools() -> list[str]` (real names). |
| `backends` | `CannedDraftBackend(drafts_dir)` also serves the tagger key from `tags.json`; `FileBackend(dir)` is built per stage folder; all three adapters raise only the listed errors. |
| `paid_gate` | `install()` returns a `Gate` with `.refused()` count that build can print; calling it twice in one process is allowed. |



=== contracts/conversation.md ===
## Interface

```python
class ConversationError(Exception): ...

@dataclass(frozen=True)
class Talk:                    # one text message of the user or the agent
    index: int                 # position in the messages list
    role: str                  # "user" | "agent"
    text: str

@dataclass(frozen=True)
class Call:                    # one tool call and its output
    index: int                 # index of the assistant message that made it
    pos: int                   # position inside that message's tool_calls
    call_id: str | None
    name: str                  # real tool name, as written
    args: dict | None          # None when arguments are not a JSON object
    args_error: str | None     # None, or why args is None
    output: object | None      # tool message content; None = no output yet
    executed: bool             # an output exists
    done: bool                 # executed and is_done(output)

@dataclass(frozen=True)
class Step:                    # one thing the agent did
    index: int
    kind: str                  # "call" | "reply"
    name: str                  # tool name, or "respond" for a reply
    args: dict | None          # reply: {"text": content}
    call: Call | None          # set when kind == "call"

class Conversation:
    messages: list[dict]
    steps: list[Step]                          # in message order
    def talk_before(self, i: int) -> list[Talk]: ...
    def executed_before(self, i: int) -> list[Call]: ...

def parse(messages: list[dict]) -> Conversation: ...
def is_done(output: object) -> bool: ...
```

- `parse`: build the view once; no state kept between calls.
- `talk_before(i)`: user and agent text of messages with index `< i`, in order.
- `executed_before(i)`: calls made by messages with index `< i` that have an output, in order.
- `is_done`: the single "call succeeded" test.

## Seam requests

none. Note for `state`/`window`: `Step.index` of the pending step is the `i` they pass; online history excludes the pending message, so `i = len(messages)`.

covers: F6.33


=== contracts/draft.md ===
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
    id: str; chunk: str; action: str; condition: str; sentences: list[str]
    description: str | None; exception_of: str | None; exception_subtype: str | None
    def to_dict(self) -> dict: ...
    @classmethod
    def from_dict(cls, d: dict) -> "Rule": ...

@dataclass(frozen=True)
class DraftProblem:                # part is "top", "rule:r1", "code_item:x", "question_item:x", "subtype:x", "helper_item:x",
    part: str; kind: str; detail: str   # or "<list>[<i>]" when the part has no usable id/name

@dataclass(frozen=True)
class DraftWarning:
    chunk: str | None; part: str; kind: str; detail: str
    def to_dict(self) -> dict: """{"stage": "stage1", "chunk", "part", "kind", "detail"} (a warnings.jsonl line)."""

@dataclass(frozen=True)
class Applied:
    o: "O"; rules: list[Rule]; warnings: list[DraftWarning]

class DraftError(Exception): problems: list[DraftProblem]
class DraftFormatError(DraftError): """Bad shape: the whole chunk is lost."""

def schema() -> dict: """The strict structured-output JSON schema of a draft (no chunk_id, every key required)."""
def strip_runner_keys(d: dict) -> dict: """Copy of a raw draft with `broken` and `broken_reason` removed from every part."""
def from_dict(obj: Any) -> Draft: """Lenient read; raises DraftFormatError on a bad shape."""
def normalize_draft(draft: Draft, o: "O", rules: list[Rule] | None, chunk_id: str | None = None) -> tuple[Draft, list[DraftWarning]]:
    """The logged fix-ups of B38-B45. Never raises."""
def validate_draft(obj: Any, o: "O", chunk: "Chunk | None", rules: list[Rule] | None) -> list[DraftProblem]:
    """Field problems of a raw draft; [] when fine; never raises; rules=None skips cross-chunk checks."""
def apply_draft(draft: Draft, o: "O", rules: list[Rule], chunk_id: str) -> Applied:
    """Normalize, re-check, then return a grown copy of O and the rule list; inputs are left unchanged."""
def render_question(item: Mapping) -> str: """The question text of a question item (B31)."""
```

Not here: the check rounds, stubbing, dropping (`draft_checks`), the exception rewrite and the compile (`stage2`).

## Seam requests

| to | request |
|---|---|
| `draft_checks` / `stage1` | call order per chunk: `strip_runner_keys` → `from_dict` → `normalize_draft` → `validate_draft` → check rounds (set `broken`/`broken_reason` on `Draft` parts, drop rules) → `apply_draft` |
| `formula` | `parse_condition` raises one error class (say `ConditionError`) with a message; `atoms(text) -> list[str]`; `names_used(expr, scope)` raises one error class when the expression does not parse; say how `scope` is built from an O (one call, e.g. `Scope.from_o(o)`) |
| `splitter` | `Chunk` exposes `id` and `sentence_ids` (set of `S<n>`) |
| `ontology` | `o.tool(name)` gives kind read/write/respond; `o.kind(name)` gives `call_arg`/`target_id`/…; `o.value_type(name)` for items and subtypes; `o.with_added(items, subtypes) -> O` returns a copy; `ontology.validate(o)` returns problems so `draft` can keep "only new problems" |
| `stage2` | consumes `Rule` from here, not a dict |

covers: F4.15, F4.17, F4.18, F4.19, F4.20, F4.21, F4.22, F4.23, F4.24, F4.25, F4.26, F4.29, F4.30, F4.31, F4.32, F4.33, F4.34, F4.35, F4.36, F4.37, F4.38, F4.39, F4.40, F4.41, F4.42, F4.43, F4.44, F4.45, F4.46, F4.47, F4.48, F4.49, F4.50, F4.51, F4.52, F4.53, F4.54, F4.55, F4.61, F4.102, F4.103, F4.104, F7.1, F7.2, F7.3, F7.4, F7.5, F7.6, F7.7, F6.87, F2.12, F2.15; context only: F4.56, F4.57, F4.58, F4.59, F4.60 (concrete airline example rules and items: data for tests of `formula` and `draft_checks`, no new draft rule).


=== contracts/draft_checks.md ===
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

@dataclass(frozen=True)
class ClearedSkip:        # a bad skip that was cleared (B40)
    item: str
    skip_value: bool

@dataclass(frozen=True)
class CheckWarning:       # one line for warnings.jsonl (B46)
    kind: str             # derived_from_replaced | unchecked_read | skip_cleared | part_stubbed | part_dropped
    part: str             # part name or global rule id
    detail: str

@dataclass
class Outcome:
    draft: dict                      # the fixed draft: stubs carry broken keys, dropped parts removed
    applied: Applied | None          # draft.apply_draft(outcome.draft, o, rules, chunk_id); None when lost
    stubs: list[StubRecord]
    dropped: list[DropRecord]
    cleared_skips: list[ClearedSkip]
    warnings: list[CheckWarning]
    unchecked_reads: int             # field-check sites logged as unchecked, after the last round
    rules_reaching_stub: list[str]   # global ids of kept rules whose closure reaches a stub
    rounds: int
    lost: str | None                 # chunk-level fault text, else None (B2)

def check_and_fix(draft: dict, o: O, rules: list[Rule], chunk: Chunk) -> Outcome:
    """Run check rounds to a fixpoint; stub or drop failed parts; never mutate inputs."""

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

## Seam requests

1. **ontology / stage2**: allow an optional `cleared_skip_value` (bool or null) on `non_code` items, or tell `draft_checks` where else the kept value goes (B41). `stage2` must read it.
2. **draft**: `validate_draft` returns structured problems `Problem(part: PartRef | None, code: str, text: str, structural: bool)` with `part=None` for chunk-level faults. It must not run rule 7 (merge) or rule 9 (binding); this module owns them (B25, B37).
3. **draft**: a pure `merge(draft, o, rules, chunk_id) -> Applied` that merges with no validation and honors the runner keys `broken`, `broken_reason`, `cleared_skip_value`. `apply_draft` must also honor them and must produce the O stub record (`broken`, `broken_reason`, no content checks).
4. **draft**: name the fields of `Applied` (`o`, `rules`) and the type `Rule`.
5. **ontology**: `validate` problems carry `record` (name), `field` (`expr`, `skip`, `test`, `key_args`, `derived_from`, `question`, …) and `code`, so a skip problem can be told from an expression problem (B25, B33).
6. **formula**: `check_expr(expr, scope) -> list[str]` (empty = ok, never raises); `names_used(expr, scope) -> set[str]` (O names only); `polarity(parsed_condition, atom) -> "pos" | "neg" | "both" | None`.
7. **helpers**: `check_helper(src, name, params) -> list[str]` (empty = ok).



=== contracts/envload.md ===
## Interface

```python
class EnvLoadError(Exception): ...          # any load error except "no package"

@dataclass(frozen=True)
class DomainInputs:
    domain: str
    policy_text: str                         # file text, unchanged
    has_package: bool                        # False only when envs/<domain>/ does not exist
    tables: dict[str, dict[str, Any]]        # stem -> {key: record}; {} when no package
    tools: list[dict[str, Any]]              # get_info() dicts; [] when no package
    def fresh_db(self) -> dict[str, dict[str, Any]]: ...   # deep copy of tables; tool code mutates it
    def run_tool(self, db: dict, name: str, args: dict) -> str: ...  # run one tool on db, like the env's step

def load_domain(domain: str, *, env_root: Path | None = None,
                policy_path: Path | None = None) -> DomainInputs: ...
```

- `load_domain`: read policy, tables, tool schemas and tool code once; return everything frozen.
- `fresh_db`: new deep copy of the start data each call; the caller owns it.
- `run_tool`: run the named tool on `db` in place; return the output text; never raises for a bad tool or a tool exception.

## Seam requests

none. Doubts for the lead: (1) `state` needs `fresh_db`/`run_tool` on `DomainInputs`; the map lists only `load_domain -> DomainInputs`, so this is a field-level addition. (2) With no package, `tools=[]`: stage0 then has no tools. Spec F6.95 gives only an empty DB.

covers: F0.2, F1.1, F9.2, F6.96, F6.97, F6.98


=== contracts/fact_eval.md ===
## Interface

```python
@dataclass(frozen=True)
class Fault:
    kind: str            # see fault table
    part: str | None     # part id, or None for fact level
    detail: str

@dataclass(frozen=True)
class FactResult:
    name: str
    value: bool                              # always a real bool
    how: Literal["combine", "skip", "blocking_value", "allow"]
    fault: Fault | None                      # set iff how == "blocking_value" because of a fault
    parts: Mapping[str, bool | None]         # None = part not evaluated
    question: QResult | None                 # set iff the question part ran or was set
    allowed_unclear: bool                    # True iff how == "allow" (guard logs every one)

@dataclass
class EvalContext:
    db: DbView                    # state module: .label, .shown, .events, .today, row lookups
    pending: Pending              # questions module type: .action, .args, .reply_text
    windows: Windows | None       # window module; None means no window available
    backend: Backend | None       # None = no answers hook
    set_answers: Mapping[str, Answer] = {}   # question id -> "yes"|"no"
    cache: MutableMapping[str, str] | None = None

class FactBook:
    def __init__(self, compiled: Compiled, o: O, helpers: HelperSet) -> None:
        """Parse every combine and compile every part once; raise FactBookError on a bad file."""
    def evaluate(self, names: Sequence[str], ctx: EvalContext) -> dict[str, FactResult]:
        """Evaluate the named facts in the given order, once each, for one check."""
    def blocking_value(self, name: str) -> bool:
        """The stored blocking value of a fact."""

class FactBookError(ValueError): ...
class UnknownFact(KeyError): ...
```

`Compiled` = stage2 object: `.facts: Mapping[str, FactEntry]`, `.questions: Mapping[str, Mapping]` (key = `K` id). The part and combine shapes are in Files.

## Seam requests

| To | Need |
|---|---|
| `formula` | `evaluate(expr, env)` raises one named fault exception carrying `kind` and `detail` for every blocking-value row (name it `FormulaFault`), and returns the raw value otherwise. `eval_condition` must accept lazy parts (`Callable[[], bool]` per atom) and short-circuit left to right. |
| `stage2` | Writes the combine strings exactly as B17. Writes event parts as `log_event` objects, not expressions. A stub fact has one part `a` with `expr: "v5_broken('<name>')"`. |
| `state` | `DbView` exposes `.label`, `.events` (items with `.tool`, `.args`, `.ok`-derived flag or the raw output) and row lookups that raise `FormulaFault(kind="missing_object")` on a missing row. |
| `helpers` | `HelperSet.call` raises `TypeError` for any helper failure; has `.names`; has a scope context manager `.scope()`. |
| `window` | `Windows` as in `questions` seam request. |



=== contracts/formula.md ===
## Interface

```python
# check.py
@dataclass(frozen=True)
class Scope:                      # what a name may mean
    types: frozenset[str]         # O type names (first arg of db/db_all/shown/shown_all)
    names: frozenset[str]         # O item names usable as bare values
    helpers: Mapping[str, int]    # O helper name -> exact parameter count
    actions: frozenset[str]       # O action names (events(tool=...))
    @classmethod
    def from_o(cls, o: "O") -> "Scope": ...      # build from the ontology

@dataclass(frozen=True)
class Problem:
    kind: str                     # one of the check kinds in B20-B23
    detail: str                   # short plain text, names the offending piece

FUNCTIONS: Mapping[str, FunctionSpec]            # name -> (min_args, max_args, keywords, note)
REFUSED_OPERATORS: tuple[str, ...]               # "@ & | ^ << >> ~ unary +"
REFUSED_FORMS: Mapping[str, tuple[str, ...]]     # label -> >=2 sample expressions (NODE_SAMPLES)
VALUES: tuple[str, ...] = ("args", "today")

def check_expr(expr: str, scope: Scope) -> list[Problem]: ...
    """Return every problem; an empty list means the expression is in the language."""
def names_used(expr: str, scope: Scope) -> list[str]: ...
    """Sorted distinct O item names the expression reads as bare values."""
def parse_expr(expr: str) -> "ast.Expression": ...
    """Parse only (mode 'eval'); raises FormulaSyntaxError. For field checks in draft_checks."""

# evaluate.py
class ReadUnknown(Exception): ...                # a Reader raises this: "I cannot answer"
class Reader(Protocol):
    def db(self, kind: str, oid: object) -> dict | None: ...
    def db_all(self, kind: str) -> list[dict]: ...
    def shown(self, kind: str, oid: object) -> dict | None: ...
    def shown_all(self, kind: str) -> list[dict]: ...
    def events(self, tool: str | None = None, ok: bool | None = None) -> list[dict]: ...

@dataclass
class Env:
    scope: Scope
    args: dict                                   # the pending call's arguments
    today: "datetime | None"                     # policy time, None if the domain has none
    names: Mapping[str, object]                  # values of O item names
    helpers: Mapping[str, Callable[..., object]] # helper name -> callable (raises on any error)
    reader: Reader

@dataclass(frozen=True)
class Outcome:
    value: bool | None                           # the bool when not blocked, else None
    blocked: bool
    kind: str | None                             # one blocking kind from B-table 2, else None
    detail: str

def evaluate(expr: str, env: Env) -> Outcome: ...
    """Check, then run. Never raises. Any fault gives blocked=True."""

# condition.py
Cond = Atom | Const | Not | And | Or            # frozen dataclasses
def parse_condition(text: str) -> Cond: ...
def atoms(tree: Cond) -> list[str]: ...         # distinct, first-appearance order
def eval_condition(tree: Cond, values: Mapping[str, bool]) -> bool: ...
def polarity(tree: Cond) -> dict[str, str]: ... # atom -> "pos" | "neg" | "both"
def blocking_direction(pol: str) -> bool | None: ...   # "pos"->False, "neg"->True, "both"->None

# language_spec.py
BEGIN_MARK: str; END_MARK: str
PROMPT_CLAIMS: tuple[tuple[str, str, str | None], ...]  # (claim, expression, expected check kind or None)
def language_section() -> str: ...              # the prompt text, generated from the tables above
```

## Seam requests
- `ontology`/`stage0`: `Scope.from_o` needs `o` to list types, item names (not helpers), helper names with parameter counts, and action names. If `O` offers these under other names, tell me the names. Otherwise I will build them from `o.tool`, `o.item`, `o.kind`.
- `guard`/`fact_eval`: supply a `Reader` that raises `ReadUnknown` on the empty DB `[pending X.4]`. `events` returns list of dicts; the dict keys are `state`'s business and formula does not read them.
- `helpers`: `HelperSet.call(name, args)` must raise on every error. `Env.helpers` wraps it as `lambda *a: hs.call(name, list(a))`.
- `stage2`: `eval_condition` is strict (B31); use `blocking_direction` for the twin decision.

covers: F4.27, F4.28, F4.64, F4.67, F4.68, F4.69, F4.70, F4.71, F4.72, F4.73, F4.74, F4.75, F4.76, F4.77, F4.78, F4.79, F4.80, F4.81, F4.82, F4.83, F4.84, F4.85, F4.86, F4.87, F4.88, F4.89, F4.90, F4.91, F4.92, F4.93, F4.94, F4.95, F4.96, F4.97, F4.98, F4.99, F4.100, F7.34, F7.35, F7.36, F7.37, F1.6 (context only: the three things a test reads are the three Reader/`args` sources here; the choice of source belongs to `stage2`), F9.5, F9.9, F9.11 (context only: "more v4-file edits" is a ticket list, not a rule; its content is F4.90–F4.94, all covered)


=== contracts/guard.md ===
## Interface

```python
from dataclasses import dataclass, field
from typing import Any, Callable

class GuardLoadError(Exception): ...        # compiled/ unusable; .problems: list[str]

@dataclass(frozen=True)
class CheckRecord:
    step: int                    # index into conv.steps
    tool: str                    # real name as the agent wrote it ("respond" for a reply)
    action: str | None           # O action name; None only for an unknown tool
    decision: str                # "allow" | "block" | "pending"
    reason: str | None           # "no_rule" | "unknown_tool" | "rule_failed" | "guard_error" | "pending" | None
    rules: list[str]             # selected rule ids, integer order
    failing_rules: list[str]
    facts: dict[str, dict]       # atom -> {"value": bool, "source": str}
    questions: list[dict]        # copied from fact_eval, one per question asked
    db: str | None               # "live" | "rebuilt" | "empty_db" (state label)
    allows: list[dict]           # every on_unclear=allow taken
    errors: list[str]            # faults that gave a blocking value
    pending: list[str]           # answer keys still missing (decision "pending")
    message: str | None          # block text for the agent, else None
    def to_json(self) -> dict: ...  # key order as in Files

class Guard:
    @classmethod
    def load(cls, dir: str, *, backend: "Backend", state_source: "StateSource",
             words: "set[str] | None" = None) -> "Guard": ...  # read compiled/, validate, build
    def check(self, conv: "Conversation", i: int) -> CheckRecord: ...  # decide step i; read-only on conv
    @property
    def compiled(self) -> "Compiled": ...

class EpisodeGuard:                   # online protocol seam (vendor episode loop)
    def __init__(self, guard: Guard, *, make_conversation: Callable[[list[dict]], "Conversation"] = ...): ...
    def new_episode(self) -> dict: ...                                   # fresh state
    def check(self, state: dict, executed: list[dict], msg: dict, index: int) -> dict: ...  # rec dict
    def commit(self, state: dict, rec: dict) -> None: ...                # call ran: advance state
```

## Seam requests

| To | Request |
|---|---|
| `fact_eval` | Publish `FactResult` fields: `value: bool \| None`, `source: str`, `questions: list[dict]`, `allows: list[dict]`, `errors: list[str]`, `pending: list[str]`. `evaluate` must not raise on `AnswerPending`/`StaleAnswer`; it returns `value=None` and the keys in `pending`, and keeps evaluating the other names (so one round collects every missing answer). |
| `fact_eval` | Publish the `ctx` type: `FactContext(step, db: DbView, windows_fn, backend, cache)`. The guard builds it. Name the `windows` call it needs. |
| `conversation` | `Conversation.steps[i]` exposes `kind` (`call` or `respond`), `name` (real), `args` (dict), `text`, `index`. `Conversation` can be built from `(executed, msg)` for B24. |
| `state` | Name one error class for a failed replay or env load (`StateError`), so `replay` can catch it per conversation. `DbView.label` is `live`, `rebuilt` or `empty_db`. |
| `ontology` | `o.tool_by_real(name) -> Tool \| None` returns `None` for an unknown name, and the O name is on the result. |
| `stage2` | `Compiled` exposes `rule_set`, `facts`, `questions`, `rule_table`, `o`, `policy_text`. |
| `formula` | `parse_condition(text) -> tree`, `atoms(tree) -> list[str]` in left-to-right order, `eval_condition(tree, {atom: bool}) -> bool`. |



=== contracts/helpers.md ===
## Interface

```python
MAX_LINES: int = 80; MAX_CHARS: int = 4000; MAX_NODES: int = 600
ALLOWED_MODULES: tuple[str, ...]            # ("datetime", "math")
ALLOWED_BUILTINS: frozenset[str]            # 31 names, see B13
ALLOWED_EXCEPTIONS: frozenset[str]          # 8 names, see B13
REFUSED_NAMES: frozenset[str]               # exact list, see B11
REFUSED_ATTRS: frozenset[str]               # exact list, see B12
REFUSED_ATTR_PREFIXES: tuple[str, ...]      # ("_", "co_", "f_", "gi_", "cr_", "ag_", "tb_")

def check_helper(src: str, name: str, params: list[str]) -> list[str]:
    """Static problems of one helper source, [] when fine. AST only, nothing runs, never raises."""

class HelperError(TypeError):
    """Raised by HelperSet.call for every failure. A TypeError so the evaluator takes its type_error path."""

class HelperSet:
    @classmethod
    def from_o(cls, o) -> "HelperSet": """Build from the `helper` items of an O object."""
    @classmethod
    def from_items(cls, items: Iterable[Mapping]) -> "HelperSet": """Build from dicts with keys name, params, python."""
    def names(self) -> list[str]:               """Helper names in item order (including ones that failed the check)."""
    def has(self, name: str) -> bool:           """True when the name is a helper of this set."""
    def params(self, name: str) -> tuple[str, ...]:  """Argument names; KeyError when unknown."""
    def problems(self) -> dict[str, list[str]]: """name -> static problems, only for helpers that failed the check."""
    def call(self, name: str, args: Sequence[Any]) -> Any:
        """Run one helper on deep copies of args; any failure raises HelperError."""
```

`HelperSet` is immutable after construction. It holds no thread or context state.

## Seam requests

| to | request |
|---|---|
| `ontology` | `o.items` must be iterable and expose each record's `kind`, `name`, `params`, `python` (or give `o.helper_items()`), so `from_o` can read them |
| `formula` | take helper arity and names from `HelperSet.names()` / `params()`; treat `HelperError` (a `TypeError`) as the type_error path |

covers: F4.109, F4.110, F4.111, F4.112, F4.113, F4.114, F4.115, F4.116, F4.117, F4.118, F4.119, F4.120, F4.121, F4.122, F4.123, F4.127, F4.129, F6.18, F6.19, F6.20; F4.128 is context only: void, v4 is deleted, no registry exists (B17 states the check is absent).


=== contracts/ontology.md ===
## Interface

```python
# v5/ontology/__init__.py
class OntologyFormatError(Exception):
    problems: list[str]                         # shape problems, one line each

class O:                                        # one parsed O file (plain dataclasses, no I/O)
    schema_version: int; domain: str; about: str | None
    types: list[Type]; subtypes: list[Subtype]; tools: list[Tool]; items: list[Item]
    def tool(self, name: str) -> Tool | None            # by safe name
    def tool_by_real(self, real: str) -> Tool | None    # by `original`, else `name`
    def item(self, name: str) -> Item | None
    def type(self, name: str) -> Type | None
    def subtype(self, name: str) -> Subtype | None
    def kind(self, name: str) -> str | None             # "type"|"subtype"|"db_field"|...|"helper"|None
    def edges(self) -> list[tuple[str, str, str]]       # (edge kind, from, to)
    def value_type(self, name: str) -> str | None       # None for a helper or unknown name
    def actions(self) -> list[Tool]                     # every tool, read and write, plus respond
    def to_dict(self) -> dict                           # fixed key order, nulls kept for kind keys

def from_dict(d: dict) -> O                     # strict shape; raises OntologyFormatError
def load(path: str | Path) -> O                 # read JSON, then from_dict
def save(o: O, path: str | Path) -> None        # stable text: indent 2, trailing newline
def validate(o: O, *, content_check: Callable[[O], list[str]] | None = None) -> list[str]
def validate_dict(d: dict, *, content_check=None) -> list[str]   # shape + meaning on parsed JSON; never raises
def wording_warnings(o: O) -> list[str]         # `second` equal to or not shorter than `question`

# v5/ontology/names.py
RESERVED: frozenset[str]
def is_name(s: str) -> bool                     # ^[a-z][a-z0-9_]*$ and not reserved
def safe_name(s: str) -> str
def singular(s: str) -> str
def tool_names(real_names: list[str]) -> dict[str, str]           # real -> safe, schema order
def type_name(raw: str, taken: set[str], *, parent: str | None = None) -> str
def item_name(prefix: str, path: str, taken: set[str]) -> str
```

`Type`, `Subtype`, `Tool`, `Arg`, `Field`, `Item` are dataclasses with exactly the keys in Files. `content_check` is the seam for the expression, question-wording and helper checks that live in `formula` and `helpers`.

## Seam requests

- `formula`/`helpers`: one function `content_problems(o) -> list[str]` that `build`, `draft_checks` and `stage2` pass as `content_check`. It covers B56 and the expression, `skip`, helper and subtype-test checks, and it skips broken records itself. `ontology` cannot import `formula` (map: no dependencies).
- `stage0`: call `names.tool_names` once for all tools, never one by one (B20, 22 need the whole list).

covers: F3.1, F3.2, F3.5, F3.7, F3.8, F3.9, F3.10, F3.20, F3.21, F3.22, F3.23, F3.26, F3.28, F3.29, F3.30, F3.32, F3.33, F3.34, F3.35, F3.36, F3.40, F3.46, F3.61, F3.62, F3.90, F3.91, F3.95, F3.96, F3.97, F7.10, F7.11, F1.2, F2.9


=== contracts/paid_gate.md ===
## Interface

```python
class PaidCallRefused(Exception): ...          # raised by every blocked path; message names the path

class Gate:
    def refused(self) -> list[Refusal]: ...    # every refusal so far, in order (counter)
    def count(self) -> int: ...                # len(refused())
    def reset_counter(self) -> None: ...       # clears the list only; guards stay on

@dataclass(frozen=True)
class Refusal:
    seq: int; path: str; detail: str           # path in {"socket","imds","client","litellm","tgr_judge","user_sim","forbidden_read","other"}

def install(*, forbid_reads: Sequence[str] = ()) -> Gate: ...   # idempotent per process; returns the one Gate
def refuse(what: str) -> NoReturn: ...         # record a refusal and raise PaidCallRefused(what)
def assert_tgr_safe(rule_set: Any, config: Mapping[str, Any]) -> None: ...  # raise PaidCallRefused unless TGR flags avoid its LLM calls
```

## Seam requests

none

covers: F8.5 (B1, B18, B19, B24). Context only: inventory a §5.5, §5.6, §6 and b §0, 1.6, 1.8, 3.2 (sources of B3–B15, B21). U9 stated in Not in scope.


=== contracts/questions.md ===
## Interface

```python
Answer = Literal["yes", "no", "unclear"]
Outcome = Literal["yes", "no", "unclear_allow", "unclear_block", "error", "pending"]  # "pending" is never returned: AnswerPending/StaleAnswer propagate

@dataclass(frozen=True)
class CallLog:                     # one backend call (or cache hit)
    wording: Literal[1, 2]         # 1 = entry["question"], 2 = entry["second"]
    window: Literal["first", "retry"]
    key: str                       # sha256 hex, also the Backend.complete key
    cached: bool
    status: Literal["yes", "no", "unclear", "quote_failed", "invalid"]   # derived, never trusted from a file
    quote: str | None

@dataclass(frozen=True)
class QResult:
    qid: str                       # "K1"..
    outcome: Outcome
    answer: Answer | None          # final answer before on_unclear; None on error
    branch: Literal["set_answer", "empty_window", "yes_first", "no_first", "retry", "second", "error"]
    calls: tuple[CallLog, ...]     # 0, 1 or 2 items
    quote: str | None              # quote of the deciding yes, else None
    window_kind: str               # Windows.kind, e.g. "generic_v5"
    allow_value: bool | None       # set only when outcome == "unclear_allow"
    detail: str                    # "" or the reason text for error / unclear_block

def ask(entry: Mapping, pending: Pending, windows: Windows, backend: Backend | None,
        *, set_answer: Answer | None = None, cache: MutableMapping[str, str] | None = None) -> QResult:
    """Answer one question item at one check: at most 2 calls, quote-checked, on_unclear applied."""

def render_request(entry: Mapping, pending: Pending, window: Window, wording: Literal[1, 2]) -> dict:
    """Build {"system": str, "user": str}; pure."""

def request_key(entry: Mapping, wording: Literal[1, 2], request: dict) -> str:
    """sha256 hex of JSON [qid, wording, system, user]; the cache key and the Backend key."""

def parse_answer(raw: str) -> tuple[Answer, str, str] | None:
    """Strict parse of the model reply to (answer, quote, missing); None = invalid."""

def quote_ok(quote: str, speaker: str, window: Window, pending: Pending) -> bool:
    """True when the quote passes the quote check for that speaker in that window."""

SYSTEM_PROMPT: str                 # text in "Files"
```

`Pending` (guard builds): `.action: str` (O action name), `.args: Mapping[str, Any]` (O arg names), `.reply_text: str | None` (set only for `respond`).
`Window` / `Windows` (window module): see Seam requests.
`entry` is one `questions.json` entry (stage2 owns the file). Fields read: see Files.

## Seam requests

| To | Need |
|---|---|
| `window` | `Windows` has `.first: Window`, `.retry: Window \| None`, `.kind: str`. `Window` has `.messages: Sequence[Msg]`, `Msg` has `.role` in `{"user","agent"}` and `.text: str`. |
| `backends` | `request` for `complete` is `dict` with keys `system`, `user`; the key is a sha256 hex string; the return value is raw text. `AnswerPending`, `StaleAnswer`, `BackendError` are importable. |
| `guard` | Builds `Pending(action, args, reply_text)`. |



=== contracts/replay.md ===
## Interface

```python
from dataclasses import dataclass

class ReplayError(Exception): ...               # bad arguments or bad input file; exit 2

@dataclass(frozen=True)
class SavedConv:
    id: str                    # "<set>/<domain>/<arm>/<task_index>#<row>"
    domain: str
    task_index: int | None
    messages: list[dict]       # OpenAI-style chat messages (see Files)

@dataclass(frozen=True)
class Select:
    limit: int | None = None            # first N after sorting
    tasks: tuple[int, ...] | None = None  # keep these task_index values only
    arms: tuple[str, ...] = ("none",)   # arm folder names under <domain>/

@dataclass
class ReplayResult:
    out_dir: str
    conversations: int
    checks: int
    decisions: dict[str, int]    # {"allow": n, "block": n, "pending": n}
    pending_keys: list[str]      # answer keys still missing, sorted, unique
    error_rows: int
    mismatches: list[str]        # from check_expectations; [] when none given
    exit_code: int               # 0, 1, 2, 3

def load_saved(path: str, *, select: Select | None = None) -> list[SavedConv]: ...  # read episodes.jsonl files
def replay(convs: list[SavedConv], guard: "Guard", *, out_dir: str,
           expect: dict | None = None) -> ReplayResult: ...              # run every check, write files
def check_expectations(rows: list[dict], expect: dict) -> list[str]: ...  # [] = all met
def bind_live(inputs: "DomainInputs", env: object) -> "StateSource": ...  # online seam: live-DB state source
def main(argv: list[str] | None = None) -> int: ...                      # CLI, returns exit code
```

CLI: `python -m v5.replay --compiled DIR --data PATH --out DIR [--domain D] [--backend file|fake] [--answers DIR] [--policy yes|no|unclear] [--limit N] [--tasks 1,2] [--arm none] [--expect FILE]`

## Seam requests

| To | Request |
|---|---|
| `paid_gate` | `install()` is idempotent and returns the one `Gate`. |
| `backends` | `FileBackend(dir)` and `FakeBackend(policy="yes")` constructors; `AnswerPending` and `StaleAnswer` carry the answer key in `.key`. |
| `state` | A `StateError` base class for replay and load faults; `source_for(inputs)` with no `live_env` gives the rebuilt or empty source. |
| `conversation` | `parse(messages)` raises a named error (`ConversationError`) on bad input. |
| `envload` | `load_domain(domain)` signals "no package" in a way `replay` can read (the empty-DB case is handled in `state`; replay only needs `EnvLoadError` for the rest). |
| `guard` | `CheckRecord.to_json()` has the key order given in the guard contract. |



=== contracts/splitter.md ===
## Interface

```python
@dataclass(frozen=True)
class Sentence:
    id: str            # "S1", "S2", ... over the whole policy
    text: str

@dataclass(frozen=True)
class Chunk:
    index: int         # 0-based, in policy order
    title: str         # heading text without `#`; "" for a chunk with no heading
    sentences: tuple[Sentence, ...]

def split(policy_text: str) -> list[Chunk]: ...
def numbered(chunks: list[Chunk]) -> str: ...
```

- `split`: policy text → chunks with global sentence ids.
- `numbered`: chunks → the text of `policy.txt` and of the Stage 1 user part; works for a one-chunk list.

## Seam requests

none. Doubts: B2 (heading-like test) and B19 (line format) are lead choices; `stage1` and `stage2` must parse ids as `S<digits>`.

covers: F4.1, F4.2, F4.3, F4.4, F4.5, F4.6, F4.7, F4.8, F4.9, F4.10, F4.11, F2.11


=== contracts/stage0.md ===
## Interface

```python
def build_o(inputs: "DomainInputs", tags: "TagResult") -> tuple["O", list[str]]: ...
    """Make O and the Stage 0 log lines (tagger lines first). Deterministic. Raises Stage0Error on bad inputs."""

def safe_name(raw: str) -> str: ...
    """camelCase -> camel_case, other chars -> '_', lower case, 'n_' before a leading digit or '_'."""

def singular(name: str) -> str: ...
    """The singular rule of B9."""

class Stage0Error(ValueError):
    problems: list[str]
```

`inputs` fields used (from `envload.DomainInputs`): `domain: str`; `tables: dict[str, dict[str, Any]]` (top-level data file stem → `{record key: record}`, file order); `tool_schemas: list[dict]` (shape of `tagger.md`, schema order). `tags` is `tagger.TagResult`. The returned `O` is `ontology.O`; `build_o` builds a dict and calls `O.from_dict`.

## Seam requests

- `ontology`: `validate` must accept a write tool with `effect`, `target_type`, `target_arg`, `target_source` all null (unknown effect, F3.58). Today OF:59,182 requires `effect` in {create, update}. Update: `target_arg` is an arg that refers to `target_type`; that applies only when `effect == "update"`.
- `ontology`: top-level `about` may be null.
- `ontology`: `O.from_dict` accepts the dict `build_o` makes (key order free).
- `envload`: `DomainInputs` carries `domain`, `tables` (file stem → `{key: record}`, file order) and `tool_schemas` (list in schema order).
- `build`: pass `TagResult` straight in; write `stage0.log` from the returned lines.

covers: F3.3, F3.4, F3.6, F3.11, F3.12, F3.13, F3.14, F3.15, F3.16, F3.17, F3.18, F3.19, F3.24, F3.25, F3.27, F3.37, F3.38, F3.39, F3.41, F3.42, F3.43, F3.44, F3.45, F3.55, F3.56, F3.57, F3.58, F3.59, F3.60, F3.77, F3.84, F3.85, F3.86, F3.87, F3.88, F3.89, F3.92, F3.93, F3.94, F7.48, F0.3, F2.6, F2.7, F2.8, F2.10, F2.45, F9.1. Not in a B line by id: F3.27 is context for the guard (B23 only fixes the `text` name). F3.38 and F3.39 are in B25. F3.94 is the example of B43.


=== contracts/stage1.md ===
## Interface

```python
# stage1/__init__.py
@dataclass(frozen=True)
class Stage1Result:
    status: str                  # "complete" | "incomplete"
    o: O                         # final O (input O is never changed)
    rules: list[dict]            # global-id rule dicts, in apply order (exception rules still in the list)
    lost_chunks: list[str]       # chunk ids, chunk order
    lost_sentences: list[str]    # "S<n>" of the lost chunks, policy order
    events: list[dict]           # warnings, fix-ups, drops, stubs: {stage, chunk, part, kind, detail}
    drafts: dict[str, dict]      # chunk id -> draft as applied (after checks), for the log
    calls: int                   # backend calls made

class Stage1Interrupted(Exception):   # base: .status, .chunk_id, .partial (Stage1Result so far)
class Stage1Aborted(Stage1Interrupted):   # status "aborted at <chunk>"; __cause__ = the backend error
class Stage1Pending(Stage1Interrupted):   # status "pending at <chunk>"; __cause__ = AnswerPending

def run_stage1(chunks: list[Chunk], o: O, backend: Backend) -> Stage1Result:
    """Run every chunk in order: one call, parse, check, apply."""

# stage1/prompt.py
PROMPT_VERSION: str                       # bumped on every prompt edit (one batch per edit, F7.66)
def system_prompt(o: O) -> str:           # static blocks + generated language section + reserved names
def user_prompt(o: O, chunk: Chunk, rules: list[dict]) -> str:   # chunk, O so far, earlier rules
def build_request(o: O, chunk: Chunk, rules: list[dict]) -> dict:
    """{"system": str, "user": str, "schema": dict} handed to Backend.complete."""
```

Backend key for chunk `C2`: `stage1_C2`.

## Seam requests

| To | Request |
|---|---|
| `splitter` | `Chunk` has `.id` (`"C2"`), `.title`, `.sentences` (each with `.id` `"S5"` and `.text`). `numbered([chunk])` renders only that chunk, one `S<n> <text>` line per sentence. |
| `draft` | `from_dict` raises `DraftError` for exactly the U10 faults (B9) and for nothing else; field-level faults go to `validate_draft`. `json_schema() -> dict` for the structured-output schema. `Applied` has `.o`, `.rules`, `.events`. |
| `draft_checks` | `Outcome` has `.draft` (after stubs and drops), `.events` (list of `{stage, chunk, part, kind, detail}`), `.dropped_rules`, `.dropped_helpers`, `.stubs`. `build` needs the drop and stub lists for the gates; `Stage1Result.events` carries them. |
| `backends` | `Backend.complete` accepts a dict request with keys `system`, `user`, `schema`. A blank file answer raises `AnswerPending`; the real adapter raises `BackendError` on empty, refused or not-completed replies. |
| `ontology` | `O.to_dict()` keeps file order. `names.RESERVED` is iterable. |
| `build` | Catch `Stage1Interrupted`, write the summary from `.partial`, then exit 2 or 3 (or re-raise `__cause__` for abort). |



=== contracts/stage2.md ===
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
    reason: str        # free text, first words are a fixed kind: "unbound name", "reaches broken <n>", "skip reads a question", "kept skip value is blocking", "unknown name"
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
    arg: str           # arg path of the action that holds the id (via "arg"), or its target_arg (via "fk")
    field: str | None  # foreign-key field path of the target type (via "fk"), else None
```

Input shapes assumed from other modules (see Seam requests): `Rule` (from `draft.apply_draft`): `id` (global `<chunk_id>.<local>`), `chunk_id`, `action` (O action name), `condition`, `sentences`, `description`, `exception_of` (global id or None), `exception_subtype`. `Chunk`: `id`, `sentences` (each `.id` `"S<n>"`, `.text`).

## Seam requests

- `formula`: `parse_condition(text)`, `atoms(cond) -> list[str]`, `polarity(cond) -> {atom: set of +1/-1}` (+1 = even NOT). Add `rewrite_events_tools(expr: str, rename: Mapping[str, str]) -> str` (rewrites only constant `tool=` arguments of `events(...)`, B20) and `names_used(expr, scope)` usable on a skip/test text without O errors. [ref v4_formats]
- `ontology`: `wording_warnings(o) -> list[dict]` (B25), `O.save`, lookups `o.item(name)`, `o.tool(name)`, `o.kind(name)`, `o.subtype(name)`, and the record fields `broken`, `broken_reason`, `original`, `about`, `sentences`, `provenance`.
- `draft`: the applied rule record shape of the Interface (`id, chunk_id, action, condition, sentences, description, exception_of, exception_subtype`), global ids, input order = chunk order then draft order.
- `splitter`: `Chunk.id`, `Chunk.sentences[].id/.text`, `numbered(chunks)`.
- `build`: treat `Drop` as rule drop (exit 6); copy Stage 2 `Stub`s with an `unbound name` reason into summary `problems`; write `warnings.jsonl` from `Compiled.warnings`.
- `fact_eval`/`guard`: use `stage2.bind_sources` for binding; do not redo it. The guard must read the skip part `b` as "skip taken" and short-circuit before asking (B17). `allow` values are bools of the fact, not answer words.

covers: F4.105, F4.106, F4.107, F4.151, F4.153, F5.1, F5.2, F5.3, F5.4, F5.5, F5.6, F5.7, F5.8 (example: context only, shape shown in Files), F5.9, F5.10, F5.11, F5.12, F5.13, F5.14, F5.15, F5.16, F5.17, F5.18, F5.19, F5.20, F5.21, F5.22, F5.23, F5.24 (example: context only, covered by B15/B22/B23/B27 and the facts example), F5.25, F5.26, F5.27, F5.28, F5.29, F5.30, F5.31, F5.32, F5.33, F5.34, F5.35, F5.36, F5.38, F5.39, F5.40, F5.41, F7.12, F7.13, F7.14, F7.17, F7.53, F2.16 (context only: statement that Stage 2 is code), F2.20, F9.7


=== contracts/state.md ===
## Interface
```python
DbLabel = Literal["live", "rebuilt", "empty_db"]

class StateError(Exception): ...            # replay raised, or bad live_env
class StateUnknown(Exception): ...          # a read that cannot be answered -> caller takes the blocking value

def source_for(inputs: DomainInputs, o: O, *, live_env: LiveEnv | None = None) -> StateSource:
    """Pick the DB source: live_env given -> live; inputs has env package -> rebuilt; else empty_db."""

class StateSource:
    label: DbLabel
    def at(self, conv: Conversation, i: int) -> DbView:
        """DB view for the check of step i of conv."""

class DbView:
    label: DbLabel
    today: datetime | None
    def db_get(self, kind: str, oid: str | int) -> dict | None:
        """Record of O type `kind` with that id, or None. Deep copy."""
    def db_all(self, kind: str) -> list[dict]:
        """All records of O type `kind`. Deep copies."""
    def shown_get(self, kind: str, oid: str | int) -> dict | None:
        """Latest version of the record shown in an earlier tool output, or None."""
    def shown_all(self, kind: str) -> list[dict]:
        """All latest shown records of `kind`, in first-shown order."""
    def events(self, tool: str | None = None, ok: bool | None = None) -> list[dict]:
        """Earlier executed calls, oldest first, filtered by O action name and success."""

class LiveEnv(Protocol):                    # shape only; bound by replay.bind_live
    data: dict                              # the env's own DB tables, read at each read
```

## Seam requests
1. `source_for` needs `o` (types, id fields, `original`, `nested_in`). Map row 16 shows `source_for(inputs, *, live_env=None)`. Request: `source_for(inputs, o, *, live_env=None)`. Owner: lead / `guard`, `replay` callers.
2. `envload.DomainInputs` must expose `has_env: bool`, `today: datetime | None`, `fresh_db() -> dict`, `invoke(db, real_name, args) -> str`. Owner: `envload`.
3. `conversation`: `executed_before(i)` items need `tool` (real name), `args`, `ok`, `output`, `pos` (index in the message list). Owner: `conversation`.
4. `formula`/`fact_eval`: any exception from a lookup, `StateUnknown` included, maps to the blocking value. Owner: `formula`.

Doubts: (a) B20 shown extraction is not defined by the spec; the rule is mine. (b) Nested-type walk (B19) is generic and unchecked against real tables.

covers: F6.5, F6.93, F6.94, F6.95, F6.99, F6.100 (B-line: F6.100 stated in Not in scope, context only: no test against a real env), F7.44, F9.6, F2.22


=== contracts/tagger.md ===
## Interface

```python
Backend = "v5.backends.Backend"          # .complete(key: str, request: str) -> str

@dataclass(frozen=True)
class Tag:
    tag: str | None        # tagger path: exactly "read"|"update"|"create"|"unclear". Table path: the text as given, or None when no usable text
    target_arg: object     # as given (str or None normally; not checked here)
    target_type: object    # as given (str or None normally; not checked here)
    reason: object         # model's one-line reason, or None

@dataclass
class TagResult:
    source: str            # "table" | "tagger" | "none"
    tags: dict[str, Tag]   # key = REAL tool name. Complete (every schema tool) for "table" and "tagger"; empty for "none"
    log: list[str]         # plain-text lines, format below
    fallback_count: int    # number of log lines whose event is row_ignored, tool_unclear or answer_unusable
    request: str | None    # the prompt sent (tagger path only), for the run folder
    answer: str | None     # raw model answer (tagger path only), for the run folder

TAGGER_SYSTEM: str         # fixed system text of the prompt (Behavior B12-B14 fix required sentences)

def get_tags(domain: str, tool_schemas: list[dict], *, table: dict | None = None,
             backend: Backend | None = None) -> TagResult: ...
    """Table if given, else one backend call with key 'tag_<domain>', else no tags."""

def tagger_request(tool_schemas: list[dict]) -> str: ...
    """Build the full prompt text (system part + tool list); deterministic."""

def parse_answer(answer: str, tool_names: list[str]) -> tuple[dict[str, Tag], list[str]]: ...
    """Strict parse of one tagger answer into complete tags and log lines. Never raises on bad content."""

class TaggerError(ValueError): ...   # malformed tool_schemas only
```

`tool_schemas` item shape: `{"type": "function", "function": {"name", "description", "parameters"}}` (the tool's `get_info()` dict).

## Seam requests

- `backends`: `Backend.complete(key: str, request: str) -> str` takes the request as one text string (system part, blank line, tool JSON).
- `build`: write `TagResult.request` / `.answer` to `<run>/tagger/`; read `fallback_count` into the summary.

covers: F3.47, F3.48, F3.49, F3.50, F3.51, F3.52, F3.53, F3.54, F3.63, F3.64, F3.65, F3.66, F3.67, F3.68, F3.69, F3.70, F3.71, F3.72, F3.73, F3.74, F3.75, F3.76, F3.80, F3.81, F3.82, F3.83, F2.4, F9.3, F7.58. Context only: F2.5 (which real model answers is a backend/run choice; B30 notes it).


=== contracts/window.md ===
## Interface
```python
@dataclass(frozen=True)
class Pending:
    tool: str                 # O action name (`respond` for a reply)
    args: dict                # reply text is args["text"]

@dataclass(frozen=True)
class Msg:
    speaker: Literal["user", "agent"]
    text: str
    pos: int                  # index in the conversation's message list

@dataclass(frozen=True)
class Window:
    msgs: tuple[Msg, ...]     # conversation order; may be empty
    start: int | None         # pos of its first message, None when empty

@dataclass(frozen=True)
class Windows:
    main: Window
    retry: Window | None      # only when its start differs from main's
    kind: Literal["mention", "fallback", "empty"]
    floor: int | None         # pos of the floor call, None = no floor
    match_ids: tuple[str, ...]   # after the key filter, in found order

class WindowError(Exception): ...

def windows(conv: Conversation, i: int, pending: Pending, o: O, *,
            words: Collection[str] | None = None) -> Windows:
    """Window(s) for the pending step i. `words` replaces the system word list (tests)."""

def has_id(text: str, id_: str) -> bool:
    """True when `id_` is a whole token in `text`, case ignored."""

def key_ok(id_: str, words: Collection[str] | None) -> bool:
    """True when `id_` survives the key filter (length, letters-only, word list)."""
```
Constants: `SPAN = 8`, `MIN_KEY_LEN = 4`, `FALLBACK_USER_TURNS = 2`. `MAX_KEY_ARGS = 2` is a Stage 1 limit owned by `draft`, not used here. (F6.25)

Inputs from `conversation` (shape needed): `conv.talk_before(i) -> list[Msg]` (user and agent text messages before step `i`, tool calls and outputs removed); `conv.executed_before(i) -> list[Call]`, `Call` has `tool` (real name), `args`, `ok`, `pos`. From `ontology`: `o.tool_by_real(name)` gives `kind` (read/write/respond), `effect` (create/update/None), `target_arg`, `target_type`, and args with `path`, `refers_to`, `owner`.

## Seam requests
1. `conversation`: `Msg.pos` and `Call.pos` must share one index space (position in the message list), so "after the floor" is a comparison. `executed_before(i)` must include failed calls (with `ok` false), but not blocked ones.
2. `conversation`: an agent message with text and tool calls counts as agent talk for its text. Confirm.
3. `ontology`: `o.tool_by_real(name)` returns kind, effect, `target_arg`, args with `refers_to`/`owner`, or None.

Doubts: (a) read/reply floor match is exact text equality; the spec says "holds the id", not whether case is ignored (C6.2). (b) "known ids" count failed executed calls too (G6.21 says "executed"). (c) B26: "never earlier than the update floor" has no extra work to do for tools with no target arg. (d) B51 is user decision U6, pending.

covers: F6.8, F6.9, F6.24, F6.25, F6.26, F6.27, F6.28, F6.29, F6.30, F6.31, F6.32, F6.34, F6.35, F6.36, F6.37, F6.40, F6.41, F6.42, F6.43, F6.44, F6.45, F6.46, F6.47, F6.48, F6.49, F6.50, F6.51, F6.52, F6.53, F6.54, F6.55, F6.56, F6.57, F6.58, F6.59, F6.60, F7.46, F7.47, F9.4; context only: F6.38 (reason for the floor, used in B51/B56), F6.39 (tag doubts: owned by tagger/stage0, noted in B21 and Not in scope), F6.33 (owned by conversation, listed only for B26 of state)
