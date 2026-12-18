# Decision: guard every agent action

Category: Decisions. Related: [O type tree](method-o-type-tree.md), [sub: ontology](sub-ontology.md), [sub: window](sub-window.md).

- On 2026-12-18 (Q3, after L3), the user agreed to check after every agent call. Reason in the user's words: there might be rules on what the agent can read or on any other tool, not only on writes to the database or the user.
- The guard checks every agent step before it happens: any tool (read or write) and `respond(text)`. Rules may name any of them. Policies can restrict reads too (`decisions.md`, "User decisions 2026-12-18").
- This SUPERSEDES the earlier gap in P6/P1 that only write tools could be rule actions (P6 GAP line).
- Build (F1a, F1b, 2026-12-18): tools carry `kind` (read, write, respond). Stage 0 adds a generic `respond` tool with one arg `text`. A rule action may be any tool of O. A domain tool named `respond` becomes `respond_tool`.
- Windows for reads and respond: see [window rule](dec-window-rule.md).
- Open, from the review: a tool missing from `data/tool_table.json` is tagged "read" silently. See [review gaps](prob-review-gaps.md).

- Update, 2026-12-18 (commit a3e01fb): the "tool missing from tool_table.json is tagged read" item is SUPERSEDED. No table is read; a missing or unclear tag means write ([tagger decision](dec-tagger-effect.md)).
