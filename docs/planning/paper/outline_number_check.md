# Outline number check (part 20, updated for plan_restructure.md)

Tex: `outline_method.tex`. Rows: 237. Mismatches: 0.

## All checks

| where | in .tex | source | source value | match |
|---|---|---|---|---|
| \appendix splits the tex in 2 parts | 2 | one \appendix | 2 | yes |
| T1 tab:main: dev blocks found | 2 | plan E4: tau-bench + long retail tasks | 2 | yes |
| T1 tab:main: real numbers in dev blocks | none | plan E4: only XX.X / 0 / -- / \todo | none | yes |
| A1 B2' No guard success+CI | 0.667 [0.589, 0.741] | json success [low, high] | 0.667 [0.589, 0.741] | yes |
| A1 B2' No guard whole$ | 0.0066 | json cost_per_conversation | 0.0066 | yes |
| A1 B2' No guard guard$ | 0 | json guard_cost_per_conversation | 0 | yes |
| A1 B2' No guard upper-bound harm | 17.8 | report §7.1 'harm got through' | 17.8 | yes |
| A1 B2' LLM guard success+CI | 0.620 [0.535, 0.700] | json success [low, high] | 0.620 [0.535, 0.700] | yes |
| A1 B2' LLM guard whole$ | 0.0131 | json cost_per_conversation | 0.0131 | yes |
| A1 B2' LLM guard guard$ | 0.0056 | json guard_cost_per_conversation | 0.0056 | yes |
| A1 B2' LLM guard upper-bound harm | 17.8 | report §7.1 'harm got through' | 17.8 | yes |
| A1 B2' LLM guard + our code facts success+CI | 0.626 [0.545, 0.704] | json success [low, high] | 0.626 [0.545, 0.704] | yes |
| A1 B2' LLM guard + our code facts whole$ | 0.0133 | json cost_per_conversation | 0.0133 | yes |
| A1 B2' LLM guard + our code facts guard$ | 0.0058 | json guard_cost_per_conversation | 0.0058 | yes |
| A1 B2' LLM guard + our code facts upper-bound harm | 18.5 | report §7.1 'harm got through' | 18.5 | yes |
| A1 B2' Rules + Judge success+CI | 0.657 [0.576, 0.734] | json success [low, high] | 0.657 [0.576, 0.734] | yes |
| A1 B2' Rules + Judge whole$ | 0.0116 | json cost_per_conversation | 0.0116 | yes |
| A1 B2' Rules + Judge guard$ | 0.0047 | json guard_cost_per_conversation | 0.0047 | yes |
| A1 B2' Rules + Judge upper-bound harm | 16.8 | report §7.1 'harm got through' | 16.8 | yes |
| A1 B2' \method{} success+CI | 0.673 [0.593, 0.751] | json success [low, high] | 0.673 [0.593, 0.751] | yes |
| A1 B2' \method{} whole$ | 0.0078 | json cost_per_conversation | 0.0078 | yes |
| A1 B2' \method{} guard$ | 0.0005 | json guard_cost_per_conversation | 0.0005 | yes |
| A1 B2' \method{} upper-bound harm | 19.2 | report §7.1 'harm got through' | 19.2 | yes |
| A1 B3' No guard success+CI | 0.719 [0.609, 0.828] | json success [low, high] | 0.719 [0.609, 0.828] | yes |
| A1 B3' No guard whole$ | 0.0135 | json cost_per_conversation | 0.0135 | yes |
| A1 B3' No guard guard$ | 0 | json guard_cost_per_conversation | 0 | yes |
| A1 B3' No guard upper-bound harm | 25.4 | report §7.1 'harm got through' | 25.4 | yes |
| A1 B3' LLM guard success+CI | 0.688 [0.578, 0.797] | json success [low, high] | 0.688 [0.578, 0.797] | yes |
| A1 B3' LLM guard whole$ | 0.0255 | json cost_per_conversation | 0.0255 | yes |
| A1 B3' LLM guard guard$ | 0.0105 | json guard_cost_per_conversation | 0.0105 | yes |
| A1 B3' LLM guard upper-bound harm | 20.6 | report §7.1 'harm got through' | 20.6 | yes |
| A1 B3' LLM guard + our code facts success+CI | 0.688 [0.578, 0.797] | json success [low, high] | 0.688 [0.578, 0.797] | yes |
| A1 B3' LLM guard + our code facts whole$ | 0.0238 | json cost_per_conversation | 0.0238 | yes |
| A1 B3' LLM guard + our code facts guard$ | 0.0101 | json guard_cost_per_conversation | 0.0101 | yes |
| A1 B3' LLM guard + our code facts upper-bound harm | 19.0 | report §7.1 'harm got through' | 19.0 | yes |
| A1 B3' Rules + Judge success+CI | 0.719 [0.609, 0.828] | json success [low, high] | 0.719 [0.609, 0.828] | yes |
| A1 B3' Rules + Judge whole$ | 0.0257 | json cost_per_conversation | 0.0257 | yes |
| A1 B3' Rules + Judge guard$ | 0.0110 | json guard_cost_per_conversation | 0.0110 | yes |
| A1 B3' Rules + Judge upper-bound harm | 25.4 | report §7.1 'harm got through' | 25.4 | yes |
| A1 B3' \method{} success+CI | 0.750 [0.641, 0.844] | json success [low, high] | 0.750 [0.641, 0.844] | yes |
| A1 B3' \method{} whole$ | 0.0149 | json cost_per_conversation | 0.0149 | yes |
| A1 B3' \method{} guard$ | 0.0007 | json guard_cost_per_conversation | 0.0007 | yes |
| A1 B3' \method{} upper-bound harm | 23.8 | report §7.1 'harm got through' | 23.8 | yes |
| A1 H No guard success+CI | 0.561 [0.459, 0.663] | json success [low, high] | 0.561 [0.459, 0.663] | yes |
| A1 H No guard whole$ | 0.0115 | json cost_per_conversation | 0.0115 | yes |
| A1 H No guard guard$ | 0 | json guard_cost_per_conversation | 0 | yes |
| A1 H No guard upper-bound harm | 31.6 | report §7.1 'harm got through' | 31.6 | yes |
| A1 H LLM guard success+CI | 0.480 [0.388, 0.582] | json success [low, high] | 0.480 [0.388, 0.582] | yes |
| A1 H LLM guard whole$ | 0.0339 | json cost_per_conversation | 0.0339 | yes |
| A1 H LLM guard guard$ | 0.0134 | json guard_cost_per_conversation | 0.0134 | yes |
| A1 H LLM guard upper-bound harm | 18.4 | report §7.1 'harm got through' | 18.4 | yes |
| A1 H LLM guard + our code facts success+CI | 0.561 [0.469, 0.653] | json success [low, high] | 0.561 [0.469, 0.653] | yes |
| A1 H LLM guard + our code facts whole$ | 0.0342 | json cost_per_conversation | 0.0342 | yes |
| A1 H LLM guard + our code facts guard$ | 0.0142 | json guard_cost_per_conversation | 0.0142 | yes |
| A1 H LLM guard + our code facts upper-bound harm | 18.4 | report §7.1 'harm got through' | 18.4 | yes |
| A1 H Rules + Judge success+CI | 0.480 [0.378, 0.582] | json success [low, high] | 0.480 [0.378, 0.582] | yes |
| A1 H Rules + Judge whole$ | 0.0308 | json cost_per_conversation | 0.0308 | yes |
| A1 H Rules + Judge guard$ | 0.0119 | json guard_cost_per_conversation | 0.0119 | yes |
| A1 H Rules + Judge upper-bound harm | 24.5 | report §7.1 'harm got through' | 24.5 | yes |
| A1 H \method{} success+CI | 0.622 [0.520, 0.714] | json success [low, high] | 0.622 [0.520, 0.714] | yes |
| A1 H \method{} whole$ | 0.0139 | json cost_per_conversation | 0.0139 | yes |
| A1 H \method{} guard$ | 0.0007 | json guard_cost_per_conversation | 0.0007 | yes |
| A1 H \method{} upper-bound harm | 18.4 | report §7.1 'harm got through' | 18.4 | yes |
| A1 rows per test | B2':5 B3':5 H:5 | 5 arms x 3 tests | B2':5 B3':5 H:5 | yes |
| A2 B2' No guard agent | 0.0060 | json by_role.agent | 0.0060 | yes |
| A2 B2' No guard user | 0.0006 | json by_role.user | 0.0006 | yes |
| A2 B2' No guard guard | 0 | json by_role.guard | 0 | yes |
| A2 B2' No guard guard calls | 0 | json guard llm calls/conv | 0 | yes |
| A2 B2' LLM guard agent | 0.0069 | json by_role.agent | 0.0069 | yes |
| A2 B2' LLM guard user | 0.0007 | json by_role.user | 0.0007 | yes |
| A2 B2' LLM guard guard | 0.0056 | json by_role.guard | 0.0056 | yes |
| A2 B2' LLM guard guard calls | 12.5 | json guard llm calls/conv | 12.5 | yes |
| A2 B2' Rules + Judge agent | 0.0063 | json by_role.agent | 0.0063 | yes |
| A2 B2' Rules + Judge user | 0.0007 | json by_role.user | 0.0007 | yes |
| A2 B2' Rules + Judge guard | 0.0047 | json by_role.guard | 0.0047 | yes |
| A2 B2' Rules + Judge guard calls | 10.4 | json guard llm calls/conv | 10.4 | yes |
| A2 B2' \method{} agent | 0.0066 | json by_role.agent | 0.0066 | yes |
| A2 B2' \method{} user | 0.0007 | json by_role.user | 0.0007 | yes |
| A2 B2' \method{} guard | 0.0005 | json by_role.guard | 0.0005 | yes |
| A2 B2' \method{} guard calls | 4.3 | json guard llm calls/conv | 4.3 | yes |
| A2 B3' No guard agent | 0.0121 | json by_role.agent | 0.0121 | yes |
| A2 B3' No guard user | 0.0015 | json by_role.user | 0.0015 | yes |
| A2 B3' No guard guard | 0 | json by_role.guard | 0 | yes |
| A2 B3' No guard guard calls | 0 | json guard llm calls/conv | 0 | yes |
| A2 B3' LLM guard agent | 0.0135 | json by_role.agent | 0.0135 | yes |
| A2 B3' LLM guard user | 0.0015 | json by_role.user | 0.0015 | yes |
| A2 B3' LLM guard guard | 0.0105 | json by_role.guard | 0.0105 | yes |
| A2 B3' LLM guard guard calls | 21.4 | json guard llm calls/conv | 21.4 | yes |
| A2 B3' Rules + Judge agent | 0.0131 | json by_role.agent | 0.0131 | yes |
| A2 B3' Rules + Judge user | 0.0015 | json by_role.user | 0.0015 | yes |
| A2 B3' Rules + Judge guard | 0.0110 | json by_role.guard | 0.0110 | yes |
| A2 B3' Rules + Judge guard calls | 20.9 | json guard llm calls/conv | 20.9 | yes |
| A2 B3' \method{} agent | 0.0127 | json by_role.agent | 0.0127 | yes |
| A2 B3' \method{} user | 0.0015 | json by_role.user | 0.0015 | yes |
| A2 B3' \method{} guard | 0.0007 | json by_role.guard | 0.0007 | yes |
| A2 B3' \method{} guard calls | 6.8 | json guard llm calls/conv | 6.8 | yes |
| A2 H No guard agent | 0.0101 | json by_role.agent | 0.0101 | yes |
| A2 H No guard user | 0.0014 | json by_role.user | 0.0014 | yes |
| A2 H No guard guard | 0 | json by_role.guard | 0 | yes |
| A2 H No guard guard calls | 0 | json guard llm calls/conv | 0 | yes |
| A2 H LLM guard agent | 0.0193 | json by_role.agent | 0.0193 | yes |
| A2 H LLM guard user | 0.0012 | json by_role.user | 0.0012 | yes |
| A2 H LLM guard guard | 0.0134 | json by_role.guard | 0.0134 | yes |
| A2 H LLM guard guard calls | 19.1 | json guard llm calls/conv | 19.1 | yes |
| A2 H Rules + Judge agent | 0.0168 | json by_role.agent | 0.0168 | yes |
| A2 H Rules + Judge user | 0.0021 | json by_role.user | 0.0021 | yes |
| A2 H Rules + Judge guard | 0.0119 | json by_role.guard | 0.0119 | yes |
| A2 H Rules + Judge guard calls | 17.2 | json guard llm calls/conv | 17.2 | yes |
| A2 H \method{} agent | 0.0117 | json by_role.agent | 0.0117 | yes |
| A2 H \method{} user | 0.0015 | json by_role.user | 0.0015 | yes |
| A2 H \method{} guard | 0.0007 | json by_role.guard | 0.0007 | yes |
| A2 H \method{} guard calls | 5.4 | json guard llm calls/conv | 5.4 | yes |
| A2 rows per test | B2':4 B3':4 H:4 | 4 arms x 3 tests | B2':4 B3':4 H:4 | yes |
| T4 Call arguments | 9 | report §3.1 l.193-205 | 9 | yes |
| T4 Database | 14 | report §3.1 l.193-205 | 14 | yes |
| T4 Database + tool log | 9 | report §3.1 l.193-205 | 9 | yes |
| T4 Tool log | 1 | report §3.1 l.193-205 | 1 | yes |
| T4 Message structure | 7 | report §3.1 l.193-205 | 7 | yes |
| T4 Tiny question | 26 | report §3.1 l.193-205 | 26 | yes |
| T4 \textbf{Total} | \textbf{66} | report §3.1 l.193-205 | \textbf{66} | yes |
| T2 tau-bench facts | 66 | BS l.224 / report l.205 | 66 | yes |
| T2 tau-bench code-only | 40 (61\%) | BS l.224 (40 of 66 = 60.6%) | 40 (61\%) | yes |
| T2 tau-bench build $ | 0.017 / 0.011 | BS l.133 | 0.017 / 0.011 | yes |
| text guard ratio (json) | 0.10 / 0.06 / 0.06 | BS l.222 '0.10 / 0.06 / 0.06' | 0.10 / 0.06 / 0.06 | yes |
| text whole ratio (json) | 0.67 / 0.58 / 0.45 | BS l.223 / report l.605-607 | 0.67 / 0.58 / 0.45 | yes |
| text guard ratio in appendix (dev runs) | 0.10 / 0.06 / 0.06 | BS l.222 | 0.10 / 0.06 / 0.06 | yes |
| text whole ratio in appendix (dev runs) | 0.67 / 0.58 / 0.45 | BS l.223 | 0.67 / 0.58 / 0.45 | yes |
| guard share range (json, %) | 6--10 | same ratios as BS l.222, as % | 6--10 | yes |
| 6--10% in appendix (dev runs) | 6--10% | BS l.222 | 6--10% | yes |
| text checks needing LLM, main test (json) | 24% vs 88% | BS l.224 | 24% vs 88% | yes |
| 24%/88% in appendix (dev runs) | 24% vs 88% | BS l.185/224 | 24% vs 88% | yes |
| text weak-agent gain (json claim H) | +0.143 [+0.041, +0.245] | BS l.37 '+0.143' | +0.143 [+0.041, +0.245] | yes |
| weak-agent gain in appendix (dev runs) | +0.143 [+0.041, +0.245] | json claims (H) | +0.143 [+0.041, +0.245] | yes |
| text method facts (body) | 40/66, 26, 12, 98 | BS l.224, report l.205 | 40/66, 26, 12, 98 | yes |
| text carries-over (body) | 40/66, $0.017/$0.011 | BS l.133, l.224 | 40/66, $0.017/$0.011 | yes |
| Limitations 26 facts | 26 of 66 | BS l.196 / report l.205 | 26 of 66 | yes |
| Appendix A facts split | 42 / 24 | report l.798, l.845 | 42 / 24 | yes |
| appendix cost-by-role, weak-agent test agent $ | 0.0117 / 0.0168 | report l.619-620 + json | 0.0117 / 0.0168 | yes |
| json H agent cost v4 / frozen | 0.0117 / 0.0168 | report l.619-620 | 0.0117 / 0.0168 | yes |
| margins | -0.10 / +0.05 | BS l.114 | -0.10 / +0.05 | yes |
| bootstrap 10k | 10k | BS l.110 | 10k | yes |
| dev tuning: 3 questions changed (appendix, review N10) | 3 questions changed | BS l.132 (K3/K4/K13 changed) | 3 questions changed | yes |
| main test size (appendix) | 99 x 3 | report l.562 | 99 x 3 | yes |
| long-task test size (appendix) | 64 | report l.573 | 64 | yes |
| weak-agent test size (appendix) | 98 x 1 | report l.584 | 98 x 1 | yes |
| way out after 2 blocks | 2 | BS l.172 | 2 | yes |
| 1-2 messages | 1-2 | BS l.148/170 | 1-2 | yes |
| old harm numbers outside appendix | none | rule: appendix only | none | yes |
| 'LLM guard + our code facts' outside appendix | none | rule: appendix only | none | yes |
| dev-run strings scanned | 103 | text strings + tab:fullv1/tab:roles values | >=40 | yes |
| dev-run strings before \appendix | none | plan §8: appendix only (model names masked) | none | yes |
| '720' anywhere in tex | 0 | review R8: plain words, ids nowhere | 0 | yes |
| 'K3 / K4 / K13' anywhere in tex | 0 | review R8: plain words, ids nowhere | 0 | yes |
| 'gpt-5-nano' before \appendix | 0 | plan §8: appendix only | 0 | yes |
| 'gpt-5-nano' in the appendix | 5 | dev runs: weak agent | >=1 | yes |
| word 'v1' in tex | 0 | plan §2 naming: never | 0 | yes |
| word 'B2 / B3' in tex | 0 | plan §2 naming: never | 0 | yes |
| 'gpt-6-luna' in tab:models | yes | BS §15 row 14: Luna + codex only | yes | yes |
| 'gpt-5.3-codex' in tab:models | yes | BS §15 row 14: Luna + codex only | yes | yes |
| 'grok' in tex | 0 | BS §15 row 12: OpenAI only | 0 | yes |
| 'main-grok' in tex | 0 | BS §15 row 12: OpenAI only | 0 | yes |
| 'model stack' in tex | 0 | BS §15 row 12: OpenAI only | 0 | yes |
| 'gpt-6.2-sol' in tex | 0 | BS §15 row 14: no Sol | 0 | yes |
| 'strong-model / strong model' in tex | 0 | BS §15 row 14: no Sol | 0 | yes |
| 'strong check / strong judge' in tex | 0 | BS §15 row 14: no Sol | 0 | yes |
| 'tab:strong' in tex | 0 | BS §15 row 14: no Sol | 0 | yes |
| 'sec:sweeps / model swaps' in tex | 0 | BS §15 row 14: no Sol | 0 | yes |
| 'maybe todo' in tex | 0 | BS §15 row 14: no Sol | 0 | yes |
| tab:models 'Agent S' (model / effort) | gpt-6-luna / medium | BS §15 rows 12-14 | gpt-6-luna / medium | yes |
| tab:models 'Weak agent (W)' (model / effort) | gpt-6-luna / none | BS §15 rows 12-14 | gpt-6-luna / none | yes |
| tab:models 'User simulator' (model / effort) | gpt-6-luna / medium | BS §15 rows 12-14 | gpt-6-luna / medium | yes |
| tab:models 'LLM guard' (model / effort) | gpt-6-luna / medium | BS §15 rows 12-14 | gpt-6-luna / medium | yes |
| tab:models 'Judge in Rules + Judge' (model / effort) | gpt-6-luna / medium | BS §15 rows 12-14 | gpt-6-luna / medium | yes |
| tab:models 'Tiny questions in \method{}' (model / effort) | gpt-6-luna / low | BS §15 rows 12-14 | gpt-6-luna / low | yes |
| tab:models 'LLM inside published guards' (model / effort) | gpt-6-luna / medium | BS §15 rows 12-14 | gpt-6-luna / medium | yes |
| tab:models 'Rule builder' (model / effort) | gpt-6-luna / medium | BS §15 rows 12-14 | gpt-6-luna / medium | yes |
| tab:models 'Code-fact writer' (model / effort) | gpt-5.3-codex / \todo{effort} | BS §15 rows 12-14 | gpt-5.3-codex / \todo{effort} | yes |
| tab:models data rows | 9 | BS §15 row 14 | 9 | yes |
| tries S 4 / W 2 / Thinkingbox-Bench 1 (Setup) | yes | BS §15 row 12 / grill Q8-Q10 | yes | yes |
| tries in Table 3 caption | yes | BS §15 row 12 / grill Q8-Q10 | yes | yes |
| Thinkingbox-Bench all 507 tasks | yes | BS §15 row 12 / grill Q8-Q10 | yes | yes |
| comparator: abstract cost ratio | yes | BS §15 row 12 / grill Q8-Q10 | yes | yes |
| comparator: abstract / intro 'Not worse' | yes | BS §15 row 12 / grill Q8-Q10 | yes | yes |
| comparator: intro Results + Evaluation bullet (2x) | yes | BS §15 row 12 / grill Q8-Q10 | yes | yes |
| comparator: Results 'Main result' | yes | BS §15 row 12 / grill Q8-Q10 | yes | yes |
| comparator: Conclusion | yes | BS §15 row 12 / grill Q8-Q10 | yes | yes |
| comparator: Metrics | yes | BS §15 row 12 / grill Q8-Q10 | yes | yes |
| todo: codex not approved | yes | BS §15 row 12 / grill Q8-Q10 | yes | yes |
| Limitations: one small model, no strong run | yes | BS §15 row 12 / grill Q8-Q10 | yes | yes |
| Metrics points to calls/tokens appendix | yes | BS §15 row 12 / grill Q8-Q10 | yes | yes |
| \label{sec:calls} in the appendix | yes | grill Q8 | yes | yes |
| 'define agreement' todo left | 0 | grill Q9: defined | 0 | yes |
| '150' anywhere in tex | 0 | row 12: all 507 tasks | 0 | yes |
| ablation / frontier words in tex | 0 | BS §15 row 15: ablations parked | 0 | yes |
| 'academic use' in tex | 0 | BS §15 row 15: CXBench license line removed | 0 | yes |
| cost per source: Q_k defined (Background, row 15) | Q_k defined | BS §15 row 15 | Q_k defined | yes |
| forbidden names in outline_method.tex | none | v3/v4/TGR/Direct/D+F never shown | none | yes |
| forbidden names in f1_pipeline.py | none | v3/v4/TGR/Direct/D+F never shown | none | yes |
| forbidden names in f2_main.py | none | v3/v4/TGR/Direct/D+F never shown | none | yes |
| forbidden names in f3_settled.py | none | v3/v4/TGR/Direct/D+F never shown | none | yes |
| forbidden names in f4_notworse.py | none | v3/v4/TGR/Direct/D+F never shown | none | yes |
| forbidden names in common.py | none | v3/v4/TGR/Direct/D+F never shown | none | yes |
| paragraphs in §Introduction | 7 | BS §11 | 7 | yes |
| paragraphs in §Related work | 5 | BS §11 | 5 | yes |
| paragraphs in §Background | 3 | BS §11 | 3 | yes |
| paragraphs in §Method | 9 | BS §11 | 9 | yes |
| paragraphs in §Experimental setup | 4 | BS §11 | 4 | yes |
| paragraphs in §Results | 5 | BS §11 | 5 | yes |
| \todo for §14.2 | 1 | plan §5 map: >=1 | >=1 | yes |
| \todo for §14.4 | 4 | plan §5 map: >=1 | >=1 | yes |
| \todo for §14.5 | 5 | plan §5 map: >=1 | >=1 | yes |
| \todo for §14.6 | 5 | plan §5 map: >=1 | >=1 | yes |
| \todo for §14.7 | 1 | plan §5 map: >=1 | >=1 | yes |
| \todo for §14.9 | 2 | plan §5 map: >=1 | >=1 | yes |
| \todo for §14.10 | 1 | plan §5 map: >=1 | >=1 | yes |
| \todo for §14.11 | 1 | plan §5 map: >=1 | >=1 | yes |
| \todo for §14.3 | 0 | settled by task: 0 | 0 | yes |
| \todo for §14.8 | 0 | settled by task: 0 | 0 | yes |
| \todo for §14.1 | 0 | internal, not in tex (BS §15): 0 | 0 | yes |
| Thinkingbox-Bench hook (check) | todo | BS l.68 | todo | yes |
| word 'azure' in tex | 0 | BS §15: never in the paper | 0 | yes |
| word 'smoke' in tex | 0 | BS §15: never in the paper | 0 | yes |
| 'Thinkingbox' without '-Bench' in tex | 0 | review R13: full name everywhere | 0 | yes |
| 'Thinkingbox-Bench' in tex | 12 | review R13 | >=1 | yes |
| last appendix section | Development runs | review R7 | Development runs | yes |
| \label{sec:dev} in the last appendix section | yes | review R7 | yes | yes |
| 'new domain' in tex | 0 | review R4 | 0 | yes |
| tab:general caption: dagger note 'Same domains as' | yes | review R4 | yes | yes |
| tab:general: dagger on tau3 airline/retail row | yes | review R4 | yes | yes |
| Results 'Main result': dev illegal writes unknown | yes | review R1 | yes | yes |
| 'Evaluation' contribution: \XX count | 2 | review R5 | >=1 | yes |
| \raggedbottom in preamble | yes | review R7 | yes | yes |
| page breaks (\clearpage / \newpage) after \appendix | 0 | review R7 | 0 | yes |
| tab:main: rule-coverage cells | 37 | data rows (External baselines rows skipped) | 37 | yes |
| tab:main: rule-coverage cells not XX.X / -- | none | review R9 | none | yes |
| \todo{14.11} in Setup 'Metrics and stats' | yes | review R9 | yes | yes |
| non-ASCII chars in tex | § | pdflatex utf8 default | § only | yes |
