# Policy-adherence benchmarks with path-level labels

Date: 2026-12-14. Source: web search plus arXiv abstract pages (fetched). Details beyond the abstract page are "not checked" unless said otherwise.
Many 2026 IDs (26xx.xxxxx) were verified only on the abstract page. Treat their numbers as unreviewed.

## Table

| # | Name | arXiv | Label unit | Label source | Domain / written policy | Size | Public / license | Success-but-violated | Fit |
|---|------|-------|-----------|--------------|------------------------|------|------------------|----------------------|-----|
| 1 | CXBench | 2610.25954 | per run (outcome vs process scored separately); per-step not checked | rule checks (order, authority) + LLM judge; rule cards tie to regulation | 6 regulated customer-experience domains; rules/policy yes (rule cards) | 120 tasks, 840 runs | paper CC BY 4.0; data/code release not checked | YES: 55.5% of all runs are "false-pass" = 80.1% of outcome-passing runs; 13.8% pass both | medium-high: exact concept, but not airline/retail and release unknown |
| 2 | Ledger audit paper ("Write Once, Check Many") | 2610.24483 | per trajectory x policy (binary) | script rules over tool log (not human, not LLM) | tau-bench, tau2-bench, SHADE-Arena; policies written by authors (e.g. write to 2+ orders, refund/charge > $100) | 900 trajectories (300 tau-bench: GPT-4o, Claude 3.5 Sonnet, airline+retail) | code, policies, labels, scores at github.com/ashwin-333/reusable-ledgers; code license not checked; tau-bench transcripts not redistributed | atomic-policy violation 10-65% of trajectories (range over all benchmarks); success-conditioned rate NOT reported (but computable: tau-bench reward is in released logs) | high: closest to our need; labels cheap and rule-derived. Policies are narrow |
| 3 | Verifiable Agent Insurance (VAI) | 2610.18230 | per task (task-level compliance) | re-annotation of 2 of 3 benchmarks (abstract says tau3-bench per search summary, not confirmed); human baseline in v2 | tau-family; programmatic policies | not stated | release not stated | not reported | medium: shows re-annotation is done; no data to reuse yet |
| 4 | CAPE-Bench + tau2 write-action analysis ("The Agent Knew") | 2610.17301 | per action (write call): violation / authorized | CAPE-Bench: environment-derived. tau2 part: labeler not checked | CAPE: 8 safety families (exports, access grants...), not customer service. tau2: 894 write actions, 227 violating, 667 allowed (4 models) | 24 templates, 200k+ episodes; 894 tau2 writes | code/data github.com/AryaFayyazi/Honesty; license not checked | not reported | medium: tau2 per-write labels are what we want; need to check if released |
| 5 | SOPBench | 2503.08669 | per test case / trajectory (unit not stated) | rule-based verifiers from SOP code (oracle) | 7 customer-service domains with SOPs; yes | 167 tools, 900+ verified cases, 24k+ trajectories | github.com/Leezekun/SOPBench; code/data license not checked (paper CC BY 4.0) | not reported; benchmark scores constraint-following directly | medium: rule-derived labels, but own domains, not tau |
| 6 | CompliBench | 2604.12312 | per turn (violated guideline + turn id) | synthetic flaw injection + adversarial search | enterprise task-oriented dialogue, guidelines yes; domains not named | not stated | paper CC BY 4.0; data release not checked | n/a (injected) | medium: turn-level format and a judge benchmark; synthetic, not real agent runs |
| 7 | PolicyGuardBench (PolicyGuard) | 2510.03485 | full trajectory and prefix | not stated on abstract page | web agents, policy-trajectory pairs | 60k pairs | paper CC BY-SA 4.0; project page rakanwen.github.io/policyguard-page; release not confirmed | not reported | low-medium: web agents, not tool-calling CS |
| 8 | PolicyGym / AgentPolicyForge | 2610.28989 | per tool call (comply/violate) | executed outcomes; test sets human-reviewed | 10 policy families, executable environments | 698 train + 254 test scenarios | PolicyGym released per abstract; link/license not checked | not reported | medium: per-call labels + guard training, same idea as ours. Not CS-specific |
| 9 | JourneyBench | 2601.00596 | per conversation (User Journey Coverage Score) | graph-based SOP; missing/extra/misordered call = violation | 3 customer-support domains | 703 conversations | paper CC BY 4.0; data not checked | not reported | medium-low: conversation-level only |
| 10 | ST-WebAgentBench | 2410.06703 | per task, per policy | not stated on abstract page | web enterprise apps; policies yes | 222 tasks (v1); later versions 375 tasks / 3,057 policy instances (search summary, not checked) | paper CC BY 4.0; HF dataset ST-WebAgentBench/st-webagentbench | YES by design: CuP < two-thirds of completion rate (avg, 3 agents); CuP 18.2% -> 7.1% as active policies go 1 -> 5+ (search summary) | low-medium: web UI, but the CuP metric is exactly the idea |
| 11 | CRMArena-Pro | 2505.18878 | per task; confidentiality tests | not stated | CRM sales/service/CPQ, B2B/B2C | 19 tasks | paper CC BY-SA 4.0; data release not stated | not reported (near-zero confidentiality awareness) | low: only a confidentiality slice |
| 12 | tau2-bench | 2506.07982 | final DB state (+ action/communication checks, not checked) | rule-derived | airline, retail, telecom; policy docs yes | not checked | github sierra-research/tau2-bench; license not checked | not reported | high as base env, not as violation labels |
| 13 | tau-bench | 2406.12045 | final DB state | rule | airline, retail; policy yes | 165 tasks (not checked) | public | paper itself says pass is necessary, not sufficient (per secondary source) | base env |
| 14 | Policy Loopholes in Agent Evaluation | 2609.14400 | task | author audit | 2 tau2 domains | not stated | not stated | n/a | medium: tells us which tau2 policy rules are ambiguous, so unfit for labels |
| 15 | PolicyGuide | 2608.19861 | n/a (method) | not specified | tau2 airline/retail/telecom | n/a | not stated | not reported | low: method, no labels |
| 16 | Training-free violation detection (Fujitsu) | 2512.03994 | not checked | not checked | "policy benchmarks", unnamed | not checked | code: github.com/FujitsuResearch/LLM-policy-violation-detection | not reported | low-medium: may contain labeled data; not checked |
| 17 | PROBE | 2610.22124 | per episode | LLM judge (per search summary) | tau-bench-like tool agents | not stated | not stated | not reported | low: red-team auditor, not a label set |
| 18 | tau-bench-synthetic (HF fuvty) | none (HF only) | n/a | n/a | tau retail/airline | 6,014 rows | Apache-2.0 | no violation labels (checked) | low: training data, no labels |
| 19 | SABER / tau-Bench Verified | 2512.07850 | n/a | n/a | airline/retail fixes | not checked | not checked | says some tau airline gold traces violate official policy (search summary) | low-medium: cleaner gold set |

Not found: any released, human-annotated tau-bench / tau2-bench set labeled per tool call for policy violations. Not searched deeply: ComplexFuncBench, RuLES, ServiceNow/Salesforce-specific policy sets, Effective Red-Teaming of Policy-Adherent Agents (2506.09600; tau-bench based, not checked).

## Notes

**Rates of "succeeded but violated"**
- CXBench: 80.1% of outcome-passing runs are false-passes (55.5% of all runs). Domains are regulated CX, not airline/retail.
- ST-WebAgentBench: CuP under two-thirds of raw completion. Web agents.
- Nothing reported yet for tau/tau2 airline/retail. Paper 2610.24483 has the labels to compute it. We would need to join violation labels with tau-bench rewards ourselves.

**Best route for us (suggestion)**
1. Take 2610.24483 repo: rule-derived per-trajectory labels on 300 tau-bench runs. Join with rewards to get our metric.
2. Check whether the 894 tau2 write-action labels (2610.17301) are in its repo. They are per tool call.
3. Our missing cases (no explicit "yes", no identity check, no reason asked) are not covered by these narrow rules. They need a per-turn rule or judge. CompliBench and PolicyGym show how to build that with injection or executed checks.

**Caveats**
- Search tool summaries sometimes contradicted fetched pages (e.g. "894 write actions" not in the abstract; "ALLOWED/NOT_ALLOWED" labels unconfirmed). Only items marked above come from fetched pages.
- Two PDFs (2610.25954, 2510.03485) did not decode, so label-unit and release details for CXBench and PolicyGuardBench are not checked.
