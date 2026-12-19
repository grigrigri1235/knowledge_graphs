# Cases: formula (G2), designed from contracts/formula.md only
Ids `FORMULA-n`. No `XG` cases: formula needs no other group's bodies (`ontology` dataclasses and `O` are built by hand; `helpers.HelperError` is only constructed).
`check_expr`/`evaluate` rows: "OK" = `[]` problems / not blocked. "P:kind" = list contains a Problem of that kind. "B:kind" = `EvalResult(blocked=True, value=None, kind=kind)`. "V:x" = `EvalResult(value=x, blocked=False, kind=None)`. Every blocked row also asserts `value is None`. `evaluate` never raises: each row is called without try/except.

## Fixtures (shared by all slices)
- **SC** `Scope(types={t,reservation,user}, names={limit,gold_tier}, helpers={h1:1,h2:2}, actions={book,cancel})`.
- **R0** fake Reader. `db('t','a')`=`{'k':1,'n':3,'m':'gold'}`; `db('t','zz')`=None (any other id too); `db('t','nan')`=`{'f':nan}`; `db('t','inf')`=`{'f':inf}`; `db('t','big')`=`{'f':1e308}`; `db('t','txt')`=`{'n':'x'}`; `db('t','nul')`=`{'n':None}`; `db('t','bl')`=`{'n':True}`; `db('t','dt')`=`{'d':datetime(2025,1,2)}`; `db_all('t')`=`[{'p':2,'n':1},{'p':5,'n':2}]`; `db_all('user')`=`[]`; `shown`/`shown_all` the same data; `events()`=`[]`; `events(tool='book',ok=True)`=`[{'tool':'book'}]`. Other kinds return None / [].
- **RU** Reader whose every method raises `ReadUnknown`.
- **E0** `Env(scope=SC, args={'k':7}, today=datetime(2025,1,2,9,0,0), names={limit:5, gold_tier:'gold'}, helpers={h1: lambda a: a, h2: lambda a,b: a+b}, reader=R0)`. Variants: **E-args0** `args={}`; **E-today-None** `today=None`; **E-nonames** `names={}`.
- `x` in the contract tables = `db('t','a')` unless a row names another record.

## Fakes (`predicate_correctness/tests/v5/g2_fakes.py`, formula part)
Import only from the skeleton: `v5.formula` names, `v5.ontology.{O, Item, Subtype, Type, Tool, OProblem}`, `v5.helpers.HelperError`. No other file defines these.
- `SC`, `E0`, `E_args0`, `E_today_none`, `E_nonames`: as in Fixtures. `make_env(**overrides)` returns a fresh `Env` from E0 with fields replaced (so tests never share a mutated Env).
- `FakeReader(tables=None, all_tables=None, events_map=None)`: `tables` maps `(kind, oid) -> dict|None`, `all_tables` maps `kind -> list[dict]`. Default data = R0. `shown`/`shown_all` read the same tables. `events(tool=None, ok=None)` looks up `events_map[(tool, ok)]`, default map `{('book', True): [{'tool':'book','ok':True}]}`, missing key → `[]` (so R0 `events()` = `[]`, as stated above). Missing table keys → None / `[]`. Every call is appended to `.calls` as `(method, args_tuple, kwargs_dict)`.
- `R0 = FakeReader()`. `RaisingReader(exc)`: every method raises `exc` (an instance). `RU = RaisingReader(ReadUnknown())`.
- `counting(fn)`: wraps a callable, exposes `.n` (call count) and `.order` list (shared list optional) for helper and condition-callable tests.
- `ret_helper(value)`: a 1-arg callable that ignores its arg and returns `value`. `raise_helper(exc)`: raises `exc`.
- `FakeO(O)`: `__init__(self, types=(), subtypes=(), items=(), tools=())` sets `schema_version=1`, `domain='d'`, `about=None` and the four lists. Fills the G1 methods from the lists: `item(name)`, `subtype(name)`, `type(name)`, `tool(name)`, `kind(name)` (item kind, `'subtype'`, `'type'`, else None), `actions()` returns `list(self.tools)` plus a `Tool(name='respond', ...)`.
- Record builders using the real skeleton dataclasses (kind keys in `Item.extra`, ontology seam rule):
  `type_(name)` → `Type(name, 'id', [], {})`; `tool_(name)` → `Tool(name, False, 'read', [])`;
  `code_item(name, expr, derived_from=(), broken=False)` → `Item(name, 'code', 'added', ['S1'], list(derived_from), extra={'expr': expr, 'value_type': 'boolean', 'broken': broken, 'broken_reason': 'r' if broken else None})`;
  `non_code_item(name, skip=None)` → `Item(..., 'non_code', ..., extra={'question':'q?','second':'s','quote_from':'user','key_args':[],'skip':skip,'skip_value': None if skip is None else False,'on_unclear':'block','broken':False,'broken_reason':None})`;
  `helper_item(name, params, python='def f(a):\n    return a\n')` → `Item(name, 'helper', 'added', ['S1'], [], extra={'params': list(params), 'docstring': 'd', 'python': python})`;
  `db_item(name)` → `Item(name, 'db_field', 'layer0', [], [], extra={'type':'t','path':'k'})`;
  `subtype_(name, test, broken=False)` → `Subtype(name, 't', test, 'added', ['S1'], broken=broken)`.
- `content_problems` tests always `monkeypatch.setattr("v5.helpers.check_helper", fake)` (seam rule: formula calls `helpers.check_helper` through the module attribute). Default fake returns `[]` and records its `(src, name, params)` calls.
- Builder seams these fakes rely on: `Scope.from_o` reads `o.types`, `o.items`, `o.subtypes`, `o.actions()` (names via `.name`); item kind keys via attribute, else `item.extra[...]`. `FUNCTIONS` is a plain `dict` and `language_section()` reads `FUNCTIONS` and `REFUSED_FORMS` at call time (tests use `monkeypatch.setitem` on the dict object).

## Slices (one test writer each; file `tests/v5/test_formula_<slice>.py`)
| slice | cases | count |
|---|---|---|
| `check` | 1-84, 113-115, 406-408, 416, 418, 422, 424 | ~95 |
| `eval_access` | 116-238, 409-415, 417 | ~131 |
| `eval_math` | 239-349 | 111 |
| `cond_spec` | 85-112, 350-405, 419-420 | ~86 |

# SLICE 1: checker, names_used, content_problems, build/run agreement, language section

## 1a. check_expr accepted forms (B1, B2, B5-B7)
| id | input | expected | source |
|---|---|---|---|
| FORMULA-1 | `check_expr("args['k'] == 7", SC)` | `[]` | B1, F4.64 |
| FORMULA-2 | constants: `check_expr("'a' == 'a'")`, `1 == 1`, `1.5 > 1`, `True == True`, `None == None` (one case per literal) | each `[]` | B2 |
| FORMULA-3 | `x[key]` and `x[-1]`: `[1,2][0] == 1`, `[1,2][-1] == 2`, `(1,2)[0] == 1` | each `[]` | B2, F4.79 |
| FORMULA-4 | `.get`: `args.get('k') == 1`, `args.get('k', 0) == 1` | `[]` | B2, F4.79 |
| FORMULA-5 | list and tuple displays: `1 in [1,2]`, `1 in (1,2)` | `[]` | B2 |
| FORMULA-6 | every FUNCTIONS call at a legal count: `db('t','a') is None`, `len(db_all('t')) == 1`, `shown('t','a') is None`, `len(shown_all('t')) == 1`, `len(events()) == 0`, `len(events('book')) == 0`, `len(events(tool='book', ok=True)) == 0`, `date('2025-01-02') < today`, `len('a') == 1`, `sum([1]) == 1`, `any([True])`, `all([True])`, `min(1,2) == 1`, `min([1,2]) == 1`, `max(1,2) == 2`, `abs(-1) == 1`, `round(1.5) == 2`, `round(1.5, 1) == 1.5`, `exists(args)` | each `[]` | B5, F4.69 |
| FORMULA-7 | all comparisons: `1 == 1`, `1 != 2`, `1 < 2`, `1 <= 2`, `2 > 1`, `2 >= 1`, `1 in [1]`, `1 not in [2]`, `None is None`, `1 is not None` | each `[]` | B7, F4.76 |
| FORMULA-8 | all arithmetic: `1 + 1 == 2`, `3 - 1 == 2`, `2 * 2 == 4`, `4 / 2 == 2`, `5 % 2 == 1`, `5 // 2 == 2`, `2 ** 2 == 4`, `-1 < 0` | each `[]` | B7, F4.77 |
| FORMULA-9 | bool ops: `True and False`, `True or False`, `not True`, `1 < 2 < 3` | each `[]` | B2 |
| FORMULA-10 | comprehension: `any(r['p'] > 1 for r in db_all('t'))`, `len([r for r in db_all('t') if r['p'] > 1]) == 1`, `min(r['p'] for r in db_all('t')) == 2` | each `[]` | B2, G4.3, F4.93 |
| FORMULA-11 | generator is the sole arg of each of `min`,`max`,`sum`,`any`,`all` (5 expressions) | each `[]` | B2, B16 |
| FORMULA-12 | bare names `args`, `today`, item names `limit`, `gold_tier`: `args['k'] < limit`, `today is None`, `gold_tier == 'gold'` | each `[]` | B3, F4.68 |
| FORMULA-13 | helper calls with exact counts: `h1(1) == 1`, `h2(1,2) == 3` | `[]` | B6, F4.70 |
| FORMULA-14 | loop variable use: `[r for r in db_all('t') if r['n'] > 0] == []` | `[]` | B3 |

## 1b. check_expr problems (B3-B14)
| id | input | expected | source |
|---|---|---|---|
| FORMULA-15 | `foo == 1` | P:unknown_name, detail contains `foo` | B3, F4.68 |
| FORMULA-16 | `limit` loop-free but misspelled `limt == 1` | P:unknown_name | B3 |
| FORMULA-17 | `h1 == 1` (helper as value) | P:helper_as_value | B4, G4.11 |
| FORMULA-18 | `h1` in list: `[h2] == []` | P:helper_as_value | B4 |
| FORMULA-19 | arg counts: `db('t')`, `db('t','a','b')`, `db_all()`, `db_all('t','x')`, `shown('t')`, `shown_all()`, `events(1,2)`, `date()`, `date(1,2)`, `len()`, `len(1,2)`, `sum()`, `any()`, `all()`, `min()`, `min(1,2,3)`, `max()`, `abs()`, `abs(1,2)`, `round()`, `round(1,2,3)`, `exists()`, `exists(1,2)` (one case each, expression wrapped `X == 1` where needed) | each P:arg_count | B5, F4.69 |
| FORMULA-20 | `h1()`; `h1(1,2)`; `h2(1)`; `h2(1,2,3)` | each P:arg_count | B6 |
| FORMULA-21 | `str(1) == '1'`; `int(1) == 1`; `open('f')`; `foo(1)` | each P:unknown_function | B6, F4.70 |
| FORMULA-22 | each refused operator: `1 @ 2`, `1 & 2`, `1 \| 2`, `1 ^ 2`, `1 << 2`, `1 >> 2`, `~1`, `+1` | each P:refused_operator | B8, F4.78 |
| FORMULA-23 | attribute access `args.k == 1`; `db('t','a').name` | P:refused_form | B9, F4.80 |
| FORMULA-24 | method other than get: `'a'.lower() == 'a'`; `args.keys()` | P:refused_form | B9 |
| FORMULA-25 | `1 if True else 2` (as `(1 if True else 2) == 1`) | P:refused_form | B9 |
| FORMULA-26 | slice `[1,2][0:1] == [1]`; `[1,2][::2]` | P:refused_form | B9 |
| FORMULA-27 | starred `[*[1]] == [1]`; `max(*[1,2])` | P:refused_form | B9 |
| FORMULA-28 | dict display `{} == {}`; `{'a':1} == args` | P:refused_form | B1, B9 |
| FORMULA-29 | set display `{1} == {1}`; set comp `{r for r in [1]}`; dict comp `{r:1 for r in [1]}` | each P:refused_form | B9 |
| FORMULA-30 | `lambda`: `(lambda: 1)() == 1` | P:refused_form | B9 |
| FORMULA-31 | walrus `(y := 1) == 1` | P:refused_form | B9 |
| FORMULA-32 | f-string `f'a' == 'a'`; `f'{1}' == '1'` | P:refused_form | B9 |
| FORMULA-33 | bytes `b'a' == b'a'`; complex `1j == 1j` | P:refused_form | B10 |
| FORMULA-34 | `await args`; `(yield 1)`; `(yield)` (all three parse in mode eval on Python 3.12, checked) | each P:refused_form, no raise | B10, B13 |
| FORMULA-35 | keyword arg other than tool/ok: `events(foo=1)`; `len(x=1)`; `h1(a=1)`; `db(kind='t', oid='a')`; `max(1, key=abs)` | each P:refused_form (pinned). Other kinds in the same list (events_argument, arg_count, unknown_name) are allowed; the test asserts only that refused_form is present | B10 |
| FORMULA-36 | `**kwargs`: `events(**{})`; `h1(**args)` | P:refused_form | B10 |
| FORMULA-37 | comprehension target not a plain name: `[a for (a, b) in [(1,2)]]`; `[a for a.b in [1]]` | P:refused_form | B10 |
| FORMULA-38 | loop variable reuses reserved: `[args for args in [1]]`; `[today for today in [1]]` | P:refused_form | B10, A2-X31, F4.67 |
| FORMULA-39 | loop variable reuses FUNCTIONS name `[len for len in [1]]`; helper name `[h1 for h1 in [1]]`; O item name `[limit for limit in [1]]` | P:refused_form each | B10, A2-X31 |
| FORMULA-40 | generator not allowed: `(r for r in [1]) == 1`; `list(r for r in [1])`; `len(r for r in [1])`; `sum((r for r in [1]), 0)` (not the only arg); `abs(r for r in [1])` | each P:refused_form (pinned: B10 refuses a generator anywhere outside B2, also inside an unknown callee). Extra kinds (unknown_function, arg_count) allowed; the test asserts refused_form is present | B2, B10 |
| FORMULA-41 | (removed: duplicate of 29 and 10) | - | - |
| FORMULA-42 | `db(1,'a')`; `db(args['t'],'a')`; `db_all(x)`; `shown(None,'a')`; `shown_all(1)` (first arg not a text constant) | each P:type_not_constant | B11, G4.13 |
| FORMULA-43 | `db('nosuch','a')`; `db_all('nosuch')`; `shown('nosuch','a')`; `shown_all('nosuch')` | each P:unknown_type, detail contains `nosuch` | B11, F4.71, F4.72 |
| FORMULA-44 | `events(tool='nosuch')` (not an O action) | P:events_argument | B12, G4.12, F4.73 |
| FORMULA-45 | `events(tool=args['t'])`; `events(tool=1)`; `events(tool=None)` | each P:events_argument | B12 |
| FORMULA-46 | `events(ok=1)`; `events(ok='yes')`; `events(ok=None)`; `events(ok=args['k'])` | each P:events_argument | B12 |
| FORMULA-47 | `events(tool='book', ok=False)` | `[]` | B12 |
| FORMULA-48 | syntax: `1 +`; `args[`; `)`; `a b` | each `[p.kind for p in problems] == ['syntax']`, no raise | B13, F4.65 |
| FORMULA-49 | empty text `""`; whitespace `"   "` | P:syntax | B13 |
| FORMULA-50 | collects all problems: `foo == 1 and bar == 2 and h1` | kinds contain `unknown_name` at least twice (one detail names `foo`, one `bar`) and `helper_as_value` once | B13 |
| FORMULA-51 | statement text `x = 1`; `import os`; `a; b` | P:syntax, no raise | B1 (mode eval), B13 |
| FORMULA-52 | `check_expr` never raises for non-parse text; return type is a list of `Problem` with str `kind` and `detail` | list, each Problem has non-empty `detail` | B13, A2-X28 |
| FORMULA-53 | every `Problem.kind` produced in cases 15-51 is in the Check-kinds set (`syntax`, `unknown_name`, `helper_as_value`, `arg_count`, `unknown_function`, `refused_operator`, `refused_form`, `type_not_constant`, `unknown_type`, `events_argument`) | subset check | Errors section |

## 1c. FUNCTIONS table and constants
| id | input | expected | source |
|---|---|---|---|
| FORMULA-54 | `FUNCTIONS` keys | exactly `db db_all shown shown_all events date len sum any all min max abs round exists` | B5 |
| FORMULA-55 | `FUNCTIONS[name]` min/max args per B5: db (2,2) db_all (1,1) shown (2,2) shown_all (1,1) events (0,1) date (1,1) len sum any all abs exists (1,1) min max (1,2) round (1,2); `events` keywords contain `tool` and `ok`; every spec has a non-empty note | exact | B5, B37 |
| FORMULA-56 | `REFUSED_OPERATORS` | contains `@ & \| ^ << >> ~` and a unary-plus entry (8 entries total, as strings) | B8, B39 |
| FORMULA-57 | `VALUES` | `("args","today")` | B3 |
| FORMULA-58 | `REFUSED_FORMS`: every key a non-empty `str`, every value a tuple of >= 2 `str` samples. Label names are free. Coverage by AST: parse every sample (mode eval) and collect node types; the union contains `IfExp`, `Slice`, `Starred`, `Dict`, `Set`, `Lambda`, `NamedExpr`, `JoinedStr`, one of `SetComp`/`DictComp`, an `Attribute` that is not the func of a `Call`, and a `Call` whose func is an `Attribute` with `attr != 'get'` | structure | B9, B40, F4.100 |
| FORMULA-59 | for every label and every sample in `REFUSED_FORMS`: `check_expr(sample, SC)` has a `refused_form` problem | pass for all | B40 |

## 1d. Scope.from_o (S23)
| id | input | expected | source |
|---|---|---|---|
| FORMULA-60 | `FakeO(types=[type_('t'),type_('user')], items=[db_item('limit'), helper_item('h1',['a'])], subtypes=[subtype_('gold_member',{'expr':'True'})], tools=[tool_('book')])` | `Scope.types==frozenset({'t','user'})`; `names==frozenset({'limit','gold_member'})` (no `h1`, no type names); `dict(helpers)=={'h1':1}`; `actions==frozenset({'book','respond'})` (from `o.actions()`) | S23, Interface |
| FORMULA-61 | `O` with two helpers (1 and 3 params) | `helpers` maps exact counts | S23, B6 |
| FORMULA-62 | `Scope` is frozen: assigning an attribute raises `FrozenInstanceError` | raises | Interface |

## 1e. names_used (B15, B48)
| id | input | expected | source |
|---|---|---|---|
| FORMULA-63 | `names_used("limit > 1", SC)` | `['limit']` | B15 |
| FORMULA-64 | `names_used("gold_tier == 'gold' and limit > 1 and limit < 9", SC)` | `['gold_tier','limit']` (sorted, distinct) | B15, S16 |
| FORMULA-65 | `args['k'] > 1 and today is None` | `[]` | B15 |
| FORMULA-66 | loop variable named like nothing in scope: `any(r['n'] > 1 for r in db_all('t'))` | `[]` | B15 |
| FORMULA-67 | helper call, no item names: the F4.57 expression (contract Files section; scope with types `reservation,user`, helper `free_bags_per_passenger`:2) | `[]` | B15, F4.57, F4.48 |
| FORMULA-68 | name outside scope `zzz == 1` | `[]` (ignored) | Interface |
| FORMULA-69 | refused but parses: `limit > 1 and args.k` | `['limit']`, no raise | B48, A2-X30 |
| FORMULA-70 | does not parse `limit >`; `""` | raises `FormulaSyntaxError` | B48, S16 |
| FORMULA-71 | `FormulaSyntaxError` is a `ValueError` subclass; `parse_expr("1 +")` raises it with `.kind == 'syntax'`; `names_used("limit >", SC)` error also has `.kind == 'syntax'` | raises | S16, Errors |
| FORMULA-72 | `parse_expr("1 + 1")` returns `ast.Expression` (mode eval); `parse_expr("x = 1")` raises `FormulaSyntaxError`; `parse_expr("")` raises | exact | S16 |
| FORMULA-73 | `parse_expr` accepts refused-but-parsing text `args.k` (parse only, no check) | returns Expression | S16 |

## 1f. content_problems (B45, B46)
Hand-built `O` objects with code items. `OProblem.record` is the item or subtype name.
| id | input | expected | source |
|---|---|---|---|
| FORMULA-74 | `FakeO(types=[type_('t')], items=[code_item('c1', "args['k'] == 7"), non_code_item('q1')])` (no skip) | `[]` | B45 |
| FORMULA-75 | item whose `expr` is `foo == 1` | one OProblem: `record`=item name, `field=='expr'`, `code=='unknown_name'` | B45, A2-X34 |
| FORMULA-76 | item whose `expr` is `1 +` | OProblem `field=='expr'`, `code=='syntax'` | B45 |
| FORMULA-77 | `non_code_item('q1', skip='1 @ 2')` | one OProblem `record=='q1'`, `field=='skip'`, `code=='refused_operator'`. Same O with `skip=None` gives `[]` | B45 |
| FORMULA-78 | `subtype_('gold', {'expr': 'foo == 1'})` | OProblem `record=='gold'`, `field=='test'`, `code=='unknown_name'`. A subtype with `{'item': 'q1'}` (and `non_code_item('q1')` present) gives no formula OProblem | B45 |
| FORMULA-79 | `helper_item('h1', ['a'], python=SRC)` with patched `v5.helpers.check_helper` returning `['import: os']` | patched fake called with `(SRC, 'h1', ['a'])`; one OProblem `record=='h1'`, `field=='python'`, `code=='helper_static'`, `text` contains `import`. Fake returning `[]` → no OProblem | B45, L2 |
| FORMULA-80 | O with `db_item('limit')`, `db_item('gold_tier')`, `code_item('c1', 'limit > 1', derived_from=['gold_tier'])`; also `derived_from=[]` and `derived_from=['limit','gold_tier']` | each one OProblem `record=='c1'`, `field=='derived_from'`, `code=='derived_from'` | B45, B56 |
| FORMULA-81 | `code_item('c1', "gold_tier == 'gold' and limit > 1", derived_from=['limit','gold_tier'])` (other order) | `[]` (set compare) | A2-X35 |
| FORMULA-82 | malformed records next to a bad-but-wellformed `code_item('c2','foo == 1')`: a code `Item` whose `extra` lacks `expr`; one with `extra['expr']=5`; `subtype_('s1', {})`; `subtype_('s2', 'x')` (test not a dict); a helper `Item` with no `params` | no raise; the malformed records give no OProblem; `c2` still gives its `unknown_name` OProblem | B46, S22 |
| FORMULA-83 | two bad items | one OProblem per fault, each with its own `record` | B45 |
| FORMULA-84 | every returned `OProblem.field` in `{expr,skip,test,python,derived_from}` and `code` is a Problem kind or `helper_static` or `derived_from` | membership | B45, L2 |

## 1g. language_section and tables (B36-B44)
| id | input | expected | source |
|---|---|---|---|
| FORMULA-85 | `language_section()` | non-empty text; first line == `BEGIN_MARK`, last line == `END_MARK`; `BEGIN_MARK != END_MARK`; marks are `str` constants | B36, F4.98 |
| FORMULA-86 | every `FUNCTIONS` name appears with its note in the section, one note line per function | each name present | B37, B38, F4.99 |
| FORMULA-87 | `monkeypatch.setitem(v5.formula.check.FUNCTIONS, 'zz_fn', FunctionSpec(1, 1, (), 'zz note text'))` | `language_section()` now has a line containing both `zz_fn` and `zz note text`; before the patch it has neither | B37, F4.98 |
| FORMULA-88 | `monkeypatch.setitem(FUNCTIONS, 'len', FUNCTIONS['len']._replace(note='zz changed note'))` | section contains `zz changed note` and no longer contains the old `len` note | B37, B38, F4.99 |
| FORMULA-89 | one section line contains every entry of `REFUSED_OPERATORS` (the "Not allowed" line; for the unary-plus entry, the line contains the entry text as stored). No patching (a tuple cannot be patched across imports) | present | B39, F4.100 |
| FORMULA-90 | every `REFUSED_FORMS` label appears in the section | present | B37 |
| FORMULA-91 | `VALUES` names `args` and `today` appear in the section | present | B37 |
| FORMULA-92 | `PROMPT_CLAIMS` non-empty; every row `(claim, expr, kind)` run through `check_expr(expr, SC)` (SC from g2_fakes; builder writes rows with SC names only): expected kind in the problem kinds; `None` means `[]` | all rows pass | B41, F4.100 |
| FORMULA-93 | every claim sentence printed by the section has a `PROMPT_CLAIMS` row (each `claim` string is found in the section text) | all found | B41 |
| FORMULA-94 | `PROMPT_CLAIMS` has a row for the loop-variable sentence with expected kind `refused_form` | row exists | B42a, A2-X31 |
| FORMULA-95 | section contains `A bool is not a number` | must NOT contain it | B42a, A2-X33 |
| FORMULA-96 | section states: read a field with `x['k']`, use `.get`/`exists`/`is None` only for absence sentences | text contains `x['k']`, `.get`, `exists`, `is None`, `absen` | B42, F4.95 |
| FORMULA-97 | section states texts compare letter by letter with `'1000' <= '90'` | contains `'1000' <= '90'` | B42, F4.96 |
| FORMULA-98 | section states `sum` counts True as 1 and False as 0, and `min` `max` `abs` `round` refuse True/False | contains `sum`, `min`, `max`, `abs`, `round` in those sentences | B42, F4.96, F4.88, A2-X33 |
| FORMULA-99 | section states `date(x) == today` is always False | contains `date(x) == today` and `midnight` | B42, F4.97 |
| FORMULA-100 | section states `x.get('k') != 'v'` is True when `k` is absent | contains `x.get('k') != 'v'` | B42, F4.82, F7.35 |
| FORMULA-101 | section states non-bool under `not`/`and`/`or`/comprehension `if`/`any`/`all` blocks; NaN/inf blocks; non-True/False final value blocks | contains `NaN`, `infinite`, `any`, `all`, `block` (case-sensitive for `NaN`) | B42, F4.90, F4.91, F4.85 |
| FORMULA-102 | section states missing record or missing `x['k']` blocks | contains `missing record` (case-insensitive) | B42, F4.85 |
| FORMULA-103 | section states `**` has no size limit | contains `**` and `limit` sentence | B42, F4.81 |
| FORMULA-104 | section states the loop-variable rule (may not reuse an O name, function name, `args`, `today`) | contains `loop variable` (case-insensitive) | B42, A2-X31, F4.67 |
| FORMULA-105 | section lists the O helper calling rule, the `events` keyword rule (`tool`, `ok`), the `db` type-constant rule | contains `helper`, `tool=`, `ok=`, `db(` | B44, F4.69, F4.70, G4.12, G4.13 |
| FORMULA-106 | each B42 code sample appears once: `section.count("'1000' <= '90'") == 1`, `section.count('date(x) == today') == 1`, `section.count("x.get('k') != 'v'") == 1` | count 1 | B42 |
| FORMULA-107 | the discouraged list drops `args and args['k'] > 5` | `"args and args['k'] > 5" not in language_section()` | B41b, L14, F4.101 |
| FORMULA-108 | `RUNTIME_CLAIMS` non-empty; every row is a 4-tuple `(claim: str, expr: str, env: Env, expected)`; the third field is a ready `Env` instance; `expected` is a `bool` or a `str` in the Blocking-kinds set | shape | B41a, A2-X32 |
| FORMULA-109 | every `RUNTIME_CLAIMS` row: `evaluate(expr, env)`; `expected` bool → V:expected; `expected` str → B:expected | all rows pass | B41a, B41b |
| FORMULA-110 | `RUNTIME_CLAIMS` covers 8 topics, found by row content: expected `missing_record`; expected `non_finite`; expected `not_bool`; expected `zero_division`; expected `helper_none_arg`; expr contains `'1000' <= '90'` with expected True; expr contains `sum(` with expected True; expr contains `today` and `date(` with expected False | all 8 found | B41a |
| FORMULA-111 | `RUNTIME_CLAIMS` has a row with expr `args and args['k'] > 5`, `env.args == {}`, expected `not_bool`; and one with the same expr, `env.args == {'other': 1}`, expected `not_bool` (lead ruling on AR-G2-2: the dict is a non-bool left operand of `and`, T54). Direct check too: `evaluate("args and args['k'] > 5", make_env(args={}))` and `make_env(args={'other': 1})` → B:not_bool each | both rows | B41b, T54, AR-G2-2 |
| FORMULA-112 | T8/T24/T46 results unchanged: `'1000' <= '90'` True; `date('2025-01-02') == today` False; `sum([True,True,False]) == 2` True | as listed (also in slice 2/3) | B43, F7.62, F7.63 |

> Ruling (AR-G2-2, lead): B41b kind names are typos. Both B41b rows expect `not_bool` (T54: a non-bool left operand of `and` blocks when it runs).

## 1h. Build and run agree (B14, B16)
| id | input | expected | source |
|---|---|---|---|
| FORMULA-113 | for each accepted expression in cases 1-14, evaluate on E0: result is never kind `unsupported` | `kind != 'unsupported'` | B16, F4.93 |
| FORMULA-114 | generator inside each of min/max/sum/any/all, evaluated on E0 with R0 `db_all('t')`: `min(r['p'] for r in db_all('t')) == 2`; `max(...) == 5`; `sum(r['n'] for r in db_all('t')) == 3`; `any(r['p'] > 4 for r in db_all('t'))`; `all(r['p'] > 1 for r in db_all('t'))` | V:True each | B16, G4.3 |
| FORMULA-115 | a refused expression is never run: `evaluate("db('t','a') is None and 1 @ 2", make_env(reader=FakeReader()))` → reader `.calls == []`; `evaluate("h1(1) == 1 and 1 @ 2", make_env(helpers={'h1': counting(lambda a: a), ...}))` → helper `.n == 0` | B:refused each | B14, B19, F4.65 |

# SLICE 2: evaluate, general rules, compare/absence/access (T1-T28), helpers (T60-T66)
All use E0 unless stated.

## 2a. General (B17-B25)
| id | input | expected | source |
|---|---|---|---|
| FORMULA-116 | `1 == 1` | V:True, `blocked False`, `kind None` | B17 |
| FORMULA-117 | `1 == 2` | V:False | B17 |
| FORMULA-118 | final value `None` (`None`), `0`, `1`, `'x'`, `[]`, `[True]`, `10 ** 400` | each B:not_bool | B17, F4.85, F4.90, F4.92 |
| FORMULA-119 | refused `1 @ 2` | B:refused, nothing run | B19 |
| FORMULA-120 | syntax error `1 +` and empty text `""` | B:refused each, no raise | B19, B13 |
| FORMULA-121 | unknown name `foo == 1` | B:refused | B19 |
| FORMULA-122 | `False and 1 / 0` | V:False | B21 |
| FORMULA-123 | `True or 1 / 0` | V:True | B21 |
| FORMULA-124 | `True and 1 / 0` | B:zero_division | B20, B21 |
| FORMULA-125 | `False or 1 / 0` | B:zero_division | B20 |
| FORMULA-126 | one fault blocks whole: `(1 == 1) and (db('t','zz')['f'] == 1)` | B:missing_record | B20 |
| FORMULA-127 | no partial value: `[r['x'] for r in db_all('t')] == []` (field `x` absent in every row) | B:missing_field | B20 |
| FORMULA-128 | compare chain `1 < 2 < 3` | V:True | B22 |
| FORMULA-129 | chain stops at first False: `2 < 1 < None` | V:False (no `none_compare`) | B22 |
| FORMULA-130 | chain with fault in first pair: `1 < None < 3` | B:none_compare | B22, T3 |
| FORMULA-131 | chain `1 <= 2 < None` | B:none_compare | B22, T3 |
| FORMULA-132 | `args` and `today` and item names: `args['k'] == 7`; `limit == 5`; `gold_tier == 'gold'`; `today is None` on E0 | V:True, V:True, V:True, V:False | B23, F4.68 |
| FORMULA-133 | item name missing: `limit == 5` with E-nonames | B:unbound_name | B23, T28 |
| FORMULA-134 | unbound name with short-circuit: `False and limit == 5` with E-nonames | V:False | B21, B23 |
| FORMULA-135 | `evaluate` returns `EvalResult` with `detail` a `str` for ok and for blocked rows; `EvalResult` is frozen | exact | Interface |
| FORMULA-136 | never raises: `RaisingReader(RuntimeError('x'))`; `db('t','a') is None` | B:internal (pinned: a Reader exception other than `ReadUnknown` is unexpected, B18) | B18 |
| FORMULA-137 | `RaisingReader(MemoryError())`; `len(db_all('t')) == 0`. Also `RaisingReader(KeyError('k'))` on `db('t','a') is None` | B:internal each, no raise (pinned, as 136) | B18 |
| FORMULA-138 | `h1` = `raise_helper(RecursionError())`; `raise_helper(OverflowError())`; `raise_helper(MemoryError())`; `h1(1) == 1` | B:type_error each (T62: any helper exception), no raise | B18, T62 |
| FORMULA-139 | `'(' * 500 + '1' + ')' * 500 + ' == 1'` (Python 3.12 parser: "too many nested parentheses", checked) | `check_expr` → `['syntax']`; `evaluate` → B:refused; no raise | B13, B18 |
| FORMULA-140 | `2 ** 10 == 1024` | V:True (ordinary `**` works). Tests do not run `10 ** 10 ** 8` (B25) | B25, F4.81 |
| FORMULA-141 | every `EvalResult.kind` seen in this file is in the Blocking-kinds set | membership | Errors |

## 2b. Table 1 rows (T1-T28), one case per bullet row
| id | input | expected | source |
|---|---|---|---|
| FORMULA-142 | T1: `db('t','a').get('zz') != 'gold'` (key `zz` absent) | V:True | T1, F4.82, F7.35 |
| FORMULA-143 | T2a `None == None` | V:True | T2, F4.82 |
| FORMULA-144 | T2b `db('t','a').get('zz') == None` | V:True | T2 |
| FORMULA-145 | T2c `None != 3` | V:True | T2 |
| FORMULA-146 | T3a `1 < None` | B:none_compare | T3, F4.85 |
| FORMULA-147 | T3b `None >= 1` | B:none_compare | T3 |
| FORMULA-148 | T3c `None < None` | B:none_compare | T3 |
| FORMULA-149 | T3d `1 <= 2 < None` | B:none_compare | T3 |
| FORMULA-150 | T4a `1 in None` | B:none_in | T4, F4.83 |
| FORMULA-151 | T4b `'a' not in None` | B:none_in | T4 |
| FORMULA-152 | T5a `None in [1]` | V:False | T5, F4.83 |
| FORMULA-153 | T5b `None in []` | V:False | T5 |
| FORMULA-154 | T6a `db('t','zz') is None` | V:True | T6, F4.84 |
| FORMULA-155 | T6b `db('t','zz') is not None` | V:False | T6 |
| FORMULA-156 | T6c `exists(db('t','zz'))` | V:False | T6 |
| FORMULA-157 | T6d `exists(db('t','a'))` | V:True | T6 |
| FORMULA-158 | T7a `exists(1)` | V:True | T7, F4.75 |
| FORMULA-159 | T7b `exists(0)` | V:True | T7 |
| FORMULA-160 | T7c `exists('')` | V:True | T7 |
| FORMULA-161 | T8 `'1000' <= '90'` | V:True | T8, F4.87, F7.36 |
| FORMULA-162 | T9a `'b' > 'a'` | V:True | T9, F4.87 |
| FORMULA-163 | T9b `'a' < 'a'` | V:False | T9 |
| FORMULA-164 | T10a `'a' < 1` | B:bad_operand | T10 |
| FORMULA-165 | T10b `[1] < [2]` | B:bad_operand | T10 |
| FORMULA-166 | T11a `1 in 'abc'` | B:bad_operand | T11 |
| FORMULA-167 | T11b `'a' in 5` | B:bad_operand | T11 |
| FORMULA-168 | T11c `1 in 5` | B:bad_operand | T11 |
| FORMULA-169 | T12a `'a' in 'abc'` | V:True | T12, F4.76 |
| FORMULA-170 | T12b `'k' in db('t','a')` | V:True; and `'zz' in db('t','a')` V:False | T12 |
| FORMULA-171 | T12c `2 in [1, 2]` | V:True | T12 |
| FORMULA-172 | T13 `db('t','a')['zz'] == 1` (key absent) | B:missing_field | T13, F4.85 |
| FORMULA-173 | T14 `db('t','a').get('zz') is None` | V:True (not blocked) | T14, F4.86 |
| FORMULA-174 | T15 `db('t','a').get('zz', 5) == 5` | V:True | T15, F4.79 |
| FORMULA-175 | T15b `db('t','a').get('k', 5) == 1` (present key wins) | V:True | T15 |
| FORMULA-176 | T16 `db('t','zz')['f'] == 1` | B:missing_record | T16, F4.85 |
| FORMULA-177 | T17 `db('t','zz').get('f') is None` | B:missing_record | T17 |
| FORMULA-178 | T18a `args['m'] == 1` on E0 (no `m`) | B:missing_field | T18, F4.68 |
| FORMULA-179 | T18b `args.get('m') is None` | V:True | T18, F4.86 |
| FORMULA-180 | T18c `args['k'] == 7` with E-args0 | B:missing_field | T18 |
| FORMULA-181 | T19a `[1,2][5] == 1` | B:bad_index | T19 |
| FORMULA-182 | T19b `[][-1] == 1` | B:bad_index | T19 |
| FORMULA-183 | T19c `[1,2]['a'] == 1` | B:bad_index | T19 |
| FORMULA-184 | T20 `[1,2][-1] == 2` | V:True | T20, F4.79 |
| FORMULA-185 | T21a `db('t','nan')['f'] < 1` | B:non_finite | T21, F4.91, C4.3 |
| FORMULA-186 | T21b `1 > db('t','nan')['f']` | B:non_finite | T21 |
| FORMULA-187 | T21c `db('t','nan')['f'] == db('t','nan')['f']` | B:non_finite | T21, C7.9 |
| FORMULA-188 | T21d `db('t','nan')['f'] != 1` | B:non_finite | T21 |
| FORMULA-189 | T21e `db('t','inf')['f'] > 1` (infinity operand) | B:non_finite | T39, F4.91 |
| FORMULA-190 | T22 `date('2025-01-02') < date('2025-01-03')` | V:True | T22, F4.74 |
| FORMULA-191 | T23a `date('2025-01-02 10:00:00') == date('2025-01-02 10:00:00')` | V:True (date-time value) | T23, F4.74 |
| FORMULA-192 | T23b `date('bad') is None` | V:True | T23, G4.13 |
| FORMULA-193 | T23c `date(5) is None` | V:True | T23 |
| FORMULA-194 | T23d `date(None) is None` | V:True | T23 |
| FORMULA-195 | T23e `date('2025-02-30') is None` | V:True | T23 |
| FORMULA-196 | T23f `date('2025-01-02T10:00:00') is None` | V:True | T23 |
| FORMULA-197 | T24 `date('2025-01-02') == today` (today 09:00) | V:False | T24, F4.97, F7.37 |
| FORMULA-198 | T25a `date('bad') < today` | B:none_compare | T25, F4.85 |
| FORMULA-199 | T25b `date('2025-01-02') < today` on E-today-None | B:none_compare | T25 |
| FORMULA-200 | T25c `date('2025-01-02') < today` on E0 | V:True (midnight < 09:00) | T25 |
| FORMULA-201 | T26 `today is None` on E-today-None | V:True | T26, F4.68, F4.84 |
| FORMULA-202 | T27a `db('t','a') is None` with RU | B:read_unknown | T27, B24 |
| FORMULA-203 | T27b `len(db_all('t')) == 0` with RU | B:read_unknown | T27 |
| FORMULA-204 | T27c `shown('t','a') is None`, `len(shown_all('t')) == 0`, `len(events()) == 0` each with RU | B:read_unknown each | B24 |
| FORMULA-204b | empty DB absence tests (fail-open guard): with RU, `db('t','a') is not None`; `exists(db('t','a'))`; `not exists(db('t','a'))`; `db('t','a').get('f') is None`; `len(db_all('t')) > 0` | B:read_unknown each (never V:True/V:False) | B24, 1e:18 |
| FORMULA-205 | T27d short circuit: `False and db('t','a') is None` with RU | V:False | B21, B24 |
| FORMULA-206 | T27e an expression with no read on RU: `1 == 1` | V:True | B24 |
| FORMULA-207 | T28 `limit == 5` with E-nonames | B:unbound_name | T28, B23 |
| FORMULA-208 | reads: `db('t','a')['n'] == 3`; `len(db_all('t')) == 2`; `shown('t','a')['k'] == 1`; `len(shown_all('t')) == 2`; `len(events(tool='book', ok=True)) == 1`; `len(events()) == 0` | V:True each | B2, F4.69 |

## 2c. Table 3: helpers (T60-T66), B49
The helper callables are plain Python lambdas in `Env.helpers`.
| id | input | expected | source |
|---|---|---|---|
| FORMULA-209 | T60a `h1(db('t','zz')) == 1`; helper callable counts calls | B:helper_none_arg; callable never called | T60, F4.121, F9.5 |
| FORMULA-210 | T60b `h1(None) == 1` | B:helper_none_arg, not run | T60 |
| FORMULA-211 | T60c `h2(1, None) == 1`; `h2(None, 1) == 1` | B:helper_none_arg each | T60 |
| FORMULA-212 | T60d `h1(args.get('m')) == 1` (None via `.get`) | B:helper_none_arg | T60 |
| FORMULA-213 | T61a `h1([1, None]) == 1` | B:helper_none_arg, not run | T61, F4.94 |
| FORMULA-214 | T61b `h1([[1, None]]) == 1` (nested list) | B:helper_none_arg | T61 |
| FORMULA-215 | T61c `h1([r.get('zz') for r in db_all('t')]) == 1` | B:helper_none_arg | T61 |
| FORMULA-216 | T61d `h1([1, 2]) == [1,2]` helper returns arg; no None | V:True (not blocked) | T61 |
| FORMULA-217 | T62a helper raises `ValueError` on `h1(1)` | B:type_error | T62, F4.121, F4.129 |
| FORMULA-218 | T62b helper raises `KeyError`, `ZeroDivisionError`, `RuntimeError`, `HelperError('x', kind='raised')` | B:type_error each | T62, B49, F6.18 |
| FORMULA-219 | B49 mapping: helper raises `HelperError` with kind `unknown`, `arg_count`, `not_runnable` | B:type_error each | B49, L11 |
| FORMULA-220 | B49 `HelperError(kind='none_arg')` raised by callable | B:helper_none_arg | B49 |
| FORMULA-221 | B49 `HelperError(kind='non_plain')` raised by callable | B:non_plain_result | B49 |
| FORMULA-222 | B49 `HelperError(kind='non_finite')` raised by callable | B:non_finite | B49 |
| FORMULA-223 | T63a helper returns `float('nan')`: `h1(1) > 0` | B:non_finite | T63, F4.123 |
| FORMULA-224 | T63b helper returns `inf`, `-inf` | B:non_finite each | T63 |
| FORMULA-225 | T63c helper returns `[1, float('nan')]` and `{'a': [float('inf')]}` (any depth) | B:non_finite each | T63 |
| FORMULA-226 | T64a helper returns a `set` | B:non_plain_result | T64, F4.123 |
| FORMULA-227 | T64b helper returns a `tuple` | B:non_plain_result | T64 |
| FORMULA-228 | T64c helper returns a `datetime` | B:non_plain_result | T64 |
| FORMULA-229 | T64d helper returns an `object()` | B:non_plain_result | T64 |
| FORMULA-230 | T64e helper returns a list containing a set | B:non_plain_result | T64 |
| FORMULA-231 | plain results accepted: `h1 = ret_helper(v)` for v in `1`, `1.5`, `'a'`, `True`, `None`, `[1,'a',None]`, `{'k':[1]}`; expression `h1(1) is None` | V:(v is None) each, never blocked | T64 |
| FORMULA-232 | T65a helper returns True: `h1(True)` | V:True | T65, F4.121 |
| FORMULA-233 | T65b helper returns False: `h1(False)` | V:False | T65 |
| FORMULA-234 | T65c `h1(True) and h1(True)` / `not h1(False)` | V:True | T65 |
| FORMULA-235 | T66a helper returns `5`: `h1(5)` final value | B:not_bool | T66, F4.85 |
| FORMULA-236 | T66b helper returns `'ok'`; returns `[True]`; returns `None` as final | B:not_bool each | T66 |
| FORMULA-237 | helper receives plain Python values (not copies checked here): `h2(1, 2) == 3` | V:True | B6 |
| FORMULA-238 | helper result feeds a compare: `h1(3) > 2` helper returns arg | V:True | T65 |

# SLICE 3: evaluate arithmetic, numbers, functions, logic (T29-T59); condition grammar
All evaluate rows use E0 unless stated.

## 3a. Arithmetic and numbers (T29-T39)
| id | input | expected | source |
|---|---|---|---|
| FORMULA-239 | T29a `None + 1 == 1` | B:bad_operand | T29, F4.85 |
| FORMULA-240 | T29b `1 - None == 1` | B:bad_operand | T29 |
| FORMULA-241 | T29c `'a' + 'b' == 'ab'` | B:bad_operand | T29 |
| FORMULA-242 | T29d `[1] + [2] == [1,2]` | B:bad_operand | T29 |
| FORMULA-243 | T29e `db('t','a') * 2 == 1` (dict) | B:bad_operand | T29 |
| FORMULA-244 | T29f `'a' * 2 == 'aa'` | B:bad_operand | T29 |
| FORMULA-245 | T29g `'%d' % 5 == '5'` | B:bad_operand | T29 |
| FORMULA-246 | T30a `True + 1 == 2` | B:bad_operand | T30, F4.85, F7.34 |
| FORMULA-247 | T30b `2 * False == 0` | B:bad_operand | T30 |
| FORMULA-248 | T30c `True // 1 == 1` | B:bad_operand | T30 |
| FORMULA-249 | T30d `db('t','bl')['n'] + 1 == 2` (bool from data) | B:bad_operand | T30 |
| FORMULA-250 | T31a `-'a' == 1` | B:bad_operand | T31 |
| FORMULA-251 | T31b `-None == 1` | B:bad_operand | T31 |
| FORMULA-252 | T31c `-True == 1` | B:bad_operand | T31 |
| FORMULA-253 | T31d `-[1] == 1` | B:bad_operand | T31 |
| FORMULA-254 | T32a `-3 < 0` | V:True | T32, F4.77 |
| FORMULA-255 | T32b `7 % 4 == 3` | V:True | T32 |
| FORMULA-256 | T32c `7 // 2 == 3` | V:True | T32 |
| FORMULA-257 | T32d `2 ** 3 == 8` | V:True | T32 |
| FORMULA-258 | T32e `1 / 4 == 0.25` | V:True | T32 |
| FORMULA-259 | T33a `1 / 0 == 1` | B:zero_division | T33 |
| FORMULA-260 | T33b `1 % 0 == 1` | B:zero_division | T33 |
| FORMULA-261 | T33c `1 // 0 == 1` | B:zero_division | T33 |
| FORMULA-262 | T33d `1 / 0.0 == 1` | B:zero_division | T33 |
| FORMULA-263 | T33e `0 ** -1 == 1` | B:zero_division | T33 |
| FORMULA-264 | T33f `0.0 ** -1 == 1` | B:zero_division | T33 |
| FORMULA-265 | T34 `10 ** 400 / 3 > 1` | B:overflow | T34, F4.92 |
| FORMULA-266 | T35a `2.0 ** 10000 > 1` | B:overflow | T35 |
| FORMULA-267 | T35b `1e308 * 10 > 1` (result inf) | B:non_finite | T35, F4.91 |
| FORMULA-268 | T35c `db('t','big')['f'] * 10 > 1` | B:non_finite | T35 |
| FORMULA-269 | T36 `(-8) ** 0.5 > 0` | B:complex_result | T36 |
| FORMULA-270 | T37 `10 ** 400 > 5` | V:True | T37, F4.92 |
| FORMULA-271 | T38 final values `1`, `0`, `'x'`, `None`, `[True]`, `10 ** 400` (also in 118; here one case per value) | B:not_bool each | T38 |
| FORMULA-272 | T39a NaN operand to arithmetic: `db('t','nan')['f'] + 1 > 0` | B:non_finite | T39 |
| FORMULA-273 | T39b `min(db('t','nan')['f'], 1) == 1`; `abs(db('t','nan')['f']) > 0`; `round(db('t','nan')['f']) == 1`; `max([1, db('t','inf')['f']]) > 0` | B:non_finite each | T39 |
| FORMULA-274 | T39c ±inf operand: `db('t','inf')['f'] - 1 > 0`; `-db('t','inf')['f'] < 0` | B:non_finite each | T39 |
| FORMULA-275 | T39d `sum([db('t','nan')['f']]) > 0`; `db('t','nan')['f'] == 1` | B:non_finite each | T39 |
| FORMULA-276 | T39e NaN in a list element of compare: `db('t','nan')['f'] in [1]` | B:non_finite | T39 |

## 3b. Functions (T40-T52)
| id | input | expected | source |
|---|---|---|---|
| FORMULA-277 | T40a `min(1, 2) == 1` | V:True | T40, F4.75 |
| FORMULA-278 | T40b `max(0, 5) == 5` | V:True | T40 |
| FORMULA-279 | T40c `min([3, 1]) == 1` | V:True | T40 |
| FORMULA-280 | T40d `max(r['p'] for r in db_all('t')) > 0` | V:True | T40, F4.93, G4.3 |
| FORMULA-281 | T40e `max(r['p'] for r in db_all('t')) > 5` | V:False | T40 |
| FORMULA-282 | T41a `min(1, True) == 1` | B:bad_argument | T41, F4.88 |
| FORMULA-283 | T41b `max(None, 1) == 1` | B:bad_argument | T41 |
| FORMULA-284 | T41c `min('a','b') == 'a'` | B:bad_argument | T41 |
| FORMULA-285 | T41d `min([1,'a']) == 1` | B:bad_argument | T41 |
| FORMULA-286 | T41e `min([True]) == True` | B:bad_argument | T41 |
| FORMULA-287 | T42a `min([]) == 1` | B:empty_sequence | T42 |
| FORMULA-288 | T42b `max([]) == 1` | B:empty_sequence | T42 |
| FORMULA-289 | T42c `max(r['p'] for r in db_all('user')) > 0` (empty generator) | B:empty_sequence | T42 |
| FORMULA-290 | T43a `abs(-2) == 2` | V:True | T43 |
| FORMULA-291 | T43b `abs('a') == 1` | B:bad_argument | T43 |
| FORMULA-292 | T43c `abs(None) == 1` | B:bad_argument | T43 |
| FORMULA-293 | T43d `abs(True) == 1` | B:bad_argument | T43 |
| FORMULA-294 | T44a `round(2.5) == 2` | V:True | T44 |
| FORMULA-295 | T44b `round(3.5) == 4` | V:True | T44 |
| FORMULA-296 | T44c `round(2.567, 2) == 2.57` | V:True | T44 |
| FORMULA-297 | T45a `round('a') == 1` | B:bad_argument | T45 |
| FORMULA-298 | T45b `round(True) == 1` | B:bad_argument | T45 |
| FORMULA-299 | T45c `round(1.5, True) == 2` | B:bad_argument | T45 |
| FORMULA-300 | T45d `round(1.5, 1.5) == 1` | B:bad_argument | T45 |
| FORMULA-301 | T45e `round(1.5, None) == 2` | B:bad_argument | T45 |
| FORMULA-302 | T46 `sum([True, True, False]) == 2` | V:True | T46, F4.89, F4.96, F7.36 |
| FORMULA-303 | T47a `sum([]) == 0` | V:True | T47 |
| FORMULA-304 | T47b `sum([1.5, 2]) == 3.5` | V:True | T47 |
| FORMULA-305 | T47c `sum(r['n'] for r in db_all('t')) == 3` | V:True | T47, G4.3 |
| FORMULA-306 | T48a `sum([1, None]) == 1` | B:bad_argument | T48 |
| FORMULA-307 | T48b `sum(['a']) == 1` | B:bad_argument | T48 |
| FORMULA-308 | T48c `sum(None) == 1` | B:bad_argument | T48 |
| FORMULA-309 | T48d `sum(5) == 5` | B:bad_argument | T48 |
| FORMULA-310 | T48e `sum([[1]]) == 1` | B:bad_argument | T48 |
| FORMULA-311 | T49a `len([1]) == 1` | V:True | T49 |
| FORMULA-312 | T49b `len('ab') == 2` | V:True | T49 |
| FORMULA-313 | T49c `len(()) == 0` | V:True | T49 |
| FORMULA-314 | T50a `len(None) == 0` | B:bad_argument | T50 |
| FORMULA-315 | T50b `len(5) == 0` | B:bad_argument | T50 |
| FORMULA-316 | T50c `len(db('t','a')) == 3` (dict) | B:bad_argument | T50 |
| FORMULA-317 | T51a `any([])` | V:False | T51 |
| FORMULA-318 | T51b `all([])` | V:True | T51 |
| FORMULA-319 | T51c `any([True, False])` | V:True | T51 |
| FORMULA-320 | T51d `all([True, False])` | V:False | T51 |
| FORMULA-321 | T52a `any([1])` | B:not_bool | T52, F4.90 |
| FORMULA-322 | T52b `all(['a'])` | B:not_bool | T52 |
| FORMULA-323 | T52c `any([None])` | B:not_bool | T52 |
| FORMULA-324 | T52d `any(None)` | B:bad_argument | T52 |
| FORMULA-325 | T52e `all(5)` | B:bad_argument | T52 |

## 3c. Logic (T53-T59)
| id | input | expected | source |
|---|---|---|---|
| FORMULA-326 | T53a `not 1` | B:not_bool | T53, F4.90, C7.9 |
| FORMULA-327 | T53b `not None` | B:not_bool | T53 |
| FORMULA-328 | T53c `not 'x'` | B:not_bool | T53 |
| FORMULA-329 | T53d `not []` | B:not_bool | T53 |
| FORMULA-330 | T53e `not True` / `not False` | V:False / V:True | T53 |
| FORMULA-331 | T54a `1 and True` | B:not_bool | T54 |
| FORMULA-332 | T54b `True and 1` | B:not_bool | T54 |
| FORMULA-333 | T54c `None or True` | B:not_bool | T54 |
| FORMULA-334 | T54d `True or None` (right part never runs) | V:True | T54, B21 |
| FORMULA-335 | T54e `False or None` (right part runs) | B:not_bool | T54 |
| FORMULA-336 | T55a `False and 1` | V:False | T55, B21 |
| FORMULA-337 | T55b `True or 1` | V:True | T55 |
| FORMULA-338 | T56 `len([r for r in db_all('t') if r['n']]) == 1` (`r['n']` ints) | B:not_bool | T56, F4.90 |
| FORMULA-339 | T56b comprehension `if` with bool values: `len([r for r in db_all('t') if r['p'] > 2]) == 1` | V:True | T56 |
| FORMULA-340 | T57a `True == 1` | V:True | T57, F4.82 |
| FORMULA-341 | T57b `1 == 1.0` | V:True | T57 |
| FORMULA-342 | T57c `'1' == 1` | V:False | T57 |
| FORMULA-343 | T58a `date('2025-01-03') - date('2025-01-02') == 1` | B:bad_operand | T58 |
| FORMULA-344 | T58b `today + 1 == 1` | B:bad_operand | T58 |
| FORMULA-345 | T59a `db('t','txt')['n'] + 1 > 2` (text) | B:bad_operand | T59, F4.85 |
| FORMULA-346 | T59b `db('t','nul')['n'] + 1 > 2` (None) | B:bad_operand | T59 |
| FORMULA-347 | `x['k'] + 1 > 2` fine when numeric: `db('t','a')['n'] + 1 > 3` | V:True | T59 |
| FORMULA-348 | loop variable shadow-free comprehension result: `[r['p'] for r in db_all('t')] == [2, 5]` | V:True | B2 |
| FORMULA-349 | the F4.57-style expression on a small fixture: `args['n'] == max(0, args['t'] - len(db('reservation', args['r'])['p']) * h2(1, 1))` with `make_env(args={'n':0,'t':3,'r':'r1'}, reader=FakeReader(tables={('reservation','r1'): {'p':[1,2]}}), helpers={'h1': lambda a: a, 'h2': lambda a, b: 2})` | V:True (`max(0, 3 - 2*2) == 0`) | F4.57, B2 |

## 3d. Condition grammar (B26-B35, B33a, B67)
| id | input | expected | source |
|---|---|---|---|
| FORMULA-350 | `parse_condition("a")` | `Atom('a')` (frozen dataclass; `atoms == ['a']`) | B26 |
| FORMULA-351 | `parse_condition("TRUE")`, `("FALSE")` | `Const(True)`, `Const(False)` | B26, B34 |
| FORMULA-352 | `NOT a` | `Not(Atom('a'))` | B26 |
| FORMULA-353 | `NOT NOT a` | `Not(Not(Atom('a')))` | B27 |
| FORMULA-354 | `a AND b` | `And((Atom('a'), Atom('b')))` (field `operands` is a tuple, skeleton) | B26 |
| FORMULA-355 | `a OR b` | `Or((Atom('a'), Atom('b')))` | B26 |
| FORMULA-356 | precedence `a OR b AND c` | `Or((Atom('a'), And((Atom('b'), Atom('c')))))` | B27, F4.27 |
| FORMULA-357 | precedence `a AND b OR c` | `Or((And((Atom('a'), Atom('b'))), Atom('c')))` | B27 |
| FORMULA-358 | `NOT a AND b` | `And((Not(Atom('a')), Atom('b')))` | B27 |
| FORMULA-359 | `a AND b AND c` | `And((Atom('a'), Atom('b'), Atom('c')))` | B27 |
| FORMULA-360 | `a OR b OR c` | `Or((Atom('a'), Atom('b'), Atom('c')))` | B27 |
| FORMULA-361 | parentheses `(a OR b) AND c` | `And((Or((Atom('a'), Atom('b'))), Atom('c')))`; parentheses add no node: `((a))` → `Atom('a')` | B26 |
| FORMULA-362 | F4.61 `(under_renewal_limit) OR (staff_member AND (TRUE))` | `Or((Atom('under_renewal_limit'), And((Atom('staff_member'), Const(True)))))`; atoms `['under_renewal_limit','staff_member']` | F4.61, B30 |
| FORMULA-363 | atom regex ok: `a1`, `abc_d2`, `a__bv_true` | parse as atoms | B26 |
| FORMULA-364 | atom regex bad: `A`, `1a`, `_a`, `a-b`, `Ab` as whole text | `FormulaSyntaxError` kind `bad_token` | B26, B29 |
| FORMULA-365 | refused words `IMPLIES`, `ALWAYS`, `EVENTUALLY`, `NEXT`, `UNTIL`: `a IMPLIES b`, `ALWAYS a`, `EVENTUALLY a`, `NEXT a`, `a UNTIL b` | `FormulaSyntaxError` `.kind=='refused_operator'` each | B28, F4.28 |
| FORMULA-366 | empty text `""`, `"   "` (whitespace only counts as empty) | `FormulaSyntaxError` kind `empty` each | B29 |
| FORMULA-367 | unbalanced `(a`, `a)`, `((a)`, `a ) b`, `(a))` | kind `parens` each (pinned: any text with unbalanced parentheses gives `parens`, before other kinds) | B29 |
| FORMULA-368 | missing operand `a AND`, `AND a`, `a OR`, `NOT`, `()` | kind `syntax` | B29 |
| FORMULA-369 | doubled operand `a b`, `a AND AND b`, `a OR OR b` | kind `syntax` | B29 |
| FORMULA-370 | lower-case words `a and b`, `a or b`, `not a`, `true`, `false` | kind `bad_token` | B29 |
| FORMULA-371 | other upper-case word `a XOR b`, `FOO` | kind `bad_token` | B29 |
| FORMULA-372 | text after a complete condition `a AND b c`; `(a) b`; `(a) (b)` | kind `syntax` each | B29 |
| FORMULA-373 | `FormulaSyntaxError` has `.kind` and `.detail` attributes (str) | present | Errors |
| FORMULA-374 | `atoms` first-appearance order and distinct: `b AND a AND b OR c` | `['b','a','c']` | B30, S20 |
| FORMULA-375 | `atoms` of `TRUE AND FALSE` | `[]` | B30 |
| FORMULA-376 | `atoms` of `(a OR b) AND NOT (c AND NOT d)` | `['a','b','c','d']` | B35 |
| FORMULA-377 | `eval_condition(parse_condition("a AND b"), {'a':True,'b':False})` | False; and `{'a':True,'b':True}` True | B31 |
| FORMULA-378 | `OR`/`NOT`/`TRUE`/`FALSE`: `a OR b` with a False,b True -> True; `NOT a` -> inverse; `TRUE` -> True; `FALSE` -> False (values `{}`) | exact | B31 |
| FORMULA-379 | callable values: `{'a': lambda: True}`; callable called exactly once even if atom appears twice (`a AND a`) | True; call count 1 | B31 |
| FORMULA-380 | short circuit: `a AND b` with a False: callable for b not called; `a OR b` with a True: b not called | call count 0 | B31 |
| FORMULA-381 | short circuit also means missing atom not needed does not raise: `a OR b` with `{'a': True}`; also `{'a': True, 'b': 1}` (unneeded non-bool) | True each, no error | B31 |
| FORMULA-382 | left to right: callables record order for `a AND b AND c` all True | order a,b,c | B31 |
| FORMULA-383 | value not a bool: `{'a': 1}`, `{'a': None}`, `{'a': 'x'}` | `TypeError` each | B31 |
| FORMULA-384 | callable returns non-bool `lambda: 1` | `TypeError` | B31 |
| FORMULA-385 | missing needed atom `a AND b` with `{'a': True}` | `KeyError` | B31 |
| FORMULA-386 | polarity `a AND NOT b` | `{'a':'pos','b':'neg'}` | B32, B35 |
| FORMULA-387 | polarity `a OR NOT a` | `{'a':'both'}` (one entry) | B32, B35 |
| FORMULA-388 | polarity `(a OR b) AND NOT (c AND NOT d)` | `{a:pos,b:pos,c:neg,d:pos}` | B35, F4.61 |
| FORMULA-389 | polarity `NOT NOT a` | `{'a':'pos'}` | B32 |
| FORMULA-390 | polarity `a AND a` (repeats same sign) | `{'a':'pos'}` one key | B32 |
| FORMULA-391 | polarity `NOT a AND NOT a` | `{'a':'neg'}` | B32 |
| FORMULA-392 | polarity `TRUE`, `FALSE`, `TRUE AND FALSE` | `{}` each; an absent atom is not a key | B34, G5.18 |
| FORMULA-393 | `blocking_direction('pos')` | False | B33, G5.7 |
| FORMULA-394 | `blocking_direction('neg')` | True | B33 |
| FORMULA-395 | `blocking_direction('both')` | None | B33 |
| FORMULA-396 | `rename_negated("a AND NOT b", "b", "b__bv_true")` | `a AND NOT b__bv_true` | B33a, T67, L13 |
| FORMULA-397 | `rename_negated("b OR NOT b", "b", "b__bv_true")` | `b OR NOT b__bv_true` | T67 |
| FORMULA-398 | `rename_negated("NOT (a AND NOT a)", "a", "a__bv_true")` | `NOT (a__bv_true AND NOT a)` | T67 |
| FORMULA-399 | `rename_negated("a AND b", "b", "x")` (no negated occurrence) | unchanged | B33a |
| FORMULA-400 | `rename_negated` keeps all other text byte for byte, including odd spacing: `"a  AND   NOT  b"` | `"a  AND   NOT  b__bv_true"` | B33a |
| FORMULA-401 | `rename_negated("NOT NOT a", "a", "n")` (two NOTs = even) | unchanged | B33a |
| FORMULA-402 | `rename_negated` does not rename a longer atom with the same prefix: `NOT ab AND NOT a`, atom `a` | `NOT ab AND NOT n` | B33a |
| FORMULA-403 | `rename_negated("NOT a", "a", "n")` and `"NOT (a)"` | `NOT n`; `NOT (n)` | B33a |
| FORMULA-404 | frozen dataclasses: `Atom('a').name = 'b'`; `Const(True).value = False`; `Not(Atom('a')).operand = Atom('b')` (field names from the skeleton at fcfaef6: `Atom.name`, `Const.value`, `Not.operand`, `And.operands`, `Or.operands`) | `dataclasses.FrozenInstanceError` each | B26, Interface |
| FORMULA-405 | condition functions do not raise on odd input: `atoms(parse_condition("a"))`, `polarity` on `Const` | no raise | Errors |

## 3e. Added by review
| id | input | expected | source |
|---|---|---|---|
| FORMULA-406 | loop variable used outside its comprehension: `[r for r in [1]] == [] and r == 1` | P:unknown_name (detail names `r`) | B3 |
| FORMULA-407 | positional `events` argument follows the `tool=` rule [reviewer, fail closed; AR-G2-F1]: `events('nosuch')`; `events(args['t'])`; `events(1)` | P:events_argument each; `len(events('book')) == 0` → `[]` | B5, B12 |
| FORMULA-408 | `names_used("any(r['p'] > limit for r in db_all('t'))", SC)`; `names_used("[gold_tier for r in db_all('t')] == []", SC)` | `['limit']`; `['gold_tier']` (names inside a comprehension count; the loop variable does not) | B15 |
| FORMULA-409 | reads pass the run-time values to the Reader (`FakeReader().calls`): `db('t', args['k']) is None` → `('db', ('t', 7), {})` or the same with `oid=7` as keyword (test accepts either form: kind `'t'`, oid `7`); `len(events(tool='book', ok=True)) == 1` → events got tool `'book'`, ok `True`; `len(events('book')) == 0` → events got tool `'book'`, ok None | V:True (R0 has no `('t', 7)` row); V:True; V:True; calls as listed | B2, F4.69 |
| FORMULA-410 | ReadUnknown has no partial value: with RU, `db('t','a') is None or True`; `True and len(db_all('t')) == 0`; `not (db('t','a') is None)`; `any(r['p'] > 0 for r in db_all('t')) or True` | B:read_unknown each | B20, B24 |
| FORMULA-411 | `.get` or `[...]` on a None that is not a record read: `args.get('m').get('x') is None`; `args.get('m')['x'] == 1`; `(1).get('x') is None` | `blocked is True`, `value is None`, kind in the Blocking-kinds set (kind not pinned; contract silent) | B20, fail closed |
| FORMULA-412 | date-time against other types: `today < 1`; `date('2025-01-02') < 'a'`; `today == 'x'` | B:bad_operand; B:bad_operand; V:False (plain `==`, T57) | T10, T57 `[lead]` |
| FORMULA-413 | mixed int/float: `1 < 1.5`; `2.0 == 2`; `1.5 + 1 == 2.5` | V:True each | T32, T57 |
| FORMULA-414 | `date('2025-01-02 10:00:00') > date('2025-01-02')` (time kept) | V:True | T23, F4.74 |
| FORMULA-415 | item name values of any type: `make_env(names={'limit': None, 'gold_tier': 'gold'})`, `limit is None` → V:True; `limit > 1` → B:none_compare | as listed | B23, T3 |
| FORMULA-416 | parser overflow: `'-' * 100000 + '1'` (Python 3.12 parser raises MemoryError, checked) | `check_expr` → `['syntax']`, no raise; `evaluate` → B:refused; `names_used` and `parse_expr` raise `FormulaSyntaxError` (not MemoryError) | B13, B18, S16 |
| FORMULA-417 | deep AST: `'not ' * 3000 + 'True'` (parses) | `check_expr` and `evaluate` do not raise; `evaluate` gives V:True or `blocked is True` (kind any) | B18 |
| FORMULA-418 | broken flag: `code_item('c1', 'foo == 1', broken=True)`; `subtype_('s1', {'expr': 'foo == 1'}, broken=True)` | `content_problems` → `[]` (content checks skip broken records) | B46, ontology B57, B65, F7.11 |
| FORMULA-419 | `eval_condition(parse_condition("NOT a"), {'a': False})` → True; `parse_condition("TRUE OR a")` with `{}` → True (a not needed) | exact | B31 |
| FORMULA-420 | `rename_negated("a AND NOT a", "a", "n")` | `a AND NOT n` | B33a |
| FORMULA-422 | FUNCTIONS name as a bare value: `len == 1`; `[db] == []` | P:unknown_name each | B3 |
| FORMULA-424 | `content_problems` checks expressions against `Scope.from_o(o)`: O with `helper_item('h1', ['a'])`, `code_item('c1', 'h1(1) == 1')` → `[]`; `code_item('c2', 'h1(1, 2) == 1')` → OProblem `record=='c2'`, `field=='expr'`, `code=='arg_count'`; `code_item('c3', "db('nosuch','a') is None")` → `code=='unknown_type'` | as listed | B45, S23 | (changed per ruling, 2026-12-19) |

# Trace
F4.27: 350-362, 374, 386-388
F4.28: 365
F4.64: 1, 28, 59
F4.65: 48, 51, 115, 119, 120
F4.66: 115, 119
F4.67: 1, 2, 38, 39, 104
F4.68: 12, 15, 132, 133, 178, 180, 201
F4.69: 6, 19, 105, 208
F4.70: 13, 20, 21, 105
F4.71: 43
F4.72: 43
F4.73: 44-47
F4.74: 190-196
F4.75: 158-160, 277-281
F4.76: 7, 169-171
F4.77: 8, 254-258
F4.78: 22
F4.79: 3, 4, 174, 175, 184
F4.80: 23-32
F4.81: 103, 140
F4.82: 142-145, 340-342, 100
F4.83: 150-153
F4.84: 154-157, 201
F4.85: 118, 146-149, 172, 176, 177, 178, 239-253, 345, 346
F4.86: 173, 179
F4.87: 161-163
F4.88: 282-286, 290-301, 98
F4.89: 302
F4.90: 118, 321-338, 101
F4.91: 185-189, 267, 268, 272-276
F4.92: 118, 265, 266, 270, 271
F4.93: 10, 11, 113, 114, 280
F4.94: 213-216
F4.95: 96
F4.96: 97, 98, 302
F4.97: 99, 197
F4.98: 85, 86, 87
F4.99: 86, 88
F4.100: 58, 59, 89, 92
F4.101: 107
F7.34: 246-249
F7.35: 100, 142
F7.36: 112, 161, 302
F7.37: 112, 197
F9.5: 209-212
F1.6: 108-111 (RUNTIME_CLAIMS env fixtures; source choice is stage2's)
F9.9: 112 (pointer to the language and run-time rules; B lines covered above)
F9.11: 10, 11, 113 (covered through F4.90-F4.94 rows)
Review additions: B3: 406, 422. B12/B5: 407. B15: 408. B2: 409. B20/B24/1e:18: 204b, 410, 411. T10/T57: 412. T32: 413. T23: 414. B23: 415. B13/B18: 139, 416, 417. B46/F7.11: 418. B31: 419. B33a: 420. B45/S23: 424.

## Review (Opus case reviewer, 2026-12-19)
Read: contract formula.md, brief seam rules, phase2_common, AR-G2-2 and the lead's update, skeleton signatures at fcfaef6. No code bodies.
Rulings on the designer's open items:
- FORMULA-34: all three texts parse in mode eval on Python 3.12 (checked with `ast.parse`). Pinned `refused_form` (B10).
- FORMULA-35, 40: pinned `refused_form` present. Extra kinds in the same list are allowed, because `check_expr` collects every problem (B13).
- FORMULA-136/137: pinned `internal`. A Reader exception other than `ReadUnknown` is unexpected (B18). Blocked either way. Added `KeyError` from a Reader.
- FORMULA-139: 500 parens is a parser error on 3.12. Pinned `syntax` / `refused`. The open "either" moved to 417 (deep `not` chain), where only "no raise, and blocked if not V:True" is pinned.
- FORMULA-404: the skeleton field is `Atom.name`. Pinned all node field names. `And`/`Or` operands are tuples; 354-361 now give exact trees.
- FORMULA-87/88: no module-attribute patching. Tests use `monkeypatch.setitem` on the `FUNCTIONS` dict object, so the import style does not matter. Builder seam: `FUNCTIONS` stays a plain dict and `language_section()` reads it at call time. 88 now changes a note instead of testing a missing helper. 89 dropped its tuple patch.
- B41b (109, 111): per the lead's ruling both rows expect `not_bool`. Added direct `evaluate` checks.
Other changes:
- Pinned vague rows: 48 (exact `['syntax']`), 50, 58 (AST node coverage, labels free), 60 (exact Scope from a FakeO, `respond` in actions), 71 (`.kind == 'syntax'`), 74-82 (exact records via the builders in Fakes, patched `check_helper`), 92 (scope SC), 96-107 (exact substrings), 108-110 (Env in row 3, topics by expected kind), 115 (helper also not run), 138 (`type_error`), 231, 273, 275, 349 (exact env), 362, 366, 367/372 (unbalanced parens → `parens` first), 381.
- Removed 41 (no-op row).
- Added 204b, 406-420, 422, 424 (20 new rows). Main ones: empty-DB absence tests must block in every form (204b, 410). Positional `events('x')` follows the `tool=` rule (407, AR-G2-F1). `content_problems` uses `Scope.from_o(o)` (424) and skips `broken` records (418). Parser overflow never escapes (416).
- New `## Fakes` and `## Slices` sections at the top. Writers import every fake from `g2_fakes.py`.
Not pinned on purpose: kind for `.get`/`[...]` on a non-record None (411 asserts blocked only).

## Review-1 additions (lead, 2026-12-19)
Test file: `tests/v5/test_formula_review1.py`. "blocked" = `blocked=True, value=None`; kind pinned only where the contract names it.
| id | input | expected | source |
|---|---|---|---|
| FORMULA-425 | `events('book', tool='cancel')` (both book and cancel are in `SC.actions`) | `check_expr` → P:`events_argument`. `evaluate` → blocked (kind not named; not `internal`). The reader gets no `events` call at all, so it never ran as `events('book')`. | B12, AR-G2-F1 |
| FORMULA-426 | `5 not in args['l']`, `l=[nan]` | B:`non_finite` | T21, T39 |
| FORMULA-427 | `5 in args['l']`, `l=[nan]` | B:`non_finite` | T21, T39 |
| FORMULA-428 | `args['l'] == args['l']`, `l=[inf]`; also `l=(inf,)` | B:`non_finite` | T21, T39 |
| FORMULA-429 | `args['d'] == {'a': nan}` with `d={'a': nan}`; also `d={'a': [nan]}` (nested twice) | B:`non_finite` | T21, T39 | (429a dropped per lead ruling D-FORMULA-429a, 2026-12-19: a dict display is refused by B9, so that form never runs)
| FORMULA-430 | `exists(args['x'])`, `x=nan`; `x=inf` | B:`non_finite` (T39: any function) | T39, T7 |
| FORMULA-431 | code item built as an object with attribute `.expr = 'foo == 1'` (nothing in `extra`) | `content_problems` non-empty, one problem for that record, code `unknown_name`, field `expr` | AR-G2-1 |
| FORMULA-432 | same, `.expr = '1 +'` | non-empty; record is the item; code `syntax` | AR-G2-1 |
| FORMULA-433 | helper item with attribute `.params = ['a','b']` (nothing in `extra`) | `Scope.from_o(o).helpers['h1'] == 2`; a code item `h1(1, 2) == 1` has no problem | AR-G2-1 |
| FORMULA-434 | `Scope.from_o` / `content_problems` on O with a helper whose `params` is the int `5` | no raise; `content_problems` non-empty (kind not named) | B46 |
| FORMULA-435 | same, helper whose name is the list `['h']` | no raise; `content_problems` non-empty (kind not named) | B46 |

## Session C amendment tests (`test_formula_sc_ar.py`)

| id | case | expected | source |
|---|---|---|---|
| FORMULA-SC-1 | XG: real `Item` helper with `extra` params | `Scope.from_o(o).helpers['h1'] == 2`, no problems | AR-G2-1 |
| FORMULA-SC-2 | subtype `name=['s']` and `name=None` | `Scope.from_o`, `content_problems` do not raise; `None` not in `Scope.names`; one `bad_record` problem with `field` `name` | AR-G2 LOW, B45/B46 |
