# Session C handoff, part 5 (written 2026-12-19)

RB = `v5_architechture/rule_building/rebuild/`. PC = `predicate_correctness/`. Branch `v5-extract`, main checkout, root `/home/azureuser/code_projects`.
You are the coordinator (chief-of-staff). All work goes to subagents. Hand off again at 120k lead context, by starting a new coordinator session (`claude --bg ...`) with a handoff like this one.

## User rules (2026-12-19, still in force)
- User is away. Do not ask unless major. Minor decisions go to Fable (model `fable`). Major = beyond the user's ask, changes an earlier user-approved design, or affects cost/paid runs. Park majors in the final report; keep going on the rest.
- $0 only. No paid API, never set an API key. Stand-ins answer once, no retry after build errors.
- Test writers read `~/.claude/skills/tdd/SKILL.md`. Builders on e2e/seam failures read `~/.claude/skills/diagnosing-bugs/SKILL.md`. Builders' done rule: `PC/scripts/new_failures.sh`. Both follow `RB/session_c/brief_fix.md`.
- Agents under 100k tokens, reports at most 100 words, at most 8 at once. Retro about 1 in 5 agents (no retro skill installed; do it by hand from transcripts, see `retro_part4.md`). Short chat, plain words. User-facing docs are .tex → PDF with real tables/figures; agent docs .md.
- Models: Sonnet for easy work and stand-ins, Opus for subtle builders and review, Fable for rulings. Wiki prefs: `v5_architechture/wiki/index.md`.

## The goal (part 4 ask)
3 stand-in fixes from `RB/session_c/standin_results.md` §5, blind tests first, then a $0 stand-in rebuild + replay per `RB/session_c/standin_runbook.md`, compare with part 3 (15 blocks: 8 true, 6 false, 1 unclear), then a short report (tex+pdf).

## Done (see `RB/session_c/log.md` "part 4" for every commit)
- Recon `recon_part4_fix{1,2,3}.md`. Rulings `ar_rulings_part4.md` R1-R8 (Fable). Plan `plan_part4.{md,pdf}` (dfc7409).
- Code landed, suite green (last full run 4760+ pass, 0 new failures): `hours_since` built-in (P4-A), subtype-free exception for record-free actions (P4-B), window widen W2 / agent-quoted widen (P4-C, P4-R2 83b25f9), prompt s1-5 (P4-D, P4-D2), bare key_args resolved via rule action (P4-R8 34cbbc2), build exit 2 prints reason.
- Review `reviews/review_part4_fixes.md`: RV4-1..3 fixed. NITs not done.
- Env fixes from retro (e3e94b8): brief_fix contract-quote rule, formula call-rule line, runbook fresh-dir line. Wiki `agent-environment-fixes.md` updated.
- Stand-in runs: run 1 aborted (`PC/output/v5_rebuild_standin_p4_abort1`, C1 dropped S8). Run 2 exit 5 on key_args stubs (`..._p4_run2`). Run 3 in progress in `PC/output/v5_rebuild_standin_p4/airline_build`: tagger + C1 reused by hash, C2-C6 answered. Build exit 0, 22 rules, stub rate 0 (`summary.json`). Compiled output ready for replay.

## Findings so far (put in the report)
- Fix 1 took: C5 writes `hours_since(created_at) <= 24` as DB code (runs 2 and 3).
- Fix 2a did NOT take in 2 of 2 C5 stand-ins: S46+S47 go on the cancel rule; no transfer exception. Likely the prompt text is not enough. Candidate for a Fable ruling or a major for the user (design: how S47 reaches rule 5).
- S8 transfer rule: dropped in run 1 (s1-4), kept in runs 2-3 (s1-5, R7 wording).
- M1 (major, parked for user): tool output in the judge's window. Fable pick: defer.

## Next
1. Build done (exit 0). If replay finds a code bug: diagnose (Sonnet + diagnosing-bugs), test first, no stand-in rewrite. A code fix that changes Stage 1 requests means a new build run.
2. Replay per runbook §3-4 into `PC/output/v5_rebuild_standin_p4/`, Haiku stand-ins per `RB/session_c/standin_brief_p4.md` "Replay stand-in" (fan out ~1 Haiku per conversation, at most 8 at once). Use the same 15 rows as part 3.
3. Analysis, split in 2-3 agents (part 3's single analyst hit 140k): blocks vs part 3 table (`standin_results.md` §1; guards in `ar_rulings_part4.md` R5 "Only an LLM build can check"), new blocks among old allows, rule listing diff. Note row 4 cause correction (recon fix 2 §0).
4. Report `RB/session_c/report_part4.{tex,pdf}` (copy style of `report_part3.tex`): fixes, run results vs part 3, the S47 gap, parked majors (M1, S47 design if it is major). Then wiki page `rebuild-session-c.md` part 4 entry, log, and end with the handoff skill.

## Suggested skills
- `chief-of-staff` (coordinate), `handoff` at the end.
- Agents: `tdd` (test writers), `diagnosing-bugs` (builders on seam/e2e or build failures).
