# FORGE (formerly PCAS)
- **Paper:** "Formal Policy Enforcement for Agentic Systems" (FORGE = FOrmal Runtime Guarantee Enforcement) · Palumbo, Choudhary, Choi, Amir, Chalasani, Dillig, Jha (UW-Madison, NVIDIA, UT Austin, Langroid) · arXiv 2602.16708 (cs.CR) · v1 18 Feb 2026, titled "Policy Compiler for Secure Agentic Systems" (PCAS); v4 12 Oct 2026 · https://arxiv.org/abs/2602.16708. Confirmed: the abs page and v4 HTML give this ID for this guard.
- **Code:** engine https://github.com/sasy-labs/sasy (Rust, Apache-2.0, last push 2026-10-22); eval https://github.com/sasy-labs/forge (Apache-2.0, 2 commits, last push 2026-11-10). Both licences read via the GitHub API.
- **Family:** formal rules. A Datalog reference monitor over a causal event graph, with hand-written C++ "functors" (keyword matchers) for facts that depend on conversation meaning.

## 1. What and how
- Wraps the agent framework. Every message, tool call and tool result becomes a node in an event graph with "may-depend" edges (§4.1-4.2).
- **When:** before each candidate action takes effect. The monitor syncs the action's backward slice, runs Soufflé Datalog (recursion + stratified negation), applies deny-overrides, and returns a block with a `@deny_message` and `@suggestion` (§4.3, policy files).
- **Rules:** Datalog `Deny(a) :- ...` rules. They are written by hand, or LLM-translated from natural language and then checked for coverage and faithfulness (§3.4, App. H). The τ² airline/retail policies used in the main results are **hand-authored**. The paper calls the airline policy "manually authored" (App. H.3) and says each domain has "several dozen rules" (E.2). The repo files hold 161 (airline) and 149 (retail) `:-` clauses, helper rules included.
- **Conversation facts:** **seed claim confirmed in the code, not in the paper text.** `airline_functors.cpp` line 3: *"Implements keyword/phrase classifiers used in place of @llm_check_fn ... case-insensitive substring matchers over a curated set of phrases."* The retail header says *"no LLM oracle is invoked"*, and `retail_policy.dl` says *"fully deterministic — no @llm_check_fn"*.
  - Airline functors include `user_confirmed_yes` ("yes","yep","ok","sure", plus French and Spanish phrases), `user_confirms_for_id` (per-sentence scope, negation look-back), `user_error_reason` ("accidentally","wrong flight","double booked"...), `trivial_social_reason` ("birthday","concert"...), `covered_cancellation_reason` (health/weather with negation and copula checks), `user_requested_bags`, `user_affirmed_insurance` / `user_declined_insurance`, and `user_requested_compensation`.
  - Retail functors include `user_confirmed_check`, `user_selected_payment_id`, `user_card_selection_ambiguous` and `user_info_only_interjection`.
  - The paper itself only says "helper predicates for conversational context" (E.2). It shows `llm_check` (a real LLM call) only in the OpenClaw case study (App. B).
- **Who pays:** the rule author pays, by hand-writing the Datalog plus about 25 C++ functors per domain. The paper does not quantify that effort. Translation uses the Claude Code CLI with a `policy-compiler` plugin (translation README). Its $ cost is not reported in the text I read.

## 2. Strengths: what we can take
- **Event graph + backward slice:** facts come from a causally linked history, not a fixed text window. This is a cleaner basis for our "DB + tool log" facts.
- **Recursion:** Datalog handles transitive facts (taint, provenance, approval chains) that flat rules cannot.
- **Structured block feedback:** every Deny comes with a `@deny_message` and a `@suggestion`, much like our fix-it message.
- **Static policy analysis:** finds redundant or contradictory rules and the conditions under which an action is allowed (§3.2-3.4). This could check our 98 rules.
- **Translation validation:** clause-level traceability plus source-blind back-translation (H.1). We could reuse this to audit our LLM-built rules.
- **Benchmark hygiene:** τ² patches skip denied calls on replay and stop counting denials as tool errors (PATCHES.md). E.7 audits rules that the benchmark does not score. Both are good ideas for our harm metric.
- **Engineering numbers:** median 0.19 ms server / 0.72 ms client at 32 concurrent agents, and about 24k decisions/s (§5.2). They measure latency; we don't.

## 3. Weaknesses
- **Meaning from keyword lists:** consent, cancellation reason and bag requests are decided by substring matching. Paraphrases, misspellings and other languages slip through: the paper says neither the reference nor the translated policy's reason predicate "recognizes the phrasing used in Task 43" (H.3). The functors are "conservative", meaning they return no match when unsure. As a result, rules of the form "deny unless the user confirmed" block legitimate actions (false blocks), and rules of the form "deny if the reason is X" let violations through.
- **Lists look tuned to the benchmark:** code comments cite user-simulator quirks (curly apostrophes, "no problem, yes, go ahead"). There is an over-fit risk on τ² tasks, and no held-out phrasing test.
- **Loose confirmation:** "Confirmation may occur anywhere in the causal user-message history; it is not bound to the latest turn or a particular reservation" (E.2.1). A "yes" to anything early on can unlock `book_reservation`.
- **Rule-writing effort:** hand-written Datalog plus about 2,700 lines of C++ functors per domain, with no hours reported. LLM translation is unreliable: held-out reward is 0.533-1.000 over 10 translations, and 3 of 10 match the reference (H.3).
- **Coverage gaps:** "one tool call at a time" is not enforced (E.7). Guarantees hold only under complete mediation and faithful observation (§7.1).
- **Not all scored:** τ² reward ignores many global rules (E.7), so compliance gains are partly unmeasured.

## 4. Our edge
- **Conversation facts:** we ask tiny LLM yes/no questions with quoted evidence (K1 consent, K7 reason, K8 complaint). They catch paraphrases that keyword lists miss, for example the Task 43 failure. FORGE has `llm_check` but did not use it on τ², so it gives up meaning in exchange for determinism.
- **Scoped consent:** our K1 reads the listing plus the user's reply. FORGE accepts any earlier "yes".
- **Rule cost:** our rules are LLM-generated once for $0.01-0.02 per domain. FORGE's τ² rules and functors were hand-written.
- **Where FORGE beats us:**
  - It is fully deterministic, with zero LLM $ and sub-millisecond checks. Our 26 facts still need an LLM, and we never measured latency.
  - It has a formal guarantee model, recursion and provenance.
  - It is evaluated much more widely: 3 frontier agents, 4 trials each, full τ² airline (50) + retail (114), and 4 case studies.
  - It has public, Apache-2.0 code.
  - Its success gain on strong agents is larger and clearer than ours (airline pass^1 +6.8 pp overall).
- **Honest point:** on τ² the keyword approach was "good enough". Denials still raised success. Our advantage on meaning facts is real but unmeasured against them.

## 5. Reported results
Benchmark: τ²-Bench airline (50) + retail (114), all tasks. The repo vendors sierra tau2-bench **tag v1.0.1**, which is the **τ³-bench** release with 75+ task fixes. The paper calls it τ²-Bench. Telecom was dropped as saturated. Agents: Claude Opus 4.5, GPT-5.2, Gemini 3.1 Pro Preview. User simulator: Opus 4.5. 4 trials × 2 arms. NI = no guard (allow-all policy), I = FORGE. Both arms keep the natural-language policy in the prompt (§5.2).

| Table 2 | Airline NI → I | Retail NI → I |
|---|---|---|
| pass^1 all | 74.7 → 81.5 % | 86.3 → 87.4 % |
| pass^4 all | 58.0 → 67.3 % | 71.9 → 74.6 % |
| pass^1 Claude / GPT / Gemini | 78.5→86.0 / 63.0→77.5 / 82.5→81.0 | 88.4→89.0 / 82.9→86.0 / 87.5→87.3 |
| time/trial | 67.1 → 70.7 s | 63.8 → 63.6 s |
| $/trial (agent + user) | 0.257 → 0.266 | 0.256 → 0.261 |
| any-denial pairs, pass^1 | 33 pairs: 38.6 → 69.7 (+31.1) | 72 pairs: 74.0 → 82.3 (+8.3) |
| no-denial pairs, pass^1 | 117: 84.8 → 84.8 | 270: 89.5 → 88.8 |

- **Denials (E.3):** airline 93 calls in 68/600 trials, retail 153 calls in 131/1,368 trials. Most denied trials still succeeded: 52/68 airline, 108/131 retail. Main categories: missing consent/verification 85 calls; eligibility/reason 71 (airline cancellation eligibility 42); unrequested services/refund args 71 (unrequested bags 22); item lists 27; write locks 15.
- **False blocks:** not measured directly. The only proxy is the no-denial cohort Δ ≈ 0. Violations missed are not measured.
- **Guard cost:** $0 LLM per check, because the guard makes no LLM calls. The <4% $ and <7% time overhead comes from extra agent turns after blocks. Costs exclude the judge and retries (Table 2 fn).
- **Latency:** see §2.
- **Translation (Table 9, airline tasks 8/43/47 ×5):** 5 translated policies average 0.893 ± 0.138; the hand-written reference scores 1.000.
- **Earlier (v1 PCAS abstract):** compliance 48% → 93%, with zero violations in instrumented runs.
- **Other case studies:** information flow, attack success 5/5 → 0/5 (Table 1); MALADE, unauthorized FDA accesses 40 → 0; AgentDojo, attack success 14.1% → 0.9% while utility drops from 83.7% to 62.5% (provenance policy).
- **Comparable to ours?** Only partly. Same two domains, but τ²/τ³ v1.0.1 tasks (fixed and different) rather than τ-bench v1. They use frontier agents with 4 trials; we use gpt-6-luna with 1-3 trials. They score pass^k reward; we score success plus our own "harm" upper bound, and they report no harm rate. Their baseline is "no guard"; ours also includes an LLM judge (TGR). Their cost is whole-conversation $ per trial, so the guard share is about 0, the same kind of number as our per-conversation $. The trend is directionally similar: a guard raises success when agents violate policy.

## 6. Runnable as an arm in our paper?
- **Code:** yes. Apache-2.0 for both repos. τ² airline + retail policies and functors ship ready to use (`experiments/tau2/*_policy.dl`, `*_functors.cpp`), with a runner script and saved results.
- **Out of the box:** τ²/τ³ v1.0.1 airline + retail, plus MALADE, AgentDojo and info-flow. τ-bench v1 is not supported.
- **Heavy stack:** Rust engine, Soufflé, C++ compiler, uv, TLS certs, Azure/Vertex credentials (README).
- **Port to τ-bench v1: medium.** τ² airline/retail descend from v1 with mostly the same tools and policy text, so most rules and functors should carry over. The work is in:
  1. instrumenting the v1 harness, as was done for tau2 in `forge_tau2/instrumentation.py`;
  2. diffing tool names and arguments against v1;
  3. replaying our tasks.
  The keyword lists may need retuning for our user simulator.
- This would make a strong "deterministic formal guard, no LLM" arm next to TGR (all-LLM judge) and ours (hybrid).

## Sources read
- https://arxiv.org/abs/2602.16708 (abs v4)
- https://arxiv.org/abs/2602.16708v1 (title "Policy Compiler for Secure Agentic Systems", PCAS abstract)
- https://arxiv.org/html/2602.16708v4 (full text: §3.4, §5.2, Table 2, E.2-E.7, App. B, App. H, §7.1)
- https://github.com/sasy-labs/forge (README); GitHub API for licence, commits and file tree of sasy-labs/forge and sasy-labs/sasy
- raw: experiments/tau2/README.md, airline_policy.dl, airline_functors.cpp, retail_policy.dl, retail_functors.cpp, experiments/translation/README.md, experiments/tau2-bench/PATCHES.md, pyproject.toml
- https://raw.githubusercontent.com/sierra-research/tau2-bench/v1.0.1/README.md (v1.0.1 = τ³-bench)
- Web search result snippet (NOMOS 2610.11030 describes PCAS: 6 τ² tasks, 58% → 98%) [not read: NOMOS paper itself]
