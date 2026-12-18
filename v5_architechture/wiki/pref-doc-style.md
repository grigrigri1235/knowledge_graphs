# Preference: readable documents, one shared style

Category: User preferences. Related: [output format](pref-output-format.md), [writing style](pref-writing-style.md), [council formula](council-formula.md).

- On 2026-12-18 the user rejected the first one-page documents (the formula rundown and the council result): fonts were inconsistent, the text was dense and hard to read, and it did not follow the writing rules. The coordinator had asked whether both were written as .tex first.
- Response, 2026-12-18: one shared LaTeX style, `rule_building/style/v5doc.sty`. One sans family (Helvetica) for body, headings, tables and boxes. 11pt, no small sizes, margins 2.2 cm, line spacing 1.15, two accent colours, mono for code. Documents `\usepackage{../style/v5doc}` and use `\doctitle`, `\dochead`, boxes and booktabs tables.
- The two documents are `formula/rundown.tex` and `council_formula/result.tex`, each compiled to PDF and merged into one by a Sonnet agent.
- Rule that follows: every document the user reads is a .tex with this style, compiled to PDF. Short blocks, a box for the point, a table for comparisons. Not a wall of text.
