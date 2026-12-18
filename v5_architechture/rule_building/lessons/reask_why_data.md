# v4 re-ask ("second" wording): mechanics and data

All paths are under predicate_correctness/ unless noted. Read-only, from saved data.

## 1. Mechanics

- Fires on: first status in UNRESOLVED = unclear, quote_failed, bad_output (questions.py:493, 1439).
  So it also fires on a failed quote check and on unparseable output, not only on "unclear".
- Not fired when the hook is a stand-in (`standin`, line 1439). Stand-in runs never re-ask.
- Status rule: answer_status, questions.py:915-929. "unclear" stays unclear; a yes needs its quote
  found in a source, else quote_failed.
- Re-ask: same inputs, wording 2 (text `second.question`, id `<qid>b`), at questions.py:1429-1451.
  Counted as `reasks` (1441) and logged as event v4=reask with both keys and statuses (1442).
- Winner: wording 2 always. `_ask_with_reask` returns rec2 whatever it says (line 1445).
  Wording 1 is not combined with it. No vote.
- Still unresolved after wording 2: `_still_unclear`, questions.py:1454-1470 (decision D10).
  - on_unclear "block": raise UseBlockingValue(kind=unclear), counted as `blocking`.
  - on_unclear "allow": the expression must pass on_unclear=True/False. That value is used,
    counted as `unclear_allowed`, logged. A mismatch with the file's mode raises ValueError.
  - Same flow in `h_ask` (1473) and per candidate in `h_ask_first_yes_reask` (1490-).
- Per-question policy (data/questions/questions.json, field on_unclear):
  allow = K4, K13, K16. block = K1, K3, K6, K7, K8, K10, K12, K17, K18.
- `second` texts: every question has one (questions.json, `questions.<K>.second`, own version
  and text_sha256). Validator requires id `<qid>b` (questions.py:627-629).
  The second is a shorter or reworded text of the same question. K1b is a plain-words variant
  ("Has the user agreed that the agent should now carry out {action}?").
- Cache key includes wording (`q<second version>b.s<system version>`, questions.py:739-743),
  so a re-ask is stored as its own record and reused later without a call.
- Git: no commit message mentions second / re-ask (grep on 130 commits). Design is in
  docs/planning/tracker_v4/cases_spec.md (lines 75, 114).

## 2. Numbers

| What | Number | Source |
|---|---|---|
| Stored v4 answer records (real calls) | 991 | output/eval_v4/questions_answers_v4.jsonl |
| Wording 1 records | 979 | same |
| Wording 1 unclear | 11 (1.1%) | same |
| Wording 1 quote_failed | 1 | same |
| Wording 1 bad_output | 0 | same |
| Re-asks (wording 2 records) | 12 | same |
| Re-ask share of records | 1.2% | same (12/991) |
| Re-ask by question | K13: 11, K1: 1 | same |
| Wording 1 unresolved by question | K13: 11, K1: 1 | same |
| Re-ask result | yes 5, no 1, still unclear 6 | same |
| Changed the answer (unclear/quote_failed -> yes/no) | 6 of 12 (50%) | same |
| Still unresolved after wording 2 | 6 (all K13, policy allow) | same |
| Re-ask tokens (in / out) | 7,599 / 2,371 | same (usage field) |
| All tokens (in / out) | 721,629 / 83,927 | same |
| Re-ask share of tokens | about 1.1% in, 2.8% out | same |
| Re-ask cost / total cost | $0.00195 / $0.1141 (1.7%) | same (cost_usd) |
| Dev run 1 asks log: re-asks (wording 2 rows) | 10 (yes 5, unclear 5; 1 no) of 1,301 rows | output/eval_v4/dev/asks_v4dev_real_20261024T080806Z.jsonl |
| Dev run 2 (offline replay) re-asks | 3 of 1,366 rows (all from cache) | output/eval_v4/dev/asks_v4dev_real_20261024T084043Z.jsonl, offline_real_report.md |
| Offline: unclear allowed | 1 | output/eval_v4/dev/offline_real_report.md |
| Offline: tiny blocks | 18 (v4) | same |
| Planned call budget for all dev passes | up to 1,347 new calls, $0.077 | output/eval_v4/dev/dev_answers_count.md |
| Was the re-ask change correct (vs label/judge) | not found | no per-record label join in saved data |
| Share of unclear caused by quote check vs model | not found | not split in logs |
| Re-ask on other eval sets (B1v4, B2v4, B3v4, Hv4) | not checked | only dev store and dev asks logs read |

Notes on the numbers:
- Dev run 1 shows 10 wording-2 rows but the store holds 12 records. Run 1 rows count only
  records seen in that run, and one run-1 row key can repeat. Treat 12 (the store) as the count
  of distinct re-asks.
- Both dev runs are in-sample (the questions were designed on these 200 conversations).

## 3. Neutral summary

1. The re-ask is rare: 12 of 991 stored calls (1.2%), and almost all on one question (K13: 11 of 12).
2. It fires on unclear and on a failed quote check, and wording 2 always overrides wording 1.
3. Half the re-asks changed the result (5 yes, 1 no); the other half stayed unclear and fell to the question's policy.
4. Cost is small: about 1.7% of dollars and 1-3% of tokens.
5. Whether the changed answers were right is not found; nothing in the saved data labels them.
