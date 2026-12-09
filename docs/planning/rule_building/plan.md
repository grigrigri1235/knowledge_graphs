# Plan: lit research for rule building (part 1)

**Goal:** find ideas for turning a policy text into guard rules automatically (replacing TGR's hand-written 98 rules / 66 facts). Research only: no code, no benchmark yet.

**Raw intuition (not binding):** read the law → per noun, what it may/must/must-not do and under which condition → merge nouns (union-find) → graph; edge = action, diamond = condition type (ERD-like). Store: networkx now, Neo4j later.

## Topics (one Fable lead each)
| Lead | Topic | Examples |
|---|---|---|
| L1 | Extract: policy/law text → rules | legal NLP, contract analysis, ODRL/XACML extraction, LLM rule mining, deontic logic |
| L2 | Merge + graph | entity resolution, union-find clustering, KG construction, ERD/schema induction |
| L3 | Retrieve (maybe) | search-engine algos (BM25, PageRank, learned ranking), fetch rules relevant to a step |

## Flow (~28 agents)
| Step | Who | Effort | Task | Bound |
|---|---|---|---|---|
| 1 | 3× Fable 5.2 | medium | write 6 narrow search questions for its topic; no searching | ≤1 page each |
| 2 | 18× Sonnet 5.5 | medium | answer one question; one short note + source links | ≤8 sources, ≤300 words |
| 3 | 3× Opus 5.5 (1 per lead) | medium | drop weak/off-topic/clearly unfitting ideas; tag kept: extract / merge / graph / retrieve | output = kept list |
| 4 | 3× Sonnet 5.5 | medium | write one .tex section each (one per lead) | style = `lit_review/summary.html` |
| 5 | me | — | intro + verdict page; assemble `summary.tex` | short |
| 6 | 1× Opus 5.5 | medium | review the whole doc: claims vs notes, readability | fix list → apply |
| 7 | me | — | compile (conda env); write `/handoff` | — |

Steps 1→2→3 run as a pipeline per lead (L1 searchers start without waiting on L2).

## Style (from summary.html)
Verdict first. Bold claim per bullet. Numbers in tables. Skimmable. No long prose.

## Output layout: `docs/planning/rule_building/`
- `questions/L{1,2,3}.md`
- `notes/L{n}_q{m}.md` (note + sources, expand later only if needed)
- `filtered/L{n}.md`
- `summary.tex` (+ PDF)

## Open
- **LaTeX:** no pdflatex/tectonic found in `graph_project_env` or `shieldagent-poc`. Which env? Or OK to install tectonic there?
- **Next time:** grill the algorithm (Q13); benchmark is later (metric = end-task success only).
