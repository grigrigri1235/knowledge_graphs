# P2 — Opus

## (1) What I adopt
- **Coverage over a suffix of the chat (Fable).** Details are often split over several messages, so one message per match is too strict. My single-carrier rule is dropped.
- **A hard cap on candidates, last 8 messages (Fable).** This bounds cost and staleness no matter what the chat looks like. It answers the user's worry: a match 30 messages back can never come into the window.
- **The judge sees what was not covered (Fable).** This makes gaps visible to the judge instead of trusting them silently. It is cheap and general.
- **content / plumbing tag per tool, set offline (Sonnet).** It is clearer than my target/delta/background labels. It also asks the right question: would a person need to see this value to agree?
- **Pad one user message before the start, fixed (Sonnet).** This replaces my two start points. It is simpler, and it catches most reasons. I drop the per-predicate start point.
- **Agent messages after the last user message do not count (Fable).** This is the same as my "a user reply must follow" rule, said more cleanly.

## (2) Where I still differ
- **Share vs all.** Fable uses ≥0.7. Sonnet needs every content leaf in one message. I propose **all content leaves, covered across the window**.
  - Against 0.7: "all" is what makes a changed value break the match. That is the stale-approval case.
  - Against one message: split details are normal.
  - With plumbing tagged out, "all" is reachable.
- **Rarity weights.** These are needed only when tags are missing. I keep them as the backup, not the main path.
- **Replay floor.** Candidates must come after the last *executed* write with the same content leaves. The cap alone does not stop a fast second call from reusing the same "yes".

## (3) Joint rule
**Offline, once per tool:** an LLM tags each arg path as content or plumbing. If a path has no tag, it counts as content.

**Run time:**
1. Flatten the args to leaves. Drop booleans, nulls and schema enums. C = the content leaves. If C is empty, use all leaves.
2. **Match forms.** Each leaf matches by its normal form for its type (schema type/format, else guessed from the value's shape):
   - numbers compare as numbers
   - dates and times are parsed by a generic parser
   - strings are casefolded with punctuation stripped

   A leaf also matches through **aliases**: the short sibling values from the tool-output record that holds the leaf.
3. **Candidates.** The last 8 user and agent messages, after the replay floor. Agent messages after the last user message do not count toward coverage.
4. **Window.** The shortest suffix of the candidates whose counting messages cover all of C. If it starts on an agent message, the user message before it is added. If it starts on a user message, the agent message before it is added.
5. **No full cover.** Use the last agent message plus the last 2 user turns. The question lists the uncovered leaves, so the judge will mostly answer "no": block, and the agent restates and asks again. Safe.
6. **Question text.** It carries the pending args and the list of uncovered leaves (empty if the cover was found).

## Open
- The cap of 8 and the alias step are untested.
- Not known: the full-cover rate on a second, non-booking domain. Measure it first.
