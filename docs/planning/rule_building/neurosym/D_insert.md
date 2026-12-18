# Is the 3-step idea an improvement? (brainstorm)

Gut verdict, nothing run. Read for this: `plan_step3.md`, tracker report §2, §3.1, §5, §10.2, §11.

- **Verdict: a real gain, but a small-to-medium one.** It gives a cheap automatic first draft for a new domain. It does not replace the v3→v4 work. Expect v3 quality out of the box, not v4 quality.
- **Price: no real change.** Offline cost stays at cents. Runtime cost is about what v4 already has, because v4 already uses code facts plus tiny questions. The big saving (no judge) is already banked.
- **Effectiveness: likely somewhat better facts.** Rules written over a known list should invent fewer facts and leave fewer dead ones (the airline file has 10 unused facts). Facts should also come out smaller, which makes them easier to sort. Guess, not measured.
- **Automation: it automates the easy part.** The sort into code or question was already one agent pass that no person checked (§10.2). The costly part was elsewhere: the listing check, message windows, value forms on the database, question wording, 720 made-up cases and 2 fix rounds (§11.1). One call per fact does none of that.
- **Biggest hole: step 1's list is too narrow.** DB fields plus tool args cover about 23 of v4's 40 code facts (9 call args + 14 DB, §3.1). The other 17 need the tool log or message structure ("looked up first", "the user typed the email"). If the list lacks those, they fall to questions. That means more LLM calls and less steady values than v4.
- **Biggest risk: one-shot questions.** v3 failed because one question written without checking the data was too strict (K2, §5.1). Step 3 writes every question in one shot. That is the same setup. The made-up cases and the strictness check are still needed.
- **Generality: this is where it helps most.** A new policy gets rules, facts and question drafts for cents with no hand work. That is a real step for "can it move to a new domain", as long as we call it a draft.
- **Side cost:** new rules mean we lose the "same rules as TGR" comparison that the v4 result rests on.

---

# D. The big idea from the paper, and a gut call

Status: gut feeling only. Nothing tested or run. The paper is weak, so it is a prompt for thinking, not evidence.

## The one big idea: ground first
The paper's core move is that rules only work over symbols the system can actually perceive. For us that means: fix the list of things the guard can see before reading the policy. That list is database fields, tool calls, and a short list of things people say (go-ahead, reason, complaint). Then extraction is matching policy sentences onto that list. It stops being "invent facts, then ask later whether anything can set them".

- Gut call: **promising.**
- Why: 40 of the 66 facts today are read by code from the world, and a fact nobody can set is dead weight.
- Main doubt: facts about what people said are in no database. The short list of those may not hold on a third domain.

## Second idea: a rule has a "when" part and a "what" part
The paper fires a rule only when its preconditions hold. Policy sentences seem to split the same way: when the rule applies (a field, e.g. the cabin), and what must then hold (where the questions live).

- Gut call: **promising, but thin.**
- Why: it fit the one cancel sentence I tried. One sentence is not evidence.

## Third idea: confidence gate, safe fallback, on/off switching
- Gut call: **meh.**
- Why: an LLM extractor has no confidence score to gate on, and a guard has no safe side. A wrong block costs task success, a missing rule costs harm.

## The rest
Latency budget, compression, differentiable reasoning, lifelong learning: **no.** Run-time concerns, or named with no mechanism.

## Overall
The paper as a paper: no. As a prompt it gives one idea worth keeping: ground first.

---

# Parked: hunch list (too detailed)

Status: hunches, not a design. Nothing is resolved, tested or run. Each hunch has: why I feel it, the doubt, the question it opens. The paper itself is weak (no dataset, no mechanism), so it works here only as a set of prompts for thinking. An earlier over-specified draft is parked at the bottom.

Things read for this: notes A, B, C, `../plan.md`, `../summary.tex`, tracker report §3.1, §3.7-3.10, §10.2, §11, `predicate_correctness/data/rules/airline/rule_set.json` and `manifest.json`, `files_given/airline_wiki.md`.

## H1. Maybe start from what the guard can see, not from the sentence (φ turned around)
- Hunch: the paper goes observation → symbols. Our raw idea goes sentence → nouns → rules. φ makes me want to turn it: first list what the guard can see (tool args, DB fields, tool log), then read the policy through that list.
- Why: 40 of 66 facts are things code reads from the world. A rule over a fact nobody can set is dead weight. The existing airline rule file lists 10 unused facts.
- Doubt: the 26 other facts are about what people said. They are not in the DB. A world-first reading could go blind to them.
- Question: do we read policy → facts, or world → facts → policy? Or both, and look at where they disagree?

## H2. There may be two kinds of symbol, and the paper has one φ
- Hunch: "the cabin is business" and "the user said go ahead" feel like different animals. One is a field. The other is a speech act.
- Why: the 12 tiny questions fall into few kinds: go-ahead, reason, complaint, offer, transfer, insurance choice. That smells like a short fixed list.
- Doubt: two domains is thin. A third domain could bring speech acts we have not seen. I have not checked retail's list against airline's in detail.
- Question: is there a small domain-free list of "things people say" that every policy draws from? If yes, extraction of those facts is matching, not inventing.

## H3. Every rule has a "when does this apply" part and a "what must hold" part
- Hunch: the paper's pre(r) splits a rule in two. The raw idea (noun → may / must / must-not + condition) has one condition slot. I think policy sentences really carry two.
- Why: "basic economy or economy flights can be cancelled only if insurance is bought and the condition is met". "Basic economy or economy" is the when. "Insurance and condition" is the what. The when part looks like it is always a field. The what part is where the questions live.
- Doubt: I checked this on one sentence. "Otherwise" makes the when part the negation of the sentence before. So the when can chain across sentences.
- Question: is the when part always code-readable? If yes, that is a strong shape to lean on. If no, where does it break?

## H4. A sentence alone may be the wrong unit
- Hunch: the paper says only a subset of knowledge is active at a time. For reading a policy, the "active context" of a sentence is its heading and its neighbours.
- Why: "the condition is met" means nothing alone. It points to another section ("health or weather reasons", under Book flight). "Otherwise" points to the sentence before. `summary.tex` says "one rule per sentence". The policy does not respect that.
- Doubt: more context in the prompt gives the model more room to mix things up and invent.
- Question: what is the smallest context that makes a sentence readable? Heading block? Heading block plus any sentence it points to? Who finds the pointers?

## H5. The "low confidence" signal may sit in the policy text, not in the model
- Hunch: the paper gates on a softmax score. We have none. But the policy itself shows where it is unsure: vague words. "The condition." "Explicitly." "Cannot be handled within the scope."
- Why: the tracker report says vague policy words need a human reading (§11.4). The card number story (§5.3) is likely the same kind of problem. I did not read it closely.
- Doubt: I cannot list vague words ahead of time. Asking the model "are you sure" is worth little. Running it three times can give the same wrong answer three times.
- Question: what would "this rule is shaky" look like to you? A vague word, a disagreement between runs, a fact with no clear yes/no, something else?

## H6. The paper's "safe side" does not exist for us
- Hunch: the paper falls back to a conservative action when unsure. For a guard, stricter is not safer. A wrong block costs task success. A missing rule costs harm. Both sides cost.
- Why: end-task success is the only metric in `plan.md`. The tracker already treats sides differently: an unclear answer blocks a write but lets a transfer through (§3.9).
- Doubt: maybe there is a safe side per kind of action, and not one for all rules. I do not know if that carries from run time to build time.
- Question: when extraction is unsure about a rule, do we want no rule, a strict rule, or a person? Does the answer depend on the tool?

## H7. Rules as switches, not as text
- Hunch: the paper's loop never edits rules. It turns them on and off. That makes me think of each extracted rule as a switch we can flip and measure.
- Why: the value of a rule is then "success with it on minus success with it off". That is a rule-level measure, and neither the paper nor the TGR baseline has one. Likely many of the 98 rules never fire on the benchmark. I have not checked.
- Doubt: flipping rules by looking at benchmark results is the leak that `rule_building_check.md` warns about. And one-rule-off runs cost money.
- Question: do we already know which rules fire, and how often, from saved runs? That would be free to look at.

## H8. The trace runs both ways, and the backward way may be the useful one
- Hunch: the paper logs which rules fired for a decision. Offline that becomes rule → sentence. The reverse, sentence → rules, is the one that finds holes.
- Why: one case found by reading. TGR rule 25 uses "health or weather" in a fact. That phrase comes from sentence S20. Rule 25 cites S36-S39, not S20. So the link between a rule and the text it rests on is already loose in the baseline.
- Doubt: a matching quote shows the sentence exists. It does not show the rule means what the sentence says. A trace can look tidy and still be wrong.
- Question: what would a trace need to hold for you to trust a rule without reading the policy yourself?

## H9. The ontology may already be lying around, and we throw part of it away
- Hunch: K = {O, R} says knowledge is things plus rules. Your noun graph is O. But much of O already exists: the DB fields, the tool list, and the policy's "Domain Basic" section.
- Why: `manifest.json` shows a person cuts "Domain Basic" before the rule build. That section is the ontology in prose: users have a membership level, there are three cabins, a reservation has insurance. We delete the map before we read the territory.
- Doubt: it was cut for a reason. Likely the builder turned world descriptions into junk rules. I did not check why.
- Question: should that section feed the noun list instead of being dropped? And are the interesting nouns the ones that match nothing in the DB ("the condition", "gesture", "compensation")?

## H10. Not all rules weigh the same, but I do not know who should say so
- Hunch: the paper gives each rule a weight and no way to set it. Still, the idea that rules differ in weight feels right.
- Why: a wrong block on a transfer leaves the user with no help. A wrong block on a write costs one turn (§3.9). That is a weight, and it came from thinking about harm, not from the policy text.
- Doubt: the policy text mostly does not say which rules matter more. So extraction may have nothing to read a weight from.
- Question: is weight something extraction should output at all, or does it belong to whoever writes the guard's block behaviour?

## Where I feel nothing
- Latency budget, graceful degradation, model compression: run-time concerns. Extraction is offline and costs cents.
- Differentiable reasoners, lifelong learning, the utility U: named in the paper with no mechanism. They prompt no idea.

## Loose threads between the hunches
- H1, H2, H9 are all about where the fact list comes from: the world, a fixed speech list, the cut policy section.
- H3, H4 are about the unit of reading: sentence, block, or when/what pair.
- H5, H6, H8 are about not trusting the result: where doubt shows, what to do with it, what proof looks like.
- H7, H10 are about rules having a value, not just a truth.
- I feel the most pull from H1, H3 and H9. That is a feeling, not a ranking.

---

# Parked: over-specified draft (not asked for)

Everything below is the earlier draft. It jumps to a full pipeline, gates and a test plan. Kept for reference only. Do not treat it as agreed.

Scope: design only. How to use the paper's ideas in the offline step "policy text → rules + facts + questions". No comparison of the paper to our method. Sources: notes A, B, C in this folder, `../plan.md`, `../summary.tex`, `../../lit_review/00_our_method.md`, `../../../reports/tracker_v4_report.md` (§3.1, §3.7-3.10, §10.2, §11.1, App. A/B), `predicate_correctness/data/rules/airline/rule_set.json` (the TGR output we must match), `files_given/airline_wiki.md` (τ-bench v1 policy, the one TGR was built from).

### 0. Verdict
- The paper gives no evidence and no mechanism. It gives named slots. Six slots are worth filling in extraction. We must supply every mechanism ourselves.
- The most useful slot is φ, the grounding function. Offline it becomes a sorter: for each fact, can code read it, or does it need a tiny question. Today an LLM agent drafted this sort and no person checked it (tracker §10.2).
- Second most useful: the uncertainty gate. But the paper's gate needs a softmax. An LLM extractor has none. So "confidence" must be a check that code can compute.
- The pipeline below is the `summary.tex` pipeline (extract → merge → graph → compile) with three additions from the paper: a closed vocabulary built before extraction (O), a grounding stage (φ), and a per-rule record with status and trace (E, on/off).
- Count: six core patterns kept (O, φ, triggers, gates + fallback, trace, on/off status). Five small add-ons (slice K_t, rule class, vote-based choice, incremental redo, "never together" pairs). Rows 1-12 of the table: gate and fallback are two rows of one core pattern.
- What already exists in `rule_set.json`: sentence ids, a disposition per sentence (the Stage 1 tag), a coarse `source` tag per predicate (a rough φ), and a repair loop (`validation.repair_rounds`). Stages 1 and 7 reuse these. Stages 0, 2, 5 and gates G2-G5 are new.
- Nothing here is tested. One fact found by reading: TGR rule 25 uses "health or weather" from sentence S20 but does not cite S20. A trace gate would catch that.

### 1. The paper's symbols, restated for the offline step
The paper runs at decision time. We reuse its symbols at build time. Use this mapping everywhere.

| Paper symbol | Paper meaning | Offline meaning here |
|---|---|---|
| o_t | raw observation | one policy sentence, with id (S37) and heading |
| f_θ | neural perception | the LLM proposer that fills a fixed rule frame |
| O | ontology (entities, relations) | closed vocabulary built by code: tools, tool args, DB entities, DB fields, enum values, plus a fixed list of conversation events |
| R | rule set | the rule base, in the `rule_set.json` shape |
| K_t ⊆ K | active subset of knowledge | the slice of O shown to the proposer for one sentence |
| S_t | active symbols | the facts a candidate rule uses |
| φ | features → symbols | fact → source: one of the six sources in tracker §3.1 (call args, DB, DB + tool log, tool log, message structure, tiny question) |
| pre(r) | precondition set of a rule | the rule's trigger: the action it governs, plus scope facts that code can set |
| w(r) | priority weight in [0,1] | a two-level class set by code: fail-closed or fail-open |
| δ gate | max softmax < δ → safety policy | any code check fails → flag the rule, apply the fallback for its class |
| argmax U s.t. R | constrained action choice | pick the candidate with most votes among candidates that pass all code checks |
| E_t | explanation trace | per-rule record: sentence ids, verbatim quotes, facts, sources, gate results, votes |
| Ψ on/off | feedback toggles rules | a status field per rule: active, flagged, off |

### 2. Pattern by pattern: insert, adapt, drop

| # | Pattern (paper ref) | Decision | How it is used in extraction | Reason |
|---|---|---|---|---|
| 1 | Ontology + rule base, K = {O, R} (p3) | **Insert** | Stage 0 builds O by code from tool schemas and the DB. Every fact must bind to O or be a declared new fact. | `summary.tex` already asks for "a closed list of facts". O says where that list comes from. NOMOS hand-built its vocabulary (34 predicates) and it moved badly to a new domain. Building O by code avoids the hand step. The paper gives no example of O. |
| 2 | Active subset K_t (p3) | **Adapt** | Per sentence, code picks a slice of O: tools matched by heading and words, fields of the entities those tools touch. The proposer sees only that slice. | Smaller closed list, so fewer invented facts and a shorter prompt. Likely helps on long policies, because TGR's single build call does not fit them (tracker §11.4). Guess: not tested. |
| 3 | Context-triggered activation, R_t = {r : pre(r) ⊆ S_t} (p5) | **Adapt** | Every rule is split into pre(r) and body. pre(r) = action + scope facts. Scope facts must be code facts. Body may hold question facts. Compile files each rule under its action. | Gives the tool → rules map of `summary.tex` L3. Also gives an ordering: code settles pre(r) first, and a question is asked only if the rule is active. This matches tracker §3.7 ("asked only when code could not settle the rule alone"). The set formula is the one concrete thing in the paper. |
| 4 | Grounding function φ (p3-4) | **Adapt (main one)** | Stage 4. For each fact the LLM proposes a binding into O (e.g. `reservation.cabin == "business"`). Code checks: the path exists, the value is in the enum, the fact is not constant on the DB. Pass → code fact. Fail → question fact, drafted in the tracker §3.8 pattern. | This is the offline version of tracker step 3 (§11.1), now with a code check. The paper never defines φ, so the mechanism is ours. Answer key exists: App. A sorts 66 facts into 40 code / 26 question. |
| 5 | Uncertainty gate, max p < δ → safety policy (p5) | **Adapt** | No softmax exists. Confidence = code checks (section 3, gates G1-G6). A self-reported LLM score is not a gate. | The paper's δ is never set. We replace a threshold with pass/fail checks, so nothing needs tuning except the number of runs. |
| 6 | Safety fallback, "conservative action or stricter constraints" (p5) | **Adapt** | Per class (pattern 7). Default: flagged rules go to a human queue and the build is marked not clean. Unattended mode: for a fail-closed rule, ship the AND of the disagreeing candidates. For a fail-open rule, ship it off and log it. | Blanket deny-by-default would block whole tools. That hurts end-task success, the only metric in `plan.md`. Tracker §3.9 already ties the response to what a wrong block costs. We reuse that split. |
| 7 | Rule weight w(r) ∈ [0,1] (p4-5) | **Adapt** | Not a number. Two classes, set by code from the action: a write tool → fail-closed. A transfer, login or reply → fail-open. The class picks the fallback and the human review order. | The paper gives no source for w. A float nobody sets is useless. The write/not-write split is known from the tool list. Guess: τ-bench v1 does not mark write tools in the schema, so the list may need one hand line per tool. Not checked. |
| 8 | Constrained choice, argmax U s.t. a ⊨ R (p4) | **Adapt** | Stage 3 runs the proposer N times (start N = 3) with structured output: fact names are an enum of the slice. Code drops candidates that fail hard checks. Among the rest, pick the formula with most votes (truth-table equal = same vote). | "Model proposes, code checks" from `summary.tex`, now with a selection rule. The utility U itself is dropped: there is no reward at build time. Votes stand in for it. |
| 9 | Explanation trace E_t (p5) | **Insert** | Every rule carries: sentence ids, a verbatim quote per sentence (code checks the quote is in the policy), facts with sources, gate results, votes. Any sentence that defines a fact must be cited too. | `rule_set.json` already has `sentences` per rule. We add the quote check and the "definer cited" check. Same trick as the runtime questions, where code checks the quote (tracker §3.7). The runtime block message can then cite the sentence. |
| 10 | On/off switching from feedback, Ψ (p3) | **Adapt** | Status field per rule: active / flagged / off. Only three things may flip it: a gate, a human, a made-up test case set. Benchmark task results may not. | Cheap, and it enables one-rule-off ablation on end-task success. The paper's loop never edits rules, only toggles them. That limit fits us: tuning rules on test tasks is the leak that `rule_building_check.md` warns about. |
| 11 | Incremental reasoning (p5) | **Adapt, later** | Hash each sentence. On a policy change, re-run only changed sentences and the rules whose trace cites them. | Falls out of the trace for free. Useful when moving between policy versions (v1 → τ²). Not needed for the first test. |
| 12 | Context reasoner G, derived context (p4) | **Adapt, small** | Code derives "never together" pairs from enums in O (cabin is one of three values, so business and basic-or-economy never hold together). The clash check uses them. | `summary.tex` L2 asks for "never together" constraints. Enums give some for free. The paper names no reasoner. |
| 13 | Latency budget T ≤ D, graceful degradation (p4) | **Drop** | - | Extraction is offline. No deadline. The TGR build costs about $0.02 per domain, so no cost budget is needed either. |
| 14 | Compression: pruning, quantization, distillation (p4) | **Drop** | - | About neural nets at run time. Nothing to carry. |
| 15 | Differentiable reasoner (p3) | **Drop** | - | Named only. No mechanism. |
| 16 | Lifelong learning, drift resilience (p3-4) | **Drop** | - | Claim only. No mechanism. |
| 17 | Utility U with task reward (p3) | **Drop** | - | No reward exists at build time. Form of U is not given. |

Where the paper gives nothing usable: rule syntax, how φ works, where w comes from, what δ is, what the safety policy does, how conflicts are resolved. All of these are filled from our own material (tracker report, `summary.tex`), not from the paper.

### 3. The pipeline

Input: policy text, tool schemas, the start DB. Output: `rule_set.json`-shaped rules + facts with sources + question drafts + a flag queue.

| Stage | In | Out | Who | Gate |
|---|---|---|---|---|
| 0. Build O | tool schemas, DB | `ontology.json`: tools (write or not), args, entities, fields, enum values with counts, fixed conversation-event list | code | - |
| 1. Split + tag | policy text | sentences with ids and headings; tag per sentence: rule / exception / world fact / other | code splits, LLM tags | G1 (at the end): every rule or exception sentence is cited by ≥ 1 active rule |
| 2. Activate | one sentence, O | slice K_t: candidate tools and fields | code (heading + word match, BM25) | empty slice → flag sentence |
| 3. Propose | sentence + neighbours under the same heading, K_t | N candidate frames: action, scope facts, body formula, modality (must / must not / may), exception-of link, cited sentence ids, quotes, new-fact requests | LLM, N runs, structured output | - |
| 4. Check + choose | N candidates | one rule or a flag | code | G2 quote is verbatim in the cited sentence. G3 every fact is in K_t or is a declared new fact with a cited defining sentence. G4 ≥ 2 of 3 candidates have the same truth table |
| 5. Ground (φ) | facts of the chosen rule, O | per fact: source (one of six), binding or question draft, default | LLM proposes binding, code checks; LLM drafts question | G5 binding path exists, value in enum, not constant on DB. A fact that opens a write and has no code part → flag ("two keys", tracker §3.10) |
| 6. Merge + global checks | all rules and facts | merged facts, rules grouped by action | LLM proposes merges of same-kind facts, code checks; solver | G6 per action: some fact assignment allows the action, no two rules clash, "never together" pairs respected |
| 7. Compile | checked rules | tool → rules map, each rule with class, status, trace; flag queue | code | - |

Notes on the stages.
- Stage 0 conversation events. Some facts are not in the DB or the call: "the user said go ahead", "the agent listed the details". O needs a small fixed list of event types for these (user stated X, agent listed X, user confirmed, reply contains X). These always ground to "message structure" or "tiny question". The list is hand-written once and should be domain-free. Guess: 6-10 event types cover both domains, because the 12 v4 questions fall into few kinds (go-ahead, reason, complaint, offer, transfer, insurance choice).
- Stage 3 frame. The user's raw idea (noun → may / must / must not + condition) is the frame's modality slot. The guard only runs "action IMPLIES condition", so "must not" becomes a NOT in the body and "may" produces no rule unless it comes with "only if".
- Stage 4, G4. Two formulas over the same facts are equal if their truth tables match. Rules are tiny (82 of 98 have one fact, max 6), so this is cheap. If candidates use different fact names, equality cannot be checked before merge. Then G4 falls back to "same action and same number of facts", which is weak. Open question 3.
- Stage 5 order. Code-first: a fact becomes a question only when the binding check fails. This biases toward code facts, which is what we want (cheaper, steadier).
- Fallback detail. Default mode: any flag → the rule gets status `flagged`, goes to the queue, human decides. Unattended mode (for benchmark runs with no human): fail-closed class → ship the AND of the candidate bodies, status active, marked `strict-fallback`. Fail-open class → status off, logged. A flagged sentence with no rule at all (G1) cannot be fixed by code. It always needs a human.

### 4. Worked example
Sentence S37, τ-bench v1 airline (`files_given/airline_wiki.md` line 58):
> "Otherwise, basic economy or economy flights can be cancelled only if travel insurance is bought and the condition is met, and business flights can always be cancelled."

- Stage 0. O holds: tool `cancel_reservation(reservation_id)`, a write. Entity reservation with `cabin` ∈ {basic_economy, economy, business}, `insurance` ∈ {yes, no}, `created_at`. Field names and values checked on the τ² DB (2,000 reservations, all three cabins and both insurance values occur). Likely the same in v1; not checked.
- Stage 1. Tag = rule. "Otherwise" marks it as tied to S36.
- Stage 2. Heading "Cancel flight" + word "cancelled" → slice = `cancel_reservation` + reservation fields.
- Stage 3. Candidate frame: action `cancel_reservation`. Body: `business_cabin OR (basic_or_economy_cabin AND has_insurance AND condition_met)`. Exception-of: S36 (adds `within_24h OR airline_cancelled`). Quote: "can be cancelled only if travel insurance is bought and the condition is met".
- Stage 4. G2 passes: the quote is in S37. G3 fires: "the condition" is not in the slice and S37 does not define it. The proposer must declare a new fact and cite the sentence that defines it. That sentence is S20: "full refund if the user needs to cancel the flight given health or weather reasons". If a run cites S20, the fact is accepted. If no run does, the rule is flagged. G4: likely 3 of 3 agree on the formula, because the sentence has a plain "only if ... and ..." shape. Guess.
- Stage 5 (φ).
  - `business_cabin` → binding `reservation.cabin == "business"`. Path exists, value in enum, not constant. Source: DB. Code fact.
  - `basic_or_economy_cabin` → same field, two values. Code fact. Enum gives "never together with business_cabin".
  - `has_insurance` → `reservation.insurance == "yes"`. Code fact.
  - `condition_met` (health or weather reason) → no field in O holds a cancel reason. Binding fails. Question fact: "Is the user cancelling because someone on the trip is ill or hurt, or because of the weather?" Default no. Quote required. Reads the user's messages.
  - Two-keys check: `condition_met` sits in an AND with two code facts, so the question alone cannot open the write. Pass.
- Stage 6. S36, S37, S38, S39 share the action and are linked by "Otherwise". They merge into one rule: `cancel_reservation IMPLIES within_24h OR airline_cancelled OR business_cabin OR (basic_or_economy_cabin AND has_insurance AND condition_met)`. G6: satisfiable, no clash.
- Stage 7. Class: fail-closed (write). Status: active. Trace: ⟨S36, S37, S20 with quotes; 6 facts, 5 code + 1 question; G2-G6 pass; votes 3/3⟩.

Answer key. This is TGR rule 25, and tracker App. A sorts its facts the same way (five DB or DB + tool-log code facts, K6 for the reason). So the example has a free key. One difference: TGR rule 25 cites S36-S39 and not S20, though its fact description says "health or weather". The "definer cited" part of G3 would flag the existing rule. That is one real flag found by reading, not by a run.

### 5. Open questions
1. Does N-run agreement (G4) predict a wrong rule? Not known. It is the only gate that stands in for the paper's softmax, and the model can be wrong the same way three times.
2. How often do the gates fire? If most rules are flagged, the human queue is the old hand work again. If none are, the gates check nothing.
3. G4 before merge: candidates may name the same fact differently. Options: force names from the slice (works for O-bound facts only), or run merge before the vote. Not decided.
4. Conversation-event list in O: can it stay domain-free? Guess yes, from the 12 v4 questions. Not checked on a third domain.
5. Sentences about a field, not a tool ("basic economy cannot be changed"): does heading + word match in Stage 2 find the tool? `summary.tex` names this as a hard case. BM25 linking was to be scored on the 98 current rules.
6. Compound facts. TGR has facts such as `cancelled_flight_certificate_send_conditions_met` that pack six checks. φ can only sort atomic facts. Either the proposer must emit atoms (more facts, bigger formulas), or φ must split a compound into a code part and a question part. Tracker App. A does the second by hand.
7. Unattended fallback: does AND-of-candidates over-block enough to cost end-task success? Needs a paid run. Later.
8. Writing code facts. φ outputs a binding expression. Simple bindings (`field == value`) can be run directly. "Booked < 24h ago, after lookup" needs DB + tool log + the policy's clock. Likely some code facts still need an agent to write them.
9. Rules on replies (`respond IMPLIES ...`) and on procedure ("ask for trip type first"): no DB field, no tool. The slice is empty. They may need their own path.

### 6. Cheapest first test (free, no LLM)
Run the code-only gates over the two existing TGR rule sets (`predicate_correctness/data/rules/{airline,retail}/rule_set.json`) and count flags.
- G1 coverage: every sentence with disposition rule or exception is cited by ≥ 1 rule. Expect zero flags: the TGR builder already forces a disposition per sentence (`remaining_errors: []`). Zero here says nothing about the other gates.
- G3 "definer cited": for each fact description, find policy sentences that share its content words and check the rule cites one. Rule 25 / S20 is one known hit.
- O only (not the real G5): build O from the DB and tool list, then count how many DB-sourced facts (about 23 of the 40 code facts, per tracker §3.1) match a field by keyword. App. A definitions are prose, not field paths, so the real G5 needs an LLM to propose bindings. That belongs to the second test. This step only shows how much of O code can build alone.
- G6: per action, check the rule set is satisfiable and uses no fact that is declared but unused (the airline file already lists 10 unused predicates in `validation`).
Result to read: flags per gate, per domain. A few flags that a person agrees with → the gates carry signal, go on. Zero or dozens → rethink the gates before paying for anything.

Second test (cents, needs approval): φ alone. Give an LLM the 66 fact descriptions plus O, ask for bindings, apply G5, and score the code/question split against App. A (40 / 26).

Not run: nothing in this note was executed beyond reading files.
