# Architecture of "Neuro Symbolic AI for Context-Aware Decision Making in Real Time Systems" (I3CTCON 2026)

Page numbers are PDF pages. Four modules (p3): neural perception, symbolic knowledge, integration, decision engine. Closed loop (p3). Fig 1 is the only diagram.

## Data flow (Sec. IV.A, p4)
o_t -> f_theta -> x_t -> phi -> S_t -> G(S_t, K_t) -> C_hat_t -> argmax U(a|C_hat_t) s.t. a satisfies R_t -> a_t -> Psi -> C_{t+1}

## Components

| # | Component | In | Out | Learned or hand-written | Equation (page) |
|---|---|---|---|---|---|
| 1 | Neural perception | raw observation o_t (sensors, streams) | latent feature x_t; "probabilistic or confidence-weighted" output | Learned. theta trained how: not specified | x_t = f_theta(o_t) (p3). CNN, RNN or Transformer "depending on modality" |
| 2 | Symbol grounding | x_t | S_t, set of active symbolic concepts/predicates | Not specified. Likely learned, no text says so | phi: x_t -> S_t (p3). Mechanism not given: no threshold, no classifier head, no vocabulary |
| 3 | Knowledge base | none (static input) | K = {O, R}; ontology O, logical rules R | Presumably hand-written. Authoring not stated | K_t subset of K = "dynamic subset of active symbols" (p3) |
| 4 | Rule scheduler | S_t, rules | R_t, the triggered rules | Weights w(r_i) in [0,1]: source not specified, "safety criticality and context relevance" (p4-5) | R_t = {r in R : pre(r) subset of S_t} (p5) |
| 5 | Symbolic/context reasoner | S_t, K_t | context state C_hat_t | Fixed engine | C_hat_t = G(S_t, K_t) (p4) |
| 6 | Decision engine | C_hat_t, R_t | action a_t | U is a "utility incorporating task rewards, rule compliance, contextual priorities" (p3). Form of U not given | a_t = argmax_{a in A} U(a given C_hat_t) s.t. a satisfies R_t (p4) |
| 7 | Uncertainty gate | x_t | switch to safety policy | Threshold delta: value not given | p_t = softmax(g(x_t)); if max(p_t) < delta, invoke safety policy (p5) |
| 8 | Explanation | S_t, R_t, C_hat_t, a_t | trace E_t | Automatic | E_t = <S_t, R_t, C_hat_t, a_t> (p5) |
| 9 | Feedback loop | C_t, a_t, o_{t+1} | C_{t+1} | Psi form not specified | C_{t+1} = Psi(C_t, a_t, o_{t+1}) (p3-4) |

## Details by part

**Rule format (not specified).**
- Rules are called "logical rules". The paper gives no syntax, language, or example rule.
- Only structure shown: a rule r has a precondition pre(r), a set of symbols (p5).
- The ontology O has "entities and relationships". No example is given.

**Inference engine (vague).**
- G is called "logical rules, ontological relationships, and constraints" (p4). No engine is named (no Prolog, Datalog, or similar).
- Sec. III.D says "differentiable reasoners or constraint based inference" (p3). It does not say which one is used.
- Incremental reasoning (p5): update only context fragments that changed between t-1 and t. No algorithm.

**Rule selection.**
- Context-triggered activation: a rule fires only if its preconditions match S_t.
- Priority: higher-weight rules run first. Under a compute shortfall, important rules go first.

**Latency (p4).**
- T_total = T_n + T_g + T_s + T_d <= D (hard deadline).
- If D cannot be met: "graceful degradation" by cutting symbolic depth and scope while keeping critical safety rules. No procedure is given.
- Compression for T_n: pruning, 8-bit quantization, distillation (p4). Generic.

**What is learned.**
- f_theta is the only clearly learned part.
- The feedback loop says it refines "neural parameters" and "activates or deactivates symbolic rules" (p3). No update rule, loss, or learning signal is given.
- Claim of "lifelong learning" and drift resilience (p4) has no mechanism behind it.
- The neural net is not trained through the symbolic part, and no loss mixes the two. No training section exists.

**Neural to symbol link.**
- This is the weakest point. Fig 1 and text only say phi "maps continuous representations to discrete symbolic predicates" (p4).
- How confidence from the softmax passes into symbols is not stated. S_t looks like a hard set.
- "Probabilistic neural evidence is combined with deterministic symbolic rules" (p3), with no combination formula.

**Context.**
- Context = a dynamic subset of active symbols K_t, plus C_hat_t derived by G.
- "Environment, time, semantic information" are listed (contributions, p2). No encoding of time or environment is given.

## Evaluation facts tied to the architecture (p6)
- Four systems: pure neural, pure symbolic, hybrid without context, proposed.
- Reported accuracy 85.2 / 78.6 / 88.9 / 93.7 percent. Latency 18 / 55 / 28 / 24 ms against a 30 ms limit.
- Drift test: accuracy falls to 92.1 percent for the proposed model. Explainability score is on a 0-5 scale.
- No dataset, task, domain, rule count, or implementation detail is named. The text never says what sensors or what actions were used.

## Summary of gaps
- No rule syntax or example rules.
- No grounding mechanism.
- No training procedure, loss, or rule-weight source.
- No named reasoner.
- No definitions of U, Psi, g, delta, D.
- Experiments are not reproducible from the text.
