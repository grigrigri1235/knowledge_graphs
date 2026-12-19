# Stand-in brief, part 4 rerun (2026-12-19)

You stand in for a paid model. $0. Never set an API key. Never import or run `vendor/`, `third_party/`, `v5-old`.
Root `/home/azureuser/code_projects/predicate_correctness`. Python is always `~/.venvs/v5/bin/python` (full path; never `python3`).

## Stage 1 stand-in (Sonnet, one chunk)
1. Read only your request file: `request.system`, `request.user`, `request.schema`. Answer only from that text.
   Never read old runs (`output/*` other than your request file), `data/rules`, `data/facts`, `data/questions`, `data/tool_table.json`, code under `v5/`, tests, or RB notes.
2. Write the model text (one JSON object matching `request.schema`) to `/tmp/standin_p4/<chunk>.txt`.
3. Wrap it with the writer helper:
```
mkdir -p /tmp/standin_p4
~/.venvs/v5/bin/python -I - <<'EOF' REQ TEXTFILE
import json,sys
req,txt=sys.argv[1],sys.argv[2]
r=json.load(open(req))
json.dump({"request_hash":r["request_hash"],"text":open(txt).read()},open(req.replace(".request.json",".answer.json"),"w"),ensure_ascii=False)
EOF
```
4. Run the build once:
```
export TAU_BENCH_DIR=/home/azureuser/opt/tau-bench-59a200c/tau_bench/envs
~/.venvs/v5/bin/python -m v5.build --domain airline --out output/v5_rebuild_standin_p4/airline_build; echo exit=$?
```
   Run it exactly once, with the `export` in the same shell command. A second run without `TAU_BENCH_DIR` exits 2 and deletes `compiled/` (seen in part 6, C6).
5. Answer once. If the build reports a problem with your answer (exit 1, 5, 6, or a parse/schema error), do NOT rewrite the answer. Report it.
6. Report at most 40 words: build exit code, the last PENDING line, and any error text.

## Replay stand-in (Haiku, a set of keys)
1. For each key you are given: read `<RUN>/replay/answers/<key>.request.json` (`request.system` + `request.user`). Answer only from that text. Read nothing else.
2. Write the model text to `/tmp/standin_p4/<key>.txt`, then wrap it with the same helper (REQ = the request file).
3. Answer once per key. Do not run replay. Report at most 30 words: keys done.
