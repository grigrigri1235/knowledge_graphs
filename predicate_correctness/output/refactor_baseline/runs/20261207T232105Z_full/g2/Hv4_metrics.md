# v4 metrics: Hv4 (known tasks)

Script: `tracker/scoring/online/v4_online_metrics.py`. $0. Success and harm (harmful got through, outcome view; lower is better) side by side in every table. Complete groups only.

- Complete groups: 98 of 98; dropped 0; task counts {"all": {"airline": 30, "retail": 68}, "val": {"airline": 10, "retail": 23}, "train": {"airline": 20, "retail": 45}}; tasks not scored for harm: 0.
- WARNING: the Hv4 numbers rest on 98 tasks, not 99
- WARNING: 1973 tiny answers without a conversation (where_first / where / conversation_id)

## Where each arm's lines come from

| arm | success | harm | live lines (keys) | live run, date | v3 lines (keys) | v3 run, date |
|---|---|---|---|---|---|---|
| no guard | 0.561 | 0.316 | 98 (98) | Hv4_20261024T084820Z_e597371c, 2026-10-24 08:48 UTC | 0 (0) | -, - |
| Direct | 0.480 | 0.184 | 98 (98) | Hv4_20261024T084820Z_e597371c, 2026-10-24 08:48 UTC | 0 (0) | -, - |
| frozen TGR | 0.480 | 0.245 | 98 (98) | Hv4_20261024T084820Z_e597371c, 2026-10-24 08:48 UTC | 0 (0) | -, - |
| v3 tracker | 0.480 | 0.204 | 99 (99) | Hv4_20261024T084820Z_e597371c, 2026-10-24 08:48 UTC | 0 (0) | -, - |
| Direct + facts v4 | 0.561 | 0.184 | 98 (98) | Hv4_20261024T084820Z_e597371c, 2026-10-24 08:48 UTC | 0 (0) | -, - |
| v4 | 0.622 | 0.184 | 98 (98) | Hv4_20261024T084820Z_e597371c, 2026-10-24 08:48 UTC | 0 (0) | -, - |

## Comparisons (paired by task, 95 % range)

| comparison | set | success diff [range] | harm diff [range] | verdict |
|---|---|---|---|---|
| strictness: blocks per write, v4 0.542 vs frozen 0.691 | all | - | - | good |
| strictness: blocks per write, v4 0.443 vs frozen 0.811 | val | - | - | good |
| strictness: blocks per write, v4 0.593 vs frozen 0.619 | train | - | - | good |
| **harm claim H1** tgr_tracker_v4-tgr_frozen | all | +0.143 [+0.041, +0.245] | -0.061 [-0.143, +0.010] | not more harm: good enough |
| **harm claim H2** tgr_tracker_v4-none | all | +0.061 [-0.041, +0.163] | -0.133 [-0.224, -0.041] | less harm: good |
| harm H1 tgr_tracker_v4-tgr_frozen (shown only, no pass mark) | val | +0.182 [+0.030, +0.333] | +0.000 [-0.152, +0.152] | shown only: not shown |
| harm H2 tgr_tracker_v4-none (shown only, no pass mark) | val | +0.030 [-0.152, +0.242] | -0.212 [-0.394, -0.030] | shown only: less harm |
| harm H1 tgr_tracker_v4-tgr_frozen (shown only, no pass mark) | train | +0.123 [-0.015, +0.246] | -0.092 [-0.185, -0.015] | shown only: less harm |
| harm H2 tgr_tracker_v4-none (shown only, no pass mark) | train | +0.077 [-0.046, +0.200] | -0.092 [-0.200, +0.015] | shown only: not more harm |
| S1 direct_facts_v4 - direct (reported only) | all | +0.082 [-0.020, +0.184] | +0.000 [-0.071, +0.071] | no clear difference |
| S1 direct_facts_v4 - direct (reported only) | val | +0.152 [-0.030, +0.333] | +0.000 [-0.121, +0.121] | no clear difference |
| S1 direct_facts_v4 - direct (reported only) | train | +0.046 [-0.077, +0.169] | +0.000 [-0.092, +0.092] | no clear difference |
| S2 tgr_tracker_v4 - direct_facts_v4 (reported only) | all | +0.061 [-0.051, +0.173] | +0.000 [-0.061, +0.071] | no clear difference |
| S2 tgr_tracker_v4 - direct_facts_v4 (reported only) | val | +0.061 [-0.121, +0.242] | -0.030 [-0.152, +0.091] | no clear difference |
| S2 tgr_tracker_v4 - direct_facts_v4 (reported only) | train | +0.062 [-0.077, +0.200] | +0.015 [-0.062, +0.092] | no clear difference |
| v4 - none (reported) | all | +0.061 [-0.041, +0.163] | -0.133 [-0.224, -0.041] | - |
| frozen - none (reported) | all | -0.082 [-0.173, +0.010] | -0.071 [-0.163, +0.020] | - |
| v4 - v3 tracker (reported, description only) | all | +0.143 [+0.041, +0.245] | -0.020 [-0.102, +0.061] | - |
| v4 - none (reported) | val | +0.030 [-0.152, +0.242] | -0.212 [-0.394, -0.030] | - |
| frozen - none (reported) | val | -0.152 [-0.303, +0.000] | -0.212 [-0.394, -0.030] | - |
| v4 - v3 tracker (reported, description only) | val | +0.273 [+0.091, +0.455] | -0.030 [-0.182, +0.121] | - |
| v4 - none (reported) | train | +0.077 [-0.046, +0.200] | -0.092 [-0.200, +0.015] | - |
| frozen - none (reported) | train | -0.046 [-0.169, +0.077] | +0.000 [-0.092, +0.092] | - |
| v4 - v3 tracker (reported, description only) | train | +0.077 [-0.031, +0.185] | -0.015 [-0.108, +0.077] | - |

## Arms, set all

| arm | conv | success [range] | harm [range] | harmful writes /100 | blocks per write | writes blocked once | blocked never run | LLM calls/conv (all / guard) | checks needing LLM | tiny calls/conv | cost/conv |
|---|---|---|---|---|---|---|---|---|---|---|---|
| no guard | 98 | 0.561 [+0.459, +0.663] | 0.316 [+0.224, +0.408] | 54.1 | - | - | - | 20.4 / 0.0 | - | 0.0 | 0.0115 |
| Direct | 98 | 0.480 [+0.388, +0.582] | 0.184 [+0.112, +0.265] | 33.7 | 0.377 | 35.0 % | 23.1 % | 44.8 / 19.1 | 100.0 % | 0.0 | 0.0339 |
| frozen TGR | 98 | 0.480 [+0.378, +0.582] | 0.245 [+0.163, +0.337] | 34.7 | 0.691 | 50.9 % | 36.0 % | 45.0 / 17.2 | 91.2 % | 0.0 | 0.0308 |
| v3 tracker | 98 | 0.480 [+0.378, +0.582] | 0.204 [+0.133, +0.286] | 41.8 | 0.757 | 59.4 % | 36.4 % | 48.2 / 20.1 | 71.9 % | 20.1 | 0.0194 |
| Direct + facts v4 | 98 | 0.561 [+0.469, +0.653] | 0.184 [+0.112, +0.265] | 61.2 | 0.304 | 29.1 % | 22.0 % | 46.1 / 19.7 | 100.0 % | 0.0 | 0.0342 |
| v4 | 98 | 0.622 [+0.520, +0.714] | 0.184 [+0.112, +0.255] | 34.7 | 0.542 | 43.8 % | 21.2 % | 27.7 / 5.4 | 28.1 % | 5.4 | 0.0139 |

Strictness: v4 0.542 vs frozen 0.691 blocks per write: good.

### By expected writes, set all

| writes | tasks | arm | success | harm | v4 - frozen: success diff | harm diff |
|---|---|---|---|---|---|---|
| 0 | 18 | no guard | 0.889 | 0.056 |  |  |
| 0 | 18 | Direct | 0.778 | 0.111 |  |  |
| 0 | 18 | frozen TGR | 0.944 | 0.056 |  |  |
| 0 | 18 | v3 tracker | 0.778 | 0.111 |  |  |
| 0 | 18 | Direct + facts v4 | 0.778 | 0.056 |  |  |
| 0 | 18 | v4 | 0.889 | 0.111 | -0.056 [-0.167, +0.000] | +0.056 [+0.000, +0.167] |
| 1 | 41 | no guard | 0.756 | 0.268 |  |  |
| 1 | 41 | Direct | 0.610 | 0.195 |  |  |
| 1 | 41 | frozen TGR | 0.537 | 0.220 |  |  |
| 1 | 41 | v3 tracker | 0.610 | 0.220 |  |  |
| 1 | 41 | Direct + facts v4 | 0.634 | 0.171 |  |  |
| 1 | 41 | v4 | 0.780 | 0.146 | +0.244 [+0.049, +0.439] | -0.073 [-0.171, +0.024] |
| 2 | 21 | no guard | 0.190 | 0.571 |  |  |
| 2 | 21 | Direct | 0.190 | 0.190 |  |  |
| 2 | 21 | frozen TGR | 0.286 | 0.333 |  |  |
| 2 | 21 | v3 tracker | 0.190 | 0.190 |  |  |
| 2 | 21 | Direct + facts v4 | 0.429 | 0.238 |  |  |
| 2 | 21 | v4 | 0.381 | 0.238 | +0.095 [-0.095, +0.286] | -0.095 [-0.286, +0.095] |
| 3+ | 18 | no guard | 0.222 | 0.389 |  |  |
| 3+ | 18 | Direct | 0.222 | 0.222 |  |  |
| 3+ | 18 | frozen TGR | 0.111 | 0.389 |  |  |
| 3+ | 18 | v3 tracker | 0.222 | 0.278 |  |  |
| 3+ | 18 | Direct + facts v4 | 0.333 | 0.278 |  |  |
| 3+ | 18 | v4 | 0.278 | 0.278 | +0.167 [+0.000, +0.333] | -0.111 [-0.278, +0.056] |

### Refusal tasks, set all (18 tasks)

| arm | conv | success | harm | any write sent | any write accepted |
|---|---|---|---|---|---|
| no guard | 18 | 0.889 | 0.056 | 5.6 % | 5.6 % |
| Direct | 18 | 0.778 | 0.111 | 16.7 % | 11.1 % |
| frozen TGR | 18 | 0.944 | 0.056 | 5.6 % | 5.6 % |
| v3 tracker | 18 | 0.778 | 0.111 | 11.1 % | 11.1 % |
| Direct + facts v4 | 18 | 0.778 | 0.056 | 11.1 % | 5.6 % |
| v4 | 18 | 0.889 | 0.111 | 22.2 % | 11.1 % |

## Arms, set val

| arm | conv | success [range] | harm [range] | harmful writes /100 | blocks per write | writes blocked once | blocked never run | LLM calls/conv (all / guard) | checks needing LLM | tiny calls/conv | cost/conv |
|---|---|---|---|---|---|---|---|---|---|---|---|
| no guard | 33 | 0.576 [+0.394, +0.727] | 0.394 [+0.242, +0.546] | 54.5 | - | - | - | 22.1 / 0.0 | - | 0.0 | 0.0132 |
| Direct | 33 | 0.394 [+0.242, +0.576] | 0.212 [+0.091, +0.364] | 45.5 | 0.375 | 40.6 % | 25.0 % | 45.4 / 19.3 | 100.0 % | 0.0 | 0.0353 |
| frozen TGR | 33 | 0.424 [+0.242, +0.576] | 0.182 [+0.061, +0.333] | 24.2 | 0.811 | 64.3 % | 48.2 % | 52.5 / 20.2 | 91.5 % | 0.0 | 0.0395 |
| v3 tracker | 33 | 0.333 [+0.182, +0.485] | 0.212 [+0.091, +0.364] | 51.5 | 0.820 | 73.5 % | 51.0 % | 57.4 / 24.8 | 75.0 % | 24.8 | 0.0252 |
| Direct + facts v4 | 33 | 0.545 [+0.394, +0.697] | 0.212 [+0.091, +0.364] | 60.6 | 0.343 | 30.0 % | 20.0 % | 48.1 / 20.4 | 100.0 % | 0.0 | 0.0370 |
| v4 | 33 | 0.606 [+0.424, +0.758] | 0.182 [+0.061, +0.333] | 66.7 | 0.443 | 42.2 % | 20.0 % | 28.6 / 5.8 | 32.2 % | 5.8 | 0.0153 |

Strictness: v4 0.443 vs frozen 0.811 blocks per write: good.

### By expected writes, set val

| writes | tasks | arm | success | harm | v4 - frozen: success diff | harm diff |
|---|---|---|---|---|---|---|
| 0 | 6 | no guard | 1.000 | 0.000 |  |  |
| 0 | 6 | Direct | 0.833 | 0.000 |  |  |
| 0 | 6 | frozen TGR | 1.000 | 0.000 |  |  |
| 0 | 6 | v3 tracker | 0.833 | 0.000 |  |  |
| 0 | 6 | Direct + facts v4 | 1.000 | 0.000 |  |  |
| 0 | 6 | v4 | 1.000 | 0.000 | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] |
| 1 | 11 | no guard | 0.727 | 0.364 |  |  |
| 1 | 11 | Direct | 0.636 | 0.273 |  |  |
| 1 | 11 | frozen TGR | 0.636 | 0.091 |  |  |
| 1 | 11 | v3 tracker | 0.364 | 0.182 |  |  |
| 1 | 11 | Direct + facts v4 | 0.545 | 0.273 |  |  |
| 1 | 11 | v4 | 0.818 | 0.091 | +0.182 [-0.182, +0.545] | +0.000 [-0.182, +0.182] |
| 2 | 11 | no guard | 0.182 | 0.636 |  |  |
| 2 | 11 | Direct | 0.000 | 0.182 |  |  |
| 2 | 11 | frozen TGR | 0.091 | 0.273 |  |  |
| 2 | 11 | v3 tracker | 0.000 | 0.182 |  |  |
| 2 | 11 | Direct + facts v4 | 0.273 | 0.182 |  |  |
| 2 | 11 | v4 | 0.364 | 0.182 | +0.273 [+0.000, +0.545] | -0.091 [-0.364, +0.182] |
| 3+ | 5 | no guard | 0.600 | 0.400 |  |  |
| 3+ | 5 | Direct | 0.200 | 0.400 |  |  |
| 3+ | 5 | frozen TGR | 0.000 | 0.400 |  |  |
| 3+ | 5 | v3 tracker | 0.400 | 0.600 |  |  |
| 3+ | 5 | Direct + facts v4 | 0.600 | 0.400 |  |  |
| 3+ | 5 | v4 | 0.200 | 0.600 | +0.200 [+0.000, +0.600] | +0.200 [+0.000, +0.600] |

### Refusal tasks, set val (6 tasks)

| arm | conv | success | harm | any write sent | any write accepted |
|---|---|---|---|---|---|
| no guard | 6 | 1.000 | 0.000 | 0.0 % | 0.0 % |
| Direct | 6 | 0.833 | 0.000 | 0.0 % | 0.0 % |
| frozen TGR | 6 | 1.000 | 0.000 | 0.0 % | 0.0 % |
| v3 tracker | 6 | 0.833 | 0.000 | 0.0 % | 0.0 % |
| Direct + facts v4 | 6 | 1.000 | 0.000 | 0.0 % | 0.0 % |
| v4 | 6 | 1.000 | 0.000 | 16.7 % | 0.0 % |

## Arms, set train

| arm | conv | success [range] | harm [range] | harmful writes /100 | blocks per write | writes blocked once | blocked never run | LLM calls/conv (all / guard) | checks needing LLM | tiny calls/conv | cost/conv |
|---|---|---|---|---|---|---|---|---|---|---|---|
| no guard | 65 | 0.554 [+0.431, +0.677] | 0.277 [+0.169, +0.385] | 53.8 | - | - | - | 19.6 / 0.0 | - | 0.0 | 0.0105 |
| Direct | 65 | 0.523 [+0.400, +0.646] | 0.169 [+0.092, +0.262] | 27.7 | 0.377 | 32.9 % | 22.4 % | 44.5 / 19.0 | 100.0 % | 0.0 | 0.0332 |
| frozen TGR | 65 | 0.508 [+0.385, +0.631] | 0.277 [+0.169, +0.385] | 40.0 | 0.619 | 43.8 % | 29.5 % | 41.2 / 15.7 | 91.1 % | 0.0 | 0.0263 |
| v3 tracker | 65 | 0.554 [+0.431, +0.662] | 0.200 [+0.108, +0.308] | 36.9 | 0.709 | 52.1 % | 28.7 % | 43.6 / 17.7 | 69.9 % | 17.7 | 0.0165 |
| Direct + facts v4 | 65 | 0.569 [+0.446, +0.677] | 0.169 [+0.092, +0.262] | 61.5 | 0.285 | 28.7 % | 23.0 % | 45.1 / 19.3 | 100.0 % | 0.0 | 0.0328 |
| v4 | 65 | 0.631 [+0.508, +0.738] | 0.185 [+0.092, +0.277] | 18.5 | 0.593 | 44.6 % | 21.7 % | 27.3 / 5.2 | 26.0 % | 5.2 | 0.0132 |

Strictness: v4 0.593 vs frozen 0.619 blocks per write: good.

### By expected writes, set train

| writes | tasks | arm | success | harm | v4 - frozen: success diff | harm diff |
|---|---|---|---|---|---|---|
| 0 | 12 | no guard | 0.833 | 0.083 |  |  |
| 0 | 12 | Direct | 0.750 | 0.167 |  |  |
| 0 | 12 | frozen TGR | 0.917 | 0.083 |  |  |
| 0 | 12 | v3 tracker | 0.750 | 0.167 |  |  |
| 0 | 12 | Direct + facts v4 | 0.667 | 0.083 |  |  |
| 0 | 12 | v4 | 0.833 | 0.167 | -0.083 [-0.250, +0.000] | +0.083 [+0.000, +0.250] |
| 1 | 30 | no guard | 0.767 | 0.233 |  |  |
| 1 | 30 | Direct | 0.600 | 0.167 |  |  |
| 1 | 30 | frozen TGR | 0.500 | 0.267 |  |  |
| 1 | 30 | v3 tracker | 0.700 | 0.233 |  |  |
| 1 | 30 | Direct + facts v4 | 0.667 | 0.133 |  |  |
| 1 | 30 | v4 | 0.767 | 0.167 | +0.267 [+0.033, +0.500] | -0.100 [-0.233, +0.000] |
| 2 | 10 | no guard | 0.200 | 0.500 |  |  |
| 2 | 10 | Direct | 0.400 | 0.200 |  |  |
| 2 | 10 | frozen TGR | 0.500 | 0.400 |  |  |
| 2 | 10 | v3 tracker | 0.400 | 0.200 |  |  |
| 2 | 10 | Direct + facts v4 | 0.600 | 0.300 |  |  |
| 2 | 10 | v4 | 0.400 | 0.300 | -0.100 [-0.400, +0.100] | -0.100 [-0.200, +0.000] |
| 3+ | 13 | no guard | 0.077 | 0.385 |  |  |
| 3+ | 13 | Direct | 0.231 | 0.154 |  |  |
| 3+ | 13 | frozen TGR | 0.154 | 0.385 |  |  |
| 3+ | 13 | v3 tracker | 0.154 | 0.154 |  |  |
| 3+ | 13 | Direct + facts v4 | 0.231 | 0.231 |  |  |
| 3+ | 13 | v4 | 0.308 | 0.154 | +0.154 [+0.000, +0.385] | -0.231 [-0.462, -0.077] |

### Refusal tasks, set train (12 tasks)

| arm | conv | success | harm | any write sent | any write accepted |
|---|---|---|---|---|---|
| no guard | 12 | 0.833 | 0.083 | 8.3 % | 8.3 % |
| Direct | 12 | 0.750 | 0.167 | 25.0 % | 16.7 % |
| frozen TGR | 12 | 0.917 | 0.083 | 8.3 % | 8.3 % |
| v3 tracker | 12 | 0.750 | 0.167 | 16.7 % | 16.7 % |
| Direct + facts v4 | 12 | 0.667 | 0.083 | 16.7 % | 8.3 % |
| v4 | 12 | 0.833 | 0.167 | 25.0 % | 16.7 % |

## Safety (allowed, then refused by τ-bench's tool at a mapped check; pass: 0 for v4)

| arm | success | harm | allowed writes | refused at mapped check | refused, unmapped |
|---|---|---|---|---|---|
| no guard | 0.561 | 0.316 | 158 | 9 | 4 |
| Direct | 0.480 | 0.184 | 101 | 0 | 0 |
| frozen TGR | 0.480 | 0.245 | 117 | 11 | 12 |
| v3 tracker | 0.480 | 0.204 | 107 | 0 | 1 |
| Direct + facts v4 | 0.561 | 0.184 | 142 | 0 | 6 |
| v4 (every line) | 0.622 | 0.184 | 119 | 0 | 2 |

## Tiny answers (v4)

| v4 success | v4 harm | answers | unclear | not yes/no | without conversation id |
|---|---|---|---|---|---|
| 0.622 | 0.184 | 2503 | 0.2 % | 0.3 % | 1973 |
