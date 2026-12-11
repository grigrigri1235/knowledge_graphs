# Style lens: section and entry flow (reader goal: learn the field, improve own method)

## What the flow IS

Every method entry has the same frame: `How it works.` / `Weakness and trade-offs.` / `Ours.` / `Idea to take.` Sections open with a 2-5 line scope note ("These methods check the tool name and the arguments of one call against a fixed rule set."). Source markers (`\src{1}`) end sentences. A closing list repeats the ideas with links. The body has long flat runs, for example Ours in FORGE: "It makes no LLM call. It checks in under a millisecond. It has a formal guarantee model. It was tested on all tasks of two domains with three frontier agents. Its code is public."

## (a) Preserve

1. Point-first openings that name the idea, not the paper: "The idea is simple: do not ask the model to judge a rule if code can check it." (Symbolic); "The idea is to keep untrusted text away from the part that decides what to do." (CaMeL).
2. Section scope notes that say what the group has in common and what to watch: "Two caveats come back in each entry. One is how the rules are written. The other is how facts about the conversation are set."
3. Ordinal walk-throughs tied to a figure: "First, the agent gets help before it acts... Second, the agent calls the write tool." This is the best flow in the text. Each step carries its reason.
4. Honest endings: "The hours are not reported." "No independent test of the toolkit was found." "Its latency is not measured."
5. Captions: color code stated once ("Orange steps use an LLM, blue steps are code."), plus one claim. Keep them.

## (b) Hurts, and where the line is

Short sentences work when each step stands alone (a procedure, a definition). They fail when the reader must supply the link: cause, contrast, or "so what".

1. **Weakness blocks are lists of findings, not an argument.** ToolGuard: "The LLM writes the rules and the code. But a human may review both. That is extra manual work." The "But" points the wrong way, and the third sentence is the real point, hidden.
2. **Ours is a spec sheet.** The reader can't tell why the listed strengths matter next to the weakness. Agent-C: "Agent-C is stronger on three points. Its check path has no LLM call. It has a soundness result relative to the spec." No sentence says what we give up or why we still differ.
3. **Same template, same sentences.** "The major weakness is hand work fitted to one benchmark." (FORGE, Symbolic). "This may not be practical for a company with many policies that change often" (5 times). A learner reads it as noise after the second time. The repeat belongs in the section note, once.
4. **Ideas to take float free.** "Report the guard's latency. FORGE reports its own. Ours is not measured." The reader doesn't learn what the method did that made the idea work, or what it costs. Sections 4-6 give ideas with no "why it helps us".
6. **No bridges between entries.** FORGE follows ToolGuard with no link ("hand-written keyword matchers" is the same weakness as ToolGuard's skipped rules). The learner must find the progression alone. Section 5 holds one entry, so it reads as an orphan.
8. **Figures sit at odd places.** `\input` falls mid-entry, after a paragraph that already narrates the figure. In Symbolic, the figure arrives after the steps, so it can't help read them.

## Rules for an editor

1. **Fuse the cause pair.** Before: "The LLM writes the rules and the code. But a human may review both. That is extra manual work." After: "The LLM writes the rules and the code, but a human may review both, so the manual work stays."
2. **Move the repeated sentence up.** Put "This may not be practical for a company with many policies that change often" in the Section 3 note once. In entries, say only what is specific ("about 2,700 lines of C++ per domain").
3. **End Weakness with one "so" sentence.** Before: "The matchers alone are about 2,700 lines of C++ per domain. The hours are not reported. This is a big bottleneck." After: "The matchers alone are about 2,700 lines of C++ per domain, and no hours are reported, so porting to a new domain is a large cost."
4. **Open each entry with one line of role.** Before (Agent-C): "Rules are written in a small language of temporal logic". After: "Agent-C checks the order of calls with temporal-logic rules. Rules are written in..." Say what it adds over the entry before.
5. **Turn Ours into one contrast.** Before: "Agent-C is stronger on three points. Its check path has no LLM call. It has a soundness result..." After: "Agent-C is stronger where we are weak: its check path has no LLM call and it has a soundness result relative to the spec. It can't read the user's words, which is our one gain."
6. **Give each Idea a reason.** Before: "Add a finish-time hook. It would catch steps promised but never done." Keep it, then add the cost: "It needs a check at the end of the run, which we do not have." State the effort and the gain in one sentence each.
7. **Add one bridge per entry.** Start the Weakness with a link to the earlier entry: "FORGE has the same hand-work problem as ToolGuard, but in the keyword matchers rather than the generated code." Do this for the first sentence only.
8. **Place figures before the walk-through.** Put the `\input` right after the sentence "Figure X follows one write", not after the steps. Add a first caption sentence naming the point: "Only the reader LLM sees tool text." (CaMeL does this well.)
