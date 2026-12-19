# formula

The formula language: a checker, a names-used reader, an evaluator with exact blocking-value rules, the rule-condition grammar, and the generated prompt section.
Files under `predicate_correctness/v5/formula/`: `check.py`, `evaluate.py`, `condition.py`, `language_spec.py` (plus `__init__.py` re-exports). Stdlib plus `helpers` and `ontology` types. No file or network access. [A2-X28]

Tag `[lead]` marks a line the spec is silent on. I chose the fail-closed reading. The lead should confirm those lines.
"Blocked" means: the expression has no usable value, and the caller (`fact_eval`) must use the fact's blocking value. `evaluate` never raises.
Public call rule: `evaluate` returns a bool or blocks. Any final non-bool value (number, string, date) blocks as `not_bool`. To test a number-valued function, compare it: `f(x) > 22.9`.
One exception: `evaluate(..., allow_value=True)` also returns a final int, float or text value (B17a). Only `fact_eval` passes it, for a code item read as a bare name.

## Interface

### check.py

```python
@dataclass(frozen=True)
class Scope:                      # what a name may mean
    types: frozenset[str]         # O type names (first arg of db/db_all/shown/shown_all)
    names: frozenset[str]         # O item names and subtype names usable as bare values [S23]
    helpers: Mapping[str, int]    # O helper name -> exact parameter count
    actions: frozenset[str]       # O action names (events(tool=...))
    @classmethod
    def from_o(cls, o: "O") -> "Scope": ...      # [S23] from o.types, non-helper items, o.subtypes, helper items (param counts), o.actions()

@dataclass(frozen=True)
class Problem:
    kind: str                     # one of the "Check kinds" list (Errors section) [A2-X28]
    detail: str                   # short plain text, names the offending piece

FUNCTIONS: Mapping[str, FunctionSpec]            # name -> (min_args, max_args, keywords, note)
REFUSED_OPERATORS: tuple[str, ...]               # "@ & | ^ << >> ~ unary +"
ACCEPTED_FORMS: Mapping[str, tuple[str, ...]]    # label -> sample expressions that pass check_expr (B37, B37a)
REFUSED_FORMS: Mapping[str, tuple[str, ...]]     # label -> >=2 sample expressions (NODE_SAMPLES)
VALUES: tuple[str, ...] = ("args", "today")

def check_expr(expr: str, scope: Scope) -> list[Problem]: ...
    """Return every problem; an empty list means the expression is in the language."""
def names_used(expr: str, scope: Scope) -> list[str]: ...
    """Sorted distinct O names the expression reads as bare values. Names outside `scope` are ignored. Raises FormulaSyntaxError on text that does not parse. [S16][S20]"""
def content_problems(o: "O") -> list["OProblem"]: ...
    """[S22] The `content_check` passed to `ontology.validate` by build, draft, draft_checks, stage2. Checks: see B45-B46. `OProblem.code` is the formula `Problem.kind`, or `helper_static`, or `derived_from`, or `bad_record`; `OProblem.field` is `expr`, `skip`, `test`, `python`, `derived_from`, `name` or `params` [L2][A2-X34]. Skips broken records. Calls `helpers.check_helper`."""
class FormulaSyntaxError(ValueError): ...        # [S16] one parse error class
def parse_expr(expr: str) -> "ast.Expression": ...
    """Parse only (mode 'eval'); raises FormulaSyntaxError [S16]. For field checks in draft_checks."""
```

### evaluate.py

```python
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
class EvalResult:                                # [S18] renamed from Outcome (Outcome belongs to draft_checks)
    value: bool | int | float | str | None       # the bool when not blocked, else None; int, float or text only with allow_value=True (B17a)
    blocked: bool
    kind: str | None                             # one blocking kind from B-table 2, else None
    detail: str

def evaluate(expr: str, env: Env, *, allow_value: bool = False) -> EvalResult: ...
    """Check, then run. Never raises. Any fault gives blocked=True. No FormulaFault exists; fact_eval turns blocked=True into its own Fault(kind, ...). [S17]
    allow_value=True: a final int, float or text value is returned, not blocked (B17a). Default False: bool only (B17)."""
```

### condition.py

```python
Cond = Atom | Const | Not | And | Or            # frozen dataclasses
def parse_condition(text: str) -> Cond: ...     # raises FormulaSyntaxError [S16]
def atoms(tree: Cond) -> list[str]: ...         # distinct, first-appearance order, takes a tree [S20]
def eval_condition(tree: Cond, values: Mapping[str, "bool | Callable[[], bool]"]) -> bool: ...  # [S19]
def polarity(tree: Cond) -> dict[str, Literal["pos","neg","both"]]: ... # an atom not in the tree is not a key [S20]
def blocking_direction(pol: str) -> bool | None: ...   # "pos"->False, "neg"->True, "both"->None
def rename_negated(text: str, atom: str, new: str) -> str: ...  # [L13] rename only occurrences of atom under an odd number of NOT
```

### language_spec.py

```python
BEGIN_MARK: str; END_MARK: str
PROMPT_CLAIMS: tuple[tuple[str, str, str | None], ...]  # (claim, expression, expected check kind or None)
RUNTIME_CLAIMS: tuple[tuple[str, str, "Env fixture", "bool | blocking kind"], ...]  # (claim, expression, env fixture, expected value or blocking kind) [A2-X32]
def language_section() -> str: ...              # the prompt text, generated from the tables above
```

## Behavior

### A. What the language is
- B1. An expression is one Python expression (parse mode `eval`) limited to the node set in B2. It is not full Python. `{}` stays out. (F4.64, F4.67)
- B2. Allowed nodes: constants (text, int, float, True, False, None); names; `list` and `tuple` displays; `x[key]` and `x[index]` including `x[-1]`; `x.get(k)` and `x.get(k, default)`; calls of FUNCTIONS and O helpers; comparisons; `and` `or` `not`; arithmetic; list comprehension; generator expression as the only argument of `min` `max` `sum` `any` `all`. (F4.75, F4.76, F4.77, F4.79, G4.3)
- B3. Bare names: `args`, `today`, O item names in `scope.names`, and comprehension loop variables. Any other name → problem `unknown_name`. (F4.68)
- B4. A helper name used as a bare value (not called) → problem `helper_as_value`. (G4.11)
- B5. FUNCTIONS table (name: args): `db` 2; `db_all` 1; `shown` 2; `shown_all` 1; `events` 0–1 positional plus keywords `tool`, `ok`; `date` 1; `hours_since` 1; `len` 1; `sum` 1; `any` 1; `all` 1; `min` 1–2; `max` 1–2; `abs` 1; `round` 1–2; `exists` 1. A wrong count → problem `arg_count`. (F4.69)
- B6. O helpers are callable with exactly `scope.helpers[name]` positional arguments. Any other callee (`str(x)`) → problem `unknown_function`. (F4.70)
- B7. Accepted comparisons: `==` `!=` `<` `<=` `>` `>=` `in` `not in` `is` `is not`. Accepted arithmetic: `+ - * / % // **` and unary minus. (F4.76, F4.77)
- B8. Refused operators: `@ & | ^ << >> ~` and unary plus → problem `refused_operator`. (F4.78)
- B9. Refused forms → problem `refused_form`: attribute access `x.name`; methods other than `.get` (`.lower()`); `a if c else b`; slices; `*x`; dict display; set display; set and dict comprehension; `lambda`; `:=`; f-strings. (F4.80)
- B10. Also refused, `refused_form` `[lead]`: bytes and complex literals, `await`, `yield`, keyword arguments except `tool` and `ok` on `events`, `**kwargs`, a comprehension target that is not a plain name, a loop variable that reuses `args`, `today`, a FUNCTIONS name, a helper name or an O item name [A2-X31 keeps this rule; stage1 P7 drops "no loop-variable rule"], a generator expression anywhere except as in B2. (F4.67; fail closed)
- B11. `db`, `db_all`, `shown`, `shown_all`: the first argument must be a text constant → else problem `type_not_constant`; the text must be in `scope.types` → else problem `unknown_type`. (G4.13, F4.71, F4.72)
- B12. [1e:8] `events(tool=X)` or `events(X)` (the one positional arg is `tool`): X must be a text constant in `scope.actions` (checked at build; a name that is not an O action makes the item a stub); `ok=` must be the constant True or False; anything else → problem `events_argument`; `tool` given both ways → `events_argument`. [AR-G2-F1] (G4.12, F4.73)
- B13. A syntax error or an empty text → problem `syntax`. A problem list never raises; `check_expr` collects all problems it finds. (F4.65)
- B14. The checker runs on every expression of every draft. A refused expression is never run. (F4.65, F4.66)
- B15. `names_used(expr, scope)` returns the sorted distinct names in `scope.names` that appear as bare values. It leaves out `args`, `today`, loop variables, FUNCTIONS and helper names. Example F4.57 (a helper call, no item names) → `[]`. (F4.48, F4.57)
- B16. Build and run agree: every expression `check_expr` accepts is run by `evaluate` without kind `unsupported`. This includes a generator inside `min`/`max`/`sum`/`any`/`all`. (F4.93, G4.3)

### B. Evaluation: general rules
- B17. `evaluate` returns `EvalResult(value=<bool>, blocked=False)` only when the final value is exactly True or False. Every other final value (None, 0, 1, text, list, a huge int) → blocked, kind `not_bool`. (F4.85, F4.90, F4.92)
- B17a. `evaluate(expr, env, allow_value=True)` also returns `EvalResult(value=<v>, blocked=False)` when the final value's type is exactly int, float or str. A bool final value works as in B17. None, a list, a dict or any other type still blocks as `not_bool`. The value is not checked further: a NaN or inf that reaches a compare in the caller's expression blocks there (T21, T39). Only `fact_eval` passes `allow_value=True`: when an expression reads a code item as a bare name, it runs that item's `expr` this way (fact_eval B30, "code item name"). So an int-valued code item can be compared (`free_baggage_allowance > 2`). Every other caller uses the default, and B17 holds for them. [77c128e]
- B18. `evaluate` never raises. Any exception from the run (including `OverflowError`, `RecursionError`, `MemoryError`, a helper error) → blocked. An unexpected exception → blocked, kind `internal`. (F4.92, F4.121)
- B19. `evaluate` runs the checker first. A refused expression → blocked, kind `refused`, nothing is run. (F4.65)
- B20. One blocking fault anywhere in the parts that are run blocks the whole expression. There are no partial values. [lead]
- B21. `and` / `or` short-circuit left to right. A part that is never run cannot block. `False and 1/0` → False. `True or 1/0` → True. [lead]
- B22. Compare chains (`a < b < c`) run pairwise left to right and stop at the first False. Each pair follows the compare rules. [lead]
- B23. Bare names at run time: `args` → `env.args`; `today` → `env.today`; an item name → `env.names[name]`; a name missing from `env.names` → blocked, kind `unbound_name`. (F4.68)
- B24. If any `Reader` method raises `ReadUnknown`, the expression is blocked, kind `read_unknown`. This holds for absence tests too (`db(..) is None`). It is how an empty database gives blocking values. [1e:18] Only a missing env package gives the empty DB; any other load error stops. On the empty DB every database read, including absence tests, takes the blocking value. (X.4, C6.8)
- B25. `**` has no size limit. `10 ** 10 ** 8` may freeze the guard. This is a specified limit. Do not add a cap or a timer. Tests must not run it. (F4.81, F4.120)

### C. Blocking-value table 1: compare, absence, access
Each row: expression → result. "blocked" = `blocked=True` with the kind shown. `x` is a dict row. `nan` is a stored float NaN.

| # | input | result | kind | ids |
|---|---|---|---|---|
| T1 | `x.get('m') != 'gold'`, key `m` absent | True | | F4.82, F7.35 |
| T2 | `None == None`; `x.get('m') == None`; `None != 3` | True; True; True | | F4.82 |
| T3 | `1 < None`; `None >= 1`; `None < None`; `1 <= 2 < None` | blocked | `none_compare` | F4.85 |
| T4 | `1 in None`; `'a' not in None` | blocked | `none_in` | F4.83 |
| T5 | `None in [1]`; `None in []` | False; False | | F4.83 `[lead]` (only the right side blocks) |
| T6 | `x is None` where x is a missing record; `x is not None`; `exists(x)` | True; False; False | | F4.84 |
| T7 | `exists(1)`; `exists(0)`; `exists('')` | True; True; True | | F4.75 |
| T8 | `'1000' <= '90'` | True (letter by letter). Specified limit, keep. | | F4.87, F7.36 |
| T9 | `'b' > 'a'`; `'a' < 'a'` | True; False | | F4.87 |
| T10 | `'a' < 1`; `[1] < [2]` | blocked | `bad_operand` | F4.85 `[lead]` |
| T11 | `1 in 'abc'`; `'a' in 5`; `1 in 5` | blocked | `bad_operand` | `[lead]` |
| T12 | `'a' in 'abc'`; `'k' in x`; `2 in [1, 2]` | True; per dict keys; True | | F4.76 |
| T13 | `x['k']`, `k` absent | blocked | `missing_field` | F4.85 |
| T14 | `x.get('k')`, `k` absent | None (not blocked) | | F4.86 |
| T15 | `x.get('k', 5)`, `k` absent | 5 | | F4.79 |
| T16 | `db('t','zz')['f']` where the record is missing | blocked | `missing_record` | F4.85 |
| T17 | `db('t','zz').get('f')` where the record is missing | blocked | `missing_record` | F4.85 `[lead]` |
| T18 | `args['m']` where the call has no `m`; `args.get('m')` | blocked; None | `missing_field` | F4.68, F4.86 |
| T19 | `[1,2][5]`; `[][-1]`; `[1,2]['a']` | blocked | `bad_index` | `[lead]` |
| T20 | `[1,2][-1] == 2` | True | | F4.79 |
| T21 | `nan < 1`; `1 > nan`; `nan == nan`; `nan != 1` | blocked | `non_finite` | F4.91, C4.3, C7.9 |
| T22 | `date('2025-01-02') < date('2025-01-03')` | True | | F4.74 |
| T23 | `date('2025-01-02 10:00:00')`; `date('bad')`; `date(5)`; `date(None)`; `date('2025-02-30')`; `date('2025-01-02T10:00:00')` | date-time; None; None; None; None; None | | F4.74, G4.13 |
| T24 | `date('2025-01-02') == today` with `today` = 2025-01-02 09:00:00 | False, always. Specified limit, keep. | | F4.97, F7.37 |
| T25 | `date('bad') < today`; `date('2025-01-02') < today` with `today` None | blocked | `none_compare` | F4.85 |
| T26 | `today is None`, `today` None | True | | F4.68, F4.84 |
| T27 | `db(...)` or `db_all(...)` with a Reader that raises `ReadUnknown`, e.g. `db('t','a') is None` | blocked | `read_unknown` | B24 [1e:18] |
| T28 | an item name missing from `env.names` | blocked | `unbound_name` | B23 |

### D. Blocking-value table 2: arithmetic, numbers, functions, logic
A bool is never a number for arithmetic and for `min` `max` `abs` `round`. It does count as 1/0 inside `sum` only. (F4.85, F4.88, F4.89)

| # | input | result | kind | ids |
|---|---|---|---|---|
| T29 | `None + 1`; `1 - None`; `'a' + 'b'`; `[1] + [2]`; `x * 2` (dict); `'a' * 2`; `'%d' % 5` | blocked | `bad_operand` | F4.85 |
| T30 | `True + 1`; `2 * False`; `True // 1` | blocked (bool is not a number) | `bad_operand` | F4.85, F7.34 |
| T31 | `-'a'`; `-None`; `-True`; `-[1]` | blocked | `bad_operand` | F4.85 |
| T32 | `-3 < 0`; `7 % 4 == 3`; `7 // 2 == 3`; `2 ** 3 == 8`; `1 / 4 == 0.25` | True | | F4.77 |
| T33 | `1 / 0`; `1 % 0`; `1 // 0`; `1 / 0.0`; `0 ** -1`; `0.0 ** -1` | blocked | `zero_division` | F4.85 |
| T34 | `10 ** 400 / 3 > 1` | blocked | `overflow` | F4.92 |
| T35 | `2.0 ** 10000 > 1`; `1e308 * 10 > 1` (result inf) | blocked | `overflow`; `non_finite` | F4.85, F4.91 |
| T36 | `(-8) ** 0.5 > 0` (complex result) | blocked | `complex_result` | F4.85 |
| T37 | `10 ** 400 > 5` (big int, no float step) | True | | F4.92 `[lead]` |
| T38 | final value `1`; `0`; `'x'`; `None`; `[True]`; `10 ** 400` | blocked | `not_bool` | F4.85, F4.92 |
| T38a | `sum(t for t in [1, 2]) * 2` with `allow_value=True`; `1 + 1` with the default | 6 (int, not blocked); blocked | `not_bool` for the second | B17a [77c128e] |
| T39 | a number operand or result that is NaN or ±inf, for any operator or function | blocked | `non_finite` | F4.91 |
| T39a | a NaN or ±inf alone or at any depth of a list, tuple or dict, given as the key of `x.get(k)`, the id of `db`/`shown`, or the argument of `date` or `exists` | blocked, the read is not made | `non_finite` | T39 [647e154] |
| T40 | `min(1, 2) == 1`; `max(0, 5) == 5`; `min([3, 1]) == 1`; `max(r['p'] for r in rows) > 0` | per value | | F4.75, F4.93, G4.3 |
| T41 | `min(1, True)`; `max(None, 1)`; `min('a','b')`; `min([1,'a'])`; `min([True])` | blocked | `bad_argument` | F4.88 |
| T42 | `min([])`; `max([])`; `max(r['p'] for r in [])` | blocked | `empty_sequence` | F4.88 |
| T43 | `abs(-2) == 2`; `abs('a')`; `abs(None)`; `abs(True)` | True; blocked; blocked; blocked | `bad_argument` | F4.88 |
| T44 | `round(2.5) == 2`; `round(3.5) == 4`; `round(2.567, 2) == 2.57` (Python rounding, half to even) | True | | F4.75 |
| T45 | `round('a')`; `round(True)`; `round(1.5, True)`; `round(1.5, 1.5)`; `round(1.5, None)` | blocked | `bad_argument` | F4.88 `[lead]` for digits |
| T46 | `sum([True, True, False]) == 2` | True. Specified limit, keep. | | F4.89, F4.96, F7.36 |
| T47 | `sum([]) == 0`; `sum([1.5, 2]) == 3.5`; `sum(r['n'] for r in rows)` | per value. The total is Python's built-in `sum` over the checked elements (bools count 1 and 0, T46). | | F4.75, G4.3, SC-F2-3 [647e154] |
| T48 | `sum([1, None])`; `sum(['a'])`; `sum(None)`; `sum(5)`; `sum([[1]])` | blocked | `bad_argument` | F4.75 `[lead]` |
| T49 | `len([1]) == 1`; `len('ab') == 2`; `len(()) == 0` | True | | F4.75 |
| T50 | `len(None)`; `len(5)`; `len(x)` (dict) | blocked | `bad_argument` | F4.75 `[lead]` (list, tuple, text only) |
| T51 | `any([])` → False; `all([])` → True; `any([True, False])` → True | per value | | F4.75 |
| T52 | `any([1])`; `all(['a'])`; `any([None])`; `any(None)`; `all(5)` | blocked | `not_bool`; for a non-list: `bad_argument` | F4.90 |
| T53 | `not 1`; `not None`; `not 'x'`; `not []` | blocked | `not_bool` | F4.90, C7.9 |
| T54 | `1 and True`; `True and 1`; `None or True`; `True or None` (when the part runs) | blocked | `not_bool` | F4.90 |
| T55 | `False and 1` → False; `True or 1` → True (the right part is not run) | per value | | B21 `[lead]` |
| T56 | `[r for r in rows if r['n']]` with `r['n']` not a bool | blocked | `not_bool` | F4.90 |
| T57 | `True == 1`; `1 == 1.0`; `'1' == 1` | True; True; False (plain compare) | | F4.82 `[lead]` |
| T58 | arithmetic on a date-time (`date(a) - date(b)`, `today + 1`) | blocked | `bad_operand` | `[lead]`; stays true. A named function is not arithmetic: use `hours_since` (T58a) |
| T58a | `hours_since('2024-05-14T16:03:16')` with `today` 2024-05-15 15:00:00; `hours_since('2024-05-14')`; `hours_since('2024-05-16 15:00:00')` | 22.93..; 39.0; -24.0 | | AR part4 R1. Forms `YYYY-MM-DD`, `YYYY-MM-DD HH:MM:SS`, `YYYY-MM-DDTHH:MM:SS`, naive. `date()` unchanged (T23 stays) |
| T58b | `hours_since` with `today` None, or x not text in a form (`'yesterday'`, None, 5) | blocked | `bad_operand` | AR part4 R1 |
| T59 | `x['a'] + 1 > 2` where `x['a']` is text or None | blocked | `bad_operand` | F4.85 |

### E. Blocking-value table 3: helpers
| # | input | result | kind | ids |
|---|---|---|---|---|
| T60 | helper called with an argument that is None (e.g. a missing record) | not run; blocked | `helper_none_arg` | F4.121, F9.5 |
| T60a | helper called with an argument that is NaN or ±inf, alone or at any depth of a list, tuple or dict. The None check (T60, T61) runs first, so `h(None, nan)` gives `helper_none_arg` | not run; blocked | `non_finite` | T39 [647e154] |
| T61 | helper called with a list argument that holds a None at any depth of the list | not run; blocked | `helper_none_arg` | F4.94 |
| T62 | helper callable raises any exception | blocked | `type_error` [L3][B-X40] | F4.121, F4.129 |
| T63 | helper returns NaN or ±inf, alone or at any depth inside a list or dict | blocked | `non_finite` | F4.123 |
| T64 | helper returns a value that is not number, text, True/False, None, or a list or dict of those (set, tuple, date-time, object) | blocked | `non_plain_result` | F4.123 `[lead]` |
| T65 | helper returns True or False and the final value is that bool | not blocked | | F4.121 |
| T66 | helper returns a plain non-bool and the expression's final value is that value | blocked | `not_bool` | F4.85 |
| T67 | `rename_negated`: `a AND NOT b`, atom `b`; `b OR NOT b`, atom `b`; `NOT (a AND NOT a)`, atom `a` (new = atom + `__bv_true`) | `a AND NOT b__bv_true`; `b OR NOT b__bv_true`; `NOT (a__bv_true AND NOT a)` | | [L13] |

### F. Rule conditions
- B26. Condition grammar: `NOT`, `AND`, `OR` (upper case only), parentheses, `TRUE`, `FALSE`, atom names. Atoms match `^[a-z][a-z0-9_]*$`. (F4.27, C4.9)
- B27. Precedence: `OR` < `AND` < `NOT`. `NOT` may repeat (`NOT NOT a`). `a OR b AND c` parses as `a OR (b AND c)`. Chains `a AND b AND c` and `a OR b OR c` are allowed and give one `And`/`Or` with all operands. (F4.27)
- B28. `IMPLIES`, `ALWAYS`, `EVENTUALLY`, `NEXT`, `UNTIL` → `FormulaSyntaxError(kind="refused_operator")`. [S16] (F4.28)
- B29. Other faults → `FormulaSyntaxError` [S16]: empty text (`empty`); unbalanced parentheses (`parens`); a missing or doubled operand (`syntax`); a lower-case `and`/`or`/`not`/`true`/`false` or any other upper-case word, or an atom not matching B26 (`bad_token`); text left after a complete condition (`syntax`). `[lead]` for the kind names. (F4.27)
- B29a. Depth cap. A condition nested more than 50 levels deep → `FormulaSyntaxError(kind="syntax")`. Each `(` and each `NOT` adds one level. Expressions have no number cap. When the parser or the checker hits Python's recursion limit, `check_expr` gives one problem `syntax` ("expression nests too deep"), and `parse_expr` and `names_used` raise `FormulaSyntaxError(kind="syntax")`. So `evaluate` refuses such an expression before it runs (B19). [647e154]
- B30. `atoms(tree)` returns distinct atom names in first-appearance order. `TRUE` and `FALSE` add none. (F4.27)
- B31. `eval_condition(tree, values)`: `values` maps each atom to a bool or a zero-argument callable returning a bool. Evaluation goes left to right with short-circuit. A callable is called at most once and only when its atom is needed. A value (or callable result) that is not a bool → `TypeError`. A missing atom that is needed → `KeyError`. [A2-X29] fact_eval and guard may pass callables. The caller supplies blocking values for faulted facts. [S19]
- B32. `polarity(tree)`: an atom's polarity is `pos` if every occurrence sits under an even number of `NOT`, `neg` if every occurrence sits under an odd number, `both` if it has both. An atom that occurs several times keeps one entry. `[lead]` (F5.39 context; G5.7)
- B33. `blocking_direction`: `pos` → False; `neg` → True; `both` → None (caller makes a `__bv_true` twin). The blocking value is the value that moves the whole condition toward false. (G5.7)
- B33a. `rename_negated(text, atom, new)` renames only the occurrences of `atom` under an odd number of `NOT`; all other text is unchanged byte for byte. Stage 2 B29/B30 call it to make `<atom>__bv_true`. Examples: `a AND NOT b` with atom `b`, new `b__bv_true` → `a AND NOT b__bv_true`. `b OR NOT b` → `b OR NOT b__bv_true`. `NOT (a AND NOT a)` with atom `a` → `NOT (a__bv_true AND NOT a)` (first `a` is under one NOT, second under two). [L13]
- B34. `TRUE`/`FALSE`-only conditions parse. `polarity` of them is `{}`. (G5.18)
- B35. Examples: `a AND NOT b` → atoms `[a, b]`, polarity `{a: pos, b: neg}`. `a OR NOT a` → `{a: both}`. `(a OR b) AND NOT (c AND NOT d)` → `{a: pos, b: pos, c: neg, d: pos}`. (F4.27, F4.61)

### G. Prompt language section
- B36. `language_section()` returns text from `BEGIN_MARK` line to `END_MARK` line, both included. The marks are fixed constant lines. `[lead]` for their text. (F4.98)
- B37. The section is generated from the same tables the checker uses: FUNCTIONS (each with its note), the `ACCEPTED_FORMS` labels (printed under "Allowed forms:"), REFUSED_FORMS labels, REFUSED_OPERATORS, VALUES. No hand-written copy. A changed table changes the section. (F4.98) [SC-F1-4]
- B37a. `ACCEPTED_FORMS` maps a label to sample expressions. The labels cover B2 and B7: constants; names; list and tuple displays; `x['k']`, `x[0]`, `x[-1]`; `x.get`; calls of FUNCTIONS and O helpers; the compare operators; `and` `or` `not`; the arithmetic operators and unary minus; list comprehension; a generator as the only argument of `min` `max` `sum` `any` `all`. The compare and arithmetic labels are built from the same operator lists the checker accepts. Every sample passes `check_expr` on a scope with type `t`, name `limit` and helper `h1` (one parameter). A test checks this. [SC-F1-4, 647e154]
- B38. A test fails when a FUNCTIONS name has no note line in the section. (F4.99)
- B39. The "Not allowed" operator line is built from REFUSED_OPERATORS. (F4.100)
- B40. `REFUSED_FORMS` has at least 2 samples per label. Every sample is refused by `check_expr` with the label's problem kind. (F4.100)
- B41. `PROMPT_CLAIMS` is a table of (claim, expression, expected kind or None). Every row runs through `check_expr`: an expected kind must appear in the problems; None means no problem. Each claim sentence that the section prints has a row. (F4.100)
- B42. The section states these facts in plain words, once each:
  - read a field with `x['k']`. Use `.get`, `exists` or `is None` only when the policy sentence speaks about absence. (F4.95)
  - `<` `<=` `>` `>=` on two texts compare letter by letter: `'1000' <= '90'` is True. (F4.96)
  - `sum` counts True as 1 and False as 0. [A2-X33] `min` `max` `abs` `round` and arithmetic refuse True and False. (F4.96, F4.88)
  - `date()` gives midnight and `today` has a clock time, so `date(x) == today` is always False. (F4.97)
  - `x.get('k') != 'v'` is True when `k` is absent. (F4.82, F7.35)
  - a non-bool under `not`, `and`, `or`, a comprehension `if`, or in `any`/`all` blocks. A NaN or infinite number blocks. A final value that is not True/False blocks. (F4.90, F4.91, F4.85)
  - a missing record or a missing `x['k']` blocks. (F4.85)
  - `**` has no size limit. (F4.81)
  - A loop variable may not reuse an O name, a function name, `args` or `today`. [A2-X31] (F4.67)
- B43. Open holes 6 and 7 (F7.36, F7.37) are closed by B42 alone. Code does not repair them: T8, T24, T46 keep their stated results. (F7.62, F7.63)
- B41a. `RUNTIME_CLAIMS` is a table of (claim, expression, env fixture, expected value or blocking kind). Each row runs through `evaluate` on a small fixed `Env`. Every B42 sentence about run-time results has a row: missing record, NaN, non-bool, `'1000' <= '90'`, `sum` of bools, `date(x) == today`, division by zero, None into a helper. A test fails on any mismatch. [A2-X32]
- B41b. The DISCOURAGED example of the old prompt (`language_spec.py:100`, v5-old) that hides absence is not `args and args['k'] > 5`: it blocks. Both an empty and a non-empty `args` give `not_bool` (the left operand of `and` is a dict, T54). The other two old examples (`args.get('k', 0) > 5`, `(args.get('k') or []) == []`) do hide absence (False and True when `k` is missing). `RUNTIME_CLAIMS` has rows `("args and args['k'] > 5", "args and args['k'] > 5", args={}, not_bool)` and `("args and args['k'] > 5", "args and args['k'] > 5", args={'other': 1}, not_bool)`. The section's discouraged list drops this example. [L14] (F4.101)
- B42a. A test fails when `language_section()` contains `A bool is not a number`. `PROMPT_CLAIMS` has a row for the loop-variable sentence of B42, expected kind `refused_form`. [A2-X33][A2-X31]
- B44. The section lists the O helper calling rule and the `events` keyword rule, and the `db` type-constant rule. (F4.69, F4.70, G4.12, G4.13)

### H. Seam additions (step 1b merge)
- B45. `content_problems(o)` returns `OProblem`s for the `derived_from` checks of ontology B56: names used in an item's expression (via `names_used`), the expression itself (via `check_expr`), `skip`, the subtype test, and helper static checks (via `helpers.check_helper`). [S22] `OProblem.record` = the item or subtype name. `field` is one of `expr`, `skip`, `test`, `python`, `derived_from`. `code` = the formula `Problem.kind`, or `helper_static`, or `derived_from`, or `bad_record` (an item or subtype whose `name` is not text, or a helper whose `params` is not a list of text, or a helper whose `name` is a B5 FUNCTIONS name, such as `min`, `max`, `abs`, `round` or `exists`; `field` = `name` or `params`). [A2-X34][L2] A helper with a FUNCTIONS name gets that one `bad_record` problem on `name` and no further helper checks. Ontology B14 also reports it (code `name`), since every FUNCTIONS name is reserved. [AR-C3-R7] The `derived_from` test compares as sets. [A2-X35]
- B46. `content_problems` skips a record that is broken (missing or malformed fields) and does not raise. The broken record is reported by ontology's own checks. A record with a non-text `name` or bad `params` gives one `bad_record` problem and is then skipped. A helper with no `params` gives no problem; it is left out of scope. [S22, AR-formula-bad_record]
- B47. (deleted, A2-X36)
- B48. `names_used` on an expression that does not parse raises `FormulaSyntaxError`. On an expression that parses but is refused, it returns the names it finds. [S16] [A2-X30]

- B49. `helpers.HelperError.kind` maps to blocking kinds: `none_arg` → `helper_none_arg`, `raised` → `type_error`, `unknown`, `arg_count` and `not_runnable` → `type_error` (any helper exception gives `type_error`, F6.18) [L11], `non_plain` → `non_plain_result`, `non_finite` → `non_finite`. [L3][A2-X39]

## Files
No file is read or written. Data crossing the module edge:
- Input text `expr`: the `expr` value of a code item in O (`O.json`, key `expr` of the item's `test`), or a draft `test_expr`. One string.
- Input text `condition`: a rule's `condition` string in a draft, or the part after `IMPLIES` in `rule_set.json`.
- Output text: `language_section()` string, embedded by `stage1` between the two mark lines.
Example expression (F4.57): `args['nonfree_baggages'] == max(0, args['total_baggages'] - len(db('reservation', args['reservation_id'])['passengers']) * free_bags_per_passenger(db('user', db('reservation', args['reservation_id'])['user_id'])['membership'], db('reservation', args['reservation_id'])['cabin']))`.
Example condition (F4.61): `(under_renewal_limit) OR (staff_member AND (TRUE))`.

## Errors and exit codes
| class | raised by | when |
|---|---|---|
| `FormulaSyntaxError(ValueError)` | `parse_expr`, `parse_condition`, `names_used` | the text does not parse; for conditions B28, B29 (has `.kind` and `.detail`) [S16] |
| `TypeError` | `eval_condition` | a value is not a bool (B31) [S19] |
| `KeyError` | `eval_condition` | a needed atom is missing from `values` (B31) [A2-X28] |
| `ReadUnknown(Exception)` | a `Reader` | the reader cannot answer; `evaluate` turns it into a blocking outcome |

`check_expr` (reports a parse failure as a `Problem`, never raises) [S16], `evaluate`, `polarity`, `atoms` do not raise on bad input. `check_expr` returns problems, `evaluate` returns `blocked`. Exit codes: none, this is a library.

Blocking kinds (the full set of `EvalResult.kind`): `none_compare`, `none_in`, `bad_operand`, `zero_division`, `overflow`, `non_finite`, `complex_result`, `not_bool`, `missing_record`, `missing_field`, `bad_index`, `bad_argument`, `empty_sequence`, `helper_none_arg`, `type_error`, `non_plain_result`, `unbound_name`, `read_unknown`, `refused`, `unsupported`, `internal`.
An expression parse error has `.kind == "syntax"`. [A2-X28]
Check kinds (`Problem.kind`): `syntax`, `unknown_name`, `helper_as_value`, `arg_count`, `unknown_function`, `refused_operator`, `refused_form`, `type_not_constant`, `unknown_type`, `events_argument`.

## Not in scope
- Turning `blocked` into the fact's blocking value, `if_nonexistent`, parts and combine: `fact_eval`.
- Building the blocking value per fact and twins `__bv_true`: `stage2` (uses `polarity`, `blocking_direction`).
- Splitting a rule on `IMPLIES`, rewriting exceptions into `parent OR (subtype AND cond)`: `stage2` / `draft_checks`.
- Helper static check, running a helper, deep copies of arguments: `helpers`. This module only calls the callable it is given.
- Field-exists and loop-variable typing checks (F4.134 and the rest of the field check): `draft_checks` (uses `parse_expr`).
- Reading the database, shown versions and events, and the empty-DB switch: `state`/`guard` (they implement `Reader`).
- Writing the Stage 1 prompt around the language section: `stage1`.
- What a question item asks: `questions`. Questions have no expression.

## Seam requests: settled by S20, S23, S24
- Settled: `Scope.from_o` source (S23); `ReadUnknown` is the one read error and `state` raises it (S24); the names and shapes of `atoms`, `polarity`, `names_used`, `check_expr` (S20).
- Still true, no decision needed: `helpers`: `HelperSet.call(name, args)` must raise on every error. `Env.helpers` wraps it as `lambda *a: hs.call(name, list(a))`.
- Still true: `stage2` uses `blocking_direction` for the twin decision; `guard`/`fact_eval` supply a `Reader` that raises `ReadUnknown` on the empty DB [1e:18].
- (S25 line deleted, A2-X28)

covers: F4.27, F4.28, F4.64, F4.67, F4.68, F4.69, F4.70, F4.71, F4.72, F4.73, F4.74, F4.75, F4.76, F4.77, F4.78, F4.79, F4.80, F4.81, F4.82, F4.83, F4.84, F4.85, F4.86, F4.87, F4.88, F4.89, F4.90, F4.91, F4.92, F4.93, F4.94, F4.95, F4.96, F4.97, F4.98, F4.99, F4.100, F7.34, F7.35, F7.36, F7.37, F9.5; context only: F9.9 (pointer to the formula language and run-time rules, which B lines cover item by item) [trace], F1.6 (the three Reader/args sources live here; the source choice is stage2's); F9.11 ("more v4-file edits" is a ticket list, not a rule; its content is F4.90–F4.94, all covered) [A2-X37]
