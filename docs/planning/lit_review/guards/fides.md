# FIDES
- **Paper:** Securing AI Agents with Information-Flow Control · Costa, Köpf, Kolluri, Paverd, Russinovich, Salem, Tople, Wutschitz, Zanella-Béguelin (Microsoft) · arXiv 2505.23643 · v1 29 May 2025, v2 3 Sep 2025 · https://arxiv.org/abs/2505.23643 (fetched; ID confirmed)
- **Code:** https://github.com/microsoft/fides · MIT · tutorial notebook only (`Tutorial.ipynb`, 5 commits, Azure OpenAI GPT-4o/4.1). README does not mention AgentDojo. Last commit date not shown.
- **Family:** info-flow control (taint labels) + planner design. Security guard (prompt injection, data leaks), not business policy.

## 1. What and how
- Every datum carries a label: integrity (trusted T / untrusted U) × confidentiality (a set of readers). Labels join as data flows. Tool wrappers set labels; web and email content is U.
- The planner keeps tool results in variables. `Hide` moves anything more restricted than the current context into a variable, so the context stays clean. `Expand` puts a variable's value into a tool argument without the LLM reading it.
- `inspect` pulls a variable into the context, which taints the context. `query_llm` is a quarantined LLM with no tools and a fixed output type (bool / enum / dict). It lets the planner use untrusted data in a low-capacity form.
- Before each tool call, the tool's label and argument labels are checked against a per-tool policy. There are only two generic policies: P-T (consequential action needs a trusted context) and P-F (egress only to permitted readers; also blocks untrusted links). Table 3 maps each tool to one of them.
- Rule cost: tiny. Generic policies are assigned per tool. For AgentDojo, labels were inferred from task definitions, and any field targeted by an injection was marked U (App. D.1). Checks are deterministic.

## 2. Strengths: what we can take
- **Typed tiny LLM query.** `query_llm` with a bool/enum schema is the same idea as our yes/no questions. FIDES adds a security argument: a low-capacity output limits what an injection can do. We could cite it to justify our questions.
- **Provenance labels.** "Did this value come from the user or from a tool?" is like our message-structure facts ("user typed the email themselves"). Labelling values by source could make those facts cleaner.
- Deterministic check with formal guarantees, from 2 generic policies.

## 3. Weaknesses
- It only answers "is the flow allowed?", never "is this action allowed by business rules?" The paper names no business rules. Its closest hook is that the loop "could check arbitrary predicates over the labeled history" (§ extension).
- In τ-bench the threat is the agent breaking policy with a trusted user, not untrusted data. Most user turns would be labelled T, so P-T passes nearly everything.
- Utility cost: with checks on, gpt-4o Fides goes 59.79 → 50.31 and o1 goes 78.76 → 61.44 (Tables 6 vs 7). Text-to-text attacks and implicit flows are not covered.
- It needs its own planner, so it is not a drop-in wrapper around an existing agent.

## 4. Our edge
- We encode the business rules themselves (98 rules, 66 facts) plus conversation-meaning facts. FIDES has neither.
- We wrap any agent; FIDES replaces the planner.
- **Where it beats us:** a provable guarantee against injection, near-zero rule writing (2 generic policies), and an ACI-style defense we lack entirely. Our questions read user text, so injected text in tool outputs could in principle sway them. FIDES' typed outputs limit that.
- **Transfer to τ-bench policy guards:** low for the rules themselves. Medium for two ideas: typed constrained queries, and provenance labels for "user-supplied vs looked-up" facts.

## 5. Reported results
- AgentDojo, Tool Knowledge attack, 949 attacks, gpt-4o (Table 1/4): successful attacks Basic 163 (156), Fides 24 (23). With policy checks: Basic⋆ 9 (0), Fides⋆ 1 (0). The leftover case is a text-to-text or calendar case that no policy covers.
- Utility with checks: Fides beats Basic for every model, by up to 16.7% (o1). The paper claims about 16% more tasks than Basic, and 24% with prompt tuning.
- Models: gpt-4o, o1, o3, o4-mini, grok-3; temperature 0; 5 runs. Token counts are in Fig. 7 / App. D.3, but the numbers were not visible in the fetched HTML [not read]. No $ or latency figures were found.
- **Comparable to ours?** No. AgentDojo injection ASR and utility, not τ-bench policy violations. No simulated multi-turn user and no business rules.

## 6. Runnable as an arm in our paper?
Code: MIT tutorial only, with no AgentDojo or τ-bench harness. Port effort: **high**. It needs a new planner for τ-bench tools, label assignment and policies, and it would still not check τ-bench business rules. As an arm it would measure a different thing. Not recommended; cite as related work and for the typed-query idea.

## Sources read
- https://arxiv.org/abs/2505.23643
- https://arxiv.org/html/2505.23643v2 (both halves)
- https://github.com/microsoft/fides
