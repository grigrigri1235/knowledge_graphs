# Preference: heavy delegation in tiny parts

Category: User preferences. Related: [token budget problem](prob-token-budget.md), [how we work](how-we-work.md).

- User's global instructions, read 2026-12-18: split plans into many tiny parts that allow parallel subagents. This saves time and context. Aim each subagent at 100k tokens. The coordinator knows only enough to delegate and to answer a subagent.
- On 2026-12-18, the user asked why only one subagent was running and where the parallelization was.
- Pattern that worked (`next_time.md`): Sonnet 5.5 medium for reading and writing parts in parallel on disjoint files; Opus 5.5 medium for judging, merging and review.

## Session 4 model rules (2026-12-19)
- User: short task, lower effort. Easy task, prefer Sonnet 5.5. Medium or hard task, Opus 5.5. Subtle, mission-critical task, Fable. Be token- and time-efficient. Use many subagents per step, not one.
- In design work, Opus 5.5 high supervises and Sonnet 5.5 medium takes smaller tasks. Sonnet may say "I don't agree". They debate, and Opus makes the final call.
- Test designers (Opus medium) are separate from test writers (Sonnet medium, low when easy). Builders are Opus medium, low for short tasks.
- User (2026-12-19, session 4): writing big stuff goes to Sonnet; Opus and Fable supervise and review, with the final call (cost: output is the expensive part). Builders are Sonnet with an Opus code reviewer, except 2-3 subtle modules the lead marks.

- On 2026-12-19 (end of session A) the user set hard limits: the main session's context never past 200k; each subagent under 100k tokens and well under 10 minutes. Session A broke both (lead 223k; agents up to 182k and 10 min). Fix: smaller slices, more parallel agents.
