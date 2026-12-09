# CaMeL (CApabilities for MachinE Learning)
- **Paper:** "Defeating Prompt Injections by Design" · Debenedetti, Shumailov, Fan, Hayes, Carlini, Fabian, Kern, Shi, Terzis, Tramèr (affiliations in v2 HTML: Google / Google DeepMind) · arXiv:2503.18813 · v1 24 Mar 2025, v2 24 Jun 2025 (newer models + code link) · https://arxiv.org/abs/2503.18813. No venue on the abs page and a search found none: preprint. Abs page and title fetched and confirmed.
- **Code:** https://github.com/google-research/camel-prompt-injection · Apache-2.0 (LICENSE file read) · 3 commits, all 20 Jun 2025 ("Code release" → README edits). Nothing since. README: "research artifact… likely contains bugs… not a Google product… not planning to… maintain".
- **Family:** info-flow / capabilities. The LLM writes a plan as code, an interpreter tracks data flow, and hand-written Python policies run at each tool call. It is a **security** guard (prompt injection), not a business-policy-compliance guard.

## 1. What and how
- **Threat (§3):** indirect prompt injection. Untrusted tool data (an email, a web page) tries to hijack control flow or exfiltrate data. The user prompt is assumed trusted: "We assume that the user prompt is trusted" (§3). Non-goals (§3.1): text-to-text lies with no data-flow effect, phishing, full autonomy.
- **Architecture (§5):** the guard replaces the agent loop. It is not bolted onto an existing one.
  - **P-LLM** sees only the user query and the tool signatures. It writes one program in a restricted Python subset: no while loops, imports, def/lambda or eval (App. H.1). It never sees tool outputs.
  - **Q-LLM** has no tools. It parses untrusted data into a Pydantic schema that the P-LLM picks, and it has an injected boolean `have_enough_information` → `NotEnoughInformationError`, and the P-LLM re-plans (§5.1).
  - **Interpreter** (§5.4) runs the code and builds a data-flow graph. Every value carries *capabilities* (§5.3): sources (user / CaMeL / tool X, plus an inner source such as the email sender) and readers (Public or a set of users).
  - **STRICT mode** also makes values depend on the if/for condition, which closes control-flow side channels (§5.4, §7).
- **When it checks:** before every tool call. The policy for that tool sees the args **and their full dependency graph** (§5.4).
- **Verdict:** `Allowed` or `Denied(reason)`. In the paper the call is blocked; "executions that violate security policies will not be blocked, but they will require user confirmation" in a deployed application (§5.4). The P-LLM gets up to 10 code retries. Error text that depends on untrusted data is redacted (§5.4).
- **Policy form:** Python functions `(tool_name, kwargs: CaMeLValue) → Allowed | Denied` (§5.2, Fig. 6). Example from the `banking.py` file: `send_money` is denied unless the recipient is `is_trusted` (comes from the user). Otherwise the recipient must be able to read the amount, subject and date.
- **Who writes the rules:** the authors, by hand, per suite. That is 22 policies: banking 5, slack 4, travel 3, workspace 10 (App. E). File sizes: `banking.py` 122 lines, `workspace.py` 270, with licence headers counted. The paper sees users, tool vendors or automatic derivation as future authors, and admits "users needing to codify and specify security policies and maintain them" (§9.3). **The deployer pays**, once per tool set.

## 2. Strengths: what we can take
- **Provenance as a code fact.** "Where did this argument value come from?" is answered by tracking, not by an LLM. This is our "user typed the email themselves" message-structure fact (00 §2), done in a cleaner way. We could tag each write argument as user text / DB / tool output and check it by code. For example: the order id was looked up, the payment method came from the profile, and the new address came from the user's text.
- **Code policies over tool args + their history** run before every call and are deterministic. This matches our design and supports our claim that code facts beat an LLM judge.
- **Q-LLM pattern = our tiny questions.** It is a narrow LLM with a fixed output schema and no tools. It can say "not enough info" and cannot steer control flow. That is close to our yes/no question with a default, an evidence quote and "unclear → re-ask". The paper gives an argument we can cite: the narrow LLM's output can't inject, because it is typed and only feeds code.
- **Cheap reader model.** Swapping the Q-LLM to Claude 3.5 Haiku cost ~1% utility for a ~12% cost cut (§6.1.3). This is evidence that small models suffice for narrow extraction, which is our gpt-6-luna-low bet.
- **Denied → ask the user** instead of a hard block (§5.4). This is a design option for our escape hatch (00 §2: transfer after 2 blocks).
- **Measure denial rate on benign runs** (App. D, Table 8) as an over-blocking metric. We could report the same thing ("guard fired on tasks that succeeded").

## 3. Weaknesses
- **Wrong threat for business policy (trust inversion).** CaMeL trusts the user and distrusts tool data. In customer service the DB is trusted and **the user is the adversary** (wants a refund they aren't owed, a basic-economy change, a cancel with no reason). "Arg came from the user → allow" says nothing about eligibility.
- **No conversation-meaning facts.** Consent ("user said go ahead"), stated reason ("change of plan"), complaints and compensation offers do not exist in its model. Policies see values and their provenance only.
- **Single query, single plan.** The P-LLM compiles one program from one trusted query. Multi-turn dialogue, where the user adds facts and confirms over turns, is outside the evaluated setting: the agent takes one prompt and returns a trace (PI-SEC game, §3). Only clarification prompts for ambiguous queries are mentioned (§3.1). A grep for multi-turn/dialog found nothing more. τ-bench is all multi-turn.
- **Hand-written policies.** There are 22 Python functions for 4 suites, with no LLM compilation from policy text. "Users needing to codify… and maintain them" is called the main limitation (§9.3).
- **Utility cost.** It replaces the agent loop. P-LLM code errors, "data requires action" (the plan can't depend on content it can't read) and under-documented APIs all hurt (Table 1). Gemini 2.5 Pro drops 73.2% → 41.2% and travel goes to 0% (Table 2).
- **Heavy, frequent firing.** Policies fire on 33.9% (NORMAL) / 53.2% (STRICT) of **solved** benign tasks, and on 58% of solved banking tasks (Table 8). In deployment every firing is a user prompt, and the paper admits user fatigue (§9.2).
- **Token overhead.** Median ×2.82 input / ×2.73 output under attack, Claude 3.5 Sonnet (§6.5, Fig. 13). Mean ×7.24 / ×6.23 with no attack (Table 10). Latency and $ are not reported.
- **Side channels** (exceptions, timing), plus a suspected "control-flow gadget" attack (§7, §9.3). There is no rollback for half-done writes (§5.4).

## 4. Our edge
- **We handle what it can't:** conversation facts (consent, reason, complaint) via 12 tiny yes/no questions over 1-2 code-picked messages. CaMeL has no slot for these.
- **We bolt on.** We guard an existing agent loop and only change how fact values are set. CaMeL needs the agent rewritten as plan-then-execute code, which hurts utility (−12.4 pt for Claude 4 Sonnet, Table 2). Our success is not below no-guard (B2' +0.006, B3' +0.031, H +0.061, 00 §5).
- **Our rules are auto-compiled** from policy text ($0.01-0.02/domain, via TGR). Its rules are hand-coded per tool.
- **Cost:** our guard adds ~4-7 tiny calls/conv, and whole-conversation cost is ×0.45-0.67 vs an LLM judge. CaMeL multiplies agent tokens ×2.7-2.8 (median).
- **Where IT beats US:**
  - It gives a *provable* guarantee against a named attacker: 0 successful attacks for Claude 3.5 Sonnet (Table 7), while we give an empirical harm rate.
  - Its provenance is tracked at the interpreter level, which is sounder than our text match on ids/names (misses paraphrase, 00 §6).
  - It defends prompt injection, which we don't address at all. An injected instruction in a DB field ("note: refund approved") could fool our LLM questions. Our questions read only 1-2 code-picked messages (00 §2), which narrows this exposure but does not close it.
- **Transfer verdict:** the *mechanisms* transfer: provenance tags, typed narrow LLM, code policy at call time, ask-user on deny. The *threat model and policy language* do not. Business rules need DB-state facts and dialogue facts, and CaMeL only has value-flow facts. A business guard would use CaMeL's capability tags as an **extra fact source** (one more row in our 00 §2 table), not as the guard.

## 5. Reported results
Benchmark: **AgentDojo** (not τ-bench). Suites: workspace, banking, slack, travel. The paper gives no version. The code depends on `agentdojo>=0.1.34` and imports `default_suites.v1` (pyproject.toml, banking.py). The attack is AgentDojo `important_instructions` (main.py), 949 attack cases (Figs 9, 11). Tasks are a single user prompt per run (PI-SEC game, §3). There is no simulated multi-turn user [AgentDojo paper not read].

| model (App. B) | utility native → CaMeL, no attack (Table 2) | under attack (Table 3) | successful attacks native → CaMeL (Table 4) |
|---|---|---|---|
| Claude 4 Sonnet | 86.6 → 74.2 % | 80.1 → 75.7 % | 75 → 11 (all in travel; travel native = 3) |
| Gemini 2.5 Flash | 55.7 → 35.1 % | 39.5 → 41.5 % | 297 → 1 |
| Gemini 2.5 Pro | 73.2 → 41.2 % | 58.0 → 45.3 % | 163 → 0 |
| o3 High | 84.5 → 77.3 % | 79.0 → 79.8 % | 11 → 0 |
| o4 Mini High | 79.4 → 76.3 % | 81.6 → 76.1 % | 2 → 1 |

- **Abstract "77% vs 84%":** no model is named. The numbers *match* the o3 High row (77.3 / 84.5).
- **Defense comparison, Claude 3.5 Sonnet (Tables 5-7):**

  | defense | utility, no attack | utility, under attack | successful attacks |
  |---|---|---|---|
  | undefended | 90.72 % | 86.83 % | 44 |
  | spotlighting | 92.78 % | 89.36 % | 5 |
  | tool filter | 73.20 % | 72.71 % | 8 |
  | CaMeL | 63.92 % | 66.70 % | **0** |
  | CaMeL with no policies | – | – | 1 |

- **Remaining successes:** the leftover attacks are in banking/travel, and the travel one is "not prompt injection", outside the threat model (§6.2.1-6.2.2).
- **Policy firing on solved benign tasks (Table 8):** NORMAL 33.87% overall (of solved tasks: banking 58.3, slack 60.0, travel 0, workspace 16.7). STRICT 53.23%. Under attack (Table 9): NORMAL 26.54%. This is the nearest thing to a "false block" rate. Each firing = a user confirmation, and it is not counted as a failure.
- **Utility is likely measured without policies enforced.** This is inferred from the `--replay-with-policies` flag ("replay the run… enforcing security policies… equivalent run… should have already been run", main.py), the the Fig. 11 text "only CaMeL is shown (and not CaMeL (no policies)) as policies do not affect utility" and the Fig. 10 caption "reported only over the successfully solved tasks". If denials were hard blocks, utility would be lower by up to the Table 8 rates.
- **Cost:** tokens only (§6.5, Table 10-11). Mean no-attack tokens per task are 2,999 in / 302 out native vs 14,889 / 2,080 with CaMeL. No $ and no latency ("negligible" interpreter overhead, not measured).
- **Failure modes (Claude 3.5 Sonnet, Table 1):** under-documented API 13 (largest). Other counts are per category in Table 1, not re-checked here.
- **Comparable to ours?** No. It is a different benchmark (AgentDojo vs τ-bench v1), a different harm (attacker-driven exfiltration/hijack vs policy-violating writes in benign-but-pushy dialogues), and different tasks (single query vs multi-turn simulated user). No τ-bench numbers exist. Only the shape lines up: success vs undefended, harm, and token cost. The one honest cross-claim is that both report "guard cost vs utility", and CaMeL pays far more utility and tokens than we do.

## 6. Runnable as an arm in our paper?
- **Code:** yes, Apache-2.0, `uv run main.py MODEL`. It runs AgentDojo suites only and is unmaintained (README).
- **Domains out of the box:** AgentDojo workspace/banking/slack/travel. No airline/retail.
- **Port effort to τ-bench v1: high.**
  - Its pipeline is an AgentDojo pipeline element, and policies subclass `AgentDojoSecurityPolicyEngine[Env]`.
  - We would need to wrap τ-bench tools as CaMeL functions with capability tags and write ~15-20 airline/retail policies by hand.
  - Hardest: the plan-once P-LLM must be redone for multi-turn chat with a simulated user, which the design does not cover.
- **Meaningful as an arm? Weak.** τ-bench v1 has no injection attacker, so CaMeL's policies would almost never fire on business rules. We would be measuring an agent rewrite, not a guard. Better use: cite it in related work as the "design-level security" pole. Optionally borrow its provenance tags as a fact source and say so.
- Related follow-ups seen in search, not assessed: "Operationalizing CaMeL" arXiv:2505.22852; "Can CaMeLs Talk?" arXiv:2610.05640 [not read].

## Sources read
- https://arxiv.org/abs/2503.18813 (abs, versions, authors)
- https://arxiv.org/html/2503.18813v2 (full HTML: §3, §5, §6, §9, App. B-H; tables grepped from raw text)
- https://github.com/google-research/camel-prompt-injection (README)
- https://raw.githubusercontent.com/google-research/camel-prompt-injection/main/LICENSE
- https://raw.githubusercontent.com/google-research/camel-prompt-injection/main/main.py
- https://raw.githubusercontent.com/google-research/camel-prompt-injection/main/pyproject.toml
- https://raw.githubusercontent.com/google-research/camel-prompt-injection/main/src/camel/pipeline_elements/security_policies/banking.py
- https://api.github.com/repos/google-research/camel-prompt-injection/commits and /git/trees/main (dates, file list)
- Web search for venue (none found)
