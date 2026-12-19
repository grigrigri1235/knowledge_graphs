# G1 amendment requests

Format: `## AR-<module>-<n>`: contract line, the change, the reason, what it blocks.

## AR-splitter-1 (2026-12-19, from the Opus case reviewer)
- Contract line: splitter B5. "A `\d+.`/`\d+)` line is a list item only when the line before is blank, a heading or a list item."
- Problem: it contradicts its own example (`- The fee is` / `25. Refunds ...` keeps `25.` as a continuation), because `- The fee is` is a list item. A1-F20 (F4.9, F4.10) backs the example.
- Proposed text: "A `\d+.` or `\d+)` line is a list item when the line before is blank or a heading, or when the line before is a list item or its continuation whose stripped text ends with `.`, `?`, `!` or `:`. Otherwise it is a continuation (B6). The first line of the policy counts as after a blank line." Cost: an unpunctuated numbered list (`1. First step` / `2. Second step`) joins into one unit.
- Alternative: a numbered line after a numbered item is a new item; after a `-`/`*`/`+` item it is a continuation. Keeps unpunctuated numbered lists, but joins `- Item.` / `3. Next.`.
- Blocks: SPL-48 only (removed until ruled). Effect: which sentence ids exist. No change to what the guard blocks or allows, cost or run shape.
