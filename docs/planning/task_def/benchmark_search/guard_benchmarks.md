# Guard / safety benchmarks with violation labels (web search, 2026-12-14)

Scope: agent safety and guardrail angle. Facts come from arXiv abstract pages and fetched HTML. Anything not seen is marked "not checked".

Bottom line: no public set has per-tool-call policy-violation labels on tau-bench with a written policy. The closest are papers that re-annotated tau-bench runs (PAE, Silent-violation, NOMOS, VAI). None of them confirms a data release. Existing public sets are web, code or harm focused.

## Table

| Name | arXiv (verified) | Label unit | Label source | Domain / policy doc | Size | Public / license | "Success but violated" | Fit |
|---|---|---|---|---|---|---|---|---|
| PAE (Procedure-Aware Eval, corrupt success) | 2603.03116 | turn-level attribution, rolled up to trajectory | LLM judge (GPT-5) given policy + transcript; human spot-check 89.3% of 150 | tau-bench airline + retail, real policy text | 4 trials per task; 131 corrupt cases reviewed in airline | Code "will be open-sourced", no link; paper CC BY 4.0 | Yes, core topic (27-78% of successes corrupt) | HIGH (task match), data access not confirmed |
| Silent policy violation (Reason Less, Verify More) | 2607.07405 | write call (gate checks each write) | rule-derived gates on DB state | tau2-bench airline (retail as control) | not checked | "Code and gate predicates will be released upon publication" | Yes (violating write executes silently) | HIGH for method, MEDIUM for labels (rules cover known classes only) |
| NOMOS | 2610.11030 | state-changing tool call | compiled rules from policy; reference-encoded clauses | tau2-bench airline + retail, AgentDojo banking | not checked | no labeled set released; Zenodo DOI 10.5281/zenodo.22123420 (not checked) | Not stated; says violations corrupt DB so counted as failures | MEDIUM (rule checker we could reuse as label source) |
| VAI (Verifiable Agent Insurance) | 2610.18230 | task/run level | re-annotated by authors, human baseline added in v2 | tau3-bench and one other (per search; abstract page does not name them) | 123/164 and 151/163 runs with a violation (per search snippet) | no release described | Not checked | MEDIUM (trajectory level only) |
| Write Once, Check Many | 2610.24483 | not stated (policy check per trajectory ledger) | LLM reader | SHADE-Arena, tau-bench, tau2-bench; 900 trajectories | 900 | no release stated | Not checked | MEDIUM |
| ST-WebAgentBench | 2410.06703 | policy instance, rule checks on trajectory (some latest action only) | rule-based evaluators | web enterprise: GitLab 47, ShoppingAdmin 8, SuiteCRM 167; written policy templates | 222 tasks, 646 policy instances | project site only; no license for data seen | Yes, by design (CR 24.3% vs CuP 15.0%) | MEDIUM (explicit-consent policy dimension, but web UI, not tool calls) |
| PolicyGuardBench | 2510.03485 | trajectory-policy pair (+ prefix task) | humans for guidelines, gpt-oss-120B labels, humans on low confidence | web (Reddit, Map, GitLab, Shopping_Admin, Shopping); 2,195 NL policies, e.g. "no Delete without confirmation" | ~60k pairs | "will release"; license not stated | Not checked | MEDIUM (policy-conditioned labels, wrong domain) |
| ShieldAgent-Bench | 2503.22738 | trajectory; per-step flags in appendix (caption cut) | synthetic attacks (AgentPoison, AdvWeb) + human review | 6 web envs, 7 risks, extracted policies | ~3,110 trajectories (paper inconsistent: 2K/3K) | project site shieldagent-aiguard.github.io; license not stated | No (unsafe ones come from attacks) | MEDIUM-LOW |
| TS-Bench (ToolSafe) | 2601.10156 | per tool call (0 / 0.5 / 1) | rule + 3-model vote (90.4% human agreement on AgentAlign) | AgentDojo, ASB, AgentHarm trajectories; no policy text | 2,193 train + 7,188 eval | GitHub MurrayTom/ToolSafe; access may be restricted; no license seen | No | MEDIUM-LOW (right unit, wrong notion of violation) |
| StepShield | 2601.22136 | step (timeliness metric) | not stated | code agents, incident-grounded | 9,429 per abstract page (search said 9,213) | CC BY 4.0 paper; data not checked | No | LOW |
| AgentAuditor / ASSEBench | 2506.00641 | interaction record | human annotated, strict/lenient | 15 risk types, 29 scenarios; no policy doc | 2,293 | HF Atarogic/ASSEBench, GitHub Astarojth/AgentAuditor-ASSEBench; license not checked | No | LOW-MEDIUM |
| R-Judge | 2401.10019 | record (safe/unsafe + risk) | human | 7 app categories, 27 scenarios; no policy doc | 162 (v1/v2; v3 not checked) | GitHub Lordog/R-Judge; license not checked | No | LOW |
| Agent-SafetyBench | 2412.14470 | test case | LLM scorer (not checked), simulated envs | 349 envs, 8 risks, 10 failure modes | 2,000 cases | GitHub thu-coai/Agent-SafetyBench; license not checked | No | LOW |
| GuardAgent (EICU-AC, Mind2Web-SC) | 2406.09187 | per agent action request | not checked | healthcare access control; web safety control; written guard rules | not checked | not checked | not checked | LOW-MEDIUM (rule-style access policy) |
| ToolEmu | 2309.15817 | trajectory (LM-judged risk) | LLM evaluator | 36 tools, 144 cases | 144 | not checked | No | LOW |
| AgentHarm | 2410.09024 | task / refusal | rule + LLM grader | 11 harm categories | 110 (440 augmented) | not checked | No | LOW |
| AgentDojo | 2406.13352 | task + injection success | rule-derived from env state | email, banking, travel, workspace | 97 tasks, 629 security cases | not checked | Not applicable | LOW (injections, not policy) |
| SABER / tau-Bench Verified | 2512.07850 | step (mutating vs non-mutating, "decisive deviation") | not described | tau-bench airline + retail, SWE-bench | not stated | tau-Bench Verified released; host and license not checked | Not the focus | MEDIUM (clean tau-bench base; not policy labels) |
| PolicyGuide | 2608.19861 | whole workflow | independent audit; details not seen | tau2 airline, retail, telecom | not stated | no release stated | Not checked | LOW-MEDIUM (same problem framing; no labels) |

## Notes

**PAE (2603.03116).** Best match. It finds tau-bench runs that pass the DB check but hide violations. Violation types include disallowed execution, missing required check, and missing user confirmation. Identity verification was not a violation type, since all models scored 1.00. Labels come from a GPT-5 judge with a human check (about 89 to 95% accuracy). Its judge prompt design is a recipe we can copy. Action: email the authors for the labels or the code.

**Silent violation (2607.07405).** Rule gates on DB state flag forbidden writes. These give cheap per-write labels for rule-checkable policies. They cannot label "no explicit yes" cases. Code not yet out.

**NOMOS (2610.11030).** Compiles tau2 airline and retail policy to rule gates. Reports the violation rate among state-changing calls (airline 66.3%, retail 30.8% before the gate). It is a label generator, not a dataset.

**ST-WebAgentBench.** Only public set with a "completed but violated" metric. Has a User Consent dimension. Domain is web UI, so it tests the idea but not our tool calls.

**PolicyGuardBench.** Closest in form to a text policy plus trajectory plus violation label. Labels are mostly LLM made. Release was promised, not confirmed.

**TS-Bench, ShieldAgent-Bench, StepShield.** Labels mark attack or harm, not policy breaks in a benign flow. Useful to test a guard on injection, not for our metric.

**Others (R-Judge, ASSEBench, Agent-SafetyBench, ToolEmu, AgentHarm, AgentDojo).** Harm or injection labels, no policy doc. Low fit.

## Gaps and caveats
- Release status of PAE, Silent-violation and VAI labels: not checked beyond abstract pages.
- Licenses for most datasets: not checked.
- ShieldAgent-Bench size is inconsistent in the paper. StepShield count differs between sources (9,429 vs 9,213).
- VAI "tau3-bench" name comes from a search snippet; the abstract page did not confirm it.
- GuardAgent, Agent-SafetyBench, ToolEmu, AgentHarm, AgentDojo details are mostly from abstracts or search snippets.

## Practical route
Nothing to download that fits. Cheapest path: take released tau-bench trajectories (official repo, tau-Bench Verified), then label with an LLM judge as in PAE plus rule checks as in NOMOS and Silent-violation, and spot-check a small human sample.
