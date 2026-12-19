# v5 decision log

Started fresh 2026-12-19 for the rebuild. Older entries are at tag `v5-old` (`git show v5-old:v5_architechture/rule_building/decisions.md`). They are history, not instructions.

## User decisions 2026-12-19 (session 4: rebuild plan)
- User (2026-12-19, session 4): the v5 code is a mess, with many bugs, and does not follow the spec. Rebuild v5 from the spec instead of repairing it. Plan: `rule_building/rebuild_plan.md` (agents) and `rebuild_plan.pdf` (user). Approved by the user ("approve").
- The spec is `report/report_full.pdf`. It wins over `decisions.md`, the code and the 92 p12 findings. The findings become a list of traps for the design to avoid. They are no longer a fix list. This SUPERSEDES session 3's "fixes: p12_review minus removals".
- Step 0: commit, tag `v5-old`, push, then delete all v4 and v5 code (`tracker/`, `scripts/`, `tests/`, `data/v5`, v4 hand-made data). Keep `vendor/tgr`, `data/partner_runs`, policies, tasks, splits, manifests, `output/`, `third_party/`. User: "don't care about v4, might be best even". This SUPERSEDES session 3's "keep the old tests" (Q27).
- Tests are blind. Test agents read only the spec and the contracts, never the code. Builders never edit tests. When a test and the code disagree, the code is wrong by default.
- Contracts are checked by a council of Fable xhigh and Opus 5.5 xhigh, and Fable wins ties. The user does not review the contracts: "you are a much better coder than me".
- Model rules: easy or short tasks go to Sonnet 5.5 at lower effort. Medium or hard tasks go to Opus 5.5. Subtle tasks where mistakes are costly go to Fable. Use many subagents in parallel per step. Sonnet may push back on the Opus lead; they debate, and Opus decides.
- Done means three things: the blind suite passes at $0, Fable xhigh finds 0 blocker spec gaps, and an airline stand-in run of about 10 conversations goes end to end. In that run Sonnet 5.5 medium plays gpt-5.3-codex and Haiku 5.5 plays gpt-6-luna, answering for real.
- Every rebuild session starts with `/chief-of-staff`. W0-A is not merged; the paid gate is rebuilt as the first phase-2 lane.
- User (2026-12-19, session 4): delete stale docs. Removed all of `docs/`, old v5 plans, councils, study, lessons, retro, reviews except `p12_review.md`, the short report, `interface_card.md`, `v4_formats.md`, the wiki's dec/method/council/prob/sub/res pages, `codebase_structure.md`, `advisor_asked.md`, `predicate_correctness/README.md` and `GLOSSARY.md`. All kept at tag `v5-old`.
- User (2026-12-19, session 4): writing big stuff goes to Sonnet; Opus and Fable supervise and review, with the final call (cost: output is the expensive part). Builders are Sonnet with an Opus code reviewer, except 2-3 subtle modules the lead marks. The plan was updated.

## Session A (2026-12-19): step 0 + phase 1 up to the council
- Step 0 done: outputs and docs committed (2c38d66, bd10199), tag `v5-old` + `v5-extract` + `w0a-paid-gate` pushed, old code deleted (ce04449). LaTeX build files ignored (4bd9ee5).
- Finding (inventory a §6): unset API keys do not stop paid calls. Azure Managed Identity works with no key on this VM. Plan line updated (c017fa1). The $0 guard blocks sockets (loopback too), IMDS, client imports and key/identity env vars.
- Lead calls: drafters may read named v4 inventory sections and `v5-old:specs/v4_formats.md` as a tagged reference (`[ref v4_formats]`), not as spec. DB layout is tau v1 per-file (seam S3). Package name `v5` under `predicate_correctness/`.
- Phase 1 state at handoff: facts (564), module map (21 modules; Opus builders for `paid_gate`, `formula`, `guard`), gaps_resolved (22 user items), contracts v0 after seam merge (S1-S54), traps.md (92: 74 covered, 8 void, 10 not covered), $0 conftest (17 tests pass), trace.md. Council 1d partly in: A1_fable, A2_opus, B_fable written; A1_opus, A2_fable, B_opus were still running at handoff.
- User (2026-12-19, session A) asked if the work was overkill, because subagents ran long. The lead agreed for the 6-agent council (each 130-150k tokens, about 7 min) and recommended one reviewer per slice (Fable for subtle modules, Opus otherwise) and no second council round. The user has not confirmed that yet. The user said a lead context of 223k is more than they want, so the session handed off there.
