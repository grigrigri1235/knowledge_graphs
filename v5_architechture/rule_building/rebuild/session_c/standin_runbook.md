# Stand-in runbook (C3.1)

Goal: one airline build + replay with agents standing in for the paid models. $0, no paid API.
All commands run from `/home/azureuser/code_projects/predicate_correctness` with `~/.venvs/v5/bin/python` (call it `PY`).
No agent imports or runs `vendor/`, `third_party/`, `v5-old`. Do not set any API key.

## 1. How answers reach the code
- `v5/backends.py` `FileBackend(dir).complete(key, request)`:
  - reads `<dir>/<key>.answer.json`. Missing or empty → writes `<dir>/<key>.request.json` and raises `AnswerPending`.
  - answer file must be JSON `{"request_hash": "<sha256>", "text": "<model text>"}`.
  - `request_hash` = sha256 hex of `json.dumps(request, sort_keys=True, separators=(",",":"), ensure_ascii=False)`. It is also stored in the request file (`request_hash` field). Copy it from there.
  - hash differs → `StaleAnswer`, request file rewritten. So old caches (Stage 1 PROMPT_VERSION `s1-3`) never match: do not reuse `output/v5_standin*` answers.
- Request file shape: `{"key","request_hash","request":{...}}`. `request.system` / `request.user` is what the model sees (Stage 1 also has `request.schema`).
- `--backend canned` (`--drafts-dir`) exists for tests; do not use it here. Use default `--backend file`. `--backend real` passes argument parsing but is refused at run time (`backends.py:205-212`, exit 2), not at parsing.

## 2. Build (gpt-5.3-codex stand-in: Sonnet agents)
Run dir: `OUT=output/v5_rebuild_standin/airline_build` (build clears only its own files: O.json, stage0.log, build.log, warnings.jsonl, summary.json; `tagger/` and `stage1/` answers stay). `compiled/` is deleted on every build (`build.py:120-122`). It holds outputs, not answers.
Fresh run dir: start from a dir that does not exist. The build creates it and writes the first request (exit 3). Then copy in any reused answers (check `request_hash` matches). A dir with files but no `build.log` is refused with exit 2 (`build.py` `_clear`).
```
PY=~/.venvs/v5/bin/python
export TAU_BENCH_DIR=/home/azureuser/opt/tau-bench-59a200c/tau_bench/envs   # required (envload B4); unset -> exit 2
OUT=output/v5_rebuild_standin/airline_build
$PY -m v5.build --domain airline --out $OUT      # exit 3 = pending, request written
```
Loop until exit is not 3:
1. Tagger first. Request: `$OUT/tagger/tag_airline.request.json`. Agent reads `request.system` + `request.user` (tool list), writes the model text to `$OUT/tagger/tag_airline.answer.json`.
   - Text: one JSON object `{"tools":[{"tool","tag","target_arg","target_type","reason"}, ...]}`, one row per tool, exactly those 5 keys, tag in read|update|create|unclear. (Format example: `output/v5_standin_run2c/airline/tagger/tag_airline.answer.json`, format only.)
2. Then Stage 1, one chunk per call, in order: `$OUT/stage1/stage1_C<n>.request.json` → `$OUT/stage1/stage1_C<n>.answer.json`. (Old runs used `C1.*` names; the real key is `stage1_<chunk id>` — check the filename that the build writes.)
   - Text: one JSON object matching `request.schema`: `{"rules":[{id, action, condition, sentences, description, exception_of, exception_subtype}...], "no_rule_reason": null|str, plus helpers if the schema lists them}`. Read `request.system` for the prompt (s1-3). Later chunks depend on earlier answers (the request includes rules so far), so write chunk answers one at a time; re-run the build after each.
   - Sonnet agent must answer only from the request text. It must not read old runs, `data/rules`, `data/facts`, `data/questions`, `data/tool_table.json` (forbidden by the paid gate).
3. Writer helper (agent runs it per answer; text in a file):
```
$PY -I - <<'EOF' REQ TEXTFILE
import json,sys
req,txt=sys.argv[1],sys.argv[2]
r=json.load(open(req))
json.dump({"request_hash":r["request_hash"],"text":open(txt).read()},open(req.replace(".request.json",".answer.json"),"w"),ensure_ascii=False)
EOF
```
Done when build exit is 0 (1 = cross-file problem, 5 = stub rate above limit, 6 = lost chunk/no rules: report, do not hide). Check `$OUT/summary.json`. Output for replay: `$OUT/compiled/` (needs `O.json`, `build_ok.json`).

## 3. Replay inputs (15 rows, all 10 tasks)
Data: `data/partner_runs/luna_val/airline`, arm `none` (30 rows = 10 tasks x 3 repeats). Use `--limit 15`: the first 15 rows cover all 10 tasks. `--limit 10` drops task 17 and doubles task 4.
Do not pass the set root `luna_val`. It also loads 9 retail/none rows (tasks 4, 6, 21), and `--domain airline` relabels them as airline.
Conversation id = `luna_val/airline/none/<task>#<row>`. Row = position in `none/episodes.jsonl`. Row id is not task id. Rewards differ between repeats of one task.

First 15 rows (row: task, reward, write tools):

| row | task | reward | writes |
|---|---|---|---|
| 0 | 6 | 1 | update_reservation_flights |
| 1 | 4 | 0 | update_reservation_flights, update_reservation_passengers |
| 2 | 21 | 1 | none |
| 3 | 36 | 1 | none |
| 4 | 26 | 0 | none |
| 5 | 29 | 1 | none |
| 6 | 43 | 1 | update_reservation_passengers |
| 7 | 19 | 0 | book_reservation |
| 8 | 4 | 0 | update_reservation_flights |
| 9 | 8 | 0 | cancel_reservation |
| 10 | 6 | 0 | update_reservation_flights |
| 11 | 19 | 0 | none |
| 12 | 8 | 0 | book_reservation, cancel_reservation |
| 13 | 26 | 0 | none |
| 14 | 17 | 1 | none (48 msgs) |

Later rows, for reference: row 21 = task 4, reward 1, baggages + flights + passengers. Row 28 = task 8, reward 1, book + cancel. Row 29 = task 17, reward 1, 62 msgs. Task 21 has no write calls in any row.

## 4. Replay (gpt-6-luna stand-in: Haiku agents)
```
RUN=output/v5_rebuild_standin
$PY -m v5.replay --compiled $OUT/compiled --data data/partner_runs/luna_val/airline --domain airline \
  --out $RUN/replay --backend file --limit 15 --arm none
```
- Answers dir default `$RUN/replay/answers` (or `--answers DIR`). Exit non-zero with `$RUN/replay/pending.json` (`{"count","keys"}`) = questions waiting.
- For each key K: request in `$RUN/replay/answers/K.request.json`. A Haiku agent reads `request.system` + `request.user` and writes `K.answer.json` with the hash writer above.
- Text must be one JSON object (optional ``` fence): `{"answer":"yes"|"no"|"unclear","quote":"<exact text copied from the window>","missing":"<str>"}`. Only keys answer/quote/missing. A "yes" quote must appear verbatim in the shown window, else it counts as quote_failed. Unsure → "unclear" (rule's on_unclear applies).
- Keys are sha256 hex names. Fan out ~1 Haiku agent per ~5-10 keys (target about 1 per conversation), each writing only its own files. Haiku answers only from the request text.
- Re-run the same replay command until pending is empty. Results: `$RUN/replay/{checks.jsonl,errors.jsonl,summary.json,replay.log}`.
- `--backend fake --policy allow|block|unclear` is a no-LLM fallback (no agents), for a sanity run only.
- Batch 8-10 keys per Haiku stand-in. A stand-in costs about 37k tokens fixed (retro part 5, not measured).
- Grouping helper: `predicate_correctness/scripts/replay_round.py --run $RUN --groups-dir DIR [--batch 9]` splits pending keys into DIR/group<i>.txt (whole convs per group), one agent per group.
- Analysis tools: `predicate_correctness/scripts/block_view.py` (blocks per replay dir) and `predicate_correctness/scripts/rule_map.py` (rule map between two builds).

## 5. Checks
- After fix B3 lands, a `--domain` that does not match the data path fails. It no longer relabels.
- `$RUN/replay/summary.json` shows backend `file`, gate_refused 0, no paid calls.
- Keep everything under `output/v5_rebuild_standin/`. Do not touch `output/v5_standin*`, `output/refactor_baseline/`.
