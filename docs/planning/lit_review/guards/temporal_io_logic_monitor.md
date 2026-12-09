# Temporal I/O Logic monitor (RNCM)
- **Paper:** *Runtime Verification of Large Language Model Agents Under Temporal Input/Output Logic* · Abhishek Kulkarni, Bastien Bernath, Anuj Tambwekar, Vele Tosevski, Aditya Karan, Leif Hancox-Li, Tim G. J. Rudner · **NeurIPS 2026 workshop posters, not main track.** Two listings, two OpenReview IDs:
  - https://neurips.cc/virtual/2026/171506: workshop "AI for Verifiable Coding: Human-Aligned Collaborative Agents for Autoformalization, Proofs, and Heuristics" · OpenReview CJunOPUKkn
  - https://neurips.cc/virtual/2026/165390: Trustworthy AI for Good (AI4GOOD) workshop · OpenReview CJ7XghFkZi
  - No arXiv version found (arXiv API title and phrase search: 0 hits). Affiliations not listed.
- **Full text: NOT READ.** OpenReview PDF and forum pages return a browser challenge (403) for both IDs. This note rests on the **two NeurIPS abstracts only**. Everything past the abstract is tagged [not read].
- **Code:** none found (no link on either NeurIPS page; none in search).
- **Family:** temporal logic / deontic (I/O logic) runtime monitor. LLM grounds propositions, automaton decides (hybrid).

## 1. What and how
- Two-stage "neurosymbolic" pipeline (abstract):
  1. An LLM grounds each utterance into atomic propositions.
  2. RNCM (Runtime Norm Compliance Monitor), a deterministic automata-theoretic monitor built from temporal I/O specifications, decides compliance.
- Norms can span many turns and include **contrary-to-duty (CTD)** norms: "if you broke duty X, you must now do repair Y". Listing 165390 adds a *graded* compliance semantics that tracks progress along reparation CTD chains.
- What it checks: an agent's compliance with "operational policies" in conversations.
- When: "runtime verification" and "anytime correctness" suggest a verdict after each turn. Whether it runs **before** a tool call, and whether it can **block**, is [not read]. The abstract says it monitors conversations, so it may be a pure monitor, not an enforcer.
- Where norms come from (hand-written vs LLM-formalized), who writes them, how many for retail: [not read].
- Grounding model, prompt, and which propositions: [not read].

## 2. Strengths: what we can take
- **Same split as ours.** The LLM does only grounding (fact values); code (an automaton) does all reasoning. This is independent support for our "LLM sets facts, code decides" design.
- **Error finding (165390 abstract):** "all errors come from proposition grounding". This matches our finding that the gap is fact extraction, not rule logic. Citable as outside evidence.
- **Temporal / ordering norms as a first-class type.** Example: "must confirm before write", "after a failed auth, must not do X until re-auth". We encode ordering inside code facts (tool log, DB + tool log). An automaton per norm could make these facts cleaner and give a formal story.
- **CTD / reparation norms.** Example: "if you offered compensation without being asked, you must retract". We have no notion of repair after a violation; we just block. Worth a sentence in related work.
- **Formal guarantees:** soundness, completeness, anytime correctness, linear in #norms. Our rule engine is a truth table checked against TGR (00_our_method §4.2), with no formal claims. Their framing could help us phrase ours.

## 3. Weaknesses
- Grounding is the single point of failure, by their own finding. If the LLM grounds every utterance into all propositions, cost grows with turns × propositions [not read: exact grounding scheme].
- Formal norm writing in temporal I/O logic needs an expert. Who pays this per domain is unknown [not read].
- Evaluated on retail only, and on conversations, not live agents (abstract). No evidence of blocking or of the effect on task success.
- Workshop papers, no code: hard to reproduce or run.

## 4. Our edge
- **Cost per check.** We ask 12 tiny yes/no questions, only when a code key fires and cheap word screens fail, over 1-2 code-picked messages (~4-7 calls/conv). Their grounder reads every utterance [likely; not read]. If so, we should be cheaper.
- **Enforcement.** We block before the write with a fix-it message and have an escape to human transfer. Theirs is a monitor; pre-execution blocking is [not read].
- **Measured on live agents.** We report task success + harm with and without the guard (B2', B3', H). They report judge-vs-monitor accuracy on conversations [likely; not read].
- **Code facts.** 40 of our 66 facts need no LLM (args, replayed DB, tool log). Their abstract says the LLM grounds utterances. Whether tool calls/DB are grounded by code is [not read].
- **Where THEY beat US:** real temporal logic and CTD semantics with proofs; norms are richer than our 1-fact rules (82/98). Their "all errors from grounding" result is cleaner evidence than ours. They are a more principled formalism; we are more engineered and measured.

## 5. Reported results
- Benchmark: **τ-bench retail conversations** (version v1 vs τ² [not read]).
- Claim: "significantly outperforms" **six open- and closed-weight frontier LLM-as-judge baselines** (abstract). Which models, metric (accuracy/F1?), numbers: [not read].
- Error analysis: all errors from proposition grounding (165390 abstract).
- Theory: sound, complete, anytime correct; RNCM scales linearly in #norms (abstract).
- Task success, false blocks, cost ($), latency, grounding model: [not read]; probably not reported, since it looks like an offline monitor study.
- **Comparable to ours?** Partly. Same benchmark family and domain (τ-bench retail), same LLM-grounds / code-decides split, same opponent (LLM judge). But it appears to be offline accuracy on fixed conversations versus judges, not a live guard measured on task success and harm. Ours covers airline + retail. Their numbers cannot be put next to ours without the full text.

## 6. Runnable as an arm in our paper?
- Code: none found. Licence: n/a.
- Domain out of the box: retail norms exist in the paper [not read: published?].
- Port effort: **high**. We would rebuild RNCM from the paper, write temporal I/O norms for airline + retail, build a grounder, and wire in pre-call blocking (may not exist).
- Verdict: **not runnable**. Cite as the closest formal cousin. Contact the authors for full text / code if we need a head-to-head.

## Sources read
- https://neurips.cc/virtual/2026/171506 (abstract page)
- https://neurips.cc/virtual/2026/165390 (abstract page)
- Web search snippets (abstract text, "graded compliance semantics over reparation CTD chains")
- Tried, failed (OpenReview challenge 403): https://openreview.net/pdf?id=CJunOPUKkn, https://openreview.net/forum?id=CJunOPUKkn, https://openreview.net/pdf?id=CJ7XghFkZi, api2.openreview.net
- arXiv API searches (title phrase, "Runtime Norm Compliance Monitor", authors Rudner+Kulkarni): 0 results
