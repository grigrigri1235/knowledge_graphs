# Paper C: Neuro-Symbolic AI for Context-Aware Real-Time Decision Making (I3CTCON 2026, 7 pp)

## 1. Evidence

**What they ran (p.5-6, Figs 2-5):** four systems compared: pure neural, pure symbolic, hybrid non-context-aware, proposed.

| Metric | Neural | Symbolic | Hybrid | Proposed |
|---|---|---|---|---|
| Accuracy % (Fig 2) | 85.2 | 78.6 | 88.9 | 93.7 |
| Latency ms (Fig 3) | 18 | 55 | 28 | 24 (limit 30) |
| Accuracy over time under drift (Fig 4) | 86 to 65 | n/a | 88 to 79 | ~94 to 92.1 |
| Explainability 0-5 (Fig 5) | 1.2 | 4.8 | 3.2 | 4.7 |

**Quality: very weak.**
- No dataset, task, domain, sensor type, or size is named. "Realistic representative real-time conditions" is all we get.
- No baseline is specified. We are not told which network, which rule set, or which hybrid.
- No hardware, no training setup, no hyperparameters, no code, no seeds, no variance, no significance tests.
- The "explainability score" has no definition. It is not stated who or what scored it.
- Fig 4 gives no drift definition. The symbolic baseline is missing from it.
- The "hybrid non-context-aware" baseline is the only ablation. Rule priority, selective activation, incremental reasoning, the uncertainty gate, and the feedback loop are never tested alone.
- The latency numbers have no stage breakdown (T_n, T_g, T_s, T_d), although the paper defines one.
- Compression (pruning, quantization, distillation) is claimed to keep accuracy. No numbers are given.
- The numbers look like a clean ordering made to fit the story. The proposed method wins every row except explainability, where it loses slightly to the symbolic baseline.
- Some references look unrelated to the claims (two heart/liver ML papers cited for neural weaknesses, a serverless survey for real-time context).
- The "Dr. Reddy's / Elevance" style author mix suggests a low-rigor venue. Not checked.

**Reproducible: no.** Treat it as a design sketch, not as evidence.

## 2. Transferable ideas (domain-free)

| # | Pattern | Page | Concreteness |
|---|---|---|---|
| 1 | Four layers: perception, knowledge base, integration, decision. Closed loop: actions change the next observation. | 3 | sketch |
| 2 | A learned model maps raw input to a feature vector. A grounding function turns the features into a set of discrete symbols (predicates). | 3-4 | sketch (phi never defined) |
| 3 | The model outputs probabilities or confidences. These feed the symbolic stage. | 3-4 | sketch |
| 4 | The knowledge base is an ontology plus a rule set. Only a dynamic subset is "active" at time t. | 3 | sketch |
| 5 | Symbolic reasoning derives a context state from active symbols plus active rules. | 4 | sketch |
| 6 | Pick the action that maximizes a utility, subject to rule compliance (rules as hard constraints, task reward in the utility). | 3-4 | sketch (equation only) |
| 7 | Context update function: next context = f(context, action, next observation). Rules switch on or off from feedback. | 3-4 | sketch |
| 8 | Latency budget: total time = sum of stage times, must stay under deadline D. | 4 | concrete (formula) |
| 9 | Graceful degradation: if the deadline is at risk, cut reasoning depth or scope. Safety rules are never cut. | 4 | buzzword-ish (no mechanism) |
| 10 | Each rule has a priority weight in [0,1]. High weight runs first. Under low compute, only the important ones run. | 4-5 | sketch (weights not learned or set by any stated method) |
| 11 | Context-triggered activation: a rule fires only if its preconditions are a subset of the current symbols. | 5 | concrete (set formula) |
| 12 | Incremental reasoning: update only the context fragments that changed between t-1 and t. | 5 | sketch |
| 13 | Uncertainty gate: if max class probability < threshold delta, switch to a conservative safety policy or stricter rules. | 5 | concrete (one rule), but delta is not chosen or tuned |
| 14 | Explanation trace per decision = (active symbols, fired rules, inferred context, action). Logged or shown live. | 5-6 | concrete (tuple) |
| 15 | Model compression (pruning, 8-bit quantization, distillation) to cut the neural stage's time. | 4 | buzzword (standard, no detail) |
| 16 | Differentiable reasoners or constraint inference to link continuous nets to discrete logic. | 3 | buzzword only |
| 17 | Lifelong context learning and drift resilience from the feedback loop. | 3-4 | buzzword only |

## Most usable
Ideas 11, 13, 14, and 8 are the most concrete and cheap to try. Idea 10 is useful only if the weights come from somewhere. Ideas 16 and 17 are claims with no mechanism.
