# Council result: question window start (Fable 5.2, Opus 5.5, Sonnet 5.5, medium; 2 phases)

## Agreed by all 3
- Offline, once per tool: an LLM tags each write-tool argument from its schema: target (the item id) / content (the details the user must see) / plumbing (ignored).
- Run time, code only:
  1. Flatten the pending call's args to leaf values. Drop plumbing.
  2. Normalize by schema type (number, date, time, string). Aliases: sibling fields of the tool-output record holding the value. No domain-specific forms.
  3. Floor: never search before the last executed write with the same target (one approval = one execution).
  4. Cap: search only the last 8 user/agent messages after the floor. Tool calls/outputs removed.
  5. Window = shortest recent run of messages covering the details, padded one message back.
  6. Agent messages after the last user message do not count as carriers.
  7. The question lists the details NOT found in the window.
  8. Fallback (nothing found): last agent message + last 2 user turns -> judge mostly says no -> block, agent restates and asks again (safe).
- One rule for all predicates (Opus dropped its 2 start points).

## Split (2 vs 1): how much must be covered
- Opus + Sonnet: ALL content details, possibly split across messages. A changed value breaks the match, so stale approvals stay out. Rarity weights only as a backup when a tool has no tags.
- Fable: >= 0.7 of rarity-weighted values, plus at least one non-target value. Reason: all-must is too strict when agents paraphrase.

## Open (not tested)
- Cap 8 and any threshold are starting guesses.
- How often a full match is found in a second, non-booking domain.
- Free-text args (reasons) have little to match.
