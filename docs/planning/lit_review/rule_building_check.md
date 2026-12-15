# Rule building check: published guards in the lit review

Source: guards/*.md notes, fujitsu/sources, review sections g0-g4 (15 guards cited). Quotes are from the notes. "n.s." = not stated. "n.c." = not checked.

| Guard | How rules were made | Benchmarks (n) | Rules written on test tasks? Held-out? | Effort | New-policy / domain test |
|---|---|---|---|---|---|
| ShieldAgent | LLM extracts policy -> LTL, learned rule weights; "Humans may review" | 4 (ShieldAgent-Bench, ST-WebAgentBench, VWA-Adv, AgentHarm) | n.s. | n.s. | Yes, 4 benchmarks, one method |
| AGT (MS toolkit) | Hand policies/regex (product) | 2 (own 280-row injection corpus, AgentDojo banking subset) | n.s. "No benchmark that checks hand-written or LLM-generated rules against intended meaning" | n.s. | No |
| AWS AgentCore | Hand Cedar or NL-to-Cedar by LLM | 0 (docs) | n/a | n.s. | n/a |
| Cedar paper | LLM (Gemini 3 Pro) writes Cedar, critic loop; extra FHIR rules by Claude Opus | 1 (MedAgentBench) | "No held-out set, train/test split or paraphrase test"; claims no benchmark constants | n.s. | No |
| FORGE | Hand Datalog + ~2,700 lines C++ functors per domain; tau2 policies "hand-authored"; LLM translation also tried | 1 (tau2 airline 50 + retail 114) | Same tasks. "Lists look tuned to the benchmark... no held-out phrasing test" | ~2,700 LOC, no hours | Translation held-out reward 0.533-1.000 over 10 runs |
| Symbolic Guardrails | Hand-written by one author per benchmark, "checked against benchmark data" | 3 (tau2-Verified airline, CAR-bench, MedAgentBench) | Same benchmark data; no split | ~2,300 LOC for tau2 airline, no hours | No (rules rewritten per benchmark) |
| ToolGuard | LLM from policy + tool specs, test-driven code gen; human may review | tau2 airline (others n.c.) | n.s. | build cost n.s. | n.c. |
| Agent-C | Hand DSL specs from tau-bench wiki policies | tau-bench retail/airline (count n.c.) | Written for the test policies | expert, no hours | Sec 7.5: Sonnet 4.5 writes specs, matches hand ones, one setting only |
| AgentSpec | Hand, or o1 from NL + labelled examples | 3 domains (code, embodied, AV) | o1 rules "over-fit to examples" (note) | n.s. | Three domains, rules per domain |
| Soteria | LLM drafts, authors hand-validate and fix "while auditing results" | 2 (tau2 airline+retail, Toolathlon) | Fixes made while auditing results (same tasks) | "a few person-hours" per domain | Yes, Toolathlon (non-CS) |
| LedgerAgent | Hand ("We wrote the tau2 and tau-Trait rules by hand"); ThinkingBox rules drafted by Claude Code, hand-checked | 3 families (tau2, tau-Trait, ThinkingBox; 8 domains, 611 tasks) | Same tasks; "dependent on user wording" rules dropped | ~4k LOC over 8 domains, no hours | Yes, 8 domains, rules per domain |
| NOMOS | LLM compiles rules; hand vocabulary of 34 predicates + 2 tables | 2 (tau2, AgentDojo) | Vocabulary hand-built on tau2; no split | "engineer time", no hours | Yes, Slack/AgentDojo: benign utility 90.5% -> 14.3% |
| Solver-aided | Domain expert hand-encodes SMT; 3 LLM-only designs failed; tuned "by running the benchmark" | 1 (tau-bench-style airline) | Tuned on eval tasks (note's reading: leak) | n.s. | No |
| CaMeL | Hand: 22 Python policies, 4 suites | 1 (AgentDojo, 4 suites) | Per suite, same suites; no split | ~122-270 LOC per suite | No |
| FIDES | Hand policies (rule origin n.c. in detail) | 1 (AgentDojo) | n.s. | n.s. | No |

## Counts (15 guards)
- Hand-written: 7 (AGT, FORGE, Symbolic, Agent-C, Solver-aided, LedgerAgent, CaMeL).
- Mixed LLM draft + hand work or either option: 4 (AgentSpec, Soteria, NOMOS, AWS).
- LLM-generated from policy text: 3 (ShieldAgent, ToolGuard, Cedar paper).
- Not stated: 1 (FIDES).
- Benchmarks (14 guards with an eval; AWS has none): 1,1,1,1,1,1,1,2,2,2,3,3,3,4. Median 1.5 (1 or 2). Seven of 14 use one.
- Held-out split of rules: 0 found. New-domain or new-benchmark test: 4 (ShieldAgent, Soteria, LedgerAgent, NOMOS). Only 1 of those (NOMOS) shows a drop. Agent-C and FORGE test LLM-translated rules, not hand rules.
- Reported hours: 1 ("a few person-hours", Soteria). LOC: FORGE, Symbolic, LedgerAgent, CaMeL.

## Verdict
1. Shown: hand-written or hand-fixed rules are the majority (11 of 15 involve hand work); most use 1-2 benchmarks; hours are almost never reported; nobody reports a held-out rule split.
2. Shown directly by notes: FORGE (tuned lists, no held-out phrasing test), Solver-aided (tuned on the eval run), Soteria (fixes during result audit), AgentSpec (LLM rules over-fit examples), NOMOS (hand vocabulary retargets badly).
3. Our inference: rules written by people who saw the test tasks inflate scores. Overfitting itself is measured in none of them. Claim as "unchecked risk", not a finding. Notes may miss details (ToolGuard, Agent-C, FIDES, AWS not fully checked); no web search done.
