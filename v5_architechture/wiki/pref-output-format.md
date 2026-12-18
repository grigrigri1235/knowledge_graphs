# Preference: output format (tex and PDF for the user, md for agents)

Category: User preferences. Related: [writing style](pref-writing-style.md), [how we work](how-we-work.md).

- User's global instructions, read 2026-12-18: anything written for the user to read (plans, reports, papers) is a .tex compiled to PDF with real visuals. A text-only .tex is a failure. Anything an agent acts on is .md. Plans get both.
- Example: `v5_architechture/rule_building/plan.md` and `plan.tex` / `plan.pdf` exist together.
- On 2026-12-18, the user said the report at the end of the pipeline should use `/write-claude-leads`, and that general subagent work should use `/chief-of-staff`.
- This wiki is .md because agents read it.
- On 2026-12-18 (session 2) the user rejected the one-page formula rundown and council result: "visually inconsistent, fonts not really readable, dense text, not according to writing rules". Rules taken from that (coordinator, 2026-12-18): one shared style file for every user document (same fonts, sizes, colours, table and box style); one font family for body, tables and boxes; no shrinking fonts to fit a page limit; a page limit means cutting content, not squeezing it; short sentences with white space; render the PDF to images and look at it before handing it over.

- Update, 2026-12-18: the user rejected early one-page documents for density and mixed fonts. See [readable documents](pref-doc-style.md).
