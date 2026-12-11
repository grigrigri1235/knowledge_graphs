# Plan: reframe the lit review as "learn the field to improve our guard"

Live copy: `~/reports/lit_rev` (Overleaf repo). Style notes: `reframe/style/*.md` (5 Sonnet reports).

## Goal
The review exists to learn what the field does, so we can improve our guard. It is not a comparison.
Today it reads as "us vs them": every entry ends with Weakness + Ours blocks.

## Decisions (from the user)
- Keep "our guard is much cheaper" and "we measure task success". They are known facts.
- Sort the ideas by value and effort. Never write that they are sorted. No ranking words.
- Add a map table (not a ranking table).
- Keep the superscript source markers.
- Fable 5.2 (the agent already holding the review context) writes. Sonnet notes set the style.

## Changes
1. **Summary (1).** Rewrite the Answer box. It says what we learned and which ideas matter most. Add a two-line goal and a one-line note on how the papers were chosen (taken from `fujitsu/plan.md`). The gap claim stays as one short finding with its evidence, not the headline.
2. **Map table (new `figures/map_table.tex`).** One row per system. Columns: how it works (one phrase), how it reads the conversation, idea we take. No "who wins" columns. Placed after the Summary.
3. **Ideas section moves up**, right after the map. Sorted silently. Each idea: one line on the change it makes to our guard, plus a link to its source entry. No word-for-word copy of entry text.
4. **Each entry (sections 3–6).** Keep "How it works". Keep "how it reads the conversation" as a field fact. Keep a weakness only if it tells us what to avoid. Merge "Ours" + "Idea to take" into one closing block, "What we take". It keeps the facts where the other guard is stronger, since ideas come from them. CaMeL/FIDES get this block too.
5. **Repetition.** State shared caveats once in each section intro. Remove the stock lines: "may not be practical for a company…" (5x), "The hours are not reported" (4x), "The major weakness is…" (4x), "may be tuned to this benchmark" (3x). Explain the quote check once, in section 2.
6. **Terms.** One name per thing: "our guard"; TGR spelled out once ("Rules + Judge" dropped or used once); "meaning fact"; "yes/no question"; "checked quote"; "call" (not action/write). List in `style/words.md`.
7. **Sentences.** Keep short sentences for single facts and step lists. Join cause, contrast and evidence with "So", "But", "because". Fix "So" where it is not a consequence. Rules: `style/sentences.md`.
8. **Markers.** Same superscripts. Fewer of them: one per group of claims from the same source. Add a marker to the unmarked opinions ("big bottleneck").
9. **Keep:** the "why not just use the toolkit?" note, all numbers, all code findings, our own stated limits.

## Steps
1. Fable rewrites all files in one pass (about 5,400 words; fits one agent). It reads the 5 style notes first.
2. Compile: `conda run -n graph_project_env tectonic main.tex`.
3. One Opus 5.5 (medium) checks: no number, citation or fact changed or lost; no ranking words; voice matches the style notes; terms consistent. Fable fixes what it finds.
4. Commit locally in `~/reports/lit_rev`. Show the user the PDF. Push to Overleaf only after the user says so.

## Out of scope
- Section 4 holding one paper: left as is.
- Any new research or new papers.
