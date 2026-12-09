# Review notes (step 5)

## Changes
- Answer, s_ours "gap" paragraph and fig_map: no longer say "no deterministic guard reads meaning facts". Now: several guards read consent, through keywords, a fixed CONFIRM reply (Symbolic), the agent's own report (Agent-C, LedgerAgent), user-turn cues (NOMOS) or a separate LLM call outside the proof (LeanGuard). Reasons and complaints are mostly dropped, left to the agent, or given to one broad LLM call (Solver-aided). Source: guards/leanguard.md, nomos.md, ledgeragent.md, symbolic_guardrails.md, solver_aided.md.
- "Ours" claims: human hand-off already gone. All remaining ones match 00_our_method.md. "One checked answer per meaning fact" changed to "small yes/no questions" (26 facts share 12 questions).
- Tags corrected where a gap or our own reading was tagged "paper states": FORGE effort, Cedar accuracy, NOMOS/LeanGuard/Solver-aided hours and accuracy, Progent effort, CaMeL multi-turn, AgentSpec domains, RLVM gate method, LeanGuard "reasons not modeled".
- Facts corrected: FORGE and Symbolic run on tau^2-bench, not tau-bench. FORGE "under 1 ms", not "well under". Matchers come from FORGE's code, not the paper. Cedar confirmation-token detection is not described. AWS can call LLM Guardrails. LeanGuard theorem is checked at build time, not per call. Solver-aided constraints were drafted by an AWS tool, then tuned by hand. The check runs before each checked call, not each write. LedgerAgent gate only applies to approval-needing writes. NOMOS 34 predicates span three domains. NOMOS has public artifacts, not only rule files. FIDES utility drop comes from its checks. CaMeL user fatigue is a remark, not a result. PolicyGuard verifier is the agent's tier. PolicyGuide fires before each user turn is answered. AgentSpec ms is measured. RLVM code promise is in the paper. Soteria overlap is one setting. Soteria repair hint no longer credited to Agent-C.
- refs_g0: "ICML 2025" dropped because the venue was not read.
- Style: about 40 joined sentences split ("X, and Y" / ", which").
- All 25 cites have bibitems. All URLs appear in guards/, review.md or sources/.

## Open doubts
- NOMOS: how consent is set from user turns is not stated. "User-turn cues / keywords" is our reading.
- LeanGuard: model, prompt and "one call per write" are not stated.
- PolicyGuard dollar range is derived, not a number from the paper.
- Agent-C: an LLM-written spec matched the hand spec in one setting. Not added (entry says "in the main experiments").
