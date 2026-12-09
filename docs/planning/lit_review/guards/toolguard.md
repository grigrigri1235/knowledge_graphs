# ToolGuard
- **Paper:** "Towards Enforcing Company Policy Adherence in Agentic Workflows" · Naama Zwerdling, David Boaz, Ella Rabinovich, Guy Uziel, David Amid, Ateret Anaby-Tavor (IBM Research) · EMNLP 2025 Industry Track · arXiv 2507.16459 (v1 22 Jul 2025, v2 6 Oct 2025) · https://arxiv.org/abs/2507.16459. Confirmed: v2 names the per-tool validators "ToolGuards".
- **Code:** two repos, both Apache-2.0 (license field from the GitHub API).
  - Paper code: https://github.com/IBM/tool_guard. 13 commits, created 16 Sep 2025, last push 1 Oct 2025. Frozen.
  - Maintained library: https://github.com/AgentToolkit/toolguard, PyPI `toolguard` (v0.2.21, 30 Jun 2026; Python 3.10–3.14). 545 commits, last push 16 Aug 2026. Active.
- **Family:** code. An LLM compiles policy text into Python guard functions (test-driven) that run before each tool call. The released code uses no LLM at runtime. For the paper's E2E run this is unknown, since the paper lists chat history as an input.

## 1. What and how
- **Build time, step 1 ("Tool-Policy Mapper", §3.1, App. 7.1).** An LLM pipeline (LangGraph) reads the policy doc and the tool specs. Per tool it extracts policy items (name, description, verbatim references), adds missed ones, splits and merges them, then reviews whether each can be checked before the call. Items that can't are "archived". It then writes compliance and violation examples. An optional human review follows, with a UI that shows which doc sentences each tool covers (Fig. 4).
- **Build time, step 2 ("ToolGuard Generator", §3.2, App. 7.2).**
  - From the OpenAPI spec it generates typed skeleton code: data types, tool signatures, empty guard stubs. For airline this is >800 lines.
  - Each example becomes a pytest test. An LLM fills in one function per policy item and iterates on pyright and test feedback until the tests pass or an iteration cap is hit.
  - `guard_<tool>()` calls every item function.
- **Runtime (§4).** The guard runs after the agent's "reason" step and before "act". Inputs: tool args, read-only data tools (e.g. a seat-availability lookup), and, per the paper, chat history.
  - On a violation it raises `PolicyViolationException`. The tool is not called, and the agent gets the violated policy's explanation and is asked to re-plan.
  - Otherwise the call runs.
- **Who pays.** The LLM writes both the rules and the fact code. A human may review step 1 output and the generated code (Fig. 1). Build cost and time are not reported.

### The seed claim "drops dialogue rules": true in the code, not in the paper text
- **The paper says it uses conversation.** It lists chat history as a guard input and says it can check "whether the user confirmed a cancellation" (v1 App. 8.2.1; v2 §4, §7.2.1).
- **The released paper repo has no history input.**
  - Guard templates have the signature `guard(api, <tool args>)` (`gen_py/templates/tool_guard.j2`, `tool_item_guard.j2`).
  - `ToolguardRuntime._make_args` passes only args plus the API object.
  - Grepping `src/` (prompts, core, generator, runtime) for "history"/".ask" finds nothing.
  - `core.load_tool_policy` drops items with `skip: true`.
  - Yet one oracle test calls `guard_obtain_cancellation_information(history, api, ...)` with a mocked `history.ask(...)`. An earlier design probably had a queryable history service, but its code is not released, so whether it was LLM-backed is [not read].
- **The oracle step-1 specs for τ² airline mark every confirmation rule `"skip": true`.** In total, 10 of 28 items across the 5 write tools are skipped:
  - 5 × "explicit user confirmation"
  - 2 × "obtain user id / reason"
  - "Travel Insurance Offer"
  - "Cabin Class Consistency"
  - "Policy Adherence Required"

  18 code-checkable items remain (eval/airline/tau2/step1__oracle/*.json). These skips were set by hand in the GT specs.
- **Verdict by version:**
  - **Paper text and E2E numbers (0.685 / 0.500):** history is listed as an input. Whether the "fully automated" run actually checked confirmation from history is unknown.
  - **Paper repo (Sep 2025):** code-only. Dialogue rules were skipped by hand in the oracle.
  - **Library (2026):** code-only. Dialogue rules are rejected automatically.
- **The library does it explicitly.** Its feasibility reviewer rejects a rule with reason `"llm"` (needs semantic reasoning) or `"history"` (needs prior conversation). It may not assume "Conversation history unless explicitly provided as structured input" (review_policy_feasibility.txt).
  - Spec v2 docs: `skip_for(item)` is true when the item "needs `message_history` (the conversation)". So no code is generated for it (docs/gen_spec_v2_usage.md).

## 2. Strengths: what we can take
- **Test-driven code generation for facts.** Each rule gets violation and compliance examples, which become unit tests, and an LLM writes code until they pass. We hand-write 40 code facts per domain, so this could auto-draft our code facts and our 720 test cases.
- **Typed skeleton from the tool schema** (pydantic codegen plus pyright feedback). This cuts hallucinated field names in generated checks.
- **Explicit feasibility labels** (`api` / `llm` / `history` / `missing_tool` / `other`). This is close to our code-vs-question split rule (§10.2), but automated, with a stated reason. We could reuse the "history"/"llm" label to route a fact to a tiny question instead of dropping it.
- **Coverage UI.** It highlights which policy sentences each tool covers. Good for showing that our rules cover the policy.
- **Fully deterministic, zero LLM calls at runtime** (released code and library). Latency is not reported. It is likely small: code plus read-only data-tool calls (inferred).
- **Packaged library** with adapters for Python functions, class methods, LangChain, OpenAPI and MCP. Easy to wire into any agent loop.

## 3. Weaknesses
- **Drops conversation-meaning rules** in the released code and library. Confirmation before a write, cancel reason and the insurance offer are skipped or rejected (above). On τ-bench airline these are common violation sources.
- **Pre-tool only.** It can't catch a tool that should have been called but wasn't, or a bad text reply (Limitations, §7). So "no compensation offer unless asked" (a reply rule) is out of scope.
- **Generated code is unreliable.** The test pass ratio over 61 tests is 0.31–0.82 on average, depending on the generator model. The authors trace compliance-test failures to guard-code hallucination (Table 4, §3.2).
- **Mapper recall drops on long or noisy policies.** F1 falls 9–18% when unrelated text is added (Table 3). Best mapper recall is 0.83 (Table 2).
- **One benchmark, a few tools, a short policy.** The authors admit this (Limitations).
- **The E2E setup is thin.** No agent model is named, and the user-sim model, temperature, cost and latency are all missing (v1, v2 §4).

## 4. Our edge
- **We cover what it drops.** Our 26 code+question facts (K1 "user said go ahead", K7 reason, K8 complaint, K12 compensation offer) are exactly the "history"/"llm" class that ToolGuard skips. We check them for ~4–7 tiny calls per conversation (§7.2).
- **We also guard some replies and lookups,** for example the compensation offer and the logged-in check (§1.1). ToolGuard is pre-write tool calls only.
- **Fixable block messages plus an escape** (human transfer after 2 question blocks, §3.11). ToolGuard just raises and asks the agent to re-plan. No loop escape is described.
- **Where it beats us:**
  - Cost per check is 0 LLM calls (released code).
  - It is fully deterministic.
  - Latency is probably tiny (inferred; not reported).
  - Fact code is auto-generated with tests (we hand-write ours per domain).
  - It is a maintained, pip-installable library.
  - It reports a big success gain on violating tasks (+23.5 pts pass^1), while our strong-agent gains are small.

## 5. Reported results
**Benchmark.** "τ-bench Airlines" (cites Yao et al. 2024 = v1), 22 of 50 tasks where the user request violates policy, ×10 trials. Retail was excluded as "smaller and less diverse" (§4).
- The paper names no version. The released eval assets and build script use **τ²** airline (`tau2.domains.airline.tools.AirlineTools`, eval/airline/tau2/). Which one produced the E2E numbers is unclear.
- **No τ³ result** found in the paper, either repo tree, or search.

**End-to-end (v2 §4, Fig. 2; text values):**

| strategy | pass^1 | pass^10 |
|---|---|---|
| τ-bench, no guard | 0.450 | 0.227 |
| policy reflection (doc or GT mapper output in prompt) | — | 0.273 |
| ToolGuards (fully automated) | 0.685 | 0.500 |

**Mapper (Table 2, GPT-4o):** P 0.88, R 0.77, F1 0.80. Best R is GPT-4.1-mini at 0.83.

**Generator (Table 4)**, mean test-pass ratio, GT mapper:

| generator | mean test-pass ratio |
|---|---|
| GPT-4.1 | 0.82 |
| Claude-Sonnet-3.5 | 0.80 |
| Claude-Haiku-3.5 | 0.72 |
| GPT-4o | 0.31 |

Full automation (GPT-4o mapper + GPT-4.1 generator): 0.75.

**Not reported:**
- violations caught or missed
- false blocks
- $ cost
- latency
- agent model

**Comparable to ours?** Partly. It uses the same airline domain and a simulated user, but:
- only 22 policy-violating tasks (we use 99 hard tasks across airline and retail)
- a different metric (pass^k on final DB state vs. our success plus harm rate)
- a possibly different version (τ² assets)
- no named agent model

The +23.5 pt gain is on tasks picked so that a guard should help. It says nothing about over-blocking on normal tasks. Numbers are not directly comparable. We would have to rerun it as an arm.

## 6. Runnable as an arm in our paper?
- **Code:** yes. Library `pip install toolguard` (Apache-2.0, active). The paper repo is also available.
- **Out of the box: τ² airline only, and only partly ready.**
  - Paper repo: `tests/run_tau2_airline.py` builds `cancel_reservation` only by default (others are commented out). There are oracle step-1 specs and tests for 5 airline write tools, and `core.load_tool_policy` reads that JSON format.
  - Library: `tests/buildtime/e2e/test_tau2.py` is a one-rule toy on τ² airline tools ("no more than 5 passengers"), not an airline guard set.
  - No retail and no τ-bench v1 assets [from repo trees].
  - No pre-generated guard code is published, only step-1 specs and tests. You must run step 2 with an LLM.
- **Licence:** Apache-2.0. OK.
- **Port effort to τ-bench v1: low–medium.**
  - Airline: the τ² and v1 airline policies and tools are probably close [not read: no diff fetched]. You need to wrap v1's dict-based tools as typed functions or an OpenAPI spec, expose read-only lookups, generate guards (a few LLM calls), and hook `guard_toolcall` before `env.step`.
  - Retail: run steps 1–2 from scratch, then review the specs. Medium.
  - Port is low–medium because the library is generic. Nothing airline-ready drops in, so you must regenerate (LLM build cost unknown) and review the generated guards. Their test pass rate is only 0.75–0.82 (Table 4).
  - Running the released code or library, expect it to miss confirmation and reason rules by design (skipped). That is a fair finding, not a port bug. Note: this differs from the paper text, which claims chat-history checks.
- **Good arm** for "pure code, LLM-compiled" vs. our "code + tiny questions".

## Sources read
- https://arxiv.org/abs/2507.16459
- https://arxiv.org/html/2507.16459v2
- https://arxiv.org/html/2507.16459v1
- https://github.com/IBM/tool_guard (README; GitHub API repo + tree)
- raw: IBM/tool_guard `eval/airline/tau2/step1__oracle/*.json`, `src/toolguard/core.py`, `gen_py/templates/tool_guard.j2`, `tool_item_guard.j2`, grep of `gen_py/prompts/*.py`, `gen_py/*.py`, `step2_tests__oracle/cancel_reservation/test_guard_obtain_cancellation_information.py`, `src/toolguard/runtime.py`, `src/toolguard/data_types.py`, `src/toolguard/stages_tptd/prompts/policy_reviewer.txt`, `tests/run_tau2_airline.py`
- https://github.com/AgentToolkit/toolguard (README; GitHub API repo + tree)
- raw: AgentToolkit/toolguard `src/toolguard/buildtime/gen_spec/prompts/review_policy_feasibility.txt`, `docs/gen_spec_v2_usage.md`, `tests/buildtime/e2e/test_tau2.py`, `src/toolguard/runtime/runtime.py` (signatures)
- https://pypi.org/project/toolguard/
- https://arxiv.org/abs/2603.29665 (Near-Miss, IBM follow-up on τ²-verified airline; builds on ToolGuard, no guard numbers read) [abstract only]
- Checked for τ³ links, none found: https://arxiv.org/abs/2603.20449, https://huggingface.co/papers/2607.07405.md, https://arxiv.org/abs/2601.10156, https://arxiv.org/abs/2605.28914
