# v5 rebuild plan (agent copy)

Made 2026-12-19, session 4, from a grilling with the user. The PDF copy is `rebuild_plan.pdf`.
Status: all questions answered. Waiting for user approval of the whole plan. Nothing below runs before that.

## Goal
Rebuild v5 from the spec, not from the current code.
The current code has many bugs (92 known findings) and does not follow the spec.
Done means three things hold (phase 3):
1. A blind test suite passes, all at $0.
2. A fresh Fable review of spec vs new code finds 0 blocker gaps.
3. One airline stand-in run goes end to end.

## Sources, in order of precedence
1. `report/report_full.tex` (sections in `report/full/sec_*.tex`) is the spec. The PDF is `report/report_full.pdf`.
2. `report/design_sheet.md`: the same facts as a list, with status tags. `[decided, not built]` facts are part of the spec.
3. `specs/O_format.md`, `specs/draft_format.md`: file formats.
4. `decisions.md`: history only. The report wins over it.

Not sources:
- Every other old doc was deleted on 2026-12-19 (stale-doc sweep). It is at tag `v5-old`. Do not read old docs from there. They describe deleted code.
- `review/p12_review.md` (92 findings): a list of traps for the design to avoid, not a fix list. Design agents may read them. Test agents may not.
- Old code at tag `v5-old` (`git show v5-old:<path>`): reference for builders only.

Spec rules that bind every agent:
- Limits the report documents are specified behavior. Example: section 7 rows, such as `'1000' <= '90'` being True. Builders must not "fix" them.
- A hole caused by what the model writes is fixed in the Stage 1 prompt only. No code default covers for the model.
- The sheet section "Outline blocks the sources contradict" goes into the user question batch (phase 1e).
- Every test and run is $0. No paid call. No `--backend real`. Sessions B and C run with the API keys unset. That is not enough alone: on this VM `vendor/tgr` gets an OpenAI client through Azure Managed Identity with no key (`rebuild/v4_inventory_a.md` section 6, 2026-12-19). So the $0 guard also blocks building any LLM client, `litellm`, sockets, and the IMDS / Managed Identity token endpoint. No agent runs `vendor/tgr` code before that guard lands.
- Void spec lines: the section 8 "proof gates" and "validators carried over from v4" no longer apply, because v4 is deleted. Readers and reviewers do not flag them as gaps.

## Model rules (user, session 4)
| task | model, effort |
|---|---|
| easy or short | Sonnet 5.5, low or medium |
| medium or hard | Opus 5.5, medium (high for leads) |
| subtle, mistakes are costly | Fable, high or xhigh |
| council | Fable xhigh + Opus 5.5 xhigh, nobody else. When they disagree, Fable wins. |

- Writing big stuff is done by Sonnet. The bigger agents (Opus, Fable) supervise and review, with the final call. Reason: big models are expensive on output, while reading (input, mostly cache reads) is cheap. So Opus and Fable read and judge, and Sonnet writes. When Sonnet disagrees with a review, they debate, and the reviewer makes the final call.
- Shorter task means lower effort.
- Hard limits (user, 2026-12-19): the main session's context never grows past 200k; hand off before. Each subagent stays under 100k tokens and well under 10 minutes. Split work into small slices and run more agents.
- Reviews (user, 2026-12-19): one reviewer per slice, Fable for subtle modules, Opus otherwise. This replaces the paired Fable+Opus council for the rest of the rebuild. Slices about 300-600 contract lines.
- Use many subagents in parallel in every step, not one.
- Sonnet may say "I don't agree" to the Opus lead. They debate. The lead makes the final call.

## Roles and walls
| role | model | reads | never reads |
|---|---|---|---|
| spec reader | Sonnet medium | one spec section + its sheet section + formats | code, `review/` |
| design lead | Opus high (the session) | facts files, `codebase-design` and `improve-codebase-architecture` SKILL.md | code |
| contract drafter | Sonnet medium | facts, lead's module map | code |
| trap checker | Sonnet low | `review/p12_review.md`, contracts | code |
| council | Fable xhigh, Opus xhigh | spec, facts, contracts, traps | code |
| test designer | Sonnet medium | contracts, facts, `tdd` SKILL.md | code, `v5-old`, `review/` |
| case reviewer | Opus medium | contracts, facts, case list | — |
| test writer | Sonnet medium/low | one case list, contracts, skeleton signatures | code bodies, `v5-old`, `review/` |
| builder | Sonnet medium (low if short); Opus medium for the 2-3 modules the lead marks subtle | contracts, facts, tests, `v5-old` as reference | never edits `tests/` |
| code reviewer | Opus medium | contract, facts, diff, test results | writes no code |
| arbiter | Fable high | spec, contracts, the disputed test | code |
| spec-gap reviewer | Fable xhigh | spec, new code | old code, `review/` |

Walls:
- A test agent never reads code bodies. It sees only signatures in the skeleton.
- A builder never edits `tests/`. Each builder commit is checked with `git diff --name-only` for no `tests/` path.
- If a test and the code disagree, the code is wrong by default.
- A builder who thinks a test is wrong flags it in `rebuild/disputes.md`. The arbiter rules. If the spec is unclear, the question goes to the user.
- Only the lead edits `contracts.md`. Every change after freeze goes in `rebuild/amendments.md` with its reason.

## Sessions
Each session starts with the user typing `/chief-of-staff <first message>`. That skill cannot be started by the model.
Each session ends with the `handoff` steps: append to `decisions.md`, rewrite `next_time.md`, commit with named paths.

### Session A: step 0 + phase 1 (contracts)

**Step 0: save, then delete.** (lead does it, or one Sonnet low agent)
1. Scan untracked `predicate_correctness/output/v5_*` for keys (grep for `sk-`, `api_key`). Commit them (about 11 MB). Committing does not write to them. Leave `output/refactor_baseline/runs/*` (v4, 60 MB) untracked.
2. Commit the session-3 and session-4 docs under `v5_architechture/` with named paths.
3. Tag `v5-old`. Push `v5-extract`, `w0a-paid-gate` and the tag.
4. Delete with `git rm -r`, not `rm -rf`, so only tracked files go. Only `__pycache__` is ignored in these folders (checked session 4). Then list what is left. Delete all our code, v4 and v5 alike (user, session 4: "don't care about v4, might be best even"). Delete `predicate_correctness/tracker/`, `scripts/`, `tests/`, `tracker.egg-info/`, `data/v5/`. Also delete v4 hand-made data that the spec forbids v5 to read: `data/facts`, `data/rule_tables`, `data/rules`, `data/questions`, `data/tool_table.json`.
5. Keep: `vendor/tgr` (third-party guard host), `data/partner_runs` (saved conversations), `data/policies`, `data/tasks`, `data/splits.json`, `data/manifests`, `output/`, `pyproject.toml`, `third_party/`. (user confirmed, session 4) Any v4 piece the spec needs gets listed in the 1b module map and ported by a builder from `v5-old`.
6. Commit "v5 rebuild step 0". Nothing should import the deleted code (check with grep over the kept files).
7. W0-A is not merged. The paid gate gets rebuilt from the spec like the rest.

**1a. Spec readers** (6 Sonnet medium, parallel). One per spec section: 3 Stage 0, 4 Stage 1, 5 Stage 2, 6 Stage 3 guard, 7 failures and gates, and one for 1, 2, 8 and 9 (section 9 "Against v4" says which v4 parts v5 kept). Each writes `rebuild/facts/sec_N.md` with:
- numbered facts `F<sec>.<n>`: inputs, outputs, errors, limits, each with its source line
- gaps: behavior the spec does not state
- contradictions between report, sheet and formats

**1a'. v4 inventory** (3-4 Sonnet medium writers, parallel, same time as the readers; they split the v4 folders between them). v4 was about 31,000 lines in `tracker/` outside `extract/` (scoring, runner, guard, facts, questions, view, state, env). They read `v5-old` outside `tracker/extract/`, and where `vendor/tgr` calls into it. Output `rebuild/v4_inventory.md`: per piece, what it does, its interface, and which spec stage needs it (guard host, formula language, fact eval, state, runner, offline replay, env loader). Interfaces only, no code. One Opus medium reviewer checks it and merges the parts. Only the lead and the council read it.
Rule: a needed piece the spec does not describe is a spec gap. It still gets a contract. Unclear behavior goes to the 1e batch.

**1b. Module map and contracts.** The Opus lead reads all facts files and the deep-module rules in `~/.claude/skills/codebase-design/SKILL.md` and `~/.claude/skills/improve-codebase-architecture/SKILL.md` (used as criteria only, no HTML report). It writes only the short module map: modules, which spec facts each owns, where the code lives. It also marks the 2-3 subtle modules that keep an Opus builder (likely the formula checker, the guard's block/allow logic, the paid gate). The old guard (section 6) sat in v4's `guard/`, `facts/`, `state/`. Those are deleted. So the map names every v4 piece the spec needs and where its new home is. Then Sonnet drafters (one per module, parallel) write each module's contract: functions, inputs and outputs, file formats, errors, exit codes. Each contract lists the fact ids it covers. Sonnet writes the contract text. The lead only merges them into `rebuild/contracts.md`.
The contracts must include these, decided by the user:
- a $0 guard: network block, judge stub, refusal of every paid call
- a run-time backend that reads answers from files, so Haiku can answer as luna in phase 3

**1c. Trap check** (3-4 Sonnet low, parallel, split the 92 findings). For each finding: covered by contract X / not covered / no longer applies. Output `rebuild/traps.md`.

**1d. Council** (Fable xhigh + Opus xhigh, parallel). Each reviews `contracts.md` against the facts and `traps.md`, plus the deep-module criteria. They agree a list of fixes. Fable wins a disagreement. The lead applies the fixes.

**1e. User batch.** Spec gaps where behavior is not stated, plus the sheet's contradiction section. One numbered list, each with a recommendation. Nothing else goes to the user. The user does not review the contracts.

**1f. Freeze and skeleton** (parallel).
- Sonnet low agents write the skeleton: every module file with the contract signatures, bodies `raise NotImplementedError`.
- One Opus medium agent writes `tests/v5/conftest.py`: the $0 guard (network blocked, no paid client can be built). This lands before any agent runs guard code.
- One Sonnet low agent writes `rebuild/trace.md`: every fact id → module → (case ids, filled in phase 2).
- Check: pytest collects `tests/v5/`. Commit contracts v1 + skeleton + conftest.

### Session B: phase 2 (tests and build, in parallel)
Lanes: one per module from the module map, plus one end-to-end lane. The first lane is the paid gate: every paid call path, `vendor/tgr` included, refuses unless approved. It must land before any agent runs guard code outside pytest.
Size: the v4 ports make this phase big. Plan for 2-3 sessions. The lead orders lanes so Stage 0 to Stage 2 finish first. Each lane gets its own worktree and owns its files.

Per lane, all at once:
1. **Test designer** (Sonnet medium) drafts `rebuild/cases/<module>.md`: case id, input, expected output or error, source fact id. Behavior through the public interface only (per `tdd`). It fills its rows in `trace.md`. An **Opus medium case reviewer** checks the draft against the contracts and facts (missing behaviors, wrong expectations) and has the final call.
2. **Test writers** (2-4 Sonnet medium/low) each take a slice of the case list and write `tests/v5/test_<module>_*.py`. Every test must fail against the skeleton with `NotImplementedError`, not with an import error.
3. **Builder** (Sonnet medium, low for short tasks) starts from the contracts at the same time. It may read `v5-old` code. When the tests land, it writes the code until they pass, in case-list order. Then an **Opus medium code reviewer** reads the diff against the contract and spec facts and accepts it or returns a fix list. The reviewer writes no code. Exception: the 2-3 modules the lead marks subtle keep an Opus builder, still with an Opus review.

End-to-end lane: a Sonnet medium designer (with an Opus case reviewer) writes cases from Stage 0 to the guard. It uses a made-up domain (a new one, written from the spec) and the airline and retail policies with canned drafts that Sonnet writers produce from the policy text.

Rules:
- Disputes go to `rebuild/disputes.md` → arbiter (Fable high). Unclear spec → user.
- v4 is gone. A port of a v4 piece is tested like any other module. The old v4 proof gates no longer apply.
- Lead merges lanes into `v5-extract` when each one is green.
- If the session runs out, the next one picks up lane by lane from `next_time.md`.

Done when: every test in `tests/v5/` passes at $0.

### Session C: phase 3 (acceptance)
Parallel:
- **3a. Spec-gap review.** 2 Fable xhigh agents, one for sections 3-5, one for 6-7. Each reads the spec and the new code. Output: gaps tagged blocker or minor. A blocker goes back as a phase-2 case + fix (designer adds the case, builder fixes it), then the review runs again on the changed parts.
- **3b. Stand-in run on airline.** Sonnet 5.5 medium plays gpt-5.3-codex. It writes the tagger and Stage 1 answers into files, with many agents in parallel, each taking some chunks. Haiku 5.5 plays gpt-6-luna. It answers the run-time questions from the request files, many agents in parallel. Output goes to a new `predicate_correctness/output/v5_rebuild_standin/`. Size: about 10 airline dev conversations (user agreed, details decided later).
- **3c. Report.** Sonnet writes a short `.tex` → PDF + artifact for the user, and Opus reviews it: what was built, test counts, gaps, run results, checked page by page.

Done when: the three goal conditions hold.

## Skills, where used
| skill | where |
|---|---|
| `chief-of-staff` | the user starts every session with it |
| `codebase-design`, `improve-codebase-architecture` | 1b and 1d, read as design criteria |
| `tdd` | test designers and builders (good tests, seams, order) |
| `grilling` | 1e question batch format |
| `handoff` | end of every session |
| `wayfinder` | used in session 4 only. The plan replaced a map because nothing was left to decide besides the contracts. |

## Open questions for the user
- Q1 (answered): delete v4 too. Remaining check: the keep list in step 0 point 5. Recommended: keep it as written. `vendor/tgr` is third-party code the guard plugs into. `data/partner_runs` holds the conversations the stand-in run replays.
- Q2 (answered, details later): stand-in run size, about 10 airline dev conversations.
