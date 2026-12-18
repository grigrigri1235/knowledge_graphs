# Preference: heavy delegation in tiny parts

Category: User preferences. Related: [token budget problem](prob-token-budget.md), [how we work](how-we-work.md).

- User's global instructions, read 2026-12-18: split plans into many tiny parts that allow parallel subagents. This saves time and context. Aim each subagent at 100k tokens. The coordinator knows only enough to delegate and to answer a subagent.
- On 2026-12-18, the user asked why only one subagent was running and where the parallelization was.
- Pattern that worked (`next_time.md`): Sonnet 5.5 medium for reading and writing parts in parallel on disjoint files; Opus 5.5 medium for judging, merging and review.
