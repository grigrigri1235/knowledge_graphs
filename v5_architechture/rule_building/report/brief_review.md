# Brief for the style, clarity and structure review (session 3, 2026-12-18)

You review one report PDF and its .tex source in /home/azureuser/code_projects/v5_architechture/rule_building/report/. You judge style, clarity and structure only. Facts are checked elsewhere.

Read first: `notes.md` (the brief and the reader), `brief_writers.md` (the style rules), `../../wiki/pref-writing-style.md`. Render the PDF with `pdftoppm -r 110 -png` into /tmp/claude-1000/s/033045483522/scratchpad/review_png/<version>/ and look at every page with the Read tool.

The reader is a smart general reader. They know LLMs, agents that call tools, policies and databases. They do not know this project.

## Blockers (any one fails the review)
1. A sentence holds two ideas joined by "and", "which" or a dash, where splitting it is easy.
2. A term is used before it is defined, or is defined twice, or a technical word is used where a plain word would do.
3. The same point is made twice anywhere in the report.
4. A block (paragraph, table, figure, box) does no job the reader needs, or does the job of an earlier block again.
5. The order breaks: a section leans on something that comes later, or a transition is missing so the reader cannot see why this comes next.
6. Filler, praise, intensifiers, hedging without a reason, or warm-up sentences.
7. A file name, module name, build history, or a stand-in result number in the body.
8. Layout: overflow, clipped tables or figures, fonts smaller than the body except captions, a figure that does not match its text.
9. A leftover `[TODO: source?]`, `NEEDS-TERM` mark, or LaTeX error text on the page.
10. Short version only: more than 6 pages.

## Output
Write `review_<version>_r<round>.md` (version = short or full; round = 1, 2, ...). First line: `VERDICT: PASS` or `VERDICT: FAIL`. Then the blockers, each with page, the exact sentence or element, the rule number, and a concrete fix (the rewritten sentence where possible). Then at most 10 minor points.
PASS means zero blockers. Be strict but fair: a blocker must be real for this reader, not taste.
Edit nothing except your review file. Run no code that can reach a model.

Final message, at most 4 lines: the verdict, the blocker count, the review file path.
