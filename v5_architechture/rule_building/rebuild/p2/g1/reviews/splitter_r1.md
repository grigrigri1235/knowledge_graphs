VERDICT: ACCEPT

Reviewed: `git show bc60437 -- predicate_correctness/v5/splitter.py`, contract `RB/contracts/splitter.md`.
Tests: 129/130. The one failure is SPL-52, under dispute D-splitter-1. It is not counted against the code.
Diff touches only `splitter.py` and `disputes.md`. No test edits, no other modules. Imports are `re` and `dataclasses` only. No paid or network path.

## Row check
- B1: `_HEADING_RE` is applied to raw lines. The title strips `#`s. Pre-heading text is kept only when non-blank (line 131). Met.
- B2: `_heading_like` (48-56) checks all five conditions. `i == 0` makes the first line count as after a blank. Probes: `"\n\nRefunds\n..."` gives title `Refunds`. `"Intro line one.\nShort title\nMore."` finds no heading-like line and falls to B3. Met.
- B3: blank-separated blocks, title `""` (147-154). Met.
- B4: heading lines go to `title`, never to `body`. Met.
- B5/B6: see the AR section below. Plain runs join with one space. A blank line ends a unit. A continuation line after an item keeps `prev` as item, so B6 holds. `"- The fee is" / "25. Refunds go back."` gives `["The fee is 25.", "Refunds go back."]`. `25.` is kept.
- B7-B10: `_CUT_RE` with the closer class and the `\s+\S` lookahead. The abbreviation and initial check only runs on `.`, using the whole token. Opening quotes and brackets are stripped from that token. Probe: `e.g.`, `Mr.`, `X.`, `J.` do not cut. `no.` and `3.` do cut. `3.5` does not. `"Go."` cuts after the quote. Met.
- B11, B12: one global counter `n` (156-164). Met.
- B13, B14: markers are removed only from item lines. Whitespace is collapsed in `_cut`. Met.
- B15, B16: titled empty chunks are kept (`"# T\n\n# U\n"` gives two empty chunks). Empty input gives `[]`. Met.
- B17, B18: CR handling at line 124. No state is kept. Met.
- B19: the format matches the contract example. `numbered([])` gives `""`. Met.
- B20: covered by the `#` path.
- Error row: `TypeError` for non-str (122). Met.

## AR-splitter-1 (B5): what the builder picked
Code, lines 73-82:
- numbered after blank, a heading, or a numbered item (or its continuation): new item.
- numbered after a `-`/`*`/`+` item (or its continuation): new item only if the prior line text ends with `. ? ! :`.
- numbered after a plain line: continuation.

This matches neither proposed text. It is a hybrid.
- Proposed text: the terminal test applies after any list item. So `1. First step` / `2. Second step` would join. The code splits it (probe: `["First step", "Second step"]`).
- Alternative: after a `-` item, a numbered line is always a continuation. So `- Item.` / `3. Next.` would join. The code splits it (probe: `["Item.", "Next."]`).

The hybrid avoids the cost named for each of the two texts. But it is a third rule, so the main session must either rule it in or pick one of the two.

Switching is easy. Everything sits in the one `if _NUM_RE.match(t)` branch (74-80):
- To get the proposed text, drop `or prev == "numitem"` at 75 and test `prev in ("item", "numitem")` at 77.
- To get the alternative, change 77-78 to `elif prev == "item": item = False`.

Each is a one- or two-line edit. Case SPL-48 then needs to follow the ruling.

## Fixes
1. should. `splitter.py:79-80`. `elif prev == "plain": item = False` is dead code, because `item` is already False. Remove it. Or replace the whole branch with one boolean expression, so the AR switch is one line.
2. should. `splitter.py:127-146`. The mode-1 and mode-2 loops are copies that differ only in the predicate and the title transform. One helper that takes `is_heading(i)` and `title_of(line)` would halve this code. Not required.
3. should. `splitter.py:74,88`. `_NUM_RE.match(t)` runs twice per line. Compute it once. This is readability only.

No must fixes. I found no fail-open path. Non-str input raises. All other input yields chunks with nothing dropped (B13). I found no code that special-cases test inputs.

## Test doubts
- SPL-52 (`test_splitter_b.py::test_SPL_52_continuation_then_cut`). `split("# T\n- A.\nB.")` expects `["A.", "B."]`. Under B9, `A.` is a single capital letter then `.`, so it does not cut. The code's `"A. B."` follows the contract. I agree with D-splitter-1. The test input should use a word longer than one letter.
