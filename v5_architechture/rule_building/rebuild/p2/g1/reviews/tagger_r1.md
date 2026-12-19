VERDICT: ACCEPT

Reviewed commit 11bac21 (`predicate_correctness/v5/tagger.py` only). Tests: 129/129 pass, $0 guard shows 0 refused calls.
All B1-B30 rows and the TaggerError row are met in code, including untested paths (non-text backend answer B28, nested repeated keys B16, bad-key row not rescued B19).
Stdlib only (`json`, `dataclasses`, `typing`). No network or client import. No test edits. No other modules touched.
No special-casing on test inputs seen.

## Fixes (all `should`, none block accept)

1. should. tagger.py:195 and :86. Log lines (G3.19, B29). The model's `reason` goes into the log line raw. A reason with a newline makes one list item hold two text lines. Checked: reason `"l1\nstage0: fake: -: x"` gives `stage0: tool_unclear: a: model said unclear: l1\nstage0: fake: -: x`. If build or stage0 writes the log to a file and counts lines by event, a model answer can forge a fallback line. Same for a table key with a newline at :86 (`str(key)`). Right: replace `\n`/`\r` in log details (for example with a space, or use `repr` for the free-text part). The `Tag.reason` value itself stays unchanged (B25).
2. should. tagger.py:147. B16 "not JSON". `json.loads` accepts `NaN`, `Infinity`, `-Infinity`, which are not JSON. Checked: `"target_arg": NaN` gives a `read` tag with `target_arg=nan`. Right: pass `parse_constant=` that raises, and map it to `answer_unusable: not JSON`.
3. should. tagger.py:67. B15. A `tool_schemas` that is not a list (for example `None` or a dict) raises `TypeError` or loops over keys, not `TaggerError`. Right: check `isinstance(tool_schemas, list)` first and raise `TaggerError`.

## Notes (no action)

- tagger.py:185. B20/B21 "JSON equality" uses `json.dumps(sort_keys=True)`. So `1` and `1.0` count as conflicting. This fails closed (tool becomes unclear). Acceptable.
- Unclear `Tag.reason` holds the log detail text; for `model said unclear` it holds the model's own reason and keeps the model's `target_arg`/`target_type`. Matches B10/B16/B24 wording.

## Test doubts

None.
