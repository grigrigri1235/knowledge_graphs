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

PROMPT_VERSION: str = "s1-1"  # bumped on every prompt edit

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
Every key of every object is present. A value you do not need is `null` (for a text) or `[]` (for a list).
Lists of text (`sentences`, `derived_from`, `definitions`, `yes_forms`, `no`, `key_args`, `params`) hold strings.
Do not write `chunk_id`. The runner sets it.
An empty list is fine for any part list."""

_P3 = """## Rules
Write one policy constraint per rule, with ids r1, r2, ... in this chunk.
So an exception waives only the constraint it names.
Condition: `NOT`, `AND`, `OR`, parentheses, `TRUE`, `FALSE`, and lower-case boolean names from O.
Action: the name of a tool of O, or `respond`.
Every part (rule, item, subtype, helper) cites sentence ids of this chunk in `sentences`.
An exception rule sets `exception_of` (the id of the parent rule) and `exception_subtype` (a subtype of O) together.
The parent has the same action. An exception of an exception is not allowed."""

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
- `derived_from` is computed by code. List the names you use. A wrong list is only a warning.
- `args and args['k'] > 5` blocks. Do not write it."""

_P8 = """## Events and arguments
For "the tool was called", use the `log_event` item of O.
A raw tool name inside `events(` must be an action name of O. A wrong name gives an always-empty list.
Build checks the name. A name that is not an O action makes the item a stub.
An item that reads `args['k']` serves only actions that have an argument `k`.
A question about one tool's argument cannot gate another tool."""

_P9 = """## Helpers
Add a helper only when the language lacks the function. Usually `helper_items` is `[]`.
If you add one, do not change its arguments later.
Every path of a helper used as a test returns True or False.
Inside a helper, do not catch errors. A raised error already blocks. A caught error hides the fault."""

_P10 = """## Questions
You add a question item when a fact needs meaning, not data. A small judge model answers it with yes, no or unclear and a short quote.
The judge sees a span of chat, the key arguments you list, and your question. You get one shot: nobody tests your question.
Word every question so that "yes" allows the action. Never write `NOT` before a question item in a rule. Never write `not q` inside a code item.
A `skip` may not name a question item, directly or through a code item.
`second` is required, differs from `ask`, and is shorter than the rendered question.

Rules, most important first:
1. If code can know it, do not ask. Ids, amounts, dates, statuses, kinds and ownership come from O. Put them in `skip` or in the rule.
2. Ask one thing, in one sentence, about one speaker. Start with "Does the user ...?" or "Does the agent ...?". Never mix two facts.
3. Ask only what the policy sentence asks. Copy its words. Add no extra condition, detail or form.
4. Never require one exact form. Say "in any words". Name the indirect forms: a statement, a restated instruction, a hint.
5. Write a "No:" list of look-alikes: a question vs an action, a mention vs a reason, a topic word vs a real intent, a confirm vs a check, who benefits vs who holds it.
6. Define every open word inside the question. Say what counts and what does not.
7. State the default. Usually: "If no message does this, answer no." For agreement: "Silence is not agreement."
8. If two parts of the text can clash, say which wins.
9. Point at the arguments that matter. Code shows the judge only the action name and the `key_args` you list. List one or two. Do not copy their values into the question.
10. Do not ask what the chat cannot show. If the answer needs a fact from outside, get it from O or drop the question.
11. Say "judge only what is written; do not guess".
12. Handle the time order. A later message that takes it back counts as no. Say when one yes covers a listed batch.
13. Say that surface words do not decide. If a common word suggests yes but is not the point, say it does not change the answer.
14. Keep it short, under about 600 characters. If you need more, split into two items or move a part into code.
15. For approval or consent, ask about THIS change: the action and key arguments in the call. An approval of a different change does not count.

Parts of a question, in this order:
1. The question: one sentence, "Does the <speaker> ...?", naming the arguments that matter.
2. Definitions: each open word, with what counts and what does not.
3. Yes forms: "in any words", plus the indirect forms.
4. "No:" list: the look-alikes from rule 5.
5. Default: what a chat with nothing relevant gets.
6. Second wording: a shorter, plainer paraphrase, asked once if the first answer is unclear. Keep the one "no" that stops the most likely false yes.
Then set `skip`, `skip_value` and `on_unclear`.

`on_unclear` is `block` by default: the item gates a write or a reply, and a wrong block costs one turn. Use `allow` only when a block would leave the user no way forward (handing the user to a person, letting the user in). Be strict in the text on the side the guard cannot undo.
Write no examples inside a question. Put each trap in the "No:" list.

Made-up example (clinic domain), policy sentence S12: "Before moving an appointment, staff must get the patient's explicit agreement to the new time." Pending call: `move_appointment(appointment_id="APT-48213", new_slot="2027-03-04 10:30", reason="clinic_change")`. This is one question item, not a draft:
```
{"name": "patient_agreed_new_time",
 "speaker": "user",
 "ask": "Does the patient agree to move the appointment to the new time in the call (new_slot)? Agree means a clear go-ahead in any words: yes, ok, that works, book it, or the patient restating the move as an instruction. One go-ahead for a listed set of changes covers each change in the set. Judge only what is written. If no patient message gives a go-ahead, answer no. Silence is not agreement.",
 "definitions": ["Agree: a clear go-ahead in any words."],
 "yes_forms": ["yes", "ok", "that works", "book it", "the patient restates the move as an instruction"],
 "no": ["only asking about the time", "maybe or let me check", "asking for or agreeing to a different time than new_slot", "only thanks or only an id", "a go-ahead that a later patient message takes back"],
 "default": "If no patient message gives a go-ahead, answer no.",
 "key_args": ["new_slot"],
 "skip": null,
 "skip_value": null,
 "on_unclear": "block",
 "second": "Does the patient clearly say yes to moving to the new time in the call, and not take it back? A question about the time, or a different time, is no.",
 "sentences": ["S12"],
 "about": null}
```"""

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
