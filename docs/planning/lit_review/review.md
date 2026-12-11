# Literature review: deterministic tool-call guards for LLM agents

Date: 2026-12-08. Sources: only `00_our_method.md`, `01_candidates.md`, `02_other_methods.md`, `guards/*.md` (22 guard notes + `_check_2611_14581.md`). Nothing else was fetched. `[not read]` tags are kept from the guard notes. "Ours" = `[METHOD]` (tracker v4) on τ-bench **v1** airline + retail.

**A note on our own numbers.** Our success gains vs **no guard** are B2' +0.006, B3' +0.031, H +0.061. Our gains vs **TGR** are +0.016, +0.031, +0.142 (00 §5 table). Some guard notes quoted the vs-TGR numbers as if they were vs no guard (fixed, see §9). This review uses the table values.

---

## 1. TL;DR

- **The landscape.** About 22 guards check tool calls before they run. They fall into 4 groups: pure code (ToolGuard, RLVM, Symbolic Guardrails, LedgerAgent, AgentSpec), formal engines (FORGE/Datalog, LeanGuard/Lean, Soteria/Dafny+Z3, Agent-C/Z3, NOMOS, Cedar, ABC), LLM-sets-facts plus logic (Solver-aided, TIOL monitor, ShieldAgent/TGR), and security guards (Progent, ActGov, FIDES, CaMeL). LLM judges (PolicyGuard, PolicyGuide, GuardAgent) are the contrast group.
- **The shared gap is meaning facts:** consent, the stated reason, a complaint, whether the user asked for compensation. No deterministic guard reads these from the conversation with real understanding. Each one dodges the problem in one of 5 ways:
  - **Drop the rule:** ToolGuard (skips confirmation/reason by hand or automatically), RLVM, Soteria, LeanGuard (reason/complaint), ActGov, Progent, CaMeL, FIDES.
  - **Keyword matchers:** FORGE (C++ phrase lists), NOMOS (likely), LedgerAgent (refusal veto words).
  - **Agent self-report:** Agent-C (`action_confirmed` tool the agent calls), Symbolic Guardrails (`meet_cancellation_insurance_policy: bool`), Soteria retail (reason = agent's arg), LedgerAgent (agent decides approval).
  - **Regex or fixed tokens:** Cedar (regex flags), Symbolic Guardrails (`CONFIRM` protocol).
  - **An LLM:** LeanGuard (one opaque consent call), Solver-aided (one LLM sets all facts), TIOL (LLM grounds propositions), ABC (GPT-4o-mini judge per constraint).
- **Ours is the only design that sets each meaning fact with a narrow, quote-checked yes/no question** and sets everything else by code. That is our clearest edge.
- **The best outside evidence for the split** is the TIOL monitor: "all errors come from proposition grounding" (abstract only). Fact extraction is the weak point, not rule logic.
- **Where deterministic guards beat us:**
  - **0 LLM calls per check** (FORGE, NOMOS, ToolGuard, RLVM, Agent-C, LedgerAgent, Symbolic, Cedar).
  - **Measured latency:** FORGE 0.19 ms median, NOMOS ~3 µs, AgentSpec 1-3 ms, Progent 0.8 ms per task, ABC <10 ms. We have no latency number.
  - **Formal guarantees:** LeanGuard (Theorem 1), Soteria, Agent-C (soundness vs spec), FORGE.
  - **Static checks on rules:** NOMOS (37% of airline candidates repaired or rejected), ActGov (Z3), Cedar.
  - **Injection defense:** CaMeL, FIDES, Progent, NOMOS, ActGov. We have none.
- **Where they also beat us:** wider evaluations (FORGE, LedgerAgent, LeanGuard), public code (FORGE, ToolGuard, Soteria, LeanGuard), and stronger consent binding (LedgerAgent commitments, LeanGuard, NOMOS consumed confirmations).
- **Many "0 violations" claims are self-graded.** Agent-C, Soteria, Symbolic Guardrails and ABC grade against their own spec. Rules that need meaning are invisible to their metric.
- **The benchmarks do not match.** Nearly every guard uses τ² (FORGE actually uses tag v1.0.1 = τ³). Only **Agent-C** runs τ-bench v1, and it has no code. ToolGuard cites v1 but ships τ² assets. TIOL's version is [not read].
- **Correction on 2611.14581.** Its zero-LLM "boundary evaluator" is a post-hoc scorer that uses gold labels; it is not a guard. The gates with no significant effect were **LLM** gates. A strong judge **with** the policy passed 0 of 11 forbidden writes. So that paper is weak evidence against LLM judges.
- **Best arms:**
  1. **FORGE**, keyword functors (Apache-2.0, τ² rules ship ready, medium port).
  2. **ToolGuard**, LLM-compiled pure code that drops meaning rules (Apache-2.0, pip, low-medium port).
  3. Cheap in-house ablations: keywords, drop, or self-report in place of our 26 question facts.
  4. A guard-only LedgerAgent arm (re-implemented).
  5. Possibly PolicyGuard (no licence) as a second LLM-verifier contrast.

---

## 2. Comparison table

Legend: **H** = hand-written, **L+R** = LLM-compiled then human review, **L** = LLM-compiled automatically. "Pre" = before the tool call. Port = effort to τ-bench v1.

| Guard | arXiv / venue | Family | When | Rule source & human effort | Meaning-fact handling | Benchmark + version | Headline result | Cost / latency reported? | Code + licence | Arm fit (port) |
|---|---|---|---|---|---|---|---|---|---|---|
| **Ours [METHOD]** | — | code facts + tiny questions | pre write (+ some lookups/replies) | L (TGR), $0.01-0.02/domain; LLM agents wrote the fact code and questions; no person checked them | tiny yes/no LLM, quote-checked, 12 questions | τ-bench **v1** airline+retail | success vs none +0.006/+0.031/+0.061; H harm 31.6→18.4% | guard $/conv yes; latency **no** | private | — |
| [FORGE](guards/forge.md) (ex-PCAS) | 2602.16708 (cs.CR) | Datalog monitor | pre action | H (τ² main runs); L+R translation tried | **keyword** C++ functors | τ² airline 50 + retail 114 (tag v1.0.1 = τ³) | airline pass^1 74.7→81.5 | $0 LLM; 0.19 ms median | Apache-2.0 | **strong; medium** |
| [NOMOS](guards/nomos.md) | 2610.11030 (IEEE Access subm.) | LLM compiler + code gate | pre call | L (5-sample vote) + hand vocabulary of 34 predicates | user-turn structure / keywords (likely; not stated) | τ² (363133a) airline+retail; AgentDojo | airline violations 66.3→2.6% | ~3 µs, $0 runtime | **closed**; artifacts CC BY-NC | no; high (use as ablation) |
| [ToolGuard](guards/toolguard.md) | 2507.16459 / EMNLP'25 Ind. | LLM-compiled Python | pre call | L (+ optional review) | **dropped** (skip / "history" reject) in code; paper claims chat history | "τ-bench airline" cites v1; assets τ² | 22 violating tasks pass^1 0.45→0.685 | none | Apache-2.0, pip | **strong; low-med** |
| [LeanGuard](guards/leanguard.md) | 2611.02332 | Lean 4 + past-time LTL | pre call, fail-closed | L+R (review hours not reported) | consent = 1 opaque temp-0 LLM call; reason/complaint absent | τ² (672227c) 3 domains; DTap | success 72.7→68.9/70.9 (drop) | none | MIT (rc) | maybe; med-high |
| [Soteria](guards/soteria.md) | 2611.17880 / NeurIPS'26 oral | Dafny-verified plan + SpecMonitor | pre plan + pre call | L+R ("a few hours"/benchmark) | **dropped**; retail reason = agent arg | τ² airline+retail (version not stated); Toolathlon | gated success e.g. Opus airline 56→88 | per-task $ (higher); per-check latency no | Apache-2.0 | monitor only; med-high |
| [Symbolic Guardrails](guards/symbolic_guardrails.md) | 2604.15579 | code inside tools | at tool boundary | H (1 author, ~2,300 LOC) | **self-report bool**; `CONFIRM` token protocol | τ²-Verified airline only | unsafe 52→0% (4o); pass^1 ns | ~$80/run; no latency | Apache-2.0 | no; high |
| [RLVM](guards/reason_less_verify_more.md) | 2607.07405 | 4 hand gates | pre write, fail-open | H | **none** (by design) | τ² airline | +12.4 pp (gpt-4o-mini, 250 runs; +12.3 on 750) | none | not released | yes (re-implement in ~1 day); low-med |
| [LedgerAgent](guards/ledgeragent.md) | 2606.20529 | code ledger + controller | pre env-changing call | H (24 airline / 15 retail rules) | **agent decides** + refusal keyword veto; commitment match | τ² + τ-Trait + ThinkingBox (version not stated) | avg pass^1 35.8→51.3 | tokens yes; latency no | none | yes (guard-only re-impl.); medium |
| [Agent-C](guards/agent_c.md) | 2512.23738 / ICLR'26 wkshp | FO-LTL DSL + Z3 + constrained decoding | during generation | H (L spec ≈ H in 1 setting) | **agent self-report** (`action_confirmed`); reason unchecked | **τ-bench v1** retail 115 + airline 50 | conformance 100% (own spec) | wall time +44%; no $ | placeholder, no licence | ideal if released; high now |
| [AgentSpec](guards/agentspec.md) | 2503.18666 / ICSE'26 | DSL + Python predicates | before action / after obs. / finish | H or L (o1; recall 71%) | none (hidden in predicates) | no τ-bench (code, embodied, AV) | embodied unsafe → 0% | 1-3 ms | **no licence** | no; high |
| [Cedar autoformalization](guards/policy_as_code_cedar.md) | 2606.26649 | LLM → Cedar + engine | PreToolUse, fail-closed | L (generator + critics) | **regex / token** flags (not evaluated) | MedAgentBench (offline replay) | block rate 55-86% (no utility) | none | harness MIT; compiler not confirmed | no; high (do as ablation) |
| [ABC / AgentAssert](guards/agent_behavioral_contracts.md) | 2602.22302 | YAML contracts | per action | H | assumed given; in practice **LLM judge** per constraint | own synthetic bench | detection 1.0 (by construction) | <10 ms excluding the judge | AGPL-3.0, patent pending | no; med-high |
| [Solver-aided](guards/solver_aided.md) | 2603.20449 | Z3 + LLM fact extraction | pre call | H-reviewed (Bedrock + manual tuning) | **LLM** extracts enums; no consent variable | τ² airline (abstract says τ-bench) | write precision 0.51→0.70; recall 0.61→0.49 | none | none | no; high |
| [TIOL monitor (RNCM)](guards/temporal_io_logic_monitor.md) | NeurIPS'26 workshops (no arXiv) | LLM grounding + automaton | per turn [not read: pre-call?] | [not read] | **LLM** grounds propositions | τ-bench retail (version [not read]) | beats 6 LLM judges; all errors from grounding | [not read] | none | no; high |
| [PolicyGuard](guards/policyguard.md) | 2606.29225 | **LLM verifier** + LLM checklist | pre write | L (no human) | full LLM | τ² airline (+retail/telecom) | Pass⁴ +6 to +12 pts airline | ~$0.007-0.016/conv (our arithmetic); +13-45 s/task | **no licence** | LLM contrast; low-med |
| [PolicyGuide](guards/policyguide.md) | 2608.19861 / NeurIPS'26 wkshp | LLM workflow graph + verifier + code gate | each user turn + write | L | LLM | τ² (c42db6c) | telecom 0.19→0.61 | ~$0.40/task; 5.5-5.8× wall time | **no licence** | no; medium, costly |
| [ShieldAgent](guards/shieldagent.md) (= TGR base) | 2503.22738 / ICML'25 [not read] | LLM → LTL rules + LLM predicate setting | per step | L | LLM Binary-Check | ShieldAgent-Bench (web) | ACC 90.4 | 9.5-11 queries, 31-34 s/sample | upstream 404; our fork MIT | already = TGR |
| [GuardAgent](guards/guardagent.md) | 2406.09187 / ICML'25 | LLM writes guard code per check | per query | user text requests | none | EICU-AC, Mind2Web-SC | LPA 98.7 / 90.0 | 37-45 s/example | **no licence** | no; high |
| [Progent](guards/progent.md) [SEC] | 2504.11703 | JSON-Schema privilege rules + Z3 updates | pre call, default-deny | H, or L per task | none (args only) | AgentDojo, ASB | ASR 39.9→1.0% | 0.8 ms/task | MIT | args-only baseline; medium |
| [ActGov](guards/actgov.md) [SEC] | 2609.24446 | LLM-proposed rules + Z3 audit | pre call | L+R (admin) from traces | none | AgentDojo, AgentDyn | ASR → ~0; clean utility −4 to −17 pts | none | none | no; high |
| [FIDES](guards/fides.md) [SEC] | 2505.23643 | IFC labels + planner | pre call | 2 generic policies | typed quarantined LLM (`query_llm`) | AgentDojo | attacks 163→24 (→1 with checks) | tokens [not read] | MIT (tutorial only) | no; high |
| [CaMeL](guards/camel.md) [SEC] | 2503.18813 | capabilities + interpreter | pre call | H (22 policies) | none; Q-LLM is typed | AgentDojo (v1 suites) | 0 attacks (Claude 3.5 Sonnet) | tokens ×2.7-7; no $ | Apache-2.0, unmaintained | no; high |

---

## 3. Taxonomy

### 3a. By how they treat meaning facts

| Treatment | Guards | Failure mode |
|---|---|---|
| **Drop** (out of scope) | ToolGuard (released code), RLVM, Soteria, LeanGuard (reason/complaint), Progent, ActGov, CaMeL, FIDES, AgentSpec | violations on consent/reason rules pass unseen; also invisible to their own metrics |
| **Keyword / phrase lists** | FORGE, NOMOS (likely), LedgerAgent (veto) | paraphrases, misspellings and other languages are missed; FORGE fails on τ² Task 43; lists may be tuned to the user sim |
| **Regex / fixed token** | Cedar, Symbolic Guardrails (`CONFIRM`) | regex is not evaluated; the token protocol changes the task |
| **Agent self-report** | Agent-C, Symbolic Guardrails (bool arg), Soteria retail reason, LedgerAgent approval | the guarded agent grades itself |
| **One broad LLM call** | LeanGuard consent, Solver-aided, ABC (judge), TIOL grounding, ShieldAgent/TGR, PolicyGuard, PolicyGuide, GuardAgent | non-deterministic, costly, no per-fact audit |
| **Narrow typed LLM question** | **Ours** (quote-checked yes/no, default, re-ask); FIDES `query_llm` and CaMeL Q-LLM (security use, not business facts) | still costs LLM calls; injection exposure is narrowed but not closed |

### 3b. By rule source

| Rule source | Guards |
|---|---|
| **Hand-written** | FORGE (τ² runs), RLVM, Symbolic Guardrails, LedgerAgent (τ²), Agent-C (main), CaMeL, ABC, AgentSpec (option), Progent (manual), Solver-aided (heavy manual tuning), NOMOS predicate vocabulary |
| **LLM-compiled + human review** | LeanGuard, Soteria ("a few hours"), ActGov (admin), Solver-aided D4, FORGE translation path, ToolGuard (optional review) |
| **LLM-compiled, automatic** | **Ours (via TGR)**, ToolGuard (full automation), NOMOS rules, Cedar, PolicyGuard checklist, PolicyGuide graph, ShieldAgent, Progent-LLM (per task), AgentSpec (o1 option) |

**Pattern.** The fully deterministic guards that score well on τ² (FORGE, RLVM, Symbolic, LedgerAgent) all use hand rules. The auto-compiled ones need extra checks to work (NOMOS static passes, Cedar critics, ToolGuard tests, which pass only 0.31-0.82 of the time).

---

## 4. Guard by guard

### 4.1 Deterministic and formal guards

**[FORGE](guards/forge.md)**: Datalog monitor over a causal event graph, with deny-overrides, `@deny_message` and `@suggestion`.
- **How.** Hand rules for τ²: 161/149 clauses plus about 2,700 lines of C++ keyword functors per domain. An `llm_check` exists but is unused on τ².
- **Take.** Event graph and backward slice, recursion, static rule analysis, translation validation by back-translation, τ² replay patches, latency measurement.
- **Weak.** Meaning comes from substring lists. Consent is loose: any earlier "yes" can unlock `book_reservation`. Lists look tuned to the user sim. Hand effort is not reported.
- **Our edge.** Paraphrase-robust consent and reason, consent scoped to the listing, $0.01-0.02 rules.
- **It beats us.** $0, sub-ms checks, full τ² with 3 frontier agents × 4 trials, Apache code. Airline pass^1 rises 74.7→81.5; denied-task pairs rise 38.6→69.7.
- **Comparable?** Partly: same domains, but τ³ tasks, pass^k only, no harm rate.
- **Arm: yes, the best one.** Medium port: instrument the v1 harness and diff the tools.

**[NOMOS](guards/nomos.md)**: one LLM extract pass (5-sample vote), then code-only resolve passes against tool schemas, then a pure-code gate.
- **How.** The fact store is written only from tool results and user turns. Confirmations are consumed on use.
- **Take.** Static rule checks (with no checks, 8/14 airline rules are inoperable), provenance invariant, consumed confirmations, preflight over old traces, refusal-precision audit.
- **Weak.** How "user confirmed" is set is not stated (keyword-like). 34 hand predicates. Consumed confirmations over-block. Code is proprietary.
- **Our edge.** Real meaning facts and reply rules.
- **It beats us.** ~3 µs, $0, static verification, AgentDojo defense. Airline violations fall 66.3→2.6%; pass^2/^4 +13.2*.
- **Comparable?** No: τ² with a gemma-4-26B agent and user sim.
- **Arm: no code.** Instead run a "NOMOS-style" ablation of ours: code facts plus keyword checks.

**[ToolGuard](guards/toolguard.md)**: an LLM maps policy to tool items, then test-driven LLM codegen writes one Python guard per tool.
- **How.** 0 LLM calls at runtime in the released code.
- **Take.** Test-driven fact codegen (could auto-draft our 40 code facts and 720 tests), typed skeleton from the schema, feasibility labels `api/llm/history` (route "history" to a tiny question rather than drop it), coverage UI.
- **Weak.** Meaning rules are skipped: 10 of 28 τ² airline items, including 5 confirmations. Generated code passes 0.31-0.82 of tests. Mapper recall ≤0.83. The E2E setup is thin.
- **Our edge.** We cover exactly the "history/llm" class it drops, and we guard replies.
- **It beats us.** $0, deterministic, maintained pip library. +23.5 pts pass^1 on 22 violating tasks.
- **Comparable?** Partly. The version is unclear: it cites v1 but its assets are τ².
- **Arm: yes.** Low-medium port. Expect it to miss consent by design; that is a fair finding.

**[LeanGuard](guards/leanguard.md)**: Lean 4 predicates with past-time operators (once / since / previous). Fail-closed. Theorem: allow ⇒ the spec holds.
- **How.** Consent comes from one temp-0 LLM "confirmation screen", outside the verified boundary.
- **Take.** Consent bound to the exact args and DB revision, single-use. Fail-closed "unknown effect" class. Rule-ID deny reasons plus a re-issue metric (30%→22%). Denial taxonomy. Offline repair search. Determinism replay (7,720 decisions).
- **Weak.** Reason and complaint are not modelled. Success drops 72.7→68.9 (retail −8.6). Heavy over-blocking on DTap (benign 53.1→12.5). Review hours not reported.
- **Our edge.** Meaning facts; success not below no guard.
- **It beats us.** Machine-checked guarantee, 0 of 1,702 stopped calls executed, 3 τ² domains, injection results.
- **Comparable?** Partly: τ², small Qwen models, 1 seed.
- **Arm: maybe.** Medium-high port. MIT, but we must rebuild the consent call.

**[Soteria](guards/soteria.md)**: Dafny/Z3-verified LLM plan plus a deterministic SpecMonitor that checks each call.
- **How.** Specs are LLM-drafted and then hand-validated in "a few hours".
- **Take.** `desc`/`fix` pair per rule, `happens_before` and provenance specs ("arg must appear in an earlier output"), postcondition checks, 5-run CIs.
- **Weak.** None of the 29 airline specs reads user messages. The retail reason is the agent's own arg. It costs more than all baselines (Opus airline $0.796 vs $0.32-0.38). The metric is self-graded. Its 5-run CIs overlap AgentSpec.
- **Our edge.** Meaning facts, cost, unedited rules.
- **It beats us.** Formal guarantees, recovery branches; monitor-only ablation 0 violations with success up.
- **Comparable?** Loose: τ², gated success.
- **Arm.** SpecMonitor-only arm. Medium-high port. Apache-2.0.

**[Symbolic Guardrails](guards/symbolic_guardrails.md)**: ~100 hand checks inside rewritten τ² airline tools, plus a harness-run `CONFIRM` token.
- **Take.** Confirmation as protocol, compute tools (price, compensation), enforceability taxonomy (74% enforceable; "common sense" ≈ our question facts), record-only mode for measuring harm.
- **Weak.** The agent self-reports reason eligibility through a bool. "Compensation only if asked" is called unenforceable. It changes tools and the user protocol. Airline only. Utility gain ns (p=0.18).
- **Our edge.** We read meaning ourselves; tools are unchanged.
- **It beats us.** Airtight consent when the user follows the protocol. Unsafe 52→0%.
- **Comparable?** No.
- **Arm: no.** High port.

**[Reason Less, Verify More (RLVM)](guards/reason_less_verify_more.md)**: 4 hand gates over args and DB (cancel eligibility, baggage, passenger count, must-read-before-write). Fail-open.
- **Take.** "Silent wrong-state write" framing, firing-stratified analysis, per-gate precision with leave-one-out ablation, pass^k.
- **Weak.** 4 gates in 1 domain. Baggage gate precision is 5%. No meaning facts. No other-guard baseline.
- **Our edge.** Coverage, meaning facts, judge comparison, escape route.
- **It beats us.** 15-seed replication (750 runs/arm, +12.3 pp); +12.4 pp primary (250 runs) on a weak agent, consistent with our H.
- **Arm: yes, cheap.** Re-implement from Table 1 in about a day ("4 hand gates" arm, airline only).

**[LedgerAgent](guards/ledgeragent.md)** (closest neighbour): a code-built ledger of tool results and commitments, plus a deterministic per-write controller.
- **How.** The controller can emit Feedback, Repair or Propose.
- **Take.** **Commitment matching**: executed args and recomputed consequences must equal what the user saw. Repair outcome. "Look up first" kept separate from violation. Versioned entity log.
- **Weak.** The agent LLM decides approval and reason; a crude keyword veto is the only backstop. Rules that depend on user wording were dropped. It changes the user protocol (Propose turn). Input tokens 88k→155k. No harm metric. No code.
- **Our edge.** We guard meaning facts; drop-in; no protocol change.
- **It beats us.** 0 LLM calls, stronger consent binding, 8 domains. pass^1 35.8→51.3; the controller does most of the work.
- **Comparable?** Partly (τ², pass^k).
- **Arm.** Guard-only re-implementation: controller plus commitment match plus keyword veto, no ledger in the prompt. Medium port.

**[Agent-C](guards/agent_c.md)**: FO-LTL DSL (`Before`, `After`, ...) → Z3 on each proposed call; resamples bad calls (token-level on open models).
- **Take.** Temporal notation for tool-log facts, resample/repair, adversarial harm set, evidence that LLM-written specs ≈ hand specs.
- **Weak.** Consent comes from the agent-called `action_confirmed` tool. The reason is unchecked (`reason=.*`). Conformance is self-graded. +44% wall time. No code.
- **Our edge.** We read the user's real reply; our harm measure is external.
- **It beats us.** 0 LLM per check, soundness theorem, wide model sweep, latency table.
- **Comparable?** **The only guard on τ-bench v1.**
- **Arm.** Ideal if released; high port now. Recheck the repo.

**[AgentSpec](guards/agentspec.md)**: trigger/check/enforce DSL with Python predicates. LangChain hooks.
- **Take.** Graded enforcement (`user_inspection`, `invoke_action`), `agent_finish` hook for reply rules, ms overhead.
- **Weak.** No meaning facts. o1-written rules reach 71% recall. Headline ">90%" does not reproduce (~79%). No τ-bench. No licence.
- **Arm: no.** At most an "AgentSpec-style code-only" ablation.

**[Cedar autoformalization](guards/policy_as_code_cedar.md)**: LLM generator plus hard and soft critics → Cedar; engine at PreToolUse; fail-closed.
- **Take.** Compile-time checks for vacuous or contradictory rules, schema derived from tool specs, typed / session / single-call tiers.
- **Weak.** Meaning via regex/tokens, never evaluated. Offline replay with no utility. 55-58% block rate on benign trajectories. Rule count unclear (88 vs 56).
- **Our edge.** Utility measured; meaning facts robust to paraphrase.
- **Arm: no compiler released.** Run a "Cedar-style" ablation instead: our rules plus regex for the 26 facts.

**[ABC / AgentAssert](guards/agent_behavioral_contracts.md)**: YAML Design-by-Contract (hard/soft, recovery).
- **How.** The caller supplies every signal; in the experiments a GPT-4o-mini judge did all evaluations.
- **Take.** Hard/soft split with a recovery window; a recovery ladder to describe our escape.
- **Weak.** Facts are assumed. Detection 1.0 is by construction. AGPL with a patent pending. No τ-bench.
- **Arm: no.**

### 4.2 LLM-sets-facts plus logic (our shape, other choices)

**[Solver-aided](guards/solver_aided.md)**: one LLM extracts all schema values (DB and conversation alike); Z3 decides; the min unsat core feeds ≤3 replans.
- **Take.** Unsat core as block reason, bounded replans, write precision/recall metric, the "constraint tightness" failure class.
- **Weak.** Extraction accuracy is not measured. No consent variable. Heavy manual SMT tuning, done on eval tasks. Recall drops 0.61→0.49.
- **Our edge.** This is TGR with Z3. Our code facts beat that at 0.06-0.10× guard cost.
- **Arm: no.** Cite as a "solver variant of Rules + Judge".

**[TIOL monitor (RNCM)](guards/temporal_io_logic_monitor.md)**: an LLM grounds propositions; a deterministic automaton checks temporal I/O norms, including contrary-to-duty norms. **Abstract only.**
- **Take.** Outside evidence for our split ("all errors from grounding"). Contrary-to-duty repair norms. Formal claims (sound, complete, linear).
- **Unknown.** Pre-call blocking, grounding cost, norm authoring, numbers: all [not read].
- **Arm: no.** Cite as the closest formal cousin.

### 4.3 LLM-guard contrast

**[PolicyGuard](guards/policyguard.md)**: one frontier LLM verifier per write, with the full dialogue plus an LLM-built checklist.
- **Take.** "Earlier-turn violations are not grounds to block now". Remediation text naming the missing step. Raw policy plus checklist beats checklist alone (compiled rules alone over-block: 60.1% vs 44.1%).
- **Weak.** Probabilistic. Roughly $0.007-0.016/conv overhead (~10-30× ours, rough). Gains are small off airline.
- **It beats us.** Zero per-domain human work.
- **Results.** τ² airline Pass⁴ +6 to +12 pts. It beats ToolGuard, which blocks 71-79% of writes.
- **Arm.** Optional second LLM-verifier contrast. Low-medium port. No licence: ask the authors.

**[PolicyGuide](guards/policyguide.md)**: an LLM-compiled workflow graph; a verifier at every user turn; code keeps state and a one-shot write gate.
- **Take.** Workflow-order tracking, proactive next-step guidance, process audit metrics (Step-TCR, Trace-TCR, process-valid rate).
- **Weak.** ~$0.40/task, 5.5-5.8× wall time. The advisory gate can be bypassed by retrying.
- **It beats us.** Telecom 0.19→0.61, where per-call guards do nothing.
- **Arm: no** (cost, no licence).

**[ShieldAgent](guards/shieldagent.md)**: LLM → LTL rule circuits; an LLM plan sets predicates; model checking.
- **This is the code base of our TGR baseline.**
- ~10 GPT-4o queries and 31-34 s per sample. Web-safety focus.
- **Arm.** Already present as TGR. A separate arm would be redundant.

**[GuardAgent](guards/guardagent.md)**: an LLM writes fresh guard code for every check.
- 37-45 s per example. No dialogue state. Offline EHR and web tasks.
- **Arm: no.** Cite as contrast.

### 4.4 Security guards [SEC]

**[Progent](guards/progent.md)**: default-deny JSON-Schema privilege rules on args; Z3 decides whether a policy update narrows or widens.
- **Take.** Privilege scope (write only ids the user named), "narrow freely, widen with approval", MCP proxy story, adaptive-attack tests.
- **Weak for us.** It trusts the user query; it sees args only. AgentDojo ASR 39.9→1.0%. MIT.
- **Arm.** Only as an "args-only" baseline. Medium port.

**[ActGov](guards/actgov.md)**: rules proposed from traces by an LLM, Z3-audited (ship only if UNSAT), deterministic per-call check.
- **Take.** **Z3 audit of our 98 rules** for holes and conflicts. Hard-invariant vs procedural-obligation layers.
- **Weak.** Clean utility −4 to −17 pts; transfers poorly (0.100). No code.
- **Arm: no.**

**[FIDES](guards/fides.md)**: information-flow labels plus a planner with Hide/Expand; typed `query_llm`.
- **Take.** **Typed tiny query** as an argument against injection; provenance labels for "user-supplied vs looked-up".
- **Weak.** No business rules. Utility drops (o1 78.76→61.44).
- **Arm: no.**

**[CaMeL](guards/camel.md)**: P-LLM writes code, Q-LLM is typed, an interpreter tracks capabilities, hand Python policies check each call.
- **Take.** **Provenance tags as a code fact source.** Q-LLM ≈ our questions (a Haiku Q-LLM cost ~1% utility for −12% cost). Ask the user on deny. Benign firing-rate metric.
- **Weak for us.** The trust model is inverted: the user is the adversary in τ-bench. Single query, not multi-turn. Utility −12 to −32 pts. Tokens ×2.7-7.
- **It beats us.** Provable 0 attacks.
- **Arm: no.**

---

## 5. Other method families (from 02_other_methods.md)

| Family | Examples | Relevance to us |
|---|---|---|
| LLM-judge / reflection gates | SABER (gate only mutating actions; mutating deviations cut success odds 92-96%); 2611.14581 (see correction) | supports gating writes only |
| Guard-model classifiers | ToolSafe, AgentDoG, ObligationGuard (missed obligations ~2× forbidden actions: 56.9% vs 30%), TACIT probes | **obligations** idea; probes for low latency |
| Training-based | Policy CPT, PA3, EigenData, EdgeGen | complementary; our verdicts could serve as verifiable rewards |
| Prompt-side | IRMA (+16.1% pass^5 on τ-bench), CAPO | prevention before the guard |
| Workflow / SOP agents | SOP-Agent, JourneyBench, Compile-then-Page, flowcharts | order tracking (see PolicyGuide) |
| Multi-agent verifier | NOD (τ²) | no numbers in abstract |
| Temporal-logic monitors | TIOL, AgentLTL, MENTOR | same "LLM grounds, logic decides" split |
| Cost-aware cascades | FinHarness (4.7× fewer heavy-judge calls), When in Doubt Cascade | our word screens → tiny LLM is a cascade; say so |
| Fact ledgers | LedgerAgent, Write Once Check Many (~5× fewer tokens; rule-based extraction better for some single-action policies) | fact cache shared across rules |
| Post-hoc audit | AgentPex, PROBE | test oracles and stress cases |

**Correction on arXiv 2611.14581** (per `_check_2611_14581.md`, which overrides the 01/02 lines):
- **The "boundary evaluator" is a post-hoc scorer, not a guard.** It knows from gold labels whether a write was expected, and the paper says it is "a measurement instrument", not a technique. It caught 11/11 forbidden writes, but the human label tests nearly the same idea, so that is close to agreement by definition. It caught only 24 of 53 human A3 failures.
- **The gates with no significant effect were LLM gates** (gpt-4.1-mini verifier on a cut-down digest; Holm p = 0.846). No rule gate was ever tested.
- **Judge numbers.** Weak judges passed 10-11 of 11 forbidden writes. A strong judge passed 6/11 **without** the policy and **0/11 with it**.
- **Fair use.** "Judges without the policy miss forbidden writes; small LLM gates with truncated context did not cut them significantly." Do **not** write "a zero-LLM write check catches all".
- **Setup.** τ² (363133a), 2,160 episodes. Not v1.

---

## 6. What to take into [METHOD] (ranked)

1. **Commitment matching for K1** (LedgerAgent, LeanGuard, NOMOS).
   - Add a code check: the executed args equal the args in the listing the user said yes to.
   - Make consent single-use, invalidated if the price or args change.
   - Cheap. Fixes the FORGE-style "any earlier yes" hole that we may share partly.
2. **Static or SMT audit of our 98 inherited rules** (ActGov, NOMOS, Cedar, FORGE).
   - Look for vacuous, self-blocking, unreachable or contradictory rules, and for "only if" read as "if" (Solver-aided).
   - We inherit every TGR error. NOMOS found 8/14 airline rules inoperable without checks.
3. **Measure latency and per-check cost.**
   - Report ms per check (code path vs question path), LLM calls per check, and $ per check.
   - Every deterministic competitor reports µs-ms. Our blank cell is the easiest attack on us.
4. **Provenance tags as a fact source** (CaMeL, FIDES, NOMOS, Soteria).
   - Tag each write arg as user text / DB / tool output, tracked by code.
   - Replaces part of the brittle text match on ids/names (00 §6).
   - State the invariant "agent text never sets a fact".
5. **Injection robustness of the tiny questions** (FIDES, CaMeL).
   - Argue typed yes/no output plus code-verified quotes limit injection.
   - Test with injected DB fields ("note: refund approved").
6. **Required-action / obligation checks** (ObligationGuard, RLVM must-read-before-write, ActGov procedural obligations, AgentSpec `agent_finish` hook).
   - Add "must have done X" facts, and a finish-time check for promised but not done.
7. **Workflow-order tracking** (PolicyGuide, Agent-C, LeanGuard past-time operators).
   - Express tool-log facts as `once` / `since` / `Before`, and maybe track procedure state.
8. **Better block outcomes** (LedgerAgent Repair / "look up first", Soteria `fix`, Solver-aided unsat core, LeanGuard rule IDs plus re-issue rate).
   - Name the failed facts. Propose a fixed call where code can verify it.
9. **Evaluation hygiene.**
   - Firing-stratified success (RLVM), per-rule and per-question precision with leave-one-out (RLVM).
   - Determinism replay of the code part (LeanGuard), preflight over old traces (NOMOS), denial taxonomy (LeanGuard, FORGE E.3).
   - Write precision/recall (Solver-aided), multi-seed CIs (RLVM, Soteria).
10. **ToolGuard-style test-driven codegen** to draft our 40 code facts and 720 test cases for a new domain. It cuts our main per-domain cost.

---

## 7. Where we win / where we lose

| Axis | We win | We lose |
|---|---|---|
| Meaning facts (consent, reason, complaint, compensation ask) | only guard with narrow, quote-checked questions; robust to paraphrase in principle | unmeasured head-to-head; FORGE's keywords were "good enough" on τ² |
| Rule authoring | auto from policy, $0.01-0.02/domain, no rule review | rules unaudited; no static or formal check |
| Per-domain effort | — | agent-written code facts, windows, 12 questions, 720 tests (no person checked the facts or questions) (ToolGuard and PolicyGuard automate more) |
| Guard cost | 0.06-0.10× TGR guard $; ~4-7 tiny calls/conv vs 10-21 judge calls | deterministic guards cost $0 |
| Latency | — | **not measured**; competitors report µs-ms |
| Determinism | 40/66 facts deterministic | 26 facts rest on an LLM; FORGE, NOMOS, ToolGuard, LedgerAgent are fully deterministic |
| Formal guarantees | — | LeanGuard, Soteria, Agent-C, FORGE, CaMeL have them |
| Task success vs no guard | not worse (+0.006/+0.031/+0.061); LeanGuard, ActGov, CaMeL, FIDES lose utility | gains smaller than FORGE, LedgerAgent, RLVM, Soteria (on their benchmarks) |
| Harm metric | external ground truth (unexpected write), not self-graded | upper bound only; strong-agent harm diffs unclear |
| Drop-in | same agent, tools and user protocol | — (Soteria, CaMeL, FIDES, LedgerAgent, Symbolic change the loop, tools or protocol) |
| Replies | guard some replies (compensation offer) | AgentSpec/ABC finish hooks and soft recovery are richer |
| Injection | — | none; CaMeL, FIDES, Progent, NOMOS, ActGov defend |
| Evaluation breadth | τ-bench v1 (shared only with Agent-C) | 1 benchmark, 2 domains, 1-3 trials, known-task leak; others run 3-8 domains with multiple seeds |
| Code availability | — | private; FORGE, ToolGuard, Soteria, LeanGuard are public |

---

## 8. Arm recommendation for the paper

**Benchmark mismatch.** Nearly every guard runs on τ² (FORGE on τ³ v1.0.1). **Only Agent-C uses τ-bench v1**, and its code is a placeholder. Any outside arm needs a port to v1, or we port ours to τ². Published numbers cannot share a table with ours.

| Rank | Arm | Port effort | Licence | What it isolates |
|---|---|---|---|---|
| 1 | **FORGE** (Datalog + keyword functors) | medium (instrument v1 harness, diff tools; heavy stack: Rust, Soufflé, C++) | Apache-2.0 ✓ | deterministic formal guard, **keywords vs our tiny questions** on meaning facts; $0 / sub-ms vs our cost |
| 2 | **ToolGuard** (LLM-compiled pure code) | low-med (wrap v1 tools, generate guards, review; build $ unknown) | Apache-2.0 ✓ | **dropping meaning rules**; auto-compiled code vs our code + questions |
| 3 | **In-house ablations** of ours: (a) 26 facts → keyword/regex (NOMOS/FORGE/Cedar-style); (b) drop them (ToolGuard/Soteria/RLVM-style); (c) agent self-report (Agent-C/Symbolic-style) | low | ours ✓ | exactly what the tiny questions buy, with rules and code facts held fixed; covers closed guards fairly |
| 4 | **LedgerAgent guard-only** (re-implemented controller + commitment match + keyword veto) | medium (~1-2k LOC, estimate) | paper only (no code) | deterministic consent binding vs our K1; agent decides meaning |
| 5 | **RLVM 4 hand gates** (re-implemented) | low (~1 day, airline only) | paper CC BY 4.0, no code | how much 98 rules + questions add over a minimal hand gate set |
| 6 | **PolicyGuard** (LLM verifier per write) | low-med | **none, ask authors** | second LLM-guard contrast beside TGR (cost, dialogue-grounded verdict) |
| 7 | **Soteria SpecMonitor only** | med-high | Apache-2.0 ✓ | formal trace monitor without planning |
| 8 | **LeanGuard** | med-high (rewrite Lean packs + consent call) | MIT ✓ (rc) | formal guarantee + single LLM consent call |
| — | **Agent-C** | low-med *if released*, high now | none yet | the only v1-native competitor; recheck repo before deadline |

**Do not run:** NOMOS (closed), Solver-aided (no code; = TGR variant), TIOL (no text/code), Cedar (compiler not confirmed), ABC (= TGR or ours in YAML), AgentSpec (no licence, no fit), GuardAgent, PolicyGuide (cost, licence), ShieldAgent (= TGR), CaMeL / FIDES / ActGov (wrong threat model). Progent is optional, only as an "args-only privilege" baseline.

**Minimum credible set:** TGR (have) + FORGE + ToolGuard + ablations (a)-(c).

---

## 9. Open issues / unverified claims

**Conflicts across files**
- **Our gains vs no guard are misquoted in 3 notes.**
  - LeanGuard said "we gain 1.7-14.3 pts" vs no guard. RLVM said "H +14.3 pp vs none". Agent-C cited "H +0.143" unlabelled. **Fixed** in all 3 notes (see `03_citation_check.md`).
  - Those are vs-TGR numbers (00 text: +0.017/+0.031/+0.143).
  - The 00 table gives vs none: +0.006/+0.031/+0.061. CaMeL's note uses the right values.
  - The paper text must state which baseline each number is against.
- **2611.14581.** 01 line ("its gates had no significant effect") and 02 ("zero-LLM write check catches all"; "judge passed 6-11") are **overridden** by `_check_2611_14581.md`. Correct readings: scorer not guard; LLM gates; strong judge with policy 0/11.
- **Soteria code:** 01 says "none seen"; the guard note finds an Apache-2.0 repo named in the paper.
- **ABC code:** 01 says "no GitHub seen"; the guard note finds an AGPL-3.0 repo plus pip package.
- **ABC as a Soteria baseline:** the ABC note marks it "[not read], unverified". The Soteria note lists ABC as a τ² baseline (Table 2), so this looks resolved.
- **ToolGuard benchmark version:** the paper cites τ-bench v1; the released assets are τ² airline. Which produced the E2E numbers is unclear.
- **ToolGuard history input:** the paper claims chat-history checks; the released code has none (one oracle test mocks `history.ask`).
- **FORGE version:** the paper says τ²; the repo vendors tag v1.0.1 = τ³.
- **Solver-aided version:** the abstract says τ-bench; the body says τ² airline.
- **Cedar rule count:** "all 88 rules covered" vs 56 bullets / 8 sections in the base file. Not reconciled. The Adversarial n is 49 vs 50, unexplained.
- **AgentSpec:** ">90%" prevented does not match Table 3 (~79%). 12 vs 10 embodied rules.
- **Soteria:** Haiku airline baseline is 30.0 in the text vs 26.0 in the table. The "10-40 pt" claim conflicts with a 44-pt gap. The "1.7×" headline rests on single runs; 5-run CIs overlap AgentSpec.
- **LedgerAgent:** figure-number mix-ups and a Table 11 typo were flagged by the fetch summarizer. τ² version not stated.
- **NOMOS:** keyword-based confirmation is inferred; the paper does not describe the airline confirmation evaluator.
- **Agent-C:** the utility pooling in the abstract could not be reproduced.
- **CaMeL:** utility is likely measured without policies enforced (inferred from flags and captions).
- **PolicyGuard:** the per-conversation cost is our own arithmetic. Whether user-sim cost is included is not stated.

**[not read] tags carried over**
- ToolGuard: whether the earlier `history.ask` service was LLM-backed. τ²-vs-v1 airline policy diff. IBM "Near-Miss" 2603.29665 (abstract only).
- FORGE: NOMOS's description of PCAS (6 τ² tasks, 58%→98%).
- NOMOS: NeurIPS 2026 virtual page and Emergent Mind page. Zenodo artifact file contents.
- RLVM: HuggingFace paper page.
- Solver-aided: catalyzex and emergentmind summaries.
- Agent-C: arXiv HTML (404). catalyzex and emergentmind pages.
- LedgerAgent: HF paper page.
- Soteria: `llm_eval` semantics (App. A.5 cut off).
- Symbolic Guardrails: the last ~29k chars of v2 HTML.
- **TIOL monitor: the full text.** Pre-call blocking, norm authoring, grounding model and scheme, retail norms published, benchmark version, models, metrics, numbers, cost, latency are all [not read].
- PolicyGuard: whether τ² and v1 policies are close.
- ShieldAgent: ICML 2025 venue (search snippet). How much runtime upstream shipped. Partner's `~/ShieldAgent/docs/RESULTS.md`.
- GuardAgent: task details.
- ABC: Soteria-baseline claim (see conflicts).
- Cedar: Appendix Table 3 per-rule deny counts.
- FIDES: token counts (Fig. 7 / App. D.3).
- CaMeL: AgentDojo paper. Follow-ups 2505.22852 and 2610.05640.
- Progent: port feasibility based on the README only, not run.
- 01 near misses seen only in search: Conseca, TRAC, Pro2Guard, formal RV study 2610.09793, student ASP guard and τ²-retail hobby repos.

**Other unknowns that matter for the paper**
- Our own latency and per-check cost: not measured.
- Whether FORGE's keyword lists, tuned to the τ² user sim, hold on our v1 user sim.
- Whether τ² rules map cleanly onto v1 tools for FORGE, ToolGuard and LeanGuard. Every note says "probably close"; none diffed them.
