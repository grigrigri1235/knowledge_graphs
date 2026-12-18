# Problem: gaps listed in the P11a review

Category: Problems. Related: [no fix loop](dec-no-fix-loop.md), [model-written helpers](dec-model-helpers.md), [live DB](dec-live-db.md), [drop policy](dec-drop-policy.md).

Source: `v5_architechture/rule_building/review/p11a_review.md` (Opus, read-only, 2026-12-18). Counts: 2 bug, 6 risk, 4 generality, 2 mismatch. Tests and proof gates were not run by the reviewer. Some findings were run as small scripts.

| # | Type | Finding | Status in decisions.md, 2026-12-18 |
|---|---|---|---|
| 1 | bug | A fact used by rules on two actions cannot compile (bindings differ) | Fixed: `<name>__at_<action>` split (p11a F1) |
| 2 | bug, likely | A fact with both blocking values stops Stage 2 | Fixed: twin `<name>__bv_true`. A single rule needing both values still fails |
| 3 | risk | A helper's lazy result escapes the error wrapper | Fixed (F3) |
| 4 | risk | No time or memory limit in helpers | Partly fixed (F4); run-time limit skipped |
| 5 | risk | A text-style problem drops a safety rule | Open; see [council on drops](council-drops.md), pending |
| 6 | generality | DB reads use `tool_table.json`, not O types | Not logged as fixed |
| 7 | generality, risk | An unknown tool is tagged "read" | Not logged as fixed |
| 8 | generality | Tools are looked up by safe name only | Fixed in "Build log fixes" (`Ontology.tool` matches `original`) |
| 9 | mismatch | The question got the full call, not key args | Fixed in "Build log fixes" (`render_call`) |
| 10 | risk | `on_unclear` allow has the wrong polarity under `not` | Logged as P9b gap; not fixed |
| 11 | risk, low | An empty window returns False without logging | Not logged as fixed |
| 12 | risk, low | Unary minus accepts any operand | Not logged as fixed |
| 13 | mismatch | System 2's `missing` field stays | Open in P8b and P9b logs |
| 14 | generality | tau-bench defaults in paths | Logged, no action |

Not checked by the reviewer: ontology validator details, splitter edge cases, the real Stage 1 backend and strict-schema fit, the arm and runner wiring.
