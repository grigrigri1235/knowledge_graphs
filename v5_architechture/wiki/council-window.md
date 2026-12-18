# Councils on the window rule

Category: Decisions. Related: [window rule](dec-window-rule.md), [councils preference](pref-councils.md).

Three councils ran, each with Fable, Opus and Sonnet in two phases (dated 2026-12-17/18 by the log header). Files are in `v5_architechture/rule_building/council_window/`: `brief*.md` (questions), `p1..p6_{fable,opus,sonnet}.md` (answers), `agreed.md`, `agreed2.md`, `agreed3.md` (results).

| Council | Question | Outcome | Final say |
|---|---|---|---|
| 1 (`agreed.md`) | How to find where the approval starts | Tag args, match values; split 2-1 on coverage | SUPERSEDED by council 2 |
| 2 (`agreed2.md`) | Id-only start | Id match; vote 2-1 for EARLIEST | User chose Fable's latest-plus-retry |
| 3 (`agreed3.md`) | The floor | Same tool, success only, user id counts; C split 2-1 | User chose Fable on C: no |

Measured inputs: window rates on saved v4 dev conversations, see [window fallback](prob-window-fallback.md) (`measure/window_rates.md`, `window_rates_v2.md`).

Not tested (from agreed.md and agreed2.md): cap 8 is a starting guess. Fallback rate outside tau-bench is unknown. Free-text args have little to match.

## Update 2026-12-18
Council 3 floor is built in `tracker/extract/window.py` (working tree, uncommitted): last successful call of the same tool on the same id; a failed call never sets it; a user message naming the id starts a window. This supersedes the P4 "any write" floor and plan.md's wording. See [window rule](dec-window-rule.md). Window rates changed with it, see [window fallback](prob-window-fallback.md).
