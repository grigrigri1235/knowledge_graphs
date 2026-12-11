# AGT determinism check (repo read at shallow clone, nothing run)
Py = agent-governance-python/agent-os/src/agent_os

## 1. "Semantic intent classifier" (goal hijack)
Py/semantic_policy.py, SemanticPolicyEngine.classify()/check(). Docstring: "heuristic classifier (no ML dependency)", "zero-dependency". Weighted regex signals per IntentCategory; best weight wins; check() raises PolicyDenied if category is denied and confidence >= threshold. No LLM, no embeddings. Deterministic.  Py/intent.py is lifecycle bookkeeping, no model.

## 2. CMVK / majority voting (memory poisoning)
No majority vote in the enforcement path. Py/memory_guard.py MemoryGuard (validate_write, verify_integrity, scan_memory) = SHA-256 hash + regex/char checks. CMVK is only a docs claim for ASI-06 (agent-compliance/docs/OWASP-COMPLIANCE.md:20,159).
CMVK code: agent-os/modules/cmvk/src/cmvk/ (verification.py = numpy drift/cosine math on text or vectors; benchmarks.py _majority_vote_consensus counts models matching ground truth). Votes are caller-supplied model outputs; no model is called inside cmvk. It is a benchmark/eval helper. Nothing in the gateway imports it. providers.py get_verification_engine() imports cmvk.verification.VerificationEngine, which I did not find defined in the cmvk module (grep empty).

## 3. Prompt-injection detector
Py/prompt_injection.py PromptInjectionDetector.detect()/_detect_impl(): compiled regex checks (_check_direct_override, _check_delimiter_attacks, _check_encoding_attacks, _check_role_play, _check_context_manipulation, _check_canary_leak, _check_multi_turn).
Optional: prompt_injection_embedding.py (local fastembed bge-small kNN margin), off by default. EvidenceSignal.blocks must be False (raises otherwise); _collect_evidence runs after verdict is final. It cannot change the verdict.

## 4. Core allow/deny path
Py/mcp_gateway.py MCPGateway.intercept_tool_call -> _evaluate: deny list, builtin regex on json.dumps(params), self._runtime.evaluate_pre_tool_call (ACS runtime), sensitive-tool human approval callback, call budget. Exceptions fail closed. No model call in this code.
ACS runtime (policy-engine/, Rust, upstream agent-control-spec crate; docs/security-model.md, README "Deterministic"): Rego/Cedar over a snapshot. Deterministic given manifest, snapshot AND annotator outputs. Manifest can declare annotators of type classifier | llm | endpoint (policy-engine/docs/stateless-runtime.md:53, llm-annotator-providers.md: OpenAI, Azure OpenAI, Bedrock, Gemini, Ollama). Bundled annotators are opt-in. Policy then reads annotations.<name>. So if a manifest uses an llm annotator, the verdict depends on a model. Failures deny (fail closed).

## 5. Model guardrail integrations that CAN affect a verdict
- ACS examples policy-engine/examples/from_agentshield/moderation/{llama-guard,azure-content-safety,openai-moderation}/: manifest annotator -> Rego denies if annotation unsafe. Demos use a stubbed dispatcher ("Deterministic ACS runtime demo"); live use needs a real dispatcher.
- Py/integrations/llamafirewall.py LlamaFirewallAdapter: modes incl. VOTE_MAJORITY, CHAIN_BOTH; returns FirewallResult. This is the only majority vote I found tied to detectors. Caller decides; not wired into the gateway (grep).
- docs/LIMITATIONS.md:45,138,152: Azure Content Safety / Llama Guard are a separate layer, out of scope.

## Verdict
Default path: deterministic (regex, lists, Rego/Cedar, hashes). Non-determinism enters only by opt-in: ACS llm/classifier/endpoint annotators, LlamaFirewall adapter. Embedding signal is advisory only. Not checked: upstream agent-control-spec crate, .NET/Go/TS SDKs.
