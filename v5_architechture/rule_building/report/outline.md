# v5 report: per-block outline (both versions)

Brief: `report/notes.md`. One line per block: what the reader should see there.
Kinds: P paragraph, F figure, T table, B box. Column "in": S = in the short and the full version, F = full version only.
Short version: at most 6 pages. Full version: no page limit, every word earns its place, no repetition.
Order of the argument: problem -> pipeline -> each stage, how it works -> how it fails -> what has run -> v4.
Rule for no repetition: stages 1-3 say only how things work. Section 7 is the one place for failure handling.
Reasons for design choices come from the wiki `dec-*` pages. A missing reason is `[TODO: reason?]`, never a guess.

## 0. Front
| id | kind | in | what the reader sees |
|---|---|---|---|
| 0.1 | B | S | Title, date, and one status line: architecture only, no real model has run. |
| 0.2 | B | S | Point box, three sentences: what v5 does; code builds the world first and the model writes rules in its terms; anything broken blocks. |

## 1. The problem
| id | kind | in | what the reader sees |
|---|---|---|---|
| 1.1 | P | S | The setting: an LLM agent serves customers through tools that read and change a database, under a written policy. A guard checks each step before it runs and can block it. |
| 1.2 | P | S | The gap: the guard needs rules it can check, but the policy is English. v4 closed the gap with hand-made files per domain, so each new domain needed hand work. |
| 1.3 | P | S | The goal of v5: build the rules from three inputs only (policy, DB, tool schemas), with no hand work per domain. Every error must block a step, not let it through. Define "fail closed" here. |

## 2. The pipeline
| id | kind | in | what the reader sees |
|---|---|---|---|
| 2.1 | F | S | The pipeline: Stage 0, tagger, splitter, Stage 1, Stage 2, guard. Code in one colour, LLM calls in another, data in grey. |
| 2.2 | P | S | A walk through the figure: what each stage takes and what it gives. |
| 2.3 | P | S | The design idea: code builds everything it can read from structure. The LLM is used only where English must be read, in three places: tagging tools, writing rules, answering questions at run time. |
| 2.4 | P | S | The worked example: one airline policy sentence on baggage fees (the sentence behind rule C3.r5), quoted. The report follows it through every stage. |

## 3. Stage 0: the object map
| id | kind | in | what the reader sees |
|---|---|---|---|
| 3.1 | P | S | Define O, the object map: one file of types, fields, tools and arguments, built by code from the DB and the tool schemas. Define an item: one named thing in O. |
| 3.2 | F | S | The slice of O the example needs: the reservation type with its bag fields, the bag-update tool with its arguments, and the links between them. |
| 3.3 | P | S | The two link kinds: "subtype of" (a gold member is a user, so rules on users reach gold members) and "derived from" (an item built from other items). |
| 3.4 | P | F | The full list of items code makes in Stage 0: a field per DB leaf field, a call argument per tool argument, a target id per update tool, a log event per tool. |
| 3.5 | P | S | The tagger: one LLM call reads each tool's name, description and arguments, and answers read, update, create or unclear. Reason: whether a step changes data decides where the guard looks for the user's approval. |
| 3.6 | P | F | How code checks the tagger: only an exact "read" counts as read. An update is kept only if its target argument exists, is not a list and points to the named type. Anything else is an "unknown effect". A network error stops the build. |

## 4. Stage 1: the model writes rules
| id | kind | in | what the reader sees |
|---|---|---|---|
| 4.1 | P | S | The splitter cuts the policy into chunks of numbered sentences (by headings, else heading-like lines, else paragraphs). The model sees one chunk plus O at a time. O grows chunk by chunk. |
| 4.2 | P | S | What a draft holds: rules ("this action needs this condition"), new items, subtypes and helpers. Define the two new item kinds: a code item (one expression over O) and a question item (a yes/no question about the conversation). Define a helper: a small pure function. |
| 4.3 | B | S | The model's draft for the baggage sentence: the code item's expression and the rule, as written. Beside it the C1.r6 question item (user confirmation), as written, with no answer. |
| 4.4 | P | S | The formula language: a code item is one expression in a small whitelisted language, not Python. Reason: code can check every expression before anything runs. |
| 4.5 | T | F | What the language allows and rejects: names, values, logic, arithmetic. |
| 4.6 | P | F | The prompt's language section is generated from the checker, and a test fails if the two drift apart. Reason: the model must be told exactly what the checker accepts. |
| 4.7 | P | F | Exceptions: a looser subtype rule names its parent rule. Code rewrites the parent to "parent condition OR (subtype test AND exception condition)". |
| 4.8 | P | F | Helpers: size limits, no imports, no files, no network, no while loops. |
| 4.9 | P | F | Checks code runs on each draft: every field named exists in O; "derived from" is computed by code, not taken from the model; a rule may read only arguments its own action has. |
| 4.10 | P | S | One pass, no fix loop: a failed part is never sent back to the model (section 7 says what happens instead). Reason from `dec-no-fix-loop`. |

## 5. Stage 2: compile
| id | kind | in | what the reader sees |
|---|---|---|---|
| 5.1 | P | S | Code turns the drafts into the guard's files: rules as "action IMPLIES condition", facts, questions and a rule table. The LLM fills no bookkeeping field. |
| 5.2 | B | S | The compiled baggage rule, as the guard reads it. |
| 5.3 | P | F | Integer rule ids, because the guard sorts ids as numbers; the readable id is kept. Exception rules are folded into their parents here. |

## 6. Stage 3: the guard at run time
| id | kind | in | what the reader sees |
|---|---|---|---|
| 6.1 | P | S | For each agent step (a tool call or a reply), the guard takes the rules for that action and evaluates their conditions. Code items read the live DB at the moment of the check. |
| 6.2 | F | S | The example at run time: a conversation, the agent's bag-update call, the guard computing the fee from the DB, and the block. The tool result and a fresh read both say basic economy. The same call also raises question K2 (C1.r6). |
| 6.3 | P | S | Question items: an LLM answers a yes/no question on a slice of the conversation. Define the window: that slice, picked by code by matching ids, not by the LLM. The example call raises K2 on this path. |
| 6.4 | F | F | The window rule on a message timeline: the floor, the last 8 messages, the id match, the padding, the fallback. Drawn on the K2 call, with its window. |
| 6.5 | P | F | The window rule's six steps, in short prose. |
| 6.6 | P | F | A question names only 1-2 key arguments. One merged retry, at most two calls. A "yes" needs a word-for-word quote from the right speaker inside the window. |
| 6.7 | P | F | The live DB: read at check time. Offline, it is rebuilt from the saved run. If that fails, the DB is empty and every DB read blocks. |

## 7. When something fails
| id | kind | in | what the reader sees |
|---|---|---|---|
| 7.1 | P | S | The rule: every failure takes the blocking value. Define the blocking value (the value that makes the guard stop the step) and a stub (a placeholder item that always takes it). |
| 7.2 | T | S | Short table, failure -> what happens: broken item -> stub; rule that reads a stub -> kept, so it blocks; unknown tool effect -> the strictest window; error at run time -> blocking value; broken rule -> dropped, listed, and the run fails. Check against the code once the gate is built. |
| 7.3 | T | F | Replaces 7.2 in the full version: the full table of failed draft parts and what happens to each (8 rows). |
| 7.4 | P | S | The one open door code can see: a dropped rule leaves its action unchecked. So every drop is listed and fails the run. A rule never written raises no drop. Check against the code once the gate is built. |
| 7.5 | P | F | Three more safeguards, one sentence each: bad skips, the unknown-effect window, allow polarity. |
| 7.6 | P | F | Gates and reports: the run fails above 10% stubs; the dropped-rule list; the uncited-sentence list (sentences no rule cites, which a person must sort). Check against the code once the gate is built. |

## 8. What has run
| id | kind | in | what the reader sees |
|---|---|---|---|
| 8.1 | P | S | One plain sentence: Claude Sonnet 5.5 played the extraction model (gpt-5.3-codex), and a fake backend answered the run-time questions. No real model has run. |
| 8.2 | P | F | How the code is checked, no result numbers: the unit tests; a gate fails if any v4 result changes; a made-up domain run end to end with a tripwire on every v4 file read; the smoke run. |

## 9. Against v4
| id | kind | in | what the reader sees |
|---|---|---|---|
| 9.1 | T | S | Part, v4, v5: rules and facts, per-domain data, read or change, expressions, DB reads. |
| 9.2 | P | S | What stays the same: the guard engine and the rule form "action IMPLIES condition". |
