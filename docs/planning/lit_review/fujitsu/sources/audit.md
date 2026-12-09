# Audit: does the lit review answer Fujitsu's ask?

**Answer: partly.** The research core is there. A document Fujitsu can read is not. `review.md` compares guards with ours and lists our weak points. `next_time.md` says an outward-facing review is still needed.

## Count (22 guard notes; my classification, from review.md and the notes' source lists)

**14 built a deterministic check.** Rule: no LLM answers a question that the check tests.
- Business or agent policy (10): FORGE, NOMOS, ToolGuard, RLVM, Symbolic Guardrails, LedgerAgent, Agent-C, Soteria, Cedar autoformalization, AgentSpec.
- Security (4): Progent, ActGov, CaMeL, FIDES.

**5 are hybrids** (an LLM sets facts, logic or contracts decide): LeanGuard, Solver-aided, TIOL, ShieldAgent, ABC.
**3 are LLM guards:** PolicyGuard, PolicyGuide, GuardAgent.
**Position papers:** none among the 22.

Other counts:
- **11** if the guard system may not call an LLM anywhere at run time (drops Soteria, CaMeL, FIDES). Progent also counts only with hand-written policies.
- **19** if logic fed by LLM facts counts.
- `review.md` §4.1 and §4.4 list 16. It also files LeanGuard and ABC as deterministic.

**14 may be low.** `01` was capped at 6 new entries. Its near misses include deterministic enforcers cut for benchmark fit or size: Open Agent Passport, an MCP policy enforcement paper, Conseca, VIGIL.

Caveats on the 14:
- Some trust the guarded agent for a fact: LedgerAgent, Agent-C, Symbolic Guardrails.
- NOMOS confirmation logic is inferred. ToolGuard's paper claims history checks that the released code lacks.
- Cedar was only replayed offline. AgentSpec has no τ-bench run.
- Public code is uneven. NOMOS is closed. RLVM, LedgerAgent, ActGov have none. Agent-C is a placeholder.
- None was run by us.

## Open, unverified, shallow
- **TIOL:** abstract only.
- **`02_other_methods.md`:** all entries abstract only. Some look like deterministic gates (AgentLTL, MENTOR). They are not in the 22.
- **`01` near misses:** none has a guard note. Conseca, TRAC, Pro2Guard, 2610.09793 and hobby repos were not fetched.
- **Partial reads:** Symbolic Guardrails (last ~29k chars), ABC (one cost subsection), Cedar (appendix table), ToolGuard follow-up 2603.29665 (abstract).
- **`03` check:** about 75 of 200 claims matched by string only.
- **Other:** paper conflicts in review §9. Agent-C and LedgerAgent code status needs a recheck. Nobody diffed τ² rules against v1.

## Recency
- Search date: 2026-12-08, yesterday. One pass; git has no earlier history for the folder. Git commits: 2026-12-09 14:04-14:05.
- Newest paper: Soteria, arXiv 2611.17880, v1 13 Nov 2026. Newest source of any kind: its repo, commit 2026-12-08.
- No paper after mid-November appears. Whether late Nov / early Dec was searched is not known.

## Search angles not covered
Judged from the 12 queries in `01`. `02` lists no queries.
- The word **"governance"** is in none of them. This is Fujitsu's term.
- No date-filtered sweep of recent arXiv.
- No venue sweep (OpenReview, security and software engineering conferences).
- No citation chasing recorded.
- No query on commercial governance products, standards or whitepapers. NeMo Guardrails is named as a baseline but has no note.
- No query targeted finance, health, enterprise workflow, coding/DevOps, computer-use or multi-agent. Some such papers appear by chance.
- No query on RBAC/ABAC, regulatory compliance, or deontic/business-process logic.
- No query on per-call violation-detection benchmarks (task (a) in `next_time.md`).
- No query on Fujitsu's own work.

## Suggested next step
Run a short gap search on the angles above. Then write an outward version: the 14 implementers first, hybrids second, no internal weak points.
