# NOMOS code status (checked 2026-12-11)
Paper: arXiv:2610.11030 (v2 2026-10-14), https://arxiv.org/abs/2610.11030

## 1. Public?
- Code: NO. Compiler, extraction prompt, predicate evaluators, gate are withheld.
- Artifacts: YES. Zenodo "NOMOS Artifacts" v1.2, 2026-11-27, CC BY-NC 4.0, NOMOS-v1.2.zip (1.8 MB), authors all at Corners Co., Ltd. https://zenodo.org/doi/10.5281/zenodo.22123419
  Zenodo page: "The implementation itself is not included in the package."
  Contents: policies, compiled rule sets, compilation reports, audit sheets, revision analysis scripts. Raw transcripts on request to corresponding author.
- Search of web (title query): no GitHub/HF/PwC repo for it. github.com/nomos-spec/spec and github.com/safe-agentic-world/nomos are unrelated.
- Paper body contains no URLs except the Zenodo DOI.

## 2. Promise of release?
No. Reproducibility section: "The implementation is proprietary and is not being released". Also "Withheld is the proprietary implementation: the compiler"; "The per-predicate evaluators belong to the withheld gate implementation". Limitations (Sec 6): "the implementation is proprietary and not released, which limits what a third party can verify directly". Date: arXiv v2, 14 Oct 2026.

## 3. Main new idea (Introduction contributions, quotes truncated by fetch tool)
1. "We identify and characterize the defect classes that make naively coupling LLM-compiled rules ..."
2. "We present a four-pass compiler whose static verification repairs or rejects 36.7% (airline) and 13.2% (retail)" of candidate rules
3. "We introduce a zero-LLM behavioral preflight: replaying compiled rules over the recorded transcripts ..."
4. "We observe, and state as an equivalence over structural predicates, that injection-attack diversity collapses ..."
5. "On tau2-bench, the compiled gate cuts violations of the reference-encoded policy clauses among state-changing calls ..."
6. "On AgentDojo banking, the gate refuses every call toward the attacker's account"
Core idea: LLM extracts rules once; code statically checks them; runtime gate has no LLM.
