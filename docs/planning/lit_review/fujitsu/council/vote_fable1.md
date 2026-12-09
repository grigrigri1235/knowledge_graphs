# Vote: fable1

## Method entries

| entry | vote | reason |
|---|---|---|
| ToolGuard | KEEP | Clearest case of "drop the conversation rules". Zero LLM calls at run time. Maintained library. |
| FORGE | KEEP | The only keyword route to dialogue facts. Strongest deterministic rival on the same benchmark. |
| Symbolic Guardrails | KEEP | The only "checks inside the tools" design. Shows the agent self-report route. Trim its three ideas to one. |
| Cedar autoformalization | SHORTEN | Merge with AWS AgentCore Policy into one "Cedar-based guards" entry. Same engine, same blind spot. |
| AWS AgentCore Policy | SHORTEN | Near-duplicate of Cedar autoformalization. Merge into it. Keep 3 lines: managed gateway, default deny, structured fields only. |
| Progent | SHORTEN | Deterministic, but an injection guard that sees arguments only. Move to G4. Half the current length is enough. |
| Microsoft Agent Governance Toolkit | APPENDIX | Read through a summary, code not read, no idea to take. Worth one short row because the reader is industry. |
| arXiv 2612.05202 | APPENDIX | The entry itself says determinism is not known. Keep only its false-allow / false-deny metric. |
| Agent-C | KEEP | Reference method for order rules with a solver. Shows consent via an agent-called tool. |
| AgentSpec | SHORTEN | Truly deterministic and well known, but no customer-service test. Its one unique lesson is the end-of-run hook. |
| ActGov | SHORTEN | Injection guard with an LLM feature extractor. Move to G4. Its solver check of the rule set repeats NOMOS. |
| RLVM | KEEP | Pure code gates on the same airline domain. The per-gate false-block table teaches something no other entry does. |
| Soteria | SHORTEN | Full agent loop, not a drop-in guard. Leave in G2 with one line saying so. Keep the "no spec reads a user message" finding and the repair hint. |
| TIOL | APPENDIX | Only two abstracts were read. Most fields say "not known". Not sure it blocks before the call. |
| LedgerAgent | KEEP | Source of Direction 1. Closest method on consent. |
| NOMOS | KEEP | Source of Direction 2. Pure-code gate plus build-time rule checks. |
| LeanGuard | KEEP | Strongest formal guarantee. Its consent step is the closest thing to our meaning questions. |
| Solver-aided policy checking | SHORTEN | Not deterministic: an LLM sets every fact. Same shape as the baseline. Keep 4-5 lines plus the Direction 2 idea. |
| ABC | APPENDIX | Facts are supplied by the caller, in practice an LLM judge. Detects, does not prevent. Teaches little. |
| ShieldAgent | CUT | Not deterministic. Already described as the baseline's parent in "Our guard". Merge two sentences into that section. |
| CaMeL and FIDES | KEEP | The only data-flow methods. Source of Direction 3. Cut the eight bullets to five. |
| PolicyGuard | SHORTEN | Not deterministic. Keep two sentences as the contrast class. Drop the cost arithmetic and licence remark. |
| PolicyGuide | APPENDIX | Not deterministic and its gate is advisory. One line is enough. |
| GuardAgent | CUT | Not deterministic, not multi-turn, no idea to take. |

Rough saving in the main body: about 3.5 pages (4 to appendix, 2 cut, 1 merge, 6 shortened).

## Ideas to take

Fixed KEEP (not voted):

| direction | where |
|---|---|
| Direction 1: tie consent to the exact change shown, recompute consequences | LedgerAgent; NOMOS single-use consent note |
| Direction 2: code checks and audit of the inherited rules | NOMOS; Solver-aided ("only if" read as "if") |
| Direction 3: provenance tags on write arguments | CaMeL and FIDES |

Voted:

| idea | vote | reason |
|---|---|---|
| ToolGuard: generate fact code from the tool schema with tests | KEEP | Answers our limit "each new domain needs new fact code". |
| ToolGuard: label each rule as code, meaning or history | KEEP | Cheap. Makes the paper's contribution countable. |
| FORGE: static analysis for contradictions and redundant rules | DROP | Same as Direction 2. Merge into it. |
| FORGE: audit LLM-built rules by back-translation | KEEP | A different check from Direction 2's code checks. List it under Direction 2. |
| FORGE: report guard latency | KEEP | Our limits section says latency is not measured. |
| Symbolic Guardrails: compute-tools for price and compensation | DROP | Changes the tools, which we say we keep unchanged. Direction 1 already recomputes consequences. |
| Symbolic Guardrails: record-only mode | KEEP | Useful for an industry rollout. No other entry offers it. |
| Symbolic Guardrails: list of enforceable requirements | DROP | Duplicate of ToolGuard rule labels. |
| Cedar: contradiction and empty-rule check | DROP | Same as Direction 2. |
| Cedar: derive fact schema from tool definitions | DROP | Duplicate of ToolGuard fact-code idea. |
| Progent: limit writes to ids the user named | DROP | Covered by Direction 3 tags. |
| Progent: adaptive attack test | DROP | Merge into the CaMeL/FIDES injection test. |
| arXiv 2612.05202: report false-allow and false-deny rates | KEEP | A plain evaluation gap the reader will ask about. |
| Agent-C: log-order facts as Before predicates (Direction 4) | KEEP | Make this the single statement of Direction 4. The other four Direction 4 notes merge here. |
| Agent-C: point the agent to the one argument to change | DROP | Merge into Soteria repair hint. |
| AgentSpec: finish-time hook for promised steps never done | KEEP | The only idea that checks after the last write. |
| AgentSpec: "ask the user to confirm" action | DROP | The block message already tells the agent what to fix. |
| ActGov: solver search for holes in the rule set | DROP | Same as Direction 2. |
| ActGov: pending-obligation check (Direction 4) | DROP | Duplicate of Agent-C Before predicates. |
| RLVM: "record was read before write" gate (Direction 4) | DROP | One instance of Agent-C Before predicates. Use it as the example there. |
| RLVM: per-gate table of fires, false blocks, leave-one-out | KEEP | Concrete audit format for our own rules. |
| Soteria: short repair hint per rule | KEEP | Cheap and concrete. Absorbs the Agent-C and TIOL versions. |
| Soteria: argument must appear in an earlier tool output (Direction 4) | DROP | This is Direction 3 in other words. |
| TIOL: repair norms | DROP | Duplicate of Soteria repair hint. Thin source. |
| LeanGuard: log unknown-fact blocks apart from rule blocks, with a block taxonomy | KEEP | Shows how often the meaning questions cause a block. |
| ABC: soft class for reply rules | DROP | Reply rules are a side case for us. Weak source. |
| CaMeL and FIDES: injection test on the small questions | KEEP | Gives a measured claim on the axis where we are weakest. |

## Notes

- Groups: move ActGov and Progent to G4 (both are injection guards). Soteria stays in G2 with a one-line caveat. G3 mixes two things: split the heading or say plainly that Solver-aided, ABC and ShieldAgent are hybrids.
- "Direction 1/2/3/4" points to an internal brief the reader has not seen. Rename them in plain words, or define them once in the Answer. Direction 4 is never defined.
- Process leaks: "our check: 404", "the code was not read", "a search of the paper found nothing more", "Source note", "our arithmetic", "cell totals". Rephrase or drop.
- Style: praise in "a good format" (RLVM) and "is clear" (FORGE). Many joined sentences in G2, G3 and the LLM-judge paragraphs. Undefined terms: pass^1, AgentDojo in ActGov, SMT in Solver-aided, "leave-one-out".
- No number about our guard found. The Limits paragraph ("no person audited them", "latency is not measured") is honest but check the partner should see it in this form.
