# A cheaper policy guard: set each fact from its cheapest source

An AI agent serves customers (airline, retail, telecom, banking, ...). A guard checks each write the agent tries
against the written policy before it runs. We start from TGR, the partner's guard (built on ShieldAgent's code):
98 rules over 66 true/false facts, all set by one big LLM judge at every check.

Our method (tracker v4) keeps TGR's rules and facts and changes only how each fact gets its value:
- 40 facts are set by code (the call, the database replay, the tool log, message structure).
- 26 facts use code plus one tiny yes/no LLM question on one or two messages picked by code.

Development result on τ-bench: the guard costs 6-10% of TGR's, with at least the same task success.
Current work: a paper that tests this on τ², τ³, Thinkingbox-Bench and CXBench.

## Where to start
- Project state, plan and next steps: [next_time.md](next_time.md)
- Paper outline: [docs/reports/paper/outline_method.pdf](docs/reports/paper/outline_method.pdf)
- Method and development runs: [docs/reports/tracker_v4_report.md](docs/reports/tracker_v4_report.md)
- Map of the repo: [codebase_structure.md](codebase_structure.md)
- Map of the code (`tracker/`, `data/`, `vendor/`): [predicate_correctness/README.md](predicate_correctness/README.md); terms: [predicate_correctness/GLOSSARY.md](predicate_correctness/GLOSSARY.md)

## History
1. ASPM reproduction of the ShieldAgent paper (removed in the 2026-11 cleanup; in git history).
2. State tracking experiment: code vs the judge on fact values (in git history).
3. Tracker eval v2, then tracker v3: first build without the judge (in git history).
4. Tracker v4: the current method (`docs/reports/tracker_v4_report.md`).
5. Paper outline (`docs/reports/paper/`), 2026-11.
