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

## Status update, 2026-12-18 (session 2)
This SUPERSEDES the "Status" column above for the p11a findings below. Commits: a3e01fb, 9365db7, c276ad6.
- Fixed in a3e01fb: 6 (DB kinds from O, [live DB](sub-live-db.md)), 7 (unknown tool read: now write, [tagger](sub-tagger.md)), 10 (allow polarity), 11 (empty window logged), 12 (unary minus: `-True`, `-'a'`, `-None` give type_error).
- Finding 4 (helper limits): the literal cap was removed on user order, see [helpers](sub-helpers.md). Finding 5 (text-style problem drops a safety rule): handled by the approved [drops council](council-drops.md) (stubs); a bad skip now stubs too.
- Finding 13 (System 2 `missing` field): user put it out of scope on 2026-12-18. Finding 14: no action.
- p11b review (code at a3e01fb, three Opus reviewers, 35 findings: R1 11, R2 12, R3 12; file `rule_building/review/p11b_review.md`): fail-open items R1-2, R1-3, R1-4, R1-10, R2-1 (same root as R3-1), R2-2, R2-3, R2-4, R3-1. All triaged into fix briefs F1a to F6b and fixed in 9365db7, with follow-ups FU1 to FU12 closed in the next round. Not fixed, logged: R2-9 (helper run time), R3-9 (tau-bench tool name in message text, low), R3-11 (failed-call text convention, assumption D17, fails closed). FU13 (11 vs 13 blocks): 11 is right, 13 was a stale number.
