# Plan: test "step 3" (sort each fact, say how to set it)

## The idea (from chat, 2026-12-15)
1. Code builds the code facts from the database fields and the possible tool-call arguments. No LLM.
2. One LLM pass reads the policy and writes the rules. It prefers code facts. If a rule needs meaning code can't see (e.g. "user approved"), it adds a non-code fact.
3. **One LLM call per non-code fact.** It answers:
   - **class:** `code` (fully derivable) / `code+question` (code narrows it, a question settles the rest) / `question`
   - **formula:** the code part, written over the code facts from step 1
   - **question:** the yes/no question text, which messages it reads, and its default answer

This check tests **step 3 only**. Steps 1-2 are not built yet. We feed step 3 the 66 facts TGR already has.

## Why all 66, not only the 26
In TGR every fact is set by the judge. So all 66 count as "non-code" there. A good step 3 should send v4's 40 facts to `code` and its 26 to `code+question`.

## Reference ("v4 split")
- `docs/reports/tracker_v4_report.md` Appendix A (66 facts: code or code + which question) and Appendix B (the 12 questions).
- **Caveat:** LLM agents wrote the v4 split, not people (see next_time.md). So agreement measures consistency with v4, not truth. A disagreement can be step 3's win. Read each one by hand.

## Steps
| # | Who | Paid | Task | Output |
|---|---|---|---|---|
| 1 | Sonnet 5.5 medium | no | Script: build the code-fact list from τ-bench tool schemas + DB schema (airline, retail). Fields, types, enum values, tool args. | `step3/vocab_{airline,retail}.json` |
| 2 | Sonnet 5.5 medium | no | Turn Appendix A + B into a table: fact, domain, v4 class, v4 code part, v4 question id. | `step3/v4_split.json` |
| 3 | me | no | Write the step-3 prompt + runner. Input per fact: name, description and policy sentences from `rule_set.json`, plus the vocab. Must NOT see v4's report. Output JSON per fact. | `step3/prompt.md`, `step3/run.py` |
| 4 | runner | **yes** | 66 calls via Azure Foundry. One model (proposal: Opus 5.5). Cost: cents. **Ask the user before running.** | `step3/out_{domain}.jsonl` |
| 5 | Sonnet 5.5 medium | no | Score: 3×3 class table vs v4; list every disagreement. | `step3/score.md` |
| 6 | Opus 5.5 medium | no | Read the disagreements + match step-3 questions to v4's 12. Verdict per case: step 3 better / v4 better / tie. | `step3/judge.md` |
| 7 | Sonnet/Fable | no | Short report .tex → PDF (class table, question match, examples). | `step3/report.pdf` |

Steps 1 and 2 run in parallel.

## What we measure
- **Class agreement:** a 3×3 table (v4 class × step-3 class). Main number: how many of v4's 40 code facts step 3 sends to code.
- **New moves to code:** v4 `code+question` facts that step 3 calls fully `code`. Each one needs a hand check. It is either a real saving or an over-derivation.
- **Question match:** how many step-3 questions mean the same as one of v4's 12.
- **Over-derivation:** formulas that claim meaning code can't see (e.g. "upset" from the refund amount).

## Not in this check
- Running the formulas on logged conversations. That would be a later step. Free if the logs have the fields.
- Steps 1-2 of the idea (the extraction pass).
- Several runs for stability. Proposal: 1 run first, then 3 runs if it looks good.

## Open (ask user)
- Which model for step 4? Proposal: Opus 5.5.
- Output folder: `docs/planning/rule_building/neurosym/step3/`. OK?
