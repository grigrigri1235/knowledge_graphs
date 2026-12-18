# Retro brief: 4 subagent runs that went over the token budget (2026-12-18)
Target per subagent: about 100k tokens (user rule). Briefs said "keep under ~100k" only from P7 on.

| Run | Tokens | Brief shape | Outcome |
|---|---|---|---|
| F1a (O + Stage 0 fix-up) | 186k | 8 numbered items over 4 modules + spec + regenerate data; read 5 spec files first | Did all 8, but left 8 review follow-ups; told to stop mid-way |
| P11a (Opus review) | 153k | review 10 new modules + prompt + 3 v4 hooks, rank findings | 14 findings, 2 real bugs found |
| P8b (compile facts + questions) | 148k | learn 2 v4 formats (facts, questions) + binding of all O item kinds + tests | Done, 3 loader conflicts reported |
| P7 (Stage 1 prompt + runner) | 136k | prompt + runner + fake and real backends + CLI + drop policy + tests | Done; self-reported 95k (actual 136k) |
Runs that stayed in budget for contrast: F1b-1 96k, F1b-2 65k, F1c 61k, P8a 84k, P9a 92k, M1 63k, helper fix 57k, key-args fix 59k.
Other problems seen: parallel agents broke each other's full test runs (in-progress edits); one agent misreported its own token use; agents re-read large v4 files that earlier agents had already summarized.
