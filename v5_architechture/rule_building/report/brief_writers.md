# Brief for the report writers (session 3, 2026-12-18)

Folder: /home/azureuser/code_projects/v5_architechture/rule_building/report/. Budget about 100k tokens each.

## Read first
- `notes.md`: the agreed brief (reader, what to leave out).
- `outline.md`: one line per block. S = in both versions, F = full version only. Do not add, drop or reorder blocks.
- `design_sheet.md`: the facts per block, with sources and status tags, and the term list. Write only what it supports. A missing fact becomes `[TODO: source?]`.
- `example_c3r5.md`: the worked example (C3.r5 baggage rule, C1.r6 confirmation question).
- `../../wiki/pref-writing-style.md` and `../../wiki/pref-doc-style.md`.
- `../style/v5doc.sty`, and `../plan.tex` for its preamble and macros (boxes, tables, colours).
- Load the `write-claude-leads` skill and follow its rules on grounding, format choice (prose, list, table, box), and cutting. There is no live user: the outline and the design sheet are the agreed decisions.

## What the report is
The full version is also the spec for a new test suite. Test writers will read only it and an interface card. So:
- Describe the decided design, not the code at 179957e. A fact tagged [decided, not built] is written as the design, in the present tense.
- A fact tagged [prompt only] is written as "the prompt asks the model to ...". Never as a guarantee.
- Every rule in the full version states its trigger, its result and its exact number: "when X, then Y". No "handles", "usually", "may".
- Section 7 never says "every failure blocks". It says what code checks, what the prompt asks for, and which holes stay open after the prompt fix.

## Where the outline and the design sheet differ
The design sheet's facts win. Keep the block's job from the outline, and write the facts from the sheet. Known cases: 0.2, 2.4 (the rule cites three sentences, S22-S24), 4.8 (helpers may use datetime and math), 4.9, 6.6 (0 to 2 key arguments), 6.7, 7.1, 7.2, 7.4, 7.5, 9.2 (v4's expression engine was changed).
Home blocks for terms the outline does not place: "fail closed" and "fail open" in 1.3; "skip" in 4.2 (full version: also its rule in 4.9); "lost chunk" and "dropped rule" in 7.2 (full version: 7.3).

## Leave out
File and module names. Build history (sessions, councils, reviews, bugs). Stand-in result numbers. Related work. The block-id comments stay in the .tex source only.
Name the model once, in block 8.1. The status line in block 0.1 names commit 179957e. Any quoted prompt text is labelled "as run".

## Words
Follow the user's writing style exactly:
- One idea per sentence. Split at "and", "which" or a dash that joins two clauses.
- Start with the point, then the reason.
- Plain everyday words. Keep a technical term only when it is the exact name of the thing, and define it once.
- Flat tone. No praise, no intensifiers, no filler.
- Every word earns its place. No repetition across sections. Each block does a job the previous one did not.

Terms: use our names (O, item, code item, question item, helper, stub, blocking value, window, floor) exactly as the design sheet's term list defines them. Define a term only in its home block. Use it after that block without defining it again. If your section needs a term before its home block, write `% NEEDS-TERM <term>` and keep going.

## Output
- Section writers: `full/sec_<n>.tex` for each section you own (n = 0..9), with no preamble. Start each block with `% block <id> [S]` or `% block <id> [F]`.
- Figures are drawn by the figure writer as `fig/pipeline.tex`, `fig/oslice.tex`, `fig/runtime.tex` and `fig/window.tex`. Place them with `\input{fig/<name>}` in the blocks the outline names.
- Run no code that can reach a model. No git commands that change state. Write only your own files.

Final message, at most 5 lines: the files written, the number of `[TODO: source?]` and `NEEDS-TERM` marks, and any block you could not write.
