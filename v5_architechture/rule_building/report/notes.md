# v5 architecture report: brief

Agreed with the user in the session-3 grilling, 2026-12-18. Agents act on this file.

- Purpose: show the architecture. Claim nothing from the stand-in numbers.
- Focus: the engineering of the pipeline and its phases.
- Reader: a general smart person. Knows LLMs, agents that call tools, policy documents, databases and guards. Knows other work only shallowly. Does not know our work. Knows v4 only roughly.
- Two versions, same style (diagrams, language, sentence shape, words): a short one (at most 6 pages), and a full one with the engineering details (no page limit). Every word earns its place, no repetition, a clear line of argument, everything with a purpose.
- Spine: follow one policy sentence through every stage (sentence -> O items -> rule -> compiled rule -> guard allows or blocks). A real stand-in rule, labelled as an example (candidate: airline C3.r5, the baggage rule).
- v4: one comparison, at the end.
- No build history (sessions, councils, retros, tokens, D1). Keep each design choice with its one-line reason.
- Stand-in runs: one sentence, no numbers, names the model: Claude Sonnet 5.5 played the extraction model (gpt-5.3-codex). The run-time questions went to a fake backend. Reword plainly; the user does not want to see it again.
- No "open" list. Only: no real model has run yet. The real run is out of scope for this work, not off for good.
- Our own names (O, stub, blocking value, window, helper): define each once, then use it (user, round 3).
- No file or module names in the body. No related-work section.
- Writing style: the user's global style. Every word earns its place. No jargon.
- Report is written while the p12 code review runs. Check it against the code after the fixes.
- Pile: plan.tex (rev 3), wiki method-* pages, report/pile_digest.md (sources and contradictions).
- Save: report/report_short.tex and report/report_full.tex with style/v5doc.sty (confirmed).
- Process: first a per-block outline of both versions (report/outline.md, PDF for the user). Then subagents write the blocks. The user reviews.
