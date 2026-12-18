# Problem: window fallback rate (the airline case)

Category: Problems. Related: [window rule](dec-window-rule.md), [council record](council-window.md), [sub: window](sub-window.md).

When no id is said aloud, the window falls back to the last agent message plus the last 2 user turns. The judge likely says "no" and the guard blocks.

## Measured, on 2026-12-18 ($0, no model calls)
Set: first 50 conversations of 4 dev sets, agent luna; 100 retail and 100 airline conversations (`v5_architechture/rule_building/measure/window_rates.md`).
- Version 1 (`window_rates.md`): write fallback airline 26.8% (82 writes), retail 0.6% (159 writes). Mention found: airline 73.2%, retail 99.4%.
- Version 2 (`window_rates_v2.md`): write fallback airline 8.5%, retail 0.0%. The source does not say what changed between versions. Likely the floor fix from council 3 (see [window rule](dec-window-rule.md)). Not confirmed.
- Reads and responds fall back much more. Version 2: airline read 75.7%, airline respond 74.9%, retail read 74.3%, retail respond 65.5%.
- Many read and respond fallbacks have no usable key (airline read 40.5%, airline respond 51.9%).

## Open
- Agents may rarely say ids aloud in other domains. Not measured (plan.md, "Risks").
- A domain with one generic update tool has the same weak spot (Fable, council 3).
- The measured airline write fallbacks were cases where the user said "yes" without repeating the id near the approval.

## Update 2026-12-18: cause of the v1 to v2 change
`window_rates_v2.md` differs from `window_rates.md` because the floor changed to same-tool, success-only (see [window rule](dec-window-rule.md)). Airline write fallback went from 26.8% to 8.5%. Retail went from 0.6% to 0%. The earlier "not confirmed" line above is SUPERSEDED. The 7 remaining airline write fallbacks are same-tool retries on M05KNL and FQ8APE.
