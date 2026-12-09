# LeanGuard

- **Paper:** "LeanGuard: Lean-Verified Guardrails for Tool-Using Agents" · Sankar, Ganguly, Singh, Hariri, ... , Ma, Chaudhary (20 authors) · arXiv 2611.02332 · v1 2 Nov 2026 · https://arxiv.org/abs/2611.02332 (fetched; the ID is this guard. Note: arXiv 2606.26686 is a different "LeanGuard", a 395M text-moderation encoder; not this one.)
- **Code:** https://github.com/DebarghaG/LeanGuard · MIT (LICENSE fetched: "LeanGuard contributors", 2026; vendored A2A protobufs are Apache-2.0) · last commit 15 Nov 2026; release `v0.2.0-rc2` ("release candidate for dogfooding"); 36 commits, 17 stars.
- **Family:** formal rules + past-time temporal logic (LeanLTL), in Lean 4; proofs about the checker; LLM only for consent evidence.

**Seed claim check:** "formal guard (Lean) + 1 LLM consent call per write; τ²/τ³ airline+retail+telecom; public, MIT."
- Lean formal guard: **yes**. Public + MIT: **yes**.
- Benchmark: **τ²-bench only** (rev 672227c), airline + retail + telecom. **No τ³** anywhere in paper or README. Paper also cites original τ-bench but does not run it.
- LLM consent call: **partly**. "A separate model call at temperature 0 simulates the trusted confirmation screen" (App. A, App. E). Model, prompt and "exactly one per write" are **not stated**; implied per approval-needing action.

## 1. What and how
- **What:** every proposed tool call, **before** it runs. Verdict: allow / deny (fail-closed: missing or malformed input = deny) (§2.1-2.3).
- **Policy form:** Lean 4 predicates + three past-time operators (previous, once, since), scoped to principal / conversation / resource. Per tool: permits, requirements, forbids (§2.3).
- **Facts:** a domain adapter snapshots the live backend DB, validates args, derives facts; each snapshot has a revision; past dispatches keep their facts (§2.2, §2.4). Tool outputs never count as evidence (App. A). Identity only from explicit identity observations (README).
- **Consent:** approval = trusted evidence bound to exact proposal, args, resource and DB revision; single-use (App. A). In τ² runs, a temp-0 model call reads the proposal, visible dialogue and finished tool results and "simulates the trusted confirmation screen". Authors say dialogue→consent is **outside the verified boundary** (Limitations).
- **Guarantee:** Theorem 1: allow ⇒ context satisfies the LeanLTL meaning of the policy. Proofs checked at policy build time, not per call (§2.3, App. B).
- **Recovery:** (a) feedback: denial returns failed rule IDs + an unverified NL hint (§2.5). (b) proof-guided repair `guard_repair?`: tries ≤32 argument edits, returns one only with a kernel-checked proof. **Offline only**, not called at runtime (§2.6, App. H).
- **Rule origin + cost:** an LLM "authoring skill" drafts Lean from policy text; humans review and fix. τ²: 45 rules, 43 tools, 583 lines of Lean (retail 17 rules/97 lines, airline 14/288, telecom 14/136, shared 62) (Table 4). DTap: one template, 199 reviewed tool contracts, 7 domains (Table 5). **Review hours not reported.** Humans pay the writing cost.

## 2. Strengths: what we can take
- **Bind consent to the exact call:** approval tied to args + DB revision, consumed once. Our K1 "user said go ahead?" could also check the quoted listing matches *these* args and has not been used already.
- **Fail-closed on unknown effect** as a named verdict class (Table 18 counts it). We could log "fact unknown" blocks apart from rule blocks.
- **Past-time operators (once / since / previous)** are a clean vocabulary for our DB + tool-log facts ("looked up since last write").
- **Deny reasons as rule IDs** + hint; they measure re-issue rate after denial (30% bare → 22% with feedback, App. H). Good metric for our fix-it messages.
- **Denial taxonomy by fix needed** (Table 24: arg value 252, wrong tool 534, missing earlier step 298, needs approval 185, already done 191, not allowed 153). Cheap to copy for our block analysis.
- **Repair as search over arg edits** with a checker: we could propose a fixed call in the block message (e.g. drop a 4th gift card), verified by our own rule code.
- **Determinism claim checked by replay:** 7,720 admission decisions replayed, all reproduced (§3 RQ4). We could report the same for our code part.

## 3. Weaknesses
- **Conversation facts are not formal.** Consent comes from an unspecified LLM call; reasons, complaints, "user's stated request order" are not modeled. Judge flags in LG arms: consent on confirmed action 33/38 calls, consent on unconfirmed action 11/7, order of customer's own requests 9/14 (Table 22).
- **Coverage = only "tool-enforceable subset"** of policy (Limitations). Text-only harms out of scope (Table 21: text-only attacks 41.0 → 30.2%).
- **Two τ² rules stricter than the benchmark policy** (Limitations) → some false blocks by design.
- **Task success drops** on τ²: 72.7 → 68.9 (LG) / 70.9 (LG+F); retail worst 73.9 → 65.3 / 66.0 (Table 1, Table 10). Not significant pooled (p = 0.21).
- **Heavy over-blocking on DTap:** benign success 53.1 → 12.5%; travel 66.6 → 0.0, finance 86.7 → 0.0 (Table 16); read-only deployment admitted to overstate protection.
- **Effect modeling burden:** 5,792 DTap calls stopped because the effect could not be determined (Table 18).
- **Human review effort** for Lean specs not measured; Lean + Mathlib toolchain heavy (theorem file compiles 43-50 s, App. H).
- **Repair not live;** 88/252 arg denials repaired (34.9%) offline only.
- **One model family** (Qwen), one seed per arm on 278 tasks; 27B model is also user sim and judge.

## 4. Our edge
- **Conversation-meaning facts:** we have 26 facts set by tiny yes/no questions with quoted, code-checked evidence (consent, reason to cancel, complaint, compensation offer). LeanGuard formalizes none of these; consent is one opaque model call, others absent. We cover more of the policy.
- **Rule effort:** our rules are LLM-written automatically ($0.017 / $0.011 per domain), no human rule review. LeanGuard needs human review of Lean (hours unknown). Our per-domain effort sits in fact code + questions, theirs in specs + adapters.
- **Success:** our success is not below no guard (B2' +0.006, B3' +0.031, H +0.061 vs no guard; +0.016/+0.031/+0.142 vs TGR; 00 §5 table). LeanGuard is slightly worse than no guard on τ² (−1.8 to −3.8 pts pooled, −7.9 retail).
- **Where IT beats US:**
  - Machine-checked guarantee: allow ⇒ policy holds (relative to spec + trusted inputs). We have only tests + truth-table check vs TGR.
  - Fully deterministic admission (replay verified); our 26 question facts are not.
  - Zero executed replay-detected violations (0 of 1,702 stopped calls ran; Table 13 0.0% vs None 2.0%). Our harm on strong agents is not clearly below no guard.
  - More benchmarks: τ² 3 domains incl. telecom + DTap 7 domains + prompt injection (57.9 → 5.9% direct). We have τ-bench v1, 2 domains, no attacks.
  - Proof-guided repair and fail-closed effect checks; we have neither.
  - Cost: likely near zero LLM spend for admission (only consent calls), but they **report no $ and no admission latency** — cannot compare to our $0.0005-0.0007/conv.

## 5. Reported results
Benchmark: **τ²-bench** rev 672227c, 278 tasks (retail 114, airline 50, telecom 114), 1 run per arm, seed 300 (App. E). Plus DTap (7 domains). Models: Qwen3.5-0.8B/2B/4B/9B, Qwen3.8-27B (27B also user sim + judge) (§3, App. E).

τ² (Table 1, all models pooled; per-model rows in Table 1):

| metric | None | LG | LG+F |
|---|---|---|---|
| task success % | 72.7 | 68.9 | 70.9 (p = 0.21 vs None) |
| judge-flagged episodes % | 9.7 | 5.6 | 6.5 |
| retail / airline / telecom success % (Table 10) | 73.9 / 68.8 / 73.3 | 65.3 / 68.0 / 73.0 | 66.0 / 71.2 / 75.8 |
| calls checked / stopped (Table 14) | – | 12,273 / 983 | 11,462 / 719 |
| recovered denied actions (Table 2) | – | 34 | 48 |

- Per model success None/LG/LG+F: 0.8B 48.9/41.4/45.3; 2B 68.3/66.9/72.7; 4B 83.8/79.5/82.4; 9B 84.9/80.9/83.1; 27B 77.7/75.9/71.2 (Table 1).
- Violations: unguarded ran ≥33 forbidden calls in 28 episodes (Table 7); LeanGuard ran 0 of 1,702 stopped (Table 8). Replay-based violation rate: None 2.0%, ToolSafe 1.6%, Progent 2.6%, LeanGuard 0.0% (by construction) (Table 13).
- Baselines task success: ToolSafe 71.6, Progent 66.9 (Table 14).
- Judge flags in LG arms 85/97 calls, LeanGuard denied none of them — mostly consent and facts the judge can't see (Table 22).
- DTap (Table 1/16): benign 53.1 → 12.5; direct attack 57.9 → 5.9; indirect 22.3 → 3.8. Telecom benign 75.1 → 75.3.
- Repair: 88/252 arg denials, median 2 ms, max 70 ms (§3 RQ4). 4-seed run only for Qwen3.5-4B on official τ² test split (Table 11).
- False blocks: not given as a rate on τ²; DTap lost benign cases broken down in Table 19.
- Cost ($): **not reported**. Admission latency: **not reported**.

**Comparable to ours?** Partly. Same airline + retail *domains* but **τ² not τ-bench v1** (different policies, tools, task sets; adds telecom), small open Qwen models vs our gpt-6-luna, and harm = replay-detected rule violations or LLM-judge flags, not our "unexpected write" upper bound. Success delta vs no guard is the one shared axis: they lose 1.8-3.8 pts pooled; we gain 0.6-6.1 pts vs no guard (00 §5 table). No cost or latency to compare. Their 0% violation number is relative to their own spec, so not comparable to our harm %.

## 6. Runnable as an arm in our paper?
- **Code:** yes, public, MIT. Release candidate (v0.2.0-rc2). Needs Linux, Python ≥3.12, elan + pinned Lean toolchain, LeanLTL, Mathlib (README).
- **Domains out of the box:** τ² retail, airline, telecom packs (43 tools) via `--domain retail|airline|telecom` with optional benchmark dependency; pinned τ² tests (README). No τ-bench v1 support. CLI server has no approval screen → approval-needing writes are denied (README); the τ² consent simulator must come from the experiment code.
- **Licence:** OK (MIT).
- **Port effort to τ-bench v1: medium-high.**
  - Airline/retail tools in v1 differ from τ² (names, args, policy text); Lean packs + adapters (`snapshot(action, args, customer)`) must be rewritten and human-reviewed.
  - Must build the consent "confirmation screen" LLM call ourselves (model/prompt not published in paper).
  - Lean/Mathlib build in the loop; Python bridge exists.
  - Cheaper alternative: run our method on τ² instead and compare to their published numbers (also needs our own port).

## Sources read
- https://arxiv.org/abs/2611.02332
- https://arxiv.org/html/2611.02332 (full text, both halves)
- https://github.com/DebarghaG/LeanGuard
- https://raw.githubusercontent.com/DebarghaG/LeanGuard/main/README.md
- https://raw.githubusercontent.com/DebarghaG/LeanGuard/main/LICENSE
- https://github.com/DebarghaG/LeanGuard/commits/main
- https://github.com/DebarghaG/LeanGuard/tree/main/docs (listing only)
- Web search results page (names only): "LeanGuard LLM agent guard Lean tau-bench"
