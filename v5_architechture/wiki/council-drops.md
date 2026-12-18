# Council on failed draft parts (APPROVED 2026-12-18)

Category: Decisions. Related: [drop policy](dec-drop-policy.md), [no fix loop](dec-no-fix-loop.md), [councils preference](pref-councils.md).

Status: was PENDING; APPROVED by the user on 2026-12-18. Implementation was in progress the same day. Earlier text 'nothing here is decided' is SUPERSEDED. Source: `v5_architechture/rule_building/council_drops/agreed.md`. Voters: Fable, Opus, Sonnet, two phases. Brief: `council_drops/brief.md`.

## Proposals (2026-12-18)
- Wording faults: warning, part kept. Relax the same checks in `ontology.py` and `stage2_facts.py`. Unanimous.
- Field faults (on_unclear, speaker, skip, name clash): fixed code default. Unanimous. Exception: a bad `key_args` is not defaulted to `[]`. Stub the fact instead (one answer reused for all calls would fail open).
- Broken item or subtype named by a rule: stub that always raises UseBlockingValue, so the rule fails closed. 2 to 1 (Fable wanted a `broken` flag).
- Read-tool rules with a broken fact: stub (2 to 1; Sonnet: drop).
- Respond rules with a broken fact: drop and list (2 to 1; Fable: stub).
- Broken rule itself: drop and list. Broken exception: drop (parent stays).
- Whole-chunk drop: run marked `incomplete`, chunk sentences listed as `lost`, run continues. Unanimous.
- No second model call. Unanimous.

## Not checked
How often failures happen (the real backend was never called). The stub path when a broken name is nested in another item's expression.
