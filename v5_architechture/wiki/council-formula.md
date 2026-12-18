# Council: the language of layer 2 (formula language)

Category: Decisions. Related: [decision](dec-formula-language.md), [language spec](sub-language-spec.md), [prompt drift](prob-prompt-checker-drift.md), [councils preference](pref-councils.md).

- Held 2026-12-18. Members: Fable A, Fable B, Opus. Three phases: phase 1 alone (answer Q1 to Q3), phase 2 after reading the one-page rundown `formula/rundown.tex`, phase 3 a meeting. Record: `rule_building/council_formula/` (`brief.md`, `p1`, `p2`, `p3` files, `result.tex`, `result.pdf`). Written by a Sonnet high agent through `/write-claude-leads`; merged with the rundown into one PDF by a Sonnet.
- Trigger, 2026-12-18 (`study/5a_standin_build.md`): in stand-in run 1 airline had 18 stubs from "Dict is not allowed" and retail had a helper dropped for a literal above 10**6. See [stand-in results](res-standin-runs.md).
- The user's questions that framed it: what is the formula language; why not make layer 2 like layer 1 with arithmetic, since `{}` can be read as "not exist".
- Recommendation (`result.tex`): keep v4's expression language and fix the prompt. Do not reshape it, do not allow full Python, do not allow `{}`. Three items: rewrite the prompt (not Python, allowed list, banned habits, stub warning, `x['k']` for a missing record); generate the prompt's language section from the checker plus one test, and report the stub rate; on the v5 path a non-True/False result gives the blocking value, and add `exists(x)`.
- Eight other points were unanimous, among them: `.get(k, d)` stays legal; a missing record passed to a helper gives the blocking value; `a if c else b` is held.
- Two splits. (1) Add `%` `//` and `min max abs round`: Fable A hold, Fable B and Opus add. (2) None in `== != in` gives the blocking value: Fable A leave, Fable B and Opus change.
- Risk noted by the council: with no number cap and `**` allowed, `10 ** 10 ** 8` can hang the guard, and a hang does not fail closed. A per-call time limit was suggested, not pushed.
- User on 2026-12-18: agreed with the recommendation and the "Result" column on both splits. Later that day the user reversed split 2, see [formula decision](dec-formula-language.md).
