# Paper B: rules and knowledge (Thakkallapelly et al., I3CTCON 2026)
Pages are PDF pages 1-7. Page 3 = Sec III, p4-5 = Sec IV.

## 1. Source of rules
- Not specified. No expert authoring, no mining, no text extraction, no learning of rules is described.
- p3: the KB "encodes domain knowledge, working policy and operational safety". That is all.
- No rule example appears anywhere. No domain, dataset, or rule count is given (Results p5-6 are only bar charts, Figs 2-5).

## 2. Form of rules (p3, Sec III.C)
- K = {O, R}. O = ontology (entities, relations). R = set of logical rules.
- Also named: "relational constraints", knowledge graph (abstract, p2).
- Rule syntax: not specified. Only `pre(r)` (a precondition set) is used, p5.
- Context = dynamic subset of active symbols: K_t ⊆ K.

## 3. Grounding neural output to symbols
- x_t = f_θ(o_t) (p3-4). Neural net maps observation to a latent vector.
- G_t = φ(x_t) (p3-4). φ maps continuous features to discrete predicates.
- φ is never defined. Not specified: thresholds, classifier heads, embeddings, how it is trained.
- Only grounding signal given: p_t = softmax(g(x_t)) (p5). g is not defined.
- Text says "differentiable reasoners or constraint based inference" link neural and logic (p3). No equation, no choice made.

## 4. Context-based selection and weighting
- Context inference: Ĉ_t = R(G_t, K_t) (p4). R is not defined beyond "applies logical rules, ontological relationships, constraints".
- Priority weight: w(r_i) ∈ [0,1] (p4-5). Higher = safety critical or context relevant. Lower = advisory.
- How w is set: not specified. Fixed or learned: not specified.
- Use of w: only a run order under compute limits. Higher weight rules run first (p5).
- Activation: R_t = { r ∈ R | pre(r) ⊆ G_t } (p5). Only rules whose preconditions are all in the active symbols fire.
- Selection is symbolic matching. Context does not change weights in any stated equation.

## 5. Decision with rules
- a_t = argmax_{a∈A} U(a | C_t) (p3). U = utility of "task rewards, rule compliance, contextual priorities". Form of U: not specified.
- Constrained version (p4): a_t = argmax_{a∈A} U(a | Ĉ_t) s.t. a ⊨ R_t.
- So rules act as hard constraints on the action set. Rule compliance also sits inside U. How both are combined: not specified.

## 6. Conflicts and uncertainty
- Rule conflicts: no mechanism. Weights imply a priority order, but no conflict resolution, no consistency check, no tie rule.
- Claims "logical consistency" (abstract, Sec IV) with no method.
- Neural uncertainty (p5): if max(p_t) < δ then invoke safety policy (conservative action or stricter symbolic constraints).
- δ value: not specified. Safety policy content: not specified.
- Deadline D (p4): T_total = T_n + T_g + T_s + T_d ≤ D. If missed, "graceful degradation": reduce symbolic depth and scope, keep critical safety rules. How "critical" is decided: not specified (likely the weight w, but not stated).
- Result p6: deadline 30 ms, proposed model 24 ms.

## 7. Updates over time
- Context update: C_{t+1} = Ψ(C_t, a_t, o_{t+1}) (p3-4). Ψ not defined.
- Text (p3): feedback "refines neural representations and activates or deactivates symbolic rules".
- So the update only toggles which existing rules are active. It does not add, edit, or delete rules.
- Weights w and the ontology O are not stated to change.
- Incremental reasoning (p5): only context fragments changed between t-1 and t are recomputed.
- Claims lifelong learning and drift resilience (p4). No mechanism shown.

## 8. Explanation trace (p5)
- E_t = ⟨G_t, R_t, Ĉ_t, a_t⟩. Logs active symbols, fired rules, context, action.

## Gap table
| Question | Answer |
|---|---|
| Rule origin | not specified |
| Rule syntax | not specified (logic + ontology + KG named) |
| Grounding φ | named only |
| Weight w source | not specified |
| Conflict handling | none |
| Threshold δ | not specified |
| Rule learning/mining | none |
| Rule add/delete online | none (only on/off) |
| Evaluation of rules | none (no rule-level ablation) |
