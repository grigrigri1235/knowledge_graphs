# Common rules for every rebuild agent (session A, 2026-12-19)

Root: `/home/azureuser/code_projects`. Rule-building dir: `v5_architechture/rule_building/` (call it RB).
The plan is `RB/rebuild_plan.md`. Read its sections "Sources", "Spec rules that bind every agent" and "Roles and walls".

- We rebuild v5 from the spec. The old code was deleted. It lives at git tag `v5-old` (`git show v5-old:<path>`).
- Obey your role's wall in the plan table. If your role "never reads" a path, do not open it, grep it, or `git show` it.
- Every run is $0. Never call a paid API. Never run pipeline code.
- Do not edit any file except the output file(s) your brief names. Do not commit. Do not use `git add`.
- Write plain English: one idea per sentence, no filler.
- Budget: about 100k tokens. If you need more, stop and say what is left.
- Final reply to the lead: 5 lines max. Output path, counts, the top 3 things the lead must know.
- Never import, run or `python -c` anything from `predicate_correctness/vendor/`, `third_party/` or `v5-old` until the $0 guard (conftest) lands. Reading files is fine. Reason: Azure Managed Identity lets paid calls work with no API key on this VM.
