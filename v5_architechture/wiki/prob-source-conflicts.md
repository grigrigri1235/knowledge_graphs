# Problem: conflicts and drift between sources

Category: Problems. Related: [window rule](dec-window-rule.md), [drop policy](dec-drop-policy.md), [method: ground first](method-ground-first.md).

Found while building this wiki, 2026-12-18. The rule used: the newest line in `decisions.md` wins.

1. Question content. `council_window/agreed2.md` item 6 and plan.md window rule 7 say the question carries the call's full arguments. A user decision on 2026-12-18 overrides this: key args only. Resolved, see [key args only](dec-key-args-only.md).
2. Window start. agreed2 voted 2 to 1 for the earliest mention. The user chose Fable's latest-plus-retry. plan.md matches the user. Resolved.
3. Window floor. agreed3 says same tool on the same target. The plan text says last write on the same target. The P4 build log says any write tool whose target arg equals the pending target. Not resolved; the code was not read.
4. Drop behaviour. The P7 log drops a part and its dependents. `council_drops/agreed.md` proposes stubs. PENDING user approval, so P7 stands.
5. Workflow. `workflow.md` (2026-12-15) sorts each non-code fact with one LLM call. The 2026-12-18 plan has no such step. Superseded.
6. Write-only actions. The P1 and P6 logs say only write tools may be rule actions. F1 on 2026-12-18 allows any action. Superseded.
7. Arithmetic. The P1 log says v4's language has no arithmetic. The user added it on 2026-12-18. Superseded.
8. Extraction model. plan.md says it is chosen at the first paid run. decisions.md names `gpt-5.3-codex`. Superseded by the decision.
9. Window rates. `window_rates.md` and `window_rates_v2.md` differ (airline write fallback 26.8% against 8.5%). The cause is not stated in the files.
10. Councils. `next_time.md` records councils of 3 Opus plus 2 Fable, 3-of-5 majority, for the lit review. The v5 councils use one Fable, one Opus, one Sonnet in two phases. Different tasks, not a conflict.
11. Self-reported tokens. P7 reported 95k, the retro says 136k.

## Resolution update, 2026-12-18
All items below are resolved, dated 2026-12-18.
- Item 1 (question content): RESOLVED. User chose key args only. See [key args only](dec-key-args-only.md).
- Item 3 (window floor): RESOLVED. Council 3 holds: last successful call of the same tool on the same id. Code in `tracker/extract/window.py` (uncommitted) does it. The P4 "any write" floor and plan.md wording are SUPERSEDED.
- Item 4 (drop behaviour): RESOLVED. The user APPROVED `council_drops/agreed.md`. Implementation in progress. P7 drops are SUPERSEDED. See [drop policy](dec-drop-policy.md).
- Item 9 (window rates): RESOLVED. v2 differs because the floor changed. Airline write fallback 26.8% to 8.5%, retail 0.6% to 0%. The remaining 7 are same-tool retries on M05KNL and FQ8APE. See [window fallback](prob-window-fallback.md).
- Item 11 (tokens): RESOLVED. The harness measured about 136k. The agent's 95k was wrong. See [token budget](prob-token-budget.md).
