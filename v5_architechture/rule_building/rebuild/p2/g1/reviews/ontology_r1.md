VERDICT: FIX

Review of f1178e1 (`predicate_correctness/v5/ontology/__init__.py`, `names.py`). Opus code reviewer, round 1.

Tests: 363/364 in this worktree. The one F is ONT-190 (D-ontology-1, not counted). log.md says the ONT-190 test fix landed later (364/364). After the run, pytest session teardown crashed with conftest `forbidden_read open _llmcache` (the rmtree of the tmp dir). This is the known flake in log.md:39. It is not ontology code.

Scope checks: stdlib only (`json`, `re`, `dataclasses`, `pathlib`, `typing`). No vendor, client or network import. No test edits. Only other file touched is `disputes.md`. No special-casing of test inputs seen.

## Fixes

1. **must**. `__init__.py:448` (B1, B4, B11, error table). `if kind not in KIND_KEYS` raises `TypeError` when an item's `kind` is a list or object (unhashable). So `from_dict` raises `TypeError`, not `OntologyFormatError`, and `validate_dict` raises too. B11 says `validate_dict` never raises. Right: check `isinstance(kind, str)` first. A non-text kind is one shape problem, for example `items[3].kind: must be text`.

2. **must**. `__init__.py:828` (B10, error table "never raise"). The six structure checks are each wrapped in try/except. But `content_check(o)` is not. An exception from `content_check` (for example `formula.content_problems` on a hand-built O with wrong types) leaves `validate`. Right: wrap it the same way. A caught exception becomes one `OProblem` (record None, field None, code `shape` or another fixed code, text naming `content_check` and the exception). It must never be a silent pass.

3. **should**. `__init__.py:434` (B36, B37). `kind = t.get("kind") or (...)` treats `kind: ""` as missing. So an empty kind is silently replaced by the derived kind, and no problem is reported. Right: derive only when the key is absent (`"kind" not in t`). Then `""` reaches validate and gets a `tool` problem.

4. **should**. `__init__.py:495` (B5). `read_text(encoding="utf-8")` sits outside the `try`. A file that is not valid UTF-8 raises `UnicodeDecodeError` instead of `OntologyFormatError`. Right: move the read into the `try`, or catch `UnicodeDecodeError` there. A missing file must still raise `OSError` (not wrapped).

5. **should**. `__init__.py:221` (B60). For a `target_id` whose tool has no arg matching `target_arg`, `value_type` returns `"string"`. That default hides a broken O (an unknown-effect or wrong tool). B60 says the arg type. Right: return None when no arg matches.

6. **should**. `__init__.py:99` (Item, contract "dataclasses with exactly the keys in Files"). `Item.__getattr__` reads kind keys from `extra` (builder note 2). Reading is correct. The guard on `__*` names and on `extra` stops recursion, and `copy`/`deepcopy` stay safe. The catch: writing `it.expr = "x"` puts the value in `__dict__`, not in `extra`. `to_dict` and `save` then drop it with no error. Right: add a `__setattr__` that sends kind keys to `extra`, or raise on them. No caller does this today (`draft.merge` goes through `to_dict`/`from_dict`, B68). So this does not block.

## Builder notes checked

- (1) try/except in `validate`: each caught exception adds one `OProblem` with code `shape` and the check name and exception text. It never passes silently. Problems found before the exception in that group stay. Problems after it in the same group are lost, but the list is non-empty, so the O is still rejected. That is fail-closed. The gap is only in `content_check` (fix 2).
- (2) `Item.__getattr__`: see fix 6.
- (3) Edge kind `subtype_test` (`__init__.py:183`). B59 says "subtype-test references" and names no kind. No other contract consumes the edge kind string (grep of `contracts/`). This is acceptable. Lead: add the name `subtype_test` to B59 by amendment, so a consumer does not guess.
- (4) A read or respond tool with `effect`/`target_*` set gives a `tool` problem (`_tools_checks`, B43). Correct.
- (5) AR-ontology-1 reading: `from_dict` accepts `broken`/`broken_reason` on helper and layer-0 items, `validate` gives a `broken` problem (B64), and `save` leaves them out (`_item_dict` writes only `KIND_KEYS`). This matches the AR. See the doubt below about save dropping them.

## Rows checked with no finding

B1–B4, B6–B9 (save does not validate, missing parent gives OSError), B12–B29 (names.py: `safe_name` with the ASCII class, two-step camel split giving `getURLNow`→`get_url_now`, `n_` prefix; `tool_names` reserves all real names first, `_tool` suffix, `_2`/`_3`; `type_name` parent/`t_` rule; `item_name` `__` join and `[]` drop; `is_name` used by validate), B30–B36, B38–B47, B48–B55 (key_args "no repeats" matches `specs/O_format.md:184`), B56–B58 (cycle includes self-parent and does not skip broken records), B59–B62, B65–B70.

## Test doubts

None against the tests.

Contract note for the lead, not a builder fix. B8 says `load(save(o)) == o` for any O that `from_dict` accepts. But B43 (save drops `effect`/`target_*` on read and respond tools) and AR-ontology-1/B66 (save drops `broken` on helper and layer-0 items) break that for an invalid O. Worse, the validate problem goes away after a save and reload. Example: a read tool with `effect: update` is flagged, saved, reloaded, and is then clean. This is safe only if every writer of `O.json` validates before saving. That is `build`'s job, not this module's. Lead: confirm that B8 holds only for valid O, or keep those keys on save.
