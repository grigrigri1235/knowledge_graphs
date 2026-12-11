# Style lens: word choice and register

## What the vocabulary is
- Verbs are plain and physical: "reads", "sets", "drops", "hands off", "checks", "blocks", "runs", "fires". Few nominalizations.
- Almost no hedge words or intensifiers. Certainty is carried by the `\src{1..5}` markers, not by adverbs. "likely" and "may" appear only with `\src{5}`.
- Jargon is rare and usually explained at first use: "a Datalog engine (a rule language)", "the Z3 solver (a logic checker)", "Dafny (a program verifier)", "`pass^1` (the share of tasks solved on one try)". Cedar gets a whole "What Cedar is" paragraph with an example.
- Concrete examples carry abstractions: "forbid a refund over 500", "``I want a refund'' and ``I do not want a refund'' both match the word ``refund''".
- Evaluative words are blunt and flat: "This is a big bottleneck.", "The generated code is unreliable.", "The tests are thin."

## (a) Preserve
1. Plain verbs ("sets", "drops", "reads") and everyday nouns.
2. Parenthetical glosses on first use of a technical name.
3. Fixed entry skeleton: "How it works / Weakness and trade-offs / Ours / Idea to take". Fixed headings are fine. They are navigation.
4. Concrete example after each abstract claim.
5. Flat bad news: "It has no defense against injected instructions."
6. The `\src` marker system for certainty.
7. Exact names kept exact: `action_confirmed`, `Before`, `delete_file`.

## (b) Hurt
Where the line falls: a repeated word is fine when it is a defined term used the same way every time. It hurts when a defined term has synonyms, or when a stock phrase replaces an argument.

### Term drift (one thing, several names)
| Thing | Names found |
|---|---|
| Facts needing the conversation | "facts that need the conversation's meaning", "meaning facts", "conversation facts", "dialogue facts", "facts about the dialogue", "meaning rule" (label) |
| Our small question | "tiny yes/no question", "small yes/no question", "quoted yes/no question", "checked yes/no questions", "checked path" |
| The baseline | "TGR", "Rules + Judge", "the baseline guard", "one large LLM judge", "one broad LLM call", "free-form judge" |
| What is checked | "tool call", "call", "action", "write", "write tool call", "proposed call" |
| The rule | "rule", "check", "spec", "policy item", "assertion", "deny rule" |
| Work by people | "hand work", "manual work", "human effort", "by hand", "hand-written", "manual validation" |
| Keyword matching | "keywords", "word lists", "cue words", "keyword matchers", "text patterns", "set phrases", "exact words" |
| The thing reviewed | "guard", "method", "toolkit", "engine", "system", "paper", "rival", "design" |
| Earlier calls | "tool log", "log of earlier tool calls", "trace", "trajectory", "call trace", "causal history", "history rule" |
| User agrees | "consent", "agreed", "approved", "said go ahead", "a yes", "confirmed" |
| Attack | "injected instructions", "prompt injection", "injection", "hidden text" |
| LLM that wrote our rules | "an LLM agent" (the same word "agent" also means the guarded agent) |

"Stronger" is the one comparison word for all rivals. That is good. But the things compared change: "stronger on cost", "stronger on other axes", "stronger in several places".

### Stock phrases that stand in for reasoning
- "This may not be practical for a company with many policies that change often" (FORGE, Symbolic, Agent-C, AgentSpec, section 5 intro). It is pasted unchanged.
- "The major weakness is hand work fitted to one benchmark" (FORGE, Symbolic). Same.
- "The hours are not reported" (four times).
- "So the rules may be tuned to this benchmark" (five-plus times).
- "Ours." blocks that restate "tiny yes/no question ... quote ... code checks" in every entry.

### Other
- Connectors: "So" is the main connector and is often used where the link is not a consequence ("So it keeps the rules ToolGuard skips.").
- "Ours" for our guard is clear. "Its" and "it" after a list of rivals sometimes lose the referent: "It has a soundness result ... It repairs a call".
- Compressed noun strings: "fact code", "block message", "check path", "would-be violations".

## Rules for an editor
1. Pick one name per thing, define it once, never vary it. Use: *meaning fact*, *yes/no question*, *tool call* (for what is checked), *rule* (for logic), *hand-written* (for human effort), *keyword match*.
   Before: "tiny yes/no question ... quoted yes/no question ... checked path"
   After: "yes/no question" every time. Say "with a quote check" only when the check matters.
2. Define "meaning fact" in section 1 and drop "conversation facts", "dialogue facts".
   Before: "Facts about the dialogue come from hand-written C++ keyword matchers"
   After: "Meaning facts come from hand-written C++ keyword matchers"
3. Name the baseline once ("TGR, which this review calls Rules + Judge") and use only one label afterward.
4. Keep "agent" for the guarded agent. Write "an LLM" for the one that drafted our rules.
   Before: "The rules were written once by an LLM agent"
   After: "An LLM wrote the rules once"
5. Replace a repeated stock sentence by a clause that names the concrete fact in that entry.
   Before: "This may not be practical for a company with many policies that change often."
   After: "Agent-C needs expert-written query functions per domain, so a company with many changing policies would need to rewrite them often." State the shared caveat once in the section intro.
6. When "So" is not a real consequence, use the right connector or merge the clauses.
   Before: "Our guard sets these conversation facts with a tiny yes/no question. ... So it keeps the rules ToolGuard skips."
   After: "Our guard sets these facts with a yes/no question, so it can keep the rules ToolGuard skips."
7. Give each comparison a stated axis. "Stronger" is fine if it is followed by a noun.
   Before: "FORGE is stronger in several places."
   After: "FORGE is stronger on cost (no LLM call), speed (under 1 ms) and guarantees."
8. Gloss every technical name once, in the same form: "X (a Y)". Missing: Rego, YAML, temporal logic, soundness, token-level repair, Datalog is glossed.
   Before: "It has a soundness result relative to the spec."
   After: "It proves the guard never allows a call that breaks the spec."
9. Replace compressed noun strings with a verb phrase when first used.
   Before: "would-be violations", "check path"
   After: "calls that would have been blocked", "the path a call takes through the checks"
10. Re-name the subject at the start of each "Ours" and "Idea" block instead of "It" after two rivals.
