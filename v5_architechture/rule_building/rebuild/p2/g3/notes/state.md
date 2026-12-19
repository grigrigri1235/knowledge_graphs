# state: case review notes (Opus case reviewer, 2026-12-19)

Case list: `RB/cases/state.md`, 118 cases, slices A 40 / B 39 / C 39.
No case is blocked. No AMENDMENT and no QUESTION is open.

## Rulings settled by contract text (also written in the case list)
- ST-024: known type, missing table -> `formula.ReadUnknown`. Contract: "A read that cannot be answered raises formula.ReadUnknown. A missing row is not an error: None."
- ST-056: done call with `args` None -> `at()` raises `StateError` (B11 "Nothing is guessed").
- ST-064..068, ST-113: stale rule covers all five read methods, on all labels, checked before `ReadUnknown`; per conversation (B14 "same conversation").
- ST-083: shown reads outputs of failed calls too (B20 "every executed call").
- ST-086: stage0 B20 "The added field's value is the record key; `state` serves it with each row" -> applies to DB rows.

## LEAD: no behavior effect on block/allow beyond the rulings; suggested rulings
- LEAD: ST-100. Event `args` for a call with `args` None is `{}`. A `log_event` with `arg` set then does not match. That is the safe side.
- LEAD: ST-107. A "current time" line with an invalid date gives `today = None`, no raise. Do not fall through to a later line.
- LEAD: ST-114. Event for a real tool unknown to O: `tool == real`, `args` = copy of `Call.args` as is (no O arg names exist to map).
- LEAD: ST-086 detection. state cannot see field provenance. Suggested rule for the builder: when a record read from a dict table (or a nested map entry) lacks the type's `id_field`, serve a copy with `id_field = <record key>`. Never overwrite a present value. List tables have no key, so nothing is added.
- LEAD: B20 "logged" (0 or 2+ type matches) has no log target in the contract. Tests check only "not shown, no error". Builder may use `logging`.
- LEAD: contract vs module_map signature. `module_map.md` row 16 shows `source_for(inputs, *, live_env=None)`. Contract and skeleton have `source_for(inputs, o, *, live_env=None)`. Tests follow the contract. The map row should be fixed in the final merge.

## Seams for test writers
- `formula.ReadUnknown` exists in the skeleton (`v5/formula/evaluate.py`, re-exported by `v5.formula`). Use it only as an exception type. No formula code is called.
- `ontology.O` methods, `envload.DomainInputs.fresh_db/run_tool` and `conversation.parse`/`Conversation.executed_before` all raise `NotImplementedError` in the skeleton. Tests must use fakes (see the case list header). Otherwise a test fails with another module's `NotImplementedError` and proves nothing about state.
- No case needs monkeypatch.
