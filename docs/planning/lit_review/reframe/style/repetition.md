# Style lens: repetition and templates

Counts are from grep over `sections/*.tex` (about 5,400 words with figures). Counts are of occurrences, not files.

## 1. The fixed template

Methods in sections 3-5 use one frame. Section 6 has one entry, and section 2 uses its own headings.

| Block | Count | Notes |
|---|---|---|
| `How it works.` | 9 | Variants: `What Cedar is`, `How the paper uses it`, `How AWS uses it`, `What the ledger is` |
| `Weakness and trade-offs.` | 9 | Cedar and Soteria included. Symbolic Guardrails splits it into "The major / second / third weakness". |
| `Ours.` | 8 | Absent in CaMeL/FIDES. Microsoft has a "Note: why not just use this toolkit?" instead. |
| `Idea to take.` | 11 | 7 methods carry one. Section 6 titles each (`Idea to take: provenance tags`). |

Inside `Ours.` the order never changes. First, what our guard does (quoted yes/no). Second, "X is stronger on ...". Third, a list of X's strengths as bare one-line sentences. Example (FORGE): "It makes no LLM call. / It checks in under a millisecond. / It has a formal guarantee model. / It was tested on all tasks... / Its code is public."

## 2. Repeated sentences and near-duplicates

| Phrase | Count | Where |
|---|---|---|
| "may not be practical for a company with many policies that change often" | 5 | FORGE, Symbolic, Agent-C, AgentSpec, section 5 intro. Word for word. |
| "The major weakness is hand work fitted to one benchmark." | 2 | FORGE, Symbolic. Identical. |
| "The major weakness is the conversation." | 2 | Cedar, LedgerAgent. Identical. |
| "The hours are not reported" / "No hours are reported" | 4 | FORGE, Symbolic, Agent-C, AgentSpec. |
| "may not carry over" / "may be tuned to this benchmark" | 5 | FORGE (2), Agent-C, Soteria, ToolGuard. Same hedge each time. |
| "X is stronger on/in ..." | 8 | Summary plus 7 `Ours.` blocks. |
| "tiny/small yes/no question" | 5 | Summary, section 2, ToolGuard, Agent-C, AgentSpec. |
| "The answer must quote the conversation. Code checks that the quote is really there." | 3 full copies | Summary, section 2, ToolGuard (as "Its answer must quote... Code checks the quote."). Agent-C copies it again. Total 4. |
| "stated reason or a complaint" | 5 | Summary, section 2, Microsoft, Agent-C, LedgerAgent in other words. |
| "No LLM takes part in the checks" family | 13 | "makes no LLM call", "zero LLM calls", "No model takes part". Used for every rival. |
| "hand-written / by hand / hand work" | 14 | Nearly every entry. |
| Source-marker 5 (our inference) | 20 | Usually follows the fixed hedge above. |
| Two blocks said twice | 2 | Record-only mode: in Symbolic "How it works" and "Idea to take" (same sentence, "It logs would-be violations without blocking"). "No person audited them": section 2 and FORGE `Ours`. |

Also duplicated: each "Idea to take" text reappears nearly verbatim in section 7 (15 items). That is an index, not filler.

## 3. Helps navigation (keep)

- The four block headings. A reader can jump to one block across entries.
- Fixed terms ("meaning fact", "yes/no question", "checked quote"). Keep the term, cut the re-explanation.
- Section 7 repeating each Idea with a link. It is an index.

## 4. Filler (cut)

- The same hedge copied five times. By the fifth entry it reads as a stamp, not a finding.
- "The major weakness is X". "Major" ranks by template, not by evidence.
- The quote check re-explained in 4 places after section 2.
- The strengths list: seven near-identical runs of 5-8 word sentences ("It makes no LLM call. Its code is public."). This is where most of the choppiness sits.
- Same sentence twice in one entry (record-only mode).

## 5. Short sentences: work vs hurt

Work: a definition or parallel facts ("If no rule permits the action, it is denied. If any rule forbids it, it is denied.").
Hurt: cause and effect split into two bare sentences, and the strengths list.

## 6. Rules for the editor

1. Say shared caveats once, in the section intro. Cut the 4 per-entry copies of "may not be practical...". Before (Agent-C): "The hours are not reported. This may not be practical for a company with many policies that change often." After (section intro): "In all four, people write the rules by hand. The hours are reported nowhere." Per entry, keep only the specific number ("about 2,700 lines of C++ per domain").
2. Drop "The major weakness is ...". Start with the fact. Before: "The major weakness is hand work fitted to one benchmark. People wrote the rules by hand..." After: "People wrote the rules and keyword matchers by hand for each domain, and tuned them to one benchmark."
3. Explain the quote check in full once (section 2). Later, one clause. Before (ToolGuard): "Our guard sets these conversation facts with a tiny yes/no question. Its answer must quote the conversation. Code checks the quote. So it keeps the rules ToolGuard skips." After: "Our guard sets these facts with a quoted yes/no question, so it keeps the rules ToolGuard skips."
4. Merge the stronger-list into one sentence with a joiner. Before (FORGE): "It makes no LLM call. It checks in under a millisecond. It has a formal guarantee model. ... Its code is public." After: "FORGE is stronger on cost and guarantees: it makes no LLM call, checks in under a millisecond, has a formal guarantee model, and its code is public."
5. Join cause and effect with "So" or "But" instead of two bare sentences. Before (Cedar): "Their accuracy is never measured, and there is no test on new phrasing. They are likely tuned to the benchmark traces." After: "Their accuracy is never measured, so they are likely tuned to the benchmark traces."
6. Fix one term. Pick "meaning fact", and drop "conversation fact", "dialogue fact", "facts that need the conversation's meaning". Pick "yes/no question", and drop "tiny" and "small" except the first time.
7. Do not repeat a sentence inside an entry. Before (Symbolic): the record-only sentence appears in both "How it works" and "Idea to take". After: leave it in the Idea only and link back.
8. Keep the four headings. Where a method has no rival, say so in a line (CaMeL has no `Ours.`), rather than inventing a block. Use the same heading across entries (section 6 renames `Idea to take: x`; use one convention).
9. Keep section 7 as an index. Do not add words that rank.
