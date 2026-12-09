# Brief for all writers (read fully)

Folder: /home/azureuser/code_projects/docs/planning/lit_review/fujitsu/ . Plan: plan.md here.

## What we make
An outward-facing survey for an industry research partner (Fujitsu). They asked for a "renewed literature review, focusing on papers that implemented a Deterministic Governance suite": systems where code or rules decide whether an LLM agent's tool call may run.

## Our guard (context only; Opus writer describes it)
A policy guard for customer-service agents (tau-bench airline/retail). It checks each write tool call before it runs. It uses the same rule set as the partner's baseline guard (TGR, "Rules + Judge": rules over facts, one big LLM judge sets every fact). In ours, plain code sets most facts. Facts that need the conversation's meaning (consent, a stated reason, a complaint) are set by code plus a tiny yes/no LLM question whose answer must quote the conversation, and the quote is checked by code. The rules were written once by an LLM agent, not audited. One-page description: ../00_our_method.md .

## Sources (no new web search, ever)
- One note per guard: ../guards/<name>.md
- Comparison: ../review.md
- Internal brief, Directions 1-5 (ideas to take): ../brief/s2_guard.tex
- New items: sources/ms_toolkit.md, sources/aws_policy.md, sources/arxiv_2612_05202.md
If a fact is missing, write "not known". Never invent a claim, number or citation.

## Entry template (for each method)
\subsection*{<Method name> [cite]}
1. **How it works.** 2-4 sentences.
2. **Weakness and trade-offs.** Each one tagged with how we know it: (paper states), (results show), (docs state), or (our inference). More human work (hand-written rules, manual policies, approvals) counts as a weakness.
3. **Ours.** How our guard handles that weakness, or plainly where this method is stronger than ours (e.g. zero LLM calls, formal guarantees, injection defense, public code).
4. **Idea to take.** Only if there is a concrete one. Mark brief Directions 1, 2, 3 as "(Direction 1/2/3)". Other ideas: mark "(candidate)".
Aim for about half a page per entry. Similar methods may share one entry.

## Hard rules
- No numbers about our guard. No dev results. Words like "weak", "strong", "cheaper" only.
- No internal phrases: no "our weak points list", no cost/value placements, no "start with" ordering.
- Name methods. Plain words. Explain any technical term once.

## Style (from the user's CLAUDE.md; follow exactly)
Write like a calm colleague explaining at a whiteboard: plain, direct, down to earth.
1. One idea per sentence. If "and", "which" or a dash joins two clauses, split there.
2. Start with the point, then give the reason.
3. Everyday words and plain verbs ("use" not "leverage", "show" not "demonstrate").
4. Flat tone. No praise, no intensifiers.
5. Be as sure as the evidence. Mark guesses with their reason. Name gaps: "not known".
6. Join steps with bare logic: "So", "But", "The catch is", "Otherwise". No filler.
Short prose, few bullets.

## LaTeX format
- Your section file: a \section{...} with a 2-3 sentence group intro, then entries. No preamble. Packages available: tikz (positioning, arrows.meta), booktabs, xcolor, hyperref, enumitem.
- Citations: \cite{<prefix>:<name>} with your prefix. Write the matching entries to your refs file as LaTeX \bibitem lines, e.g.
  \bibitem{g1:forge} Authors. Title. arXiv 2xxx.xxxxx, 2026. \url{https://arxiv.org/abs/...}
  Take URLs only from the sources above.
- Check it compiles: make a temp wrapper in /tmp/claude-1000/s/312310689017/scratchpad/ that \input's your file and a thebibliography with your refs, and run `conda run -n graph_project_env tectonic <file>`. Do not leave the wrapper in the repo.
- Edit only your own files.
