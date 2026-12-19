# Preference: approval before plans, edits and paid runs

Category: User preferences. Related: [how we work](how-we-work.md), [stage 1 sub](sub-stage1.md).

- User's global instructions, read 2026-12-18: do not edit code or execute without manually approving the plan. After writing a plan, present it and wait for explicit confirmation.
- `next_time.md` (read 2026-12-18): grill first, then plan, then stop for approval before any edit or run. No paid call or push without asking.
- v5 logs: no runs in the plan. The plan was approved on 2026-12-18 with $0 smoke tests only. A Stage 1 real run costs cents and needs a separate ask (plan.md, "Not in this plan").
- Enforced in code, 2026-12-18 (P7 log): the real backend refuses to start unless `--i-approve-paid-run` is given, the approval words check passes, and `--max-usd`, `--max-calls`, `--effort` and both prices are set. None are assumed.

## Session 2 additions (2026-12-18)
- On 2026-12-18 the user approved run plan rev 2 (`rule_building/run_plan_finish.md`): all waves at $0, checkpoint commits local only with named paths, no push.
- The split of who decides, from the user (`decisions.md`, session 2): code matters (review findings, fixes) the coordinator decides; pipeline matters the user decides. Examples of pipeline calls the user made: tag design (GATE A), bad-skip handling, the number cap, the None-compare revert.
- The real gpt-5.3-codex run was not part of session 2 and still needs a separate OK. The Sonnet stand-in is labelled "stand-in" and costs no API money ([stand-in driver](sub-standin-driver.md)).
- The weekly wiki lint cron was dropped; one lint at session end ([how we work](how-we-work.md)).

## Session 3 additions (2026-12-18)
- On 2026-12-18 (session 3) the user said: "we won't run actual runs. we just build the code." So the paid gpt-5.3-codex run is out of this work (`rule_building/decisions.md`, "User decisions 2026-12-18 (session 3)"). Supersedes the session-2 line above that the paid run "still needs a separate OK" as an open next step. Not asked yet: off for good, or only out of scope here.

## Session C part 4 (2026-12-19)
- On 2026-12-19 (part 4) the user said: do not ask unless major; minor decisions go to Fable; progress past major decisions as far as possible and park those for the user. If a handoff is needed, start a new coordinator session with the full handoff and skills. Source: `rule_building/rebuild/session_c/log.md` part 4.
