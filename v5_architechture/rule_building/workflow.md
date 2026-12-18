# v5 rule building: workflow (brainstorm, 2026-12-15)

Goal: turn a policy text into guard rules automatically. No hand-written rules or ontology.

## Steps
1. **Code facts (no LLM).** Code builds the list of code facts from the database fields and the possible tool-call arguments.
2. **Rule pass (one LLM pass over the policy).** The LLM writes the rules. It prefers code facts from step 1. If a rule needs meaning code can't see (e.g. "user approved"), it adds that as a non-code fact.
3. **Sort each non-code fact (one LLM call per fact, offline).** The call answers:
   - **class:** `code` (fully derivable from code facts) / `code+question` (code narrows it, a question settles the rest) / `question`
   - **formula:** the code part, written over the code facts
   - **question:** the yes/no question text, which messages it reads, and its default answer
