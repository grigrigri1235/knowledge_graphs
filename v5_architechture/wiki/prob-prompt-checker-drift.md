# Problem: the Stage 1 prompt and the checker drifted apart

Category: Problems. Related: [language spec](sub-language-spec.md), [council formula](council-formula.md), [stand-in results](res-standin-runs.md), [stage 1](sub-stage1.md).

- Found 2026-12-18 in stand-in run 1 (`study/5a_standin_build.md`, commit c276ad6 plus later working tree). The prompt said "literals" and `x.get(k)` but never said that dict displays are rejected, that a missing record already gives the blocking value, or that helpers have a literal cap. The stand-in wrote Python habits such as `(db(...) or {}).get(...)`. Airline: all 18 stubs had the text "Dict is not allowed".
- The one-page rundown of the language (`formula/rundown.tex`, checked at c276ad6 plus working tree) lists what the prompt did not say: not Python, dict rejected; a missing record gives the blocking value; `.get(k, d)`, `shown`, `in`, `is` are allowed; a failed item is an always-block stub while the prompt said "dropped"; helper size limits in code only.
- Second round, 2026-12-18 (run 2, `study/5c_standin_run2_build.md`): the prompt had been regenerated, and retail still had 9 stubs. Cause: the prompt never said that `args['k']` is not an O name, so `derived_from` should be empty. Same kind of gap, a different line. Handled by computing `derived_from` in code ([formula decision](dec-formula-language.md), item 6).
- Fix pattern chosen: generate the prompt section from the checker and test that they match. Records the council's Q3 answer ([council formula](council-formula.md)).
- Pattern in both rounds: the stand-in did what the prompt allowed. The cause was the prompt, not the model.
