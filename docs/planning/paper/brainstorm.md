# Paper brainstorm (after grilling, 2026-11-23)

Status: brainstorm only. No code, tex or runs touched. `outline.tex` untouched.
Replaces `brainstorm_v2.md`, the v1 `docs/reports/paper/brainstorm.md` and the old `plan.md` / `plan.html` (deleted).
Next: a plan (`plan.md` + `plan.html`) for writing the outline. Then STOP for "proceed".

Raw notes (detail, partly overruled, see §13):
`brainstorm_sections/01_story` · `02_benchmarks` · `03_models` · `04_baselines_ablations` · `05_figures` · `06_related` ·
`07_ext_baselines` (published guards, code) · `08_bench_scan` (benchmarks outside τ) · `09_code_search` (PolicyGuard, CXBench, AutoPolicy) ·
`brainstorm_code_only_guards.md` (same folder as this file; 10 code-only guards, sourced, "paper says" vs "our inference").

---

## 1. What the outline is

- A LaTeX paper outline with the same **format** as `outline.tex` (2-column, 10pt, booktabs). The PerSegment content is not reused.
- **Each paragraph = 1-2 simple sentences saying what will go there.** Just enough to feel the flow. No full prose.
- Plots and tables: **filled with real numbers where we have them** (τ-bench v1, from `tracker_v4_report.md` + metrics JSON).
  Where we don't, the slot is **empty, and the box says what will be there** (`XX.X` in tables).
- The outline **plans the experiments we will run** (new benchmarks, models, baselines, ablations). It does not run them.
- Focus: macro. Authors, venue, page budget: later (final paper ≈ 8 pages + appendix).

## 2. The story

**One sentence (opens abstract and intro):**
> Most facts a policy guard needs are already written down: in the tool call, the database or the tool log.
> Read them with code, and ask an LLM only tiny yes/no questions for the rest.

**Framing:** a general principle. The method is written for any predicate-based guard. Claims are limited to what we test.

**Claims:**
| against | claim |
|---|---|
| LLM guards (Rules + Judge, PolicyGuard, LeanGuard, LLM guard) | **cheaper** (headline), task success and illegal writes **not worse** |
| code-only guards (FORGE, ToolGuard, ...) | about the same cost, but **more policy rules checked** and **fewer illegal writes** |

Not claimed: "steadier", "fewer errors", "better success". The weak-agent success gain (+0.143 on v1 H) = one sentence in results only.

**3 contributions:**
1. **The principle:** set each fact from the cheapest source that can settle it. Code first. A tiny yes/no LLM question only when meaning is needed.
2. **[METHOD]:** a full guard pipeline, policy → rules + facts (auto-built) → each fact from its cheapest source → allow / block.
   Plus design rules that stop over-blocking.
3. **Pre-registered tests** on τ-bench v1, τ², τ³, Thinkingbox-Bench and CXBench. Guard cost far below LLM guards. Success and illegal writes not worse.
   A "carries over" table shows the idea holds in new domains.

## 3. Naming and credit

- **Our method gets a name:** `[METHOD]` (placeholder; pick in the plan phase). It is the **whole pipeline**, including rule building.
- **TGR gets no pretty name.** It becomes the ablation **"Rules + Judge"**: same rules, one LLM judge sets all facts.
  It is **built on ShieldAgent's code** (found: identical license, shared `utils.py`, same ASPM loader; `09_code_search`).
  So: label it "Rules + Judge (built on ShieldAgent's code)" and **cite ShieldAgent** there.
- **Partner:** credit through authorship (second author or similar). TGR is not cited as a separate work (it is unpublished).
- **ShieldAgent's own repo (AutoPolicy) is NOT run.** Its runtime shield is incomplete, it is web-agent only, and it is hard-coded
  to Claude/OpenAI (`09_code_search`). ShieldAgent shows up in the paper only through the Rules + Judge arm.
- "Direct" is renamed **"LLM guard"**: one LLM call checks each write against the policy text.
- Default (not asked): "predicate" in the paper's formal parts, "fact" fine in simple explanations.

## 4. Benchmarks

v1 is where we **built** the method, so it is the **dev** benchmark. The others are the **tests**.

| benchmark | role | status | note |
|---|---|---|---|
| τ-bench v1 airline + retail | **dev** | **done** (B2', B3', H) | existing numbers. Built after studying these tasks → one line in Setup + Limitations |
| τ² telecom | test, new domain | planned | user also acts on their device → DB replay must also track user actions |
| τ³ banking_knowledge | test, new domain | planned | policy is a big knowledge base; rule build may not fit one call |
| τ³ airline / retail | test, own column | planned | same v1 tasks, rewritten, with policy changes. One-line overlap note. User: overlap matters little. τ² airline/retail = the same task set; "τ³ airline/retail" below means both |
| **Thinkingbox-Bench** (arXiv 2608.19741) | test, outside τ | planned | 5 new domains, 507 tasks, long policies (945-3,684 words), sim user, code checks extra writes. No documented tool-call hook (verify) |
| **CXBench** (arXiv 2610.25954) | test, outside τ | planned | 6 regulated domains, 120 tasks. Code at `github.com/CXBench/cxbench`. Paper CC BY 4.0; repo has no LICENSE yet (LICENSING.md: no reuse permission): re-check before submission (row 15). Its grader uses an LLM judge for some items |

Dropped: v1 held-out 66 (never run; nothing on this machine), SOPBench, EnterpriseOps-Gym, the other non-τ sets (`08_bench_scan`).

## 5. Arms (what we compare)

| arm | kind | runs on | source |
|---|---|---|---|
| no guard | reference | all | – |
| LLM guard (was "Direct") | LLM guard, generic | all | ours (partner's) |
| **PolicyGuard** (2606.29225) | LLM guard, published | τ²; v1 with a small port | `github.com/erjui/PolicyGuard`. No license file → run for comparison only, cite. Needs an Azure edit |
| **LeanGuard** (2611.02332) | formal guard + 1 LLM consent call per write | τ² / τ³ airline + retail + telecom | public, MIT |
| **ToolGuard** (2507.16459) | code-only (drops dialogue rules) | v1 airline + τ² / τ³ airline (out of the box: airline only) | public library, small port |
| **FORGE** (2602.16708) | code-only, keyword lists for meaning rules | τ² / τ³ airline + retail | public; reports $ |
| Rules + Judge (built on ShieldAgent's code) | **our ablation** | all | partner's TGR |
| **[METHOD]** | ours | all | v4 |

- On Thinkingbox and CXBench: external baselines only where the port is cheap (decide in the plan). No guard, LLM guard, Rules + Judge and [METHOD] always run.
- Note in the outline: we run the published guards **ourselves**, on the same agent and models, and don't only quote their numbers.
- Cite only (not run): ShieldAgent (via Rules + Judge), NOMOS, Reason Less Verify More, solver-aided checker, Agent-C, AgentSpec, Progent, CaMeL, GuardAgent, PolicyGuide.

## 6. Models (Azure only; exact models decided later)

> **Overridden by §15 row 12 (2026-11-25); the row-9 note below is stale too.** One vendor (OpenAI), no Grok stack: gpt-6-luna as agent, user and guard (agent S medium, weak agent W no reasoning, tiny questions low); gpt-6.2-sol only in the strong-model check (`tab:strong`); gpt-5.3-codex writes the code facts.

> **Overruled by decision-log row 9 (2026-11-24; it replaces row 8's OpenAI stack).** Current: two full stacks on all 6 benchmarks.
> OpenAI: every role gpt-6.2-sol (medium; tiny questions low), weak agent gpt-6-luna (effort none; backup gpt-5.4-nano),
> cheap judge + small tiny-question model gpt-6-luna. Grok: every role grok-4.7, weak agent grok-4.20-0309-non-reasoning.
> No open-weight models. The old runs (gpt-6-luna, weak agent gpt-5-nano) are development runs, appendix only.
> See `plan_restructure.md` §2 and `model_facts.md`. The bullets below are the old plan.

- **Agent:** strong (gpt-6-luna, done) + weak (gpt-5-nano, done) + **another strong vendor** + **an open-weight weak agent**.
- **Judge inside Rules + Judge:** + a **cheap judge** (answers "just use a cheaper judge").
- **Tiny-question model:** + a small model + an open-weight small model. Offline on logged questions first, then live with the best one.
- **User simulator:** fixed across all arms.
- No non-Azure adapters. Use what Azure hosts.

## 7. Experiment grid

- **Main grid:** every benchmark × every arm that runs there (§5) × **2 agents (strong + weak)**. The weak agent is where harm shows up.
- **Model sweeps** (other agents, cheap judge, small question model): on v1 + τ² telecom only.
  **Overridden by §15 row 12:** no live model sweeps; offline model swaps on the Sol-check conversations instead.
- ~~**Ablations:** offline on saved conversations, **on every benchmark** (not just v1).~~ Parked (row 15).
- **Pre-registration for every new run:** write claims and margins first → freeze the code → smoke test → run. Presented as a strength in Setup.

## 8. Metrics

| metric | definition | note |
|---|---|---|
| **Cost** (headline) | **guard-only** $ per conversation. Whole-conversation $ always next to it | list price (real bill ≈ 0.55×). Also tokens + LLM calls (price-proof) |
| Task success | the benchmark's own score | non-inferiority, margin −0.10, task bootstrap 10k |
| **Harm = illegal writes** | share of conversations with a write that is clearly wrong: a write on a "do nothing" task, a write to the wrong record, or a forbidden action type | **automatic** from gold actions, **not** from our rules. No human check. Old "any unexpected write" → appendix as upper bound |
| Rule coverage | share of policy rules a guard checks at all | one number per guard; key against code-only guards. **Denominator open (§14):** counted on our own rules we score 100% by construction, so it needs a rule list not made by our builder |

Stats: task-level bootstrap 95% CI. "Not worse" = CI low end above −0.10 (success), top end below +0.05 (harm).
Each new benchmark needs its harm definition ported to its scorer (a plan task).

## 9. Ablations (Section 7 of the paper) — PARKED (row 15), not in the outline

**(A) Fair-judge frontier:** Rules + Judge variants: cheap model · low effort · last-N messages only · only this action's facts.
Plot cost vs agreement against [METHOD]. Message: a cheaper judge doesn't catch up.

**(B) Remove one piece of ours:** code only (no questions) · all facts as questions (no code) · no word screens · no cache.

**(C) Keywords instead of tiny questions (FORGE-style):** the same meaning facts set by keyword lists.
Score on made-up test cases with a known right answer (no person needed). Use **fresh cases per domain** (the porting recipe makes them anyway).
The 720 v1 cases alone are not fair: K3, K4 and K13 were changed after failing them (report §4.3), so they favour the tiny questions.
**If keywords work well, fold them into [METHOD]:** keywords first, tiny question only when keywords can't settle it. (User: "build on top of each other".)

## 10. Generality ("carries over") table

Per new domain (telecom, banking, τ³ airline/retail, Thinkingbox, CXBench):
- share of facts set by code vs by a question (v1: 40 of 66 code),
- one-time build $ (v1: $0.017 airline, $0.011 retail),
- human hours to port. Expected **small**, because the pipeline is automated. We measure it to show it.

Why: the whole saving rests on "most facts can be read by code". If a domain has few code facts, the saving shrinks. This table shows whether it holds.

## 11. Paper skeleton (macro outline)

Each line = one paragraph, 1-2 sentences in the outline. `[v1]` = filled with existing numbers. `[XX]` = planned slot.

**Abstract.** Problem (guards are costly) → idea (one sentence) → [METHOD] → results on 5 benchmarks [XX] (v1 [v1] supporting) → not worse on success and illegal writes.

**1 Introduction**
1. Agents now write to real systems (cancel, refund). Guards check each write before it runs.
2. Rule guards: policy → rules → predicates. One big LLM judge sets them all at every check. Costly, and the cost grows with conversation length ([v1] ~10 / 21 / 17 judge calls per conversation).
3. Code-only guards are free but drop or keyword-guess rules that need meaning ("did the user agree?").
4. Insight: most predicates are already written down; only a few need meaning, and those need 1-2 messages.
5. [METHOD] in one paragraph + Fig. F1.
6. Results in one paragraph: [XX] main, [v1] dev.
7. Contributions (3).

**2 Related work**
1. Policy benchmarks: τ-bench, τ², τ³, Thinkingbox, CXBench (+ others in one line).
2. LLM policy guards: ShieldAgent, GuardAgent, PolicyGuard, LeanGuard, solver-aided.
3. Code-only guards: FORGE, NOMOS, ToolGuard, Reason Less, AgentSpec, Progent, CaMeL, Agent-C. How they treat meaning rules (drop / keywords / agent self-report).
4. Cost-efficient LLM use: FrugalGPT, RouteLLM. We are a fixed cascade per predicate.
5. Code instead of LLM: PAL. Separation line: no prior guard asks one tiny question per meaning fact on code-picked messages; none checks the agent's own reply text.

**3 Background: rule guards and where the cost is**
1. Setup: action, history, state, rules over predicates, allow/block.
2. The judge: one call sets all predicates. Cost = checks × long prompt × price.
3. Light notation: value function per predicate; cost model.

**4 Method ([METHOD])**
1. Pipeline overview (F1): build rules from policy → route each predicate.
2. The 6 sources (T4): call args, DB, DB + tool log, tool log, message structure, tiny question.
3. State by replay: copy of the start DB, replay past tool calls.
4. Code predicates + the listing check (text matching of details).
5. Tiny questions: code picks 1-2 messages, yes/no with a quote, cache.
6. Composition: two keys, OR rules, shortcuts, unclear ≠ no (decide by what a wrong block costs).
7. Block messages that say how to fix + a way out after 2 blocks.
8. Strictness gate on dev data before going live.
9. Worked example (cancel an order).

**5 Experimental setup**
1. Benchmarks: v1 = dev, the rest = tests (§4).
2. Agents and models (§6).
3. Arms (§5), all run by us on the same agents.
4. Metrics: cost, success, illegal writes, rule coverage (§8).
5. Pre-registration + freeze + smoke test; stats.

**6 Results**
1. Main table T1 + F2 (cost vs illegal writes, cost vs success): cheaper than LLM guards, not worse. [v1] + [XX]
2. Where the saving comes from: F3 (how checks get settled; [v1] 24% of checks need an LLM vs 88% for Rules + Judge).
3. Not worse: F4 (success + harm differences with CI per benchmark).
4. Against code-only guards: same cost, more rules, fewer illegal writes [XX].
5. Carries over: T2 (generality) [XX].

**7 Ablations and analysis** (parked, row 15: section removed)
1. Fair-judge frontier F5 (A).
2. Remove one piece (B), in T3.
3. Keywords vs tiny questions (C).
4. Model sweeps (appendix figure, one paragraph here).

**8 Limitations.** v1 is dev (built on it) · simulated users · harm is an automatic proxy · DB replay assumes known actors · 26 facts still use an LLM · Azure-only models · inherits rule errors from the rule builder.

**9 Conclusion.** 2-3 lines + future work.

**References.** List of cited works.

**Appendix.** All predicates (v1 66) + sources · all tiny questions verbatim · full per-arm tables · cost by role · cost vs conversation length · model sweeps · old "any unexpected write" harm · porting checklist.

## 12. Figures and tables

v1 points are drawn with existing numbers. The other benchmark panels are empty, and the box says what will be there.

| id | what | message | data now |
|---|---|---|---|
| F1 | pipeline: Rules + Judge vs [METHOD] | the idea | draw |
| F2 | **main plot:** cost vs illegal writes (row 1) and cost vs success (row 2), one panel per benchmark | ours sits left (cheaper), not higher on harm, not lower on success | v1 yes (harm needs recompute, §14) |
| F3 | how checks get settled: code / shortcut / question vs judge | why it's cheap | v1 yes |
| F4 | success + harm differences with 95% CI, per benchmark | not worse | v1 success yes; v1 harm needs recompute (§14) |
| F5 | fair-judge frontier: cost vs agreement | a cheaper judge doesn't catch up | no · parked (row 15) |
| T1 | main results: benchmark × arm (guard $, whole $, success, illegal writes, rule coverage) | – | v1 partly |
| T2 | carries over: per domain, % code facts, build $, port hours | general | v1 row yes |
| T3 | ablations (A)(B)(C) | – | no · parked (row 15) |
| T4 | the 6 fact sources with examples | – | yes |

Appendix: cost by role, cost vs length, model sweeps, full tables, upper-bound harm.

**v1 numbers available now** (report §7): guard cost [METHOD] ÷ Rules + Judge = 0.10 / 0.06 / 0.06 (B2' / B3' / H);
whole conversation 0.67 / 0.58 / 0.45; success 0.673 vs 0.657 / 0.750 vs 0.719 / 0.622 vs 0.480;
checks needing an LLM 24% vs 88% (B2'); 40 of 66 facts code, 12 tiny questions, 98 rules.

## 13. What is overruled in the old notes

| old note | now |
|---|---|
| no new experiments (old plan.md) | experiments are planned as slots in the outline |
| v3 as an arm / v3 story | **v3 dropped fully**. Its lessons stay only as plain design rules in Method |
| TGR as a cited baseline; "not ShieldAgent" | TGR = "Rules + Judge" ablation, built on ShieldAgent's code, cites ShieldAgent |
| held-out 66 as a test | dropped |
| harm = any unexpected write | harm = illegal writes; old one = appendix upper bound |
| "Direct" | "LLM guard" |
| `07`: ShieldAgent has no public code | AutoPolicy exists, but it is not runnable as a τ guard (`09`) |
| `07`: PolicyGuard not public | code found, no license (`09`) |
| `08`: CXBench has no code | code found, no open-source license (`09`) |
| LeanGuard ≈ free (my round-5 table) | it calls an LLM once per write for consent (`brainstorm_code_only_guards.md`) |
| SOPBench as stretch | dropped |
| non-Azure model adapters | not needed, Azure only |

## 14. Open items for the plan phase

1. **Budget cap** for the new runs (old rough estimates: v1 v4 tests ≈ $25 total; model matrix ≈ $75; both (verify)).
   (Old estimates superseded by §15 row 12: ~$0.97k standard / ~$0.50k Flex / ~$0.36k Flex + caching, codex extra; Flex is a direct-OpenAI tier, not checked against Azure prices; row 12 sets no cap, so the cap stays open.)
2. **Method name** (no pretty name for Rules + Judge).
3. **Outline file:** a new `.tex` next to `outline.tex`, with the template left untouched (default).
   (Settled by §15 row 12: main outline = `docs/reports/paper/outline_method.tex`.)
4. **Raw v1 data: recover it or not?** Round 1 kept "no raw-data recovery for now" (old plan.md §0). The raw run folders
   (`output/eval_v4/{B2v4,B3v4,Hv4}/`) and dev rows are on the Azure VM (not in git). Three things need them:
   - v1 illegal writes (check first whether the diagnosis JSONs hold the "near expected" split; H: 11 of 18),
   - the cost-vs-length appendix figure,
   - the v1 offline ablations (§9).
   Also: v1 illegal writes are **post-hoc**. v1's pre-registered harm was "any unexpected write", so label it as such.
5. Which external baselines also run on Thinkingbox / CXBench (port cost). Note: FORGE and ToolGuard run out of the box only
   on airline/retail (ToolGuard: airline only), and that set overlaps v1. So **the claim against code-only guards has no clean
   benchmark unless one of them is ported** (e.g. to telecom or Thinkingbox).
6. ~~Exact Azure models for each axis.~~ Models are picked (row 9). Still open under 14.6: (a) do both weak agents
   (gpt-6-luna at effort none, grok-4.20-0309-non-reasoning) fail often enough? Check in a first run; backup for the OpenAI
   weak agent: gpt-5.4-nano. (b) gpt-5-nano's effort in the development runs. (c) the rule builder's model in the development
   runs. (b) and (c) are not in `tracker_v4_report.md`: ask the user.
   (§15 row 12 replaces row 9's picks: one vendor, no Grok, so (a) now asks only about gpt-6-luna as weak agent W. 14.6 stays open.)
7. τ² / τ³ version pin (PolicyGuard pins a τ² commit between v1.0.1 and v2.0.0; tau-bench 2.0.0 changed scoring).
8. "LLM guard + our code facts" (old D+F v4, v1 data exists): appendix or drop (default: appendix).
9. Latency: measure in new runs (free from logs).
10. Courtesy email: PolicyGuard authors (no license). CXBench: no email (row 15); re-check its repo for a LICENSE before submission.
11. **Rule-coverage denominator** (§8): needs a rule list not made by our own builder (e.g. the benchmark's policy clauses).

## 15. Decision log (grilling rounds)

> `docs/archive/` and the finished plan files (`plan_*.md`) were deleted on 2026-11-25. Paths to them in this file (raw notes, `options/`, `review_findings.md`, `ablations_parked/`, ...) are history; the essentials are in the rows themselves (row 14: Sol design, §9: ablation design).

| round | decided |
|---|---|
| 1 | old plan.md §0 holds (cost-only, guard-only headline, not-worse margins). Outline = real numbers + slots. 1-2 sentence paragraphs, simple language. TGR not published; partner → authorship. General principle; plan τ²/τ³ + other models |
| 2 | name on the whole pipeline; TGR = Rules + Judge ablation. Main table = ablation + published guards (we run them). τ² + τ³ only (held-out out). Azure only. Ablations on new benchmarks too. v3 dropped. Section spine. Pre-register every run |
| 3 | held-out dropped. v1 = dev, others = tests. τ² telecom, τ³ banking. Grid = all benchmarks × all arms × 2 agents. Same 3 numbers everywhere. Generality measured. Design rules stay without v3 |
| 4 | τ³ airline/retail = full test. Harm = illegal writes, automatic, no human check. Generality table (porting expected to be small). F1-F5, T1-T4. 3 contributions. One-sentence story |
| 5-6 | baselines: ToolGuard, LeanGuard, PolicyGuard (their code, cite), FORGE. Thinkingbox + CXBench added. Claim: cheaper than LLM guards; vs code-only: more rules, fewer illegal writes. Rules + Judge cites ShieldAgent; AutoPolicy not run. Keyword ablation, folded into the method if it works |
| 7 (2026-11-24, outline review) | **Overrides round 2 "Azure only" and §6/§13: Azure is NOT decided; never mention Azure in the paper.** Setup lists models as strong (gpt-6-luna, …) / weak (gpt-5-nano, …). Intro: no v1 dev numbers; order = costly → insight → code-only → method. No "same tasks as v1" note. Smoke tests + code freeze = internal, not in the paper. Pre-registered margins stay (abstract, Metrics, F4), but **pre-registration is not a contribution** (contribution 3 = "Evaluation"). Stats live in Metrics; Setup = 4 paragraphs. Budget (§14.1) stays internal, no `\todo` in the tex. Abstract v1 line: "costs only 6–10% of Rules + Judge" |
| 8 (2026-11-24, models) | **Overrides §6 and the "strong (…, …) / weak (…, …)" list of row 7.** The outline states real model names. Two full stacks: OpenAI (every role gpt-6-luna, weak agent gpt-5-nano) and Grok (every role grok-4.7, weak agent grok-4.20-0309-non-reasoning); in the Grok stack *everything* changes (agent, user simulator, judge, LLM guard, tiny questions), so nobody can say we picked the kindest model or user. Both stacks run on **all** benchmarks, v1 dev included (Grok cells planned) → second main table `tab:main-grok`. No open-weight models. gpt-5-nano = cheap judge (ablation A) + small tiny-question model; model sweeps = only these, on v1 + τ² telecom. Effort: medium everywhere, low for tiny questions. Models table `tab:models` in Setup. Figures stay OpenAI-stack only for now. Grok on all benchmarks about doubles the run budget (internal) |
| 9 (2026-11-24, models round 2 + dev to appendix) | **Overrides row 8 (OpenAI stack) and row 7's "Abstract v1 line".** OpenAI stack: every role gpt-6.2-sol (medium; tiny questions low); weak agent gpt-6-luna at effort none; cheap judge + small tiny-question model = gpt-6-luna. Why: gpt-5-nano shuts down Dec 11, 2026; gpt-6-luna is OpenAI's cheapest tier, not a strong model; gpt-6.2-sol is in grok-4.7's price class. Backup weak agent if gpt-6-luna does not fail enough: gpt-5.4-nano (retires Apr 1, 2027); the weak agent should fail a lot. Grok stack unchanged (grok-4.7; weak agent grok-4.20-0309-non-reasoning). Old runs (every role gpt-6-luna, weak agent gpt-5-nano) = **development runs**: all their numbers only in the appendix, with their own figures, never mixed into a test figure. Body keeps only method counts (66 facts, 40 code-only, 26 with a tiny question, 12 questions, 98 rules). Abstract: no dev sentence. New runs: both stacks × all 8 arms × 6 benchmarks (τ-bench labelled "dev: we built the method on it" + 5 tests). Sweeps on τ-bench + τ² telecom; ablations on every benchmark. Naming: never "v1/v2/…" in the paper; the benchmark is "τ-bench"; old test codes B2′ / B3′ / H = "main test" / "long-task test" / "weak-agent test". The 8 arms: No guard, LLM guard, Rules + Judge, [METHOD], PolicyGuard, LeanGuard, ToolGuard, FORGE. Budget (internal): Sol is 20× Luna's list price, and there are 2 stacks × 6 benchmarks. Model facts: `model_facts.md` |
| 10 (2026-11-25, review fixes) | Fixes from `review_findings.md` (all 13). Decisions: Fig. 4 stays OpenAI stack only; Grok copy = appendix-figure todo. Where each published guard runs = key in the Table 3 caption (reason: the released code works as is or with a small port; PolicyGuard on τ³ airline/retail has no source, todo 14.5). τ³ airline/retail = same domains as τ-bench, new version (dagger in Table 5). The code-only claim keeps its "no clean benchmark" todo 14.5 (FORGE and ToolGuard run only on the domains the method was built on). All rule-coverage cells XX.X (the 14.11 todo only in Metrics). "720" and K3 / K4 / K13 removed from the tex. "--" = the arm does not run there, or the cell does not apply. "Thinkingbox-Bench" always in text. Development runs = last appendix section (F), `\raggedbottom`, no `\clearpage` after `\appendix`. F1 6.98 in wide, min text 6.0 pt. D3 / D4 label "Weak-agent test (weak)". Open: round-2 findings N1–N10 + layout (`review_findings.md`) |
| 11 (2026-11-25, code-only guard cites) | **Overrides "no web search for citations" (for these 8 papers only) and "\cite only for the 6 \bibitem entries".** New rule: `\cite` for every `\bibitem` with an arXiv id verified on its abs page. A venue is printed only if the abs page shows it. All 8 code-only guards are now cited: FORGE, ToolGuard, NOMOS, Reason Less Verify More, AgentSpec, Progent, CaMeL, Agent-C (ids, traps and evidence in `cite_research.md`). FORGE is cited as v4 "Formal Policy Enforcement for Agentic Systems" with "(FORGE; first released as PCAS)". The Related-work note on how each treats meaning rules stays empty for now; a draft line is in `cite_research.md` §4. |
| 12 (2026-11-25, Option D + codex; decided with the academic advisor) | **Overrides row 9 (OpenAI stack on gpt-6.2-sol, gpt-6-luna as cheap judge / small question model), the Grok stack and second main table of rows 8-9, row 10's Grok copy of Fig. 4, and the live model sweeps.** One vendor (OpenAI). gpt-6-luna as agent S (medium), weak agent W (no reasoning), user simulator, LLM guard, judge, LLM inside published guards, tiny questions (low) and rule builder. gpt-6.2-sol only in a strong-model check: No guard, Rules + Judge, method; τ² telecom + τ³ airline/retail; agent S; 1 try; same rules and user (table `tab:strong`). gpt-5.3-codex writes the code facts once per ported domain (porting step 4; pilot on one domain first; needs approval from Omer, the company contact). Maybe later: PolicyGuard / LeanGuard in the strong-model check (todo in the tex). Tries: S 4, W 2; Thinkingbox-Bench all 507 tasks, 1 try; full τ-bench rerun (1 try). "Not worse" = method minus Rules + Judge, per benchmark plus one pre-registered pooled test over the 5 tests. Ablation A: strong-judge reference (Sol) replaces the cheap judge; sweeps → offline model swaps on the Sol-check conversations. Cost shown as $/1k conversations + ratio to Rules + Judge + guard calls / tokens. Price (mid, 30% spare): ~$0.97k standard / ~$0.50k Flex / ~$0.36k Flex + caching, codex extra (~$840 for 14 domains). Main outline = `docs/reports/paper/outline_method.tex` (was `option_D_outline.tex`); the old two-stack outline is archived at `docs/archive/reports/paper_2026_11_25/outline_two_stacks.tex`. Detail: `docs/archive/planning/paper_2026_11_25/options/option_D.md` |
| 13 (2026-11-25, email + outline, round 2) | **Overrides row 12's strong-judge reference for ablation A.** Agreement = share of the agent's attempted writes where a guard's allow/block matches the gold label (allow a gold action, block a clearly wrong write: the same automatic check as illegal writes; unclear writes left out). The strong judge is one more point, scored on the strong-model check's writes (not like-for-like); an optional ~$3 replay puts the gpt-6-luna variants on those writes (todo). Guard calls, tokens and cost ratio per arm and benchmark: appendix slot `sec:calls`. Email to Omer (company contact; Option D was agreed with the academic advisor, not with Omer): one total of $1,000-2,000 of API calls (all models, codex included), access to gpt-6.2-sol and gpt-5.3-codex, Grok no longer needed, Flex and cached input where allowed, venue not decided, no rate-limit line; text `email_omer_reply.txt`. Cleanup: all but the main outline (+ figures, checks), this file, the current plan and the email moved to `docs/archive/{reports,planning}/paper_2026_11_25/` (README there). `check_numbers.py` also checks each role's model and effort in Table 2, the tries, 507, 278, the comparator "not worse than Rules + Judge", and the codex / maybe todos (12 of 12 test edits caught). |
| 14 (2026-11-25, drop gpt-6.2-sol) | **Overrides the Sol parts of rows 12-13.** Models = gpt-6-luna (every agent, user and guard role, rule builder) + gpt-5.3-codex (code facts once per ported domain); gpt-5.4-nano stays the approved backup weak agent. Why: every claim compares arms that share one model (cost ratio, paired differences), and guard calls / tokens (appendix C) carry over to any model price; Sol costs 20x Luna. Removed from the outline: the strong-model check (old Table 4), the "Strong check" column of Table 2, the strong-judge row / point in ablation A, model swaps (body paragraph + appendix; Ablations now 3 paragraphs), the maybe-PolicyGuard/LeanGuard todo. Limitations: "we do not run a strong one". Only if a reviewer asks: request gpt-6.2-sol from Omer and run the ready design (No guard, Rules + Judge, method; τ² telecom + τ³ airline/retail; agent S; 1 try; 278 tasks; ~$211 list / ~$105 Flex / ~$74 Flex + cache; detail: archive `options/option_D.md`). Not in the tex: Omer reads the PDF and the email lists only codex + Luna. Email = Eran's own text (`email_omer_reply.txt`), $1,000-2,000 in total, no Sol mention. Layout: Table 5 (ablations) source moved into Results and looser float limits in the preamble, so it prints before References (10 pages). |
| 15 (2026-11-25, drop ablations; CXBench; cost text) | **Overrides §9, the ablation parts of rows 2, 5-6, 8-9 and 12-14 (ablation A, agreement, low-effort judge), and the CXBench part of §14.10.** Ablations A (fair-judge frontier), B (remove one piece) and C (keywords vs tiny questions) are out of the outline: the Ablations section, Table 5, Fig. 5 (F5) and the low-effort judge row of Table 2 are removed; archived in `docs/archive/reports/paper_2026_11_25/ablations_parked/`. A was all gpt-6-luna (no third model), so it never broke 'codex + luna'; dropped because not needed for now. Only if a reviewer asks (e.g. 'is the saving just low effort?'): run the parked A design. CXBench: no courtesy email; the paper is public (CC BY 4.0), but the repo's LICENSING.md still grants no license ('Repository visibility alone does not provide reuse permission'): re-check the repo for a LICENSE before submission. Its Limitations bullet and 14.10 todo are removed; '(academic use + cite)' was not in the file. PolicyGuard courtesy email stays. Background cost paragraphs reworded (same formulas, one notation: Q_k = facts of check k that need a tiny question). Plan: `plan_drop_ablations.md`. |
| 16 (2026-12-07, provider) | **Overrides row 7's "Azure is NOT decided".** Provider = Azure AI Foundry, managed identity (no API key), on the Azure VM. The models stay OpenAI models (row 14), served through Foundry. Row 7's paper rule stays: never mention Azure in the paper. Cost estimates in Flex (rows 12, 14, §14.1) are direct-OpenAI prices, not checked against Azure prices. |
