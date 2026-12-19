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
- `--backend canned` (`--drafts-dir`) exists for tests; do not use it here. Use default `--backend file`. `--backend real` is refused.

## 2. Build (gpt-5.3-codex stand-in: Sonnet agents)
Run dir: `OUT=output/v5_rebuild_standin/airline_build` (build clears only its own files: O.json, stage0.log, build.log, warnings.jsonl, summary.json; `tagger/`, `stage1/`, `compiled/` answers stay).
```
PY=~/.venvs/v5/bin/python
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

## 3. Replay inputs (10 conversations)
Data set `data/partner_runs/luna_val` (arm `none`, 30 rows = 10 tasks x 3 repeats; replay loads by task index). Pick tasks (guard-relevant writes in the saved conversation):

| task | write tools in saved convo | reward |
|---|---|---|
| 4 | update_reservation_flights, update_reservation_passengers | 0 |
| 6 | update_reservation_flights | 1 |
| 8 | cancel_reservation (task 8 also book+cancel) | 0 |
| 19 | book_reservation | 0 |
| 21 | baggages + flights + passengers | 1 |
| 43 | update_reservation_passengers | 1 |
| 26 | none (read only) | 0 |
| 36 | none | 1 |
| 29 | none | 1 |
| 17 | none, long (62 msgs) | 1 |

Arm `none` with `--limit` is not selective, so use `--tasks 4,6,8,19,21,26,29,36,43,17`. That gives up to ~30 conversations (3 rows per task); conversation id = `luna_val/airline/none/<task>#<row>`. If too many, add `--limit 10` (first 10 by file order) after a first pending pass.

## 4. Replay (gpt-6-luna stand-in: Haiku agents)
```
RUN=output/v5_rebuild_standin
$PY -m v5.replay --compiled $OUT/compiled --data data/partner_runs/luna_val --domain airline \
  --out $RUN/replay --backend file --tasks 4,6,8,19,21,26,29,36,43,17 --arm none
```
- Answers dir default `$RUN/replay/answers` (or `--answers DIR`). Exit non-zero with `$RUN/replay/pending.json` (`{"count","keys"}`) = questions waiting.
- For each key K: request in `$RUN/replay/answers/K.request.json`. A Haiku agent reads `request.system` + `request.user` and writes `K.answer.json` with the hash writer above.
- Text must be one JSON object (optional ``` fence): `{"answer":"yes"|"no"|"unclear","quote":"<exact text copied from the window>","missing":"<str>"}`. Only keys answer/quote/missing. A "yes" quote must appear verbatim in the shown window, else it counts as quote_failed. Unsure → "unclear" (rule's on_unclear applies).
- Keys are sha256 hex names. Fan out ~1 Haiku agent per ~5-10 keys (target about 1 per conversation), each writing only its own files. Haiku answers only from the request text.
- Re-run the same replay command until pending is empty. Results: `$RUN/replay/{checks.jsonl,errors.jsonl,summary.json,replay.log}`.
- `--backend fake --policy allow|block|unclear` is a no-LLM fallback (no agents), for a sanity run only.

## 5. Checks
- `$RUN/replay/summary.json` shows backend `file`, gate_refused 0, no paid calls.
- Keep everything under `output/v5_rebuild_standin/`. Do not touch `output/v5_standin*`, `output/refactor_baseline/`.
