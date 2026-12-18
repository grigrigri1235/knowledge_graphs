# Council result: failed draft parts in Stage 1 (no fix loop). Fable, Opus, Sonnet; 2 phases. 2026-12-18.
- Wording faults -> warning, part kept. Relax the same checks in ontology.py (~772) and stage2_facts.py (~353), or the failure moves to Stage 2. Unanimous.
- Field faults (on_unclear, speaker, skip, name clash) -> fixed code default. Unanimous. Exception (Opus, no objection): a bad key_args is NOT defaulted to [] (one answer reused for all calls = fail open) -> stub the fact instead.
- Broken item/subtype named by a rule -> kept as a stub that always raises UseBlockingValue -> the rule fails closed. 2-1 for this form (Fable preferred a `broken` flag read the same way; same effect).
- Read-tool rules with a broken fact -> stub (2-1: Fable, Opus; Sonnet: drop). Reason: dropping loses e.g. privacy limits on reads.
- respond rules with a broken fact -> drop and list (2-1: Opus, Sonnet; Fable: stub). Reason: a stub blocks every answer.
- Broken rule itself (bad action/condition/binding) -> drop and list. Broken exception -> drop (parent stays, fails closed). Unanimous.
- Whole-chunk drop -> run marked `incomplete`, chunk sentences listed as `lost`, run continues (no refusal: would need a person). Unanimous after phase 2.
- No second model call. Unanimous.
- Not checked: how often failures happen (real backend never called); stub path when a broken name is nested in another item's expression.
