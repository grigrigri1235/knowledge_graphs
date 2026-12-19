VERDICT: ACCEPT

Review of c2644f6 (`predicate_correctness/v5/ontology/__init__.py`). Opus code reviewer, round 2.

Tests: 364/364 (`PYTHONDONTWRITEBYTECODE=1`, `tests/v5/test_ontology_*.py`). $0 guard: 0 refused calls.
Scope: one file. No test edits. No new imports.

## r1 items

1. must, closed. `__init__.py:455`. A non-text item `kind` now gives `items[i].kind: must be text` before the `KIND_KEYS` lookup. So no `TypeError`. `validate_dict` stays non-raising.
2. must, closed. `__init__.py:838`. `content_check` is wrapped. An exception becomes one `shape` OProblem naming `content_check`. Fail-closed.
3. should, closed. `__init__.py:441`. Kind is derived only when the key is absent. `kind: ""` passes `_expect` (it is text) and gets the `tool` problem at `:615`. `kind: null` is still caught by `_expect` (not nullable).
4. should, closed. `__init__.py:505`. `read_bytes` sits outside the `try`, so a missing file still raises `OSError`. The decode sits inside. `UnicodeDecodeError` is a `ValueError`, so it becomes `OntologyFormatError`.
5. should, closed. `__init__.py:226`. A `target_id` with no matching arg now falls through to `return None`.
6. should, closed. `__init__.py:107`. `__setattr__` sends kind keys to `extra`. Dataclass fields go through `object.__setattr__`, so `__init__` is unaffected. `deepcopy` restores `__dict__` directly, so it does not hit this path. `_ITEM_FIELDS` is defined after the class, but it is read only at call time, so no error.

## New problems

None that block.

1. should (minor, not a regression). `__init__.py:107`. A kind key that belongs to another kind (for example `it.expr = "x"` on a `db_field` item) also lands in `extra`. `to_dict` writes only `KIND_KEYS[kind]`, so it is dropped with no error. Before this fix it was dropped too. Right: raise `AttributeError` when the key is not in `KIND_KEYS[self.kind]`. No caller does this today.

## Test doubts

None.
