# 03 · Citation check of review.md

Date: 2026-12-08. Method: every number, ID, licence, venue, benchmark version and "code / no code" claim in `review.md` was traced to a guard note (or 00/01/02) by text search, and the note was checked for a URL in its "Sources read" (02 entries carry their URL inline). Plus 8 web spot-checks (below). Judgments (port effort, "best arm", "~1 day", "~1-2k LOC estimate") are opinions, not checked.

## Summary

| | count |
|---|---|
| Claims checked | ~200 (all table cells with facts, plus numbers in §1, §4-§9) |
| OK, read in context in the note | ~120 |
| OK, matched by string only (number found in the right note, sentence not read) | ~75 |
| Wrong, fixed in review.md | 1 (RLVM run count, 2 places) + 2 stale lines updated (header note, §9 conflict) |
| Wrong, fixed in guard notes | 4 lines in 3 files (our gains vs TGR quoted as vs no guard) |
| Unsourced | 0 |
| Spot-checks on the web | 8, all confirmed |

All 22 guard notes + `_check_2611_14581.md` have a "Sources read" list with fetched URLs. The ShieldAgent note also uses a local copy of the paper and our local fork (fine for that claim set).

## Fixes

| file · line | old | new | source |
|---|---|---|---|
| guards/leanguard.md §4 | "we are "not worse" or better than no guard (B2' +0.017, B3' +0.031, H +0.143)" | "our success is not below no guard (B2' +0.006, B3' +0.031, H +0.061 vs no guard; +0.016/+0.031/+0.142 vs TGR; 00 §5 table)" | 00 §5 table: success v4/TGR/none 0.673/0.657/0.667, 0.750/0.719/0.719, 0.622/0.480/0.561 |
| guards/leanguard.md §5 | "we gain 1.7-14.3 pts" | "we gain 0.6-6.1 pts vs no guard (00 §5 table)" | same |
| guards/reason_less_verify_more.md §5 | "our H result (+14.3 pp vs none)" | "our H result (+6.1 pp vs none, +14.2 pp vs TGR; 00 §5 table)" | same |
| guards/agent_c.md §4 | "cf. our H result (+0.143)" | "cf. our H result (+0.061 vs no guard, +0.142 vs TGR; 00 §5 table)" | same (third misquoting note named in review §9) |
| review.md §2 RLVM row | "+12.4 pp (gpt-4o-mini, 750 runs)" | "+12.4 pp (gpt-4o-mini, 250 runs; +12.3 on 750)" | guards/reason_less_verify_more.md Table 2: primary 250 runs +12.4, 15-seed 750 runs +12.3; src https://arxiv.org/html/2607.07405 |
| review.md §4.1 RLVM | "15-seed replication (750 runs/arm); +12.4 pp" | "15-seed replication (750 runs/arm, +12.3 pp); +12.4 pp primary (250 runs)" | same |
| review.md header | "Some guard notes quote the vs-TGR numbers …" | "… quoted … (fixed, see §9)" | the guard-note edits above |
| review.md §9 | "LeanGuard says … RLVM says …" (2 named of "3 notes") | adds Agent-C as the third, marks all 3 **fixed** | the three edits above |

Note: `agent_c.md` was outside the two files named for this fix; same error class, review §9 named it as the third note. Revert if unwanted.

Note: 00 §5 text itself says "+0.017 / +0.031 / +0.143"; those are vs TGR (table gives +0.016/+0.142 by subtraction; rounding). The paper must say which baseline each number is against.

## Checked and OK (highlights)

- arXiv IDs and venues in the §2 table: all match the notes' Paper lines.
- Licences: FORGE Apache-2.0, ToolGuard Apache-2.0, LeanGuard MIT (rc), Soteria Apache-2.0, Symbolic Apache-2.0, Progent MIT, CaMeL Apache-2.0, FIDES MIT, ABC AGPL-3.0, Cedar harness MIT, NOMOS artifacts CC BY-NC, RLVM paper CC BY 4.0; none for PolicyGuard, PolicyGuide, AgentSpec, GuardAgent, Agent-C (placeholder); no code for LedgerAgent, RLVM, Solver-aided, ActGov, TIOL.
- Benchmark versions: FORGE tag v1.0.1 = τ³; LeanGuard 672227c; NOMOS and 2611.14581 363133a; PolicyGuide c42db6c; Agent-C τ-bench v1 (retail 115 + airline 50); ToolGuard cites v1, ships τ² assets.
- Our numbers in review.md (header, §2 row, §7): match 00 §5 ($0.01-0.02/domain, 0.06-0.10×, 4-7 vs 10-21 calls, 40/66, 98 rules, 12 questions, 720 tests, harm 31.6→18.4).
- PolicyGuard ~$0.007-0.016/conv and "~10-30× ours": arithmetic holds ($0.35-0.80 / 50 tasks; vs our $0.0005-0.0007).
- Small roundings accepted: Soteria $0.32-0.38 (note $0.318-0.382), AgentSpec 71% (70.96%), Cedar 55-86% (55.7-85.7%), ShieldAgent 9.5-11 queries (9.5-11.2).

## Remaining [not read] / unverifiable claims (left tagged in review §9)

- **TIOL monitor:** everything beyond the abstract (pre-call blocking, norm authoring, grounding, version, numbers, cost). OpenReview blocked the fetch.
- **ShieldAgent:** ICML 2025 venue (search snippet only).
- **NOMOS:** "user confirmed" set by keywords is inferred ("likely"); NeurIPS page; Zenodo file contents.
- **LedgerAgent, Soteria:** τ² version not stated in the papers.
- **ToolGuard:** which benchmark produced the E2E numbers; whether `history.ask` was LLM-backed.
- **PolicyGuard:** whether user-sim cost is in the overhead; τ² vs v1 policy closeness.
- **CaMeL:** utility likely measured without policies enforced (inferred).
- **Agent-C:** abstract utility pooling not reproduced; arXiv HTML 404.
- Smaller items as listed in review §9 ("[not read] tags carried over"): RLVM HF page, Symbolic last ~29k chars, Soteria `llm_eval`, Cedar App. Table 3, FIDES tokens, GuardAgent task details, Progent port (README only), 01 near-misses.
- **Code status of Agent-C (placeholder repo) and LedgerAgent (no repo):** not re-verified today; recheck before the deadline, the arm ranking depends on it.
- **02 numbers** (SABER, ObligationGuard, IRMA, FinHarness, Write Once, NOD): abstract-level only, per 02's own header.
- **τ² → v1 rule mapping** for FORGE / ToolGuard / LeanGuard: "probably close" in every note; nobody diffed.

## Spot-checks (web, 2026-12-08)

| # | claim | URL | result |
|---|---|---|---|
| 1 | arXiv IDs: FORGE 2602.16708, ToolGuard 2507.16459, LeanGuard 2611.02332, PolicyGuard 2606.29225, LedgerAgent 2606.20529, Agent-C 2512.23738 | https://export.arxiv.org/api/query?id_list=2602.16708,2507.16459,2611.02332,2606.29225,2606.20529,2512.23738 | all 6 titles match (FORGE v4 "Formal Policy Enforcement for Agentic Systems"; Agent-C "Enforcing Temporal Constraints for LLM Agents") |
| 2 | FORGE licence Apache-2.0 | https://api.github.com/repos/sasy-labs/forge , https://api.github.com/repos/sasy-labs/sasy | Apache-2.0 both |
| 3 | ToolGuard licence Apache-2.0 | https://api.github.com/repos/IBM/tool_guard , https://api.github.com/repos/AgentToolkit/toolguard | Apache-2.0 both |
| 4 | LeanGuard licence MIT | https://api.github.com/repos/DebarghaG/LeanGuard | MIT (last push 2026-12-05) |
| 5 | PolicyGuard no licence | https://api.github.com/repos/erjui/PolicyGuard | license null |
| 6 | FORGE uses tag v1.0.1 | https://raw.githubusercontent.com/sasy-labs/forge/main/experiments/tau2-bench/PATCHES.md | "at tag **v1.0.1**" |
| 7 | v1.0.1 = τ³-bench | https://raw.githubusercontent.com/sierra-research/tau2-bench/v1.0.1/README.md | "τ³-bench is here!", 75+ task fixes |
| 8 | PolicyGuard cost ~$0.007-0.016/conv | https://arxiv.org/html/2606.29225 (App. O) | per-trial overhead vs Baseline $0.56 / $0.80 / $0.35 (airline, 50 tasks) → $0.007-0.016/conv. Confirmed. User-sim share not stated. |
