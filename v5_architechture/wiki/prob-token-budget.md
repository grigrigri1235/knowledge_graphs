# Problem: subagents over the token budget

Category: Problems. Related: [how we work](how-we-work.md), [parallel edits](prob-parallel-edits.md), [delegation preference](pref-delegation.md).

- Rule, from the user's global instructions (read 2026-12-18): each subagent aims at 100k tokens. More means another subagent is needed.
- On 2026-12-18, a retro brief recorded four runs over budget (`v5_architechture/rule_building/retro/brief.md`):

| Run | Tokens | Shape of the brief |
|---|---|---|
| F1a (O + Stage 0 fix-up) | 186k | 8 items over 4 modules, spec, regenerate data; told to stop mid-way |
| P11a (Opus review) | 153k | review 10 modules + prompt + 3 v4 hooks |
| P8b (compile facts, questions) | 148k | learn 2 v4 formats + binding of all item kinds |
| P7 (Stage 1 prompt, runner) | 136k | prompt, runner, 2 backends, CLI, drop policy, tests; self-reported 95k |

- In budget, for contrast: F1b-1 96k, F1b-2 65k, F1c 61k, P8a 84k, P9a 92k, M1 63k, helper fix 57k, key-args fix 59k.
- Briefs said "keep under ~100k" only from P7 on.
- Update 2026-12-18: P7 harness-measured tokens were about 136k. The agent's own report of 95k was wrong. Agents misreport their token use, so trust the harness number.
- Other findings in the retro: one agent misreported its own token use. Agents re-read large v4 files that earlier agents had already summarized.
- On 2026-12-18, the user told the coordinator that a subagent ran 17 minutes with a huge context window and that this was against the rules. The same day the user asked why only one subagent was running and where the parallelization was.
- Lesson recorded: split a brief into small parts. One task shape per agent.
- This wiki task carried a 90k budget for the same reason.
