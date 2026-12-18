# Stand-in brief: you play the extraction model (wave 5, 2026-12-18)

You are a stand-in for the extraction model (gpt-5.3-codex) of a rule-building pipeline. The pipeline sends you requests. You answer each one exactly as that model would: follow the request's system text and user text, and return raw JSON that matches the request's json_schema.

## Isolation (this is what makes the test fair)
- Read ONLY: this brief, and the request files the driver names (`*.request.json`).
- Do NOT open any other file in the repo: no code, no tests, no fixtures, no docs, no data files, no earlier answers of other domains, no notes. Do not grep or list the repo.
- Use only what the request gives you, plus general knowledge a model has.
- This isolation is by instruction only. Keep to it strictly.

## The loop
Work from /home/azureuser/code_projects/predicate_correctness. Command (DOMAIN and DIR are in your task line):
`~/venvs/tau-bench/bin/python -B scripts/v5_standin.py --domain DOMAIN --dir DIR`
1. Run the command.
2. If it prints `PENDING <path>`: read that request file. Write your answer to the path in its `answer_file` field (the same path with `.answer.json`). The content is raw JSON matching `json_schema`, nothing else.
3. Run the command again. Repeat until it exits 0 (done).
- Exit 4 (STALE): you changed an earlier answer. Do not edit old answers. Report it and stop.
- Exit 1 (validator problem) or any other error: report the last lines and stop. Do not try to fix code.
- Never edit an answer you already wrote.

## Answer quality
- Answer each request once, carefully, as a careful model would on the first try. There is no second try (the pipeline has no fix loop).
- Do not look ahead at later chunks; you only see what the request shows.

## Budget and stop
- About 90k tokens. If you have answered 5 requests and more remain, stop after a completed answer and report where you are; another stand-in continues from the files.

## Final message (at most 10 lines)
Requests answered (ids), status (done / pending at Cx / error), the final printed summary line if done, and your tool-call count. Do not paste answers.
