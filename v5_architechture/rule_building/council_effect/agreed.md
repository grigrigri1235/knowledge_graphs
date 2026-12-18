# Council result: create vs update in Stage 0. Fable, Opus, Sonnet; 2 phases. 2026-12-18.
Sources: brief.md, p1_*.md, p2_*.md in this folder. Code state: 9365db7.

## Agreed (unanimous after phase 2)
- Q1: the LLM tagger decides, in its existing one call: read / update / create / unclear, and for an update the argument that holds the changed row's id. Code only checks schema facts of that argument: it exists, is not a list, it has `refers_to`. Create is accepted as said.
- Anything else (unclear, missing, check fails, no argument named) = unknown. The code's shape guess gets no vote and no veto. `CREATE_WORDS` is dropped. Reason: the shape guess is the R1-5 bug, and the verb list holds test-domain words ("book", "borrow").
- Q2: unknown = effect None. Floor = last successful call of the same tool, any arguments (FU11's fix, for every unknown cause). Window keys = every non-list argument with `refers_to`, no owner skip (the owner flag comes from the junction guess). No `__target` item, so facts on the target row take their blocking value. Each unknown is logged and counted in the Stage 0 report.
- Why it fails closed: the same-tool floor is never earlier than the update floor, and the mention search runs only after the floor (window.py 242-264). So only a wrong "update" can fail open; every doubt goes to unknown, which only over-blocks.

## Split (for the user)
- The hole left: the tagger says update but names a parent's id (adding a record under a parent). Code cannot see it from the schema alone.
  - Opus: the tagger also names the target type; code checks the argument's `refers_to` equals it. Cheap, fails closed; weak because one LLM gives both answers.
  - Fable: a generic line in the tagger prompt: "adding a record under a parent is create, even if the parent id is an argument". Fable rejects name matches (not this check).
  - Sonnet: validate through `refers_to` only.
  - Coordinator note: Opus's check and Fable's prompt line do not conflict; both are cheap.

## Decision on the split (2026-12-18)
- User: "dont care, go with what an independent fable thinks". Independent Fable judge (not in the council) picked option 4: both the target-type cross-check (Opus) and the generic prompt line (Fable). Reason: a wrong "update" is the only fail-open path, so it gets a cause fix (prompt) and a check (type), which only over-blocks.
