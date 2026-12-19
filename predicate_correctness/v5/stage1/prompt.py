"""Stage 1 prompt text and request. Contract: stage1.md, section Prompt (blocks P1-P11, U1-U4)."""
from __future__ import annotations

import json
from typing import TYPE_CHECKING

from v5 import draft, formula, splitter
from v5.ontology import names

if TYPE_CHECKING:
    from v5.draft import Rule
    from v5.ontology import O
    from v5.splitter import Chunk

PROMPT_VERSION: str = "s1-6"  # bumped on every prompt edit

_P1 = """## Task
You get one chunk of a policy, the O so far, and the rules written for earlier chunks.
Write rules over the items of O. Each rule says when a tool call is allowed.
Reuse an item of O before you add one.
Add an item or a subtype only when O has none that fits."""

_P2 = """## Output
Reply with one JSON object and nothing else. These are its top keys:
- `no_rule_reason`: string or null. Write it only when `rules` is empty. Say why the chunk has no rule.
- `rules`: list of rule objects: `id`, `action`, `condition`, `sentences`, `description`, `exception_of`, `exception_subtype`.
- `code_items`: list of objects: `name`, `expr`, `value_type`, `derived_from`, `sentences`, `about`.
- `question_items`: list of objects: `name`, `speaker`, `ask`, `definitions`, `yes_forms`, `no`, `default`, `key_args`, `skip`, `skip_value`, `on_unclear`, `second`, `sentences`, `about`.
- `subtypes`: list of objects: `name`, `parent`, `test_expr`, `test_item`, `sentences`, `about`.
- `helper_items`: list of objects: `name`, `params`, `docstring`, `python`, `sentences`, `about`.
`speaker`: one of {SPK}.
`value_type`: one of {VT}.
`on_unclear`: `block` or `allow`.
`skip`: a boolean name of O, or null. `skip_value`: true or false when `skip` is set, else null.
When `skip` is true, the question is not asked and the item takes `skip_value`. `skip_value: true` lets the action through without asking. Use it only where the policy waives the question.
`subtypes`: `parent` is a type or subtype of O. Set exactly one of `test_expr` and `test_item`. The other is null.
Every key of every object is present. A value you do not need is `null` (for a text) or `[]` (for a list).
Lists of text (`sentences`, `derived_from`, `definitions`, `yes_forms`, `no`, `key_args`, `params`) hold strings.
Do not write `chunk_id`. The runner sets it.
An empty list is fine for any part list."""
_P2 = (_P2.replace("{SPK}", ", ".join(f"`{x}`" for x in draft.SPEAKERS))
       .replace("{VT}", ", ".join(f"`{x}`" for x in draft.VALUE_TYPES)))

_P3 = """## Rules
Write one policy constraint per rule, with ids r1, r2, ... in this chunk.
So an exception waives only the constraint it names.
Condition: `NOT`, `AND`, `OR`, parentheses, `TRUE`, `FALSE`, and lower-case boolean names from O.
Action: the name of a tool of O, or `respond`.
Every part (rule, item, subtype, helper) cites sentence ids of this chunk in `sentences`.
An exception rule sets `exception_of` (the id of the parent rule). It also sets `exception_subtype` (a subtype of O), unless its action names no record; then `exception_subtype` is null. A rule that is not an exception sets both to null.
The parent has the same action. An exception of an exception is not allowed.
For a parent in this chunk write its local id (`r1`). For a parent from an earlier chunk write its global id from "Rules from earlier chunks" (`C1.r2`). A bare id always means this chunk.
Stage 2 rewrites the parent to `(parent) OR (exception_subtype AND exception condition)`. An exception only allows more. Write an extra restriction as its own rule, never as an exception.
For a sentence that says when an action is allowed or needed, first look for a rule on the same action, in "Rules from earlier chunks" and in this chunk.
- No such rule: write a rule. This holds for a sentence that states the only case for an action ("only when", "if and only if"). Never drop it because it has no parent.
- Such a rule exists, and the sentence adds one more allowed case to it: write an exception of that rule (its id), not a new rule. A second rule on the same action would only narrow.
- Such a rule exists, and the sentence limits the action further: write a new rule.
One sentence can speak about two actions: the agent cannot do one action in some case, and another action is needed or allowed in that case. Then write a part for each action. Go through the three cases above once for each action the sentence names. Citing the sentence on a rule of the first action does not cover the second action.
The part for the second action has this condition: the case the sentence states, and the user asks for the first action. A fact about a record the second call does not name reads the records shown so far.
For an action that names no record (no argument of the tool refers to a record; `respond` counts), set `exception_subtype` to null. Stage 2 then writes `(parent) OR (exception condition)`."""

_P4_HEAD = """## Names
A name you add is lower case, new to O, not a tool name, and not reserved.
Reserved names:"""

_P6 = """## Reading values
Read a field with `x['k']`. A missing key then blocks, and that is what we want.
Use `.get`, `exists` or `is None` only when the policy sentence speaks about absence.
The same holds for each argument element, for example the elements of `args['lines']`.
Field names are checked only in the shapes the check covers. A wrong key in an argument element is not caught."""

_P7 = """## Known limits
- `<` and `<=` on two texts compares letters, not numbers: `'1000' <= '90'` is True. Convert first.
- A bool counts 1 or 0 in `sum`.
- `date()` gives a date-time at midnight, and `today` has a clock time. So `date(x) == today` is always False.
- `date()` does not read the stored form with a `T`. `hours_since` does.
- A time window (within N hours of a stored time) is code: use `hours_since` as the formula language shows. Do not ask it.
- `derived_from` is computed by code. List the names you use. A wrong list is only a warning.
- `args and args['k'] > 5` blocks. Do not write it."""

_P8 = """## Events and arguments
For "the tool was called", use the `log_event` item of O.
A raw tool name inside `events(` must be an action name of O. A wrong name gives an always-empty list.
Build checks the name. A name that is not an O action makes the item a stub.
An item that reads `args['k']` serves only actions that have an argument `k`.
A question about one tool's argument cannot gate another tool.
A fact about a record the call does not name reads the records shown so far: `shown_all('type')`."""

_P9 = """## Helpers
Add a helper only when the language lacks the function. Usually `helper_items` is `[]`.
If you add one, do not change its arguments later.
Every path of a helper used as a test returns True or False.
Inside a helper, do not catch errors. A raised error already blocks. A caught error hides the fault."""

_P10 = """## Questions
You add a non-code item when a fact needs meaning, not data. The item is a yes/no question. A small, cheap LLM (the judge) answers it. The judge sees a span of chat that code picks, the key arguments of the pending call, and your question. The span starts a little before the last message that names the id of the thing being changed (at most the last 8 messages after the previous change to it). If nothing names it, the span is the last agent message and the last 2 user turns. If the call names no record (no argument refers to one), no id can anchor the span, so it holds the recent user and agent messages, up to a size cap. For a question whose quote comes from the agent, code also adds the agent messages after the previous change, up to the cap. A second try may use a wider span, from the first message that names it. It answers yes, no or unclear, plus a short exact quote. Code checks the quote. You get one shot: nobody tests or fixes your question before it is used.

Word every question so that "yes" allows the action. Never write `NOT` before a question item in a rule. Never write `not q` inside a code item.
A `skip` may not name a question item, directly or through a code item.
`second` is required, differs from `ask`, and is shorter than the rendered question.

## 1. Rules, most important first

1. **If code can know it, do not ask.** Ids, amounts, dates, statuses, kinds and ownership come from O. Put them in `skip` or in the rule, not in the question. A time window (within N hours of a stored time) is code too: `hours_since(x) <= N`.
   Why: six old questions were string or database checks; all were moved to code or merged.
2. **Ask one thing, in one sentence, about one speaker.** Start with "Does the user ...?" or "Does the agent ...?". Never mix two facts in one question.
   Why: one question that checked all details at once caused 11-12 of 17 long-task losses.
3. **Ask only what the policy sentence asks.** Copy its words. Add no extra condition, detail or form.
   Why: a question that asked for details the policy never named was too strict in 24 of 45 sampled cases.
4. **Never require one exact form.** Say "in any words". Name the indirect forms too: as a statement, as a restated instruction, as a hint.
   Why: a required form that users never write matched 0 of 742 times; all first-run yes-side misses were indirect forms.
5. **Write a "No:" list of the look-alikes.** Name the nearest wrong neighbours: a question vs an action, a mention vs a reason, a topic word vs a real intent, a confirm vs a check, who benefits vs who holds it.
   Why: most hard-no misses in the first test run were one of these neighbours.
6. **Define every open word inside the question.** Say what counts and what does not. The judge will use your definition.
   Why: an undefined "another person" gave 11 live yeses, all wrong (it matched poets and the user's own name).
7. **State the default.** Say what a chat with nothing relevant is. Usually: "If no message does this, answer no." For agreement, say "silence is not agreement".
   Why: half of the old questions carry "a message that asks for nothing new is no", and a test pins it.
8. **If two parts of the text can clash, say which wins.** For example: "A message that only says X is yes, even if it asks for nothing else."
   Why: a clash between a default and a yes form likely caused 3 yes-side misses.
9. **Point at the arguments that matter.** Code shows the judge only the arguments you list in `key_args`, as the action name plus those arguments. It does not show the others. List the one or two the question is about, and do not copy their values into the question. For an action whose only arguments are free text, list that argument in `key_args`, so the judge sees what the agent wrote. The quote must still come from the chat.
   Why: showing a whole call made the judge read a detail as a change in 14 cases.
10. **Do not ask what the chat cannot show.** The judge sees only the chat span and the key arguments. If the answer needs a fact from outside, get it from O, or drop the question.
    Why: a question about who owns an account got "unclear" and blocked a login.
    Scope: for a question about whether a request is outside what the agent can do, a request that no tool of O can carry out is outside scope, even when the agent words its refusal as a rule. A request a tool can carry out but the policy forbids is inside scope. Name the tools; do not paraphrase them.
11. **Say "judge only what is written; do not guess".** Facts the message does not give are not there.
    Why: the judge sees no data, so a guess is not grounded; the old questions about ownership and scope carry this line.
12. **Handle the time order.** The span can hold several turns. Say that a later message that takes it back counts as no. Say when one yes covers a listed batch.
    Why: one "yes" for several listed actions read as no in 21 cases.
13. **Say that surface words do not decide.** If a common word suggests yes but is not the point, say the word does not change the answer.
    Why: alarm words on a normal request were the most common miss of the hardest question.
14. **Keep it short.** Aim for under about 600 characters. If you need more, split into two items or move a part into code.
    Why: the longest question (about 1,400 characters) stayed below the pass mark after two fix rounds. This is one question, so treat it as a hint.
15. **For approval or consent, ask about THIS change.** Ask whether the user approved the change shown in the call (its action and key arguments), not "a change" or "the changes". An approval of a different change does not count.
    Why: a general "did the user approve changes" question let an earlier approval of another change pass.

## 2. The template

Each question has these parts, in this order:
1. **The question:** one sentence, "Does the <speaker> ...?", naming the arguments that matter.
2. **Definitions:** each open word, with what counts and what does not.
3. **Yes forms:** "in any words", plus the indirect forms.
4. **"No:" list:** the look-alikes from rule 5.
5. **Default:** what a chat with nothing relevant gets.
6. **Second wording:** a shorter, plainer paraphrase, asked once if the first answer is unclear. Keep the one "no" that stops the most likely false yes.

Then set `skip`, `skip_value` and `on_unclear` on the item.


Code joins `ask`, the `key_args`, `definitions`, `yes_forms`, `no` and `default` into the question the judge reads, in that order. Put each part in its own field. Do not repeat a part inside `ask`.

Worked example (made-up clinic domain). Policy sentence S12: "Before moving an appointment, staff must get the patient's explicit agreement to the new time." Pending call: `move_appointment(appointment_id="APT-48213", new_slot="2027-03-04 10:30", reason="clinic_change")`. This is one question item, not a draft.
```
{"name": "patient_agreed_new_time",
 "speaker": "user",
 "ask": "Does the patient agree to move the appointment to the new time in the call (new_slot)?",
 "definitions": ["Agree: a clear go-ahead in any words.", "One go-ahead for a listed set of changes covers each change in the set."],
 "yes_forms": ["yes", "ok", "that works", "book it", "the patient restates the move as an instruction"],
 "no": ["only asking about the time", "maybe or let me check", "asking for or agreeing to a different time than new_slot"],
 "default": "If no patient message gives a go-ahead, answer no. Silence is not agreement.",
 "key_args": ["new_slot"],
 "skip": null,
 "skip_value": null,
 "on_unclear": "block",
 "second": "Does the patient clearly say yes to moving to the new time in the call, and not take it back? A question about the time, or a different time, is no.",
 "sentences": ["S12"],
 "about": null}
```

## 3. Choosing on_unclear

Decide by the cost of a wrong block.
- **block** (default): the item gates a write or a reply. A wrong block costs one turn: the agent asks again.
- **allow**: a block would leave the user with no way forward. Examples: handing the user to a person, letting the user in, ending a dead end. Code logs each allow.
Why: in the old system, half of the blocked hand-offs came right after another wrong block, and 10 of 11 lost chats had a blocked hand-off.

Be strict in the text on the side the guard cannot undo. Do not make the text lenient to avoid blocks. The re-ask and the exit path pay for strictness.

## 4. Few-shot examples: write none

Put no examples in the question. Put each trap in the "No:" list instead.
Why:
- The old system added 1 yes + 1 hard no only after a real failure showed where the boundary was. You have no failures to look at, so an example would repeat your guess in a longer form.
- The effect of examples was never measured. Four of twelve old questions had none and passed their tests (one after a fix round).
- Examples add about 100 tokens to every call, and length hurts a small judge (rule 14).
Examples can be added later, in a fix round, once real failures are known."""

_P11 = """## Hole summary
Code cannot catch these seven faults. Each has its rule above. Check your draft for each one.
1. NOT on a question item (Questions).
2. A tagger hole. It is not a Stage 1 matter. Ignore it.
3. `.get` with a wrong key (Reading values).
4. A wrong name inside `events()` that is still an O action (Events and arguments).
5. A helper that catches its own error (Helpers).
6. `<` on texts, or `sum` over bools (Known limits).
7. `date(x) == today` (Known limits)."""


def system_prompt(o: "O") -> str:
    """Static blocks + generated language section + reserved names."""
    p4 = _P4_HEAD + "\n" + ", ".join(sorted(names.RESERVED))
    blocks = [
        f"PROMPT_VERSION: {PROMPT_VERSION}\n\n" + _P1,
        _P2, _P3, p4,
        "## Language\n" + formula.language_section(),
        _P6, _P7, _P8, _P9, _P10, _P11,
    ]
    return "\n\n".join(blocks)


def user_prompt(o: "O", chunk: "Chunk", rules: "list[Rule]") -> str:
    """Chunk, O so far, earlier rules."""
    o_json = json.dumps(o.to_dict(), indent=1, ensure_ascii=False)
    r_json = json.dumps([r.to_dict() for r in rules], indent=1, ensure_ascii=False)
    rest = [
        "## O so far\n" + o_json,
        "## Rules from earlier chunks\n" + r_json,
        f"Write the draft for chunk {chunk.id} now. Reply with the JSON object only.",
    ]
    # numbered() ends with one newline, so "\n" makes the blank line.
    return splitter.numbered([chunk]) + "\n" + "\n\n".join(rest)


def build_request(o: "O", chunk: "Chunk", rules: "list[Rule]") -> dict:
    """{"system": str, "user": str, "schema": dict} handed to Backend.complete."""
    return {"system": system_prompt(o), "user": user_prompt(o, chunk, rules), "schema": draft.schema()}
