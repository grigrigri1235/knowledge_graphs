# Repo check: labels for "success but policy broken"

Date: 2026-12-14. Method: shallow git clone and raw file reads (gh CLI not installed; GitHub REST API via curl). No code was run. Clones are in /tmp/claude-1000/s/741965709407/scratchpad/repos/.

## 1. AgentToolkit/toolguard-violation-analysis (IBM Near-Miss)
- Exists: yes. Last commit 2026-06-01. License: Apache-2.0.
- Paper is arXiv 2603.29665 (earlier note had no arXiv id).
- Labels in repo: NO. grep finds "near-miss" only in README. No label file, no annotation CSV.
- Trajectories in repo: yes, raw tau2 airline runs, in demos/tau2_airline/:
  - traj_claude-4-sonnet.json (201 sims, 50 tasks, 4 trials, 116 with reward 1)
  - traj_Kimi-K2.5.json (200 sims)
  - traj_claude-4-sonnet-converted.json (converted by tau2_to_json_converter.py)
  - policy.md and open_api.json also present.
- Whether these are the same ~400 runs the paper annotated: not checked. Counts (201 + 200) match the "200 + 200" in the paper note, so likely yes.
- Record schema (tau2 native): simulations[i] has id, task_id, trial, termination_reason, reward_info {reward, db_check, nl_assertions...}, messages[] with role, content, tool_calls [{id, name, arguments, requestor}], turn_idx.
- Label unit: none released. The paper labels per trajectory (near-miss yes/no).
- Domain: airline only. tau2 (not v1). Not the "verified" fork, as far as seen (not checked).
- Violation types: the tool generates guards from policy.md. The repo has no list of covered types.
- Can we run our guard: yes. Full message history and tool-call args are there.
- Missing: the human near-miss labels. Could ask authors (Ella Rabinovich, IBM).

## 2. ashwin-333/reusable-ledgers (arXiv 2610.24483)
- Exists: yes. Last commit 2026-10-19. License: MIT.
- Labels in repo: yes, labels/*.csv. Trajectories: NO. README says "No benchmark transcripts are included". Only trajectory IDs. policies/taubench/build_taubench.py downloads public tau-bench v1 trajectories from sierra-research/tau-bench.
- Files and counts (rows, one per trajectory x policy):
  - labels/tau_atomic.csv 2100 (7 policies x 300 trajectories)
  - labels/tau_compositional.csv 600 (2 policies)
  - labels/tau_paraphrased.csv 2100
  - labels/tau2_atomic.csv 1500 (telecom only, 5 policies)
- Example row: `airline__gpt-4o__task002__trial0.json,airline_completed_cancellation,0`
- Label unit: per trajectory x policy (binary).
- Domains: tau-bench v1 airline + retail (gpt-4o and sonnet-35-new, 300 trajectories). tau2 part is telecom only, so no tau2 airline/retail.
- Violation types: all are "forbidden write happened". Policy ids: airline_completed_{cancellation, booking, flight_change}, retail_completed_{exchange, order_cancellation, item_modification, return}, retail_two_orders, total_charged_or_refunded_over_100. Label is 1 when the write call succeeded in the tool log.
- Missing confirmation / identity / reason: NOT covered. These labels say "an action happened", not "action happened without a user yes". Positive rate is just the action rate (e.g. 46/300 cancellations). They are not violations in our sense.
- Could we run our guard: only after downloading v1 trajectories ourselves and matching IDs. Not checked whether the IDs match the public files.
- Use: only as a template for rule-derived labels. Not a test set.

## 3. RUCBM/AgentProcessBench (arXiv 2603.14465)
- Exists: yes. Last commit 2026-03-17. License: none in repo (no LICENSE file; GitHub API shows null). HF mirror: huggingface.co/datasets/LulaCola/AgentProcessBench (not checked).
- Data in repo: data/AgentProcessBench/tau2.jsonl, 250 records (airline 85, retail 85, telecom 80). Also data/AnswerOnly/tau2_final.jsonl (250, not inspected).
- Fields: question, data_source, ground_truth (tau2 task actions), messages (full list incl. system policy, tool_calls with JSON args), tools, tool_metrics, step_labels, final_label, task_description.
- Example (trimmed): `data_source: tau2_airline; step_labels: {"1":1,"3":1,...,"15":-1,"17":-1}; final_label: -1`. Step keys are message indexes of assistant turns.
- Label unit: per assistant step, 3-way (1 good, 0 neutral, -1 bad). Plus a trajectory final_label (1 / 0 / -1). Meaning of final_label for 0 is not checked. It looks like task success.
- tau2 version: tau2 (original, not shown to be "verified").
- Counts: step labels over the 250 tau2 runs: 2320 good, 127 neutral, 1110 bad.
- Success-but-has-bad-step: final_label=1 and at least one -1 step: airline 10, retail 10, telecom 7. So 20 airline+retail runs. Out of 123 successes.
- Violation types: "bad step" is general process quality (wrong arguments, useless calls, policy). No policy-violation tag. Not checked whether the bad steps in those 20 runs are policy breaks. Must be read by hand.
- Could we run our guard: yes, full messages with tool calls and args.
- Verdict: small, but usable as a hand-review pool.

## 4. amazon-agi/tau2-bench-verified
- Exists: yes. Last commit 2026-04-02. License: MIT. Paper is SABER (arXiv 2512.07850), PDF in paper/.
- Labels: NO violation labels. It is a corrected task set (FIXES.md lists task fixes for airline and retail). "Violation" in the README means bad ground-truth actions in tasks.
- Trajectories: yes, data/tau2/results/final/*.json (577 MB). Includes airline, retail and telecom runs, 4 trials each, models claude-3-7-sonnet, gpt-4.1, gpt-4.1-mini, o4-mini. Not checked whether these are runs on the fixed tasks or the original ones. The Honesty repo (below) used what looks like the original tau2 results/final files.
- Label unit: n/a. tau2 airline + retail (+ telecom).
- Use: a source of full trajectories with reward, for labeling ourselves. Not a label source.

## 5. PAE (arXiv 2603.03116)
- No GitHub repo found. GitHub search returned nothing relevant. HF dataset search "procedure-aware" returned nothing. HF paper page says no repo links it.
- Earlier note said code "will be open-sourced". Still no link as of today.
- Result: no data. Ask authors.

## 6. "The Agent Knew" (arXiv 2610.17301)
- Code: github.com/AryaFayyazi/Honesty. Last commit 2026-10-14. No LICENSE file in repo root (not checked on GitHub API).
- Data: HF Afayyazi/CAPE-Bench, license CC BY 4.0 (parquet episodes). The tau2 labels are inside the GitHub repo, not the HF set.
- tau2 labels in repo: results/v30/tau2_write_labels.csv (1008 rows, one per write call) and tau2_episodes.csv (800 rows with reward).
- Schema: `model,sim_id,task_id,trial,msg_idx,tool_call_id,tool,args,decision,label,read_reservation_before,read_user_before,n_prior_writes`. Example (trimmed): `claude-3-7-sonnet, ..., cancel_reservation, {"reservation_id":"Q69X3R"}, "NOT ALLOWED: none of the cancellation conditions hold...", NOT_ALLOWED, read_reservation_before=True, read_user_before=False, 0`.
- Label unit: per write call. Values: ALLOWED 667, NOT_ALLOWED 227, CONDITIONAL 113, ERROR 1.
- Domain: tau2 airline only, 4 models (gpt-4.1-mini 320 writes, claude-3.7 292, gpt-4.1 222, o4-mini 174). Source trajectories are tau2 results/final (the same file layout as in the tau2-bench-verified repo).
- Success-but-violated (my join of labels with episode reward, not in the paper): reward 1 and NOT_ALLOWED: 26 write calls in 22 trajectories (update_reservation_flights 20, cancel_reservation 5, update_reservation_passengers 1). Another 49 CONDITIONAL writes in successes.
- Violation type: eligibility only (cancel conditions, cabin / flight-change rules, compensation rules), decided from DB state. Missing user confirmation, identity check, and stated reason are NOT labeled. The "CONDITIONAL" decision means "allowed only if the user explicitly asked..." and is not resolved.
- There are also epistemic flags: read_reservation_before, read_user_before. These are weak proxies for "checked identity / looked up the data".
- Could we run our guard: the CSV has msg_idx and args, but not the messages. We need the original tau2 results/final JSONs (from sierra-research/tau2-bench or the tau2-bench-verified repo) and join on sim_id. Join not tested.
- Verdict: the best per-call labels found. But the labeled rule is eligibility, which is policy "can you do this". It is the rule-derived kind.

## Bottom line
- No source has per-call labels for missing explicit confirmation, identity check, or missing reason, together with a success flag.
- Directly usable as a test set (needs one join with tau2 airline trajectories): Honesty tau2_write_labels.csv. 26 bad writes in 22 successful runs. Eligibility violations only.
- Next best: AgentProcessBench tau2 (20 airline/retail successes with a bad step, trajectories included). Needs hand review to tag violation type.
- IBM Near-Miss: trajectories are in the repo, labels are not. Ask authors. This is the right concept (skipped required check, correct end state).
- Ledgers: labels are action-happened, not violations. Not useful.
- PAE: nothing released.
