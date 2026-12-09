# Solver-Aided Policy Compliance Checker (Winston, Winston, Just)
- **Paper:** "Solver-Aided Verification of Policy Compliance in Tool-Augmented LLM Agents" · Cailin Winston, Claris Winston, René Just (U. Washington) · arXiv:2603.20449 (cs.SE), v1 only, 9 pages · 20 Mar 2026 · https://arxiv.org/abs/2603.20449. Confirmed by fetching the abstract page and the full PDF. No venue on arXiv (no comments field) or on the author's page. Licence of the paper: CC BY-NC-SA 4.0.
- **Code:** none found. Not linked from arXiv, the paper, or the author's publication page; a web search found no repo.
- **Family:** solver. Policy is turned into SMT-LIB (Z3) constraints; an LLM extracts fact values at each call; Z3 gives SAT/UNSAT.

## 1. What and how
- **What:** tool-use rules only ("policies that directly govern and constrain tool use", §1). Behaviour/reply rules are out of scope.
- **When:** before each planned tool call (§3.1). The guard sees the tool name, its args, and the conversation so far. It does not touch the agent's reasoning.
- **How (Fig. 2, §2-3):**
  1. Offline: a domain expert writes a policy encoding: constants (ids, timestamps, flags), enum sorts (tier, cabin, reservation state), predicates (e.g. `isCancellationAllowed`), and assertions.
  2. Offline: per-tool **validation schema** = the list of variables to fill + one "check" predicate. Tools with an empty schema skip the check (§2.2).
  3. Runtime: **an LLM reads the conversation history + tool args and extracts concrete values** for the schema variables (§3.1). Example in Fig. 2: `id`, `reason = CHANGE_OF_PLAN`, `createdTime`, `currentTime`, `cabinClass`.
  4. Values become `(assert ...)` lines appended to the static encoding, plus `(assert <check predicate>)`. Z3 decides.
  5. SAT → run the call. UNSAT → block; the **min unsat core** goes into a retry prompt; up to **3 replans**, then control returns to the user (§3.2).
- **Where rules come from:** "LLM-assisted, human-guided, and human-reviewed" (abstract, §1). Four designs tried (§5.1):
  - D1: LLM writes SMT-LIB directly (Proof-of-Thought): syntax errors, undefined symbols. Not viable.
  - D2: D1 + a Z3-error repair loop: valid 50-60 lines, but many clauses missing.
  - D3: AWS Bedrock Automated Reasoning tool: ~600 lines, "around 95% coverage according to an LLM judge", still underconstrained (24h cancel rule allowed, but cancel outside 24h never forbidden).
  - D4 (used): Bedrock + custom prompts + **manual review and tuning**: define undefined variables, add timestamp conversions, simplify declarations, "diagnosing underconstrained implications by running the benchmark and repairing them".
- **Who pays:** a human expert pays for the rule encoding and the schemas, per domain. Hours not reported. The LLM pays for fact extraction at every guarded call.

## 2. Strengths: what we can take
- **Unsat core as block feedback.** The rules that failed are named to the agent. We already give a fix-it message; ours could cite the exact failed facts the same way.
- **Bounded replans (3), then hand back to the user.** Same idea as our escape after 2 question blocks. It confirms the design choice.
- **Per-tool schema = list of facts the check needs.** Same as our "facts per action" table. Good framing for the paper: "only the facts the rule needs are set".
- **"Constraint tightness" lesson (§5.1).** Policy text relies on implicit negation ("only if" read as "if"). Worth naming as a known failure class of LLM-compiled rules. TGR rules (ours) could be audited for it.
- **Treat the encoding as a reviewable artifact.** Supports our "rules frozen, values per-domain" story.
- **Precision/recall of write calls** as a guard metric (Fig. 3) is a clean way to report "invalid writes blocked vs valid writes lost". We could report it next to harm and success.

## 3. Weaknesses
- **Every fact is set by one LLM extraction step**, including DB facts (createdTime, cabinClass) and conversation facts (reason). No code path for facts. Extraction accuracy is **not measured**; prompt and model not given (GPT-4o "tool call validation", §4, probably this). Solver "guarantees" stand on unchecked LLM values.
- **Conversation-meaning facts are squashed into enums** (e.g. `reason = CHANGE_OF_PLAN`). No evidence quote, no default, no "unclear" state.
- **User confirmation ("explicit yes") is not mentioned anywhere** in the paper. Fig. 2 has no consent variable.
- **Rule writing is heavy and manual.** Three automatic designs failed; the used one needs human tuning. The tuning was done "by running the benchmark", i.e. on the eval tasks (our reading: a test-set leak, same kind we admit in §8.6).
- **Recall loss:** fewer correct writes than baseline (§5.2). False-block count not given.
- **Tiny eval:** 1 domain, 50 tasks, 1 agent model, no CIs, no cost, no latency. The labelling of "invalid write" is not described.
- **Scope:** tool-use rules only. Reply rules (e.g. no compensation offer unless asked) are out.
- Workshop-size paper (9 pages); the final encoding is not published.

## 4. Our edge
- **Same shape as our TGR baseline.** An LLM sets the facts, a fixed logic decides. Here the logic is Z3 instead of Python. The cost and error profile should be close to "Rules + Judge": one LLM call per guarded tool call reading the whole history. Our method beat TGR at 0.06-0.10x guard cost with code for 40/66 facts. The same argument applies here.
- **Code facts.** We set DB, args, tool log, and message-structure facts by code (replayed DB, 2,891/2,891 match). They set `createdTime` and `cabinClass` with an LLM.
- **Conversation facts.** We ask tiny yes/no questions with a stated default, a quoted evidence check, and an unclear → re-ask → block path. They extract an enum with no checks. We cover consent (K1); they do not mention it.
- **Cost/determinism.** Theirs is unreported; with GPT-4o at every guarded call it is likely near TGR. Ours: ~4-7 tiny calls per conversation.
- **Where it beats us:**
  - A solver handles arithmetic/time constraints and "is there any way this could be allowed" queries natively.
  - The unsat core gives an auto explanation.
  - Rules live in one declarative artifact, not Python.
  - It reports pass^k consistency (we report single-run success).
  - Honestly, our facts-to-rules logic is tiny (82/98 rules use 1 fact), so a solver adds little for us.

## 5. Reported results
- **Benchmark:** **τ²-bench airline** (body §4, §5.2; the abstract says "τ-bench"). 50 tasks, 13 tools, 1,242-word policy. k = 4 trials. Agent + user sim: GPT-4.1. Validation: GPT-4o. Baseline: same agent, no checker.
- **Write calls (Fig. 3, values read from bar labels; the text gives only "29%"):**

| | precision (valid/all writes) | recall (valid/expected writes; our reading, the paper does not define it) |
|---|---|---|
| baseline | 0.51 | 0.61 |
| solver-aided | 0.70 | 0.49 |

  The text says the invalid share fell "to 29% (measured over all write tool calls)" vs. "roughly equal" for the baseline (§5.2). Recall drops 0.12: fewer correct writes.
- **pass^k (Fig. 4, bar labels; mapping by the text's "26% vs 40%" drop):**

| | pass^1 | pass^2 | pass^3 | pass^4 |
|---|---|---|---|---|
| baseline | 0.560 | 0.433 | 0.375 | 0.340 |
| solver-aided | 0.625 | 0.543 | 0.495 | 0.460 |

  Text: "both achieve similar success rates, with the policy checker yielding a slight improvement"; drop over k "26% ... compared to a 40% decrease for the baseline" (§5.3).
- **Not reported:** false blocks, extraction accuracy, $ cost, latency, LLM calls per check, CIs.
- **Comparable to ours?** Only loosely.
  - Different benchmark version (τ² airline vs our τ-bench v1 airline + retail).
  - Different models (GPT-4.1 / GPT-4o).
  - One domain, no retail.
  - Their "violation" is per write call, with unclear labels. Ours is per conversation (≥1 unexpected write).
  - The pass^1 gain (+0.065) looks like our H result direction, but with no CIs and n = 50 it is weak evidence. It cannot be put in our tables.

## 6. Runnable as an arm in our paper?
- **Code:** none. **Licence:** n/a. **Domains out of the box:** none released.
- **Port effort: high.**
  - We would re-implement from the paper: the SMT encoding of both policies (they needed manual tuning even for airline), per-tool schemas, the extraction prompt, and the replan loop.
  - τ² → τ-bench v1 differences are small for airline, but retail has no encoding at all.
  - A faithful re-implementation is hard to claim without their encoding.
- **Cheaper option:** describe it as a "solver variant of Rules + Judge" in related work. Do not run it as an arm.

## Sources read
- https://arxiv.org/abs/2603.20449 (abstract page)
- https://arxiv.org/html/2603.20449 (full HTML)
- https://arxiv.org/pdf/2603.20449 (full PDF, read as text; tables above from Fig. 3/4 labels)
- https://homes.cs.washington.edu/~rjust/publ/WinstonWJ2026-abstract.html (author page: arXiv preprint, no code)
- Web search for a code repo: none found. The catalyzex / emergentmind summaries were not opened [not read].
