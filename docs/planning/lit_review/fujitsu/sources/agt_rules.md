# AGT rules: how they work (repo read at depth 1; no code run)
Root: /tmp/claude-1000/s/312310689017/scratchpad/agt_rules/ (below "R/"). Two policy systems exist side by side.

## 1. Format
A) Python mesh engine, R/agent-governance-python/agent-mesh/src/agentmesh/governance/policy.py.
 Rule = name, stage (pre_input|pre_tool|post_tool|pre_output), condition, action (allow|deny|warn|require_approval|log), priority, optional rate `limit` ("100/hour").
 Condition is a string ("action.path contains '..'", "user.role in [...]") or {field, operator, value}.
 Examples: agent-mesh/examples/policies/strict.yaml (trust_score lt 700, delegation_depth gt 1); examples/policies/cli-security-rules.yaml (regex); examples/policies/sql-safety.yaml.
B) ACS manifest (Rust core + Rego), R/policy-engine/. Manifest binds an intervention point to a Rego/Cedar query.
 Examples: policy-engine/examples/bank_agent/manifest.yaml + policy/bank_agent_rego.rego; examples/policy-templates/financial-services.yaml.
What a condition can test:
- Tool name and args, identity/trust score, delegation depth: yes.
- Counters: rate limit (policy.py `_is_rate_limited`); budgets read `snapshot.envelope.budgets` (policy/lib/budgets.rego).
- History/state: only if the host puts it in the snapshot (spec suggests `prior_decisions`, `approvals`); `session.<attr>` via governance/session_state.py (monotonic ratchet); IFC labels.
- Conversation content: yes in B. Input point sees user text; pre_model_call sees `messages`; the Rego example does `contains(lower(...message.content), "bypass approval")`. Ambient `$snap.messages` is "recommended". Matching is regex/substring; meaning comes only from optional "annotators" (classifier/llm/endpoint) that the host supplies (spec s.10).

## 2. Who writes rules
Mostly by hand. Extras:
- Prebuilt: examples/policy-templates/{healthcare,financial-services,edu-k12,general-saas}.yaml, examples/policies/*, India regulatory packs, ATR community rules, stock Rego libs policy-engine/policy/lib (egress, budgets, ifc, patterns, approval, redact).
- Generator: R/policy-engine/generator/acs_generator (engine.py, llm.py). An LLM (default gpt-4o-mini, temperature 0) emits a JSON plan from a threat statement. Code builds the Rego (rego_builder.py) and validates it. Guided init also works with flags and no LLM (--deny-keyword, --escalate-tool). Output is generic keyword/tool rules, not deep.
- Migration: agt-policies, "agt migrate v4-to-v5".

## 3. Evaluation
A) PolicyEngine.evaluate (policy.py ~1061). Order: (1) YAML rules for the stage, all matches collected, then resolved by strategy (default "priority_first_match"; also deny_overrides, allow_overrides, most_specific_wins; governance/conflict_resolution.py); (2) authority resolver; (3) Rego (first evaluator returns; opa error -> deny); (4) Cedar; (5) Policy.default_action, default "deny"; no policies loaded -> deny.
 Fail-closed: PolicyRule.evaluate treats a rule error as a match unless action is allow (then no match). This corrects my earlier note "default allow"; not checked for govern()/permissive modes.
 Mostly stateless, except the in-memory rate-limit counters (`_rate_limits`).
B) Rust core (docs/stateless-runtime.md, spec/SPECIFICATION.md s.6-7,13): resolve target, project tool, run annotators, call Rego, normalize to allow/deny/transform (plus warn/escalate). Stateless, deterministic, runtime errors -> deny with reserved reasons (spec/reserved-reasons.json). The upstream engine is an external crate (agent-control-spec); this repo holds the shim.

## 4. Rego/Cedar real?
Yes, real but through subprocess/bindings. opa.py shells out to `opa eval` or a remote OPA server. cedar.py uses cedarpy, the cedar CLI, or a built-in "simple pattern evaluator" (weaker fallback). Rego libs: policy-engine/policy/lib/*.rego (+_test.rego); Cedar libs: policy/cedar-lib/*.cedar with *_test.json.

## 5. Tests
- Many unit tests, e.g. agent-mesh/tests/test_policy_*.py, test_policy_loader_fail_closed.py; ~719 test_*.py files overall.
- policy-engine/tests/conformance (25 cases, coverage.md maps spec sections; several "Partial"), parity/, formal/acs_mediation.qnt.
- Benchmarks of detection, not of rule correctness: benchmarks/prompt-injection (280-row synthetic corpus, regex baseline); policy-engine/benchmarks/agentdojo (banking subset; README claims ASR 1.0 -> 0.0, utility unchanged; small and policy-tuned, not independently checked).
- No benchmark that checks hand-written or LLM-generated rules against intended meaning.
