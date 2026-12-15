# Readability review of the sent lit review (Opus 5.5, 2026-12-11)

Advisor said (Hebrew, translated): "A great start, but it needs work to become readable. Put it in Overleaf, then I can comment in the text."

Opus verdict: sides with the advisor. Sentences are clear one by one, but the whole is hard to follow: no setup, no summary, little thread between sections. The author reads it fine because the author knows the project.

Problems, most important first:
1. No introduction: opens with "Answer" to an unstated question. Never says what deterministic governance is, why guard tool calls, what tau-bench is, how methods were picked. Fix: half a page before Answer (problem, question, scope/search, roadmap).
2. Project before field (section 1): TGR, "Rules + Judge", ShieldAgent, facts, writes hit the reader first. Fix: short "our setting" box, or move after the survey; one name for TGR.
3. No comparison table (method, who writes rules, how conversation facts are set, LLM at run time, benchmark, code public). NOTE: user earlier said no big table unless extremely clear.
4. Choppy, repetitive style: "may not be practical for a company with many policies..." ~6 times, "hours are not reported" ~5 times. Fix: shared weaknesses once per section intro; merge sentences so the "because" shows.
5. Undefined project terms: meaning fact, code fact, history rule, write, checked quote; also temporal logic, model checking, soundness relative to spec, token-level repair, Rego, trust score. Fix: define once, or short glossary.
6. Superscript source markers look like footnotes and clash with citation numbers; key only in footer. Fix: explain once in intro, mark fewer claims, or use letters. NOTE: user asked for these markers.
7. "Ours" and "Idea to take" assume project knowledge; Microsoft "why not just use this toolkit?" note reads defensive; idea list has no conclusion; no closing synthesis of open gaps. NOTE: user removed ranking text on purpose.
8. Section names ("Fixed rules on the call", "Order and obligations") not explained; add one sentence on the grouping.

Works well: same template per method; clean figures with one color code; candid, specific weaknesses; answer up front.
