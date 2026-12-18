# Council: create vs update in Stage 0

Category: Decisions. Related: [decision](dec-tagger-effect.md), [councils preference](pref-councils.md), [window councils](council-window.md).

- Held 2026-12-18. Members: Fable, Opus, Sonnet; two phases. Record: `rule_building/council_effect/` (`brief.md`, `p1_*.md`, `p2_*.md`, `agreed.md`). Code state at the time: commit 9365db7.
- Unanimous after phase 2 (`agreed.md`): the tagger decides in its one call; code checks only schema facts; anything unclear is unknown; unknown gets the same-tool floor and no `__target`. Reason: only a wrong "update" can fail open. Every doubt goes to unknown, which only over-blocks.
- Split: the tagger says update but names a parent's id (adding a record under a parent). Opus: the tagger also names the target type and code checks `refers_to` equals it. Fable: a generic prompt line, "adding a record under a parent is create". Sonnet: validate through `refers_to` only.
- On 2026-12-18 the user said "dont care, go with what an independent fable thinks". An independent Fable judge, not in the council, picked both: the type cross-check and the prompt line. This is the tie-break pattern, see [councils preference](pref-councils.md).
