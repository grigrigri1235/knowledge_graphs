# 0c: stand-in entry for Stage 1 (and the tagger)

Read-only study. Commit 27540c7. Nothing in the repo was changed except this note.
Scratch renders: /tmp/claude-1000/s/908884457578/scratchpad/{airline,retail}/ (C*.prompt.json).

## 1. How a backend is called today (stage1.py)

- Interface: any object with `name` (str) and `complete(chunk_id: str, prompt: {"system": str, "user": str}) -> str`. Optional `usage` dict is copied to summary.json.
- Called once per chunk in `run()` (stage1.py ~l.543): `build_prompt(o, rules, ch, sentences, template)` -> writes `<C>.prompt.json` -> `raw = backend.complete(ch.id, prompt)` -> writes `<C>.raw.txt`.
- Any exception from `complete` aborts the run: `finish("aborted at Cn ...")` writes summary, then re-raises. Not a drop (P7 policy).
- Output is the raw text. `parse_response` (l.277) takes a JSON object, tolerates a ```json fence.
- Where the answer is checked: `prune()` (l.386) calls `draft.validate_draft(d, o, chunk, rules)` and `D.blocking(...)` in a loop, then drops or stubs failing parts. Then `D.apply_draft(o, rules, clean)` (draft.py:736) merges and can still refuse. This is the "real code" check.
- Where the strict JSON schema is built: `draft_schema()` (l.171) reads `tracker/extract/draft_schema.json` (9.5k chars), drops `$schema` and `title`. Only `RealBackend.__init__` calls it (`self.schema`). `RealBackend.complete` sends it as `text={"format": {"type": "json_schema", "name": "draft", "schema": ..., "strict": True}}` via `responses.create`.
- Gap: the schema is NOT checked locally on any path. Nothing runs jsonschema on an answer. The service would enforce it; fake and saved paths do not. `validate_draft` covers semantics, and probably most shape (not verified line by line).
- `jsonschema` 4.26.0 is installed in the venv, but tests must use the standard library only (AGENTS.md). So a schema check on stand-in answers has to be optional in code (try import) or a hand-written shape check. Not decided here.
- Backends in stage1.py: `FakeBackend` (l.181) and `RealBackend` (l.205). CLI `--backend {fake,real}` only.

## 2. What are "standin" and "saved"?

- "saved" = `tracker.questions.answer_backends.SavedBackend` (l.103). It is v4's tracker answer backend. Interface is `answer(*, qid, key, **kw) -> dict`. It always raises `AnswerNotSaved`. The store lookup is elsewhere. Wrong interface, wrong payload (tracker question answers, keyed by hash). It does not fit Stage 1.
- "standin" = v4 offline stand-in runs (files `offline_standin_report.md` under output/eval_v4 and output/refactor_baseline; proof-gates G1). It is a run mode of the tracker, not a Stage 1 class. Does not fit.
- "fake" = `FakeBackend`. Fit: it can take answers from a file (`--canned DIR` reads `<chunk_id>.json` or `.txt`). Limits:
  1. A missing file silently gives a "no rule here" draft. It does not stop. So it cannot do "wait for the answer".
  2. It does not write the request in a form a subagent should read (the run does write `<C>.prompt.json` before `complete`, but the run then goes on).
  3. Request k needs the answers before it (O grows), so all prompts cannot be rendered up front. A canned dir only works if all answers exist before the run starts.
- Conclusion: no existing backend gives stop-and-resume. A tiny new backend is needed. Everything after the answer (parse, prune, apply) already is the real code.

## 3. Smallest design: file-based stand-in backend

New class `FileBackend` in stage1.py (or a new tracker/extract/standin.py; one class, about 40 lines). Name `"standin"`.

```
class AnswerPending(BackendError): ...   # carries chunk_id and the request path

class FileBackend:
    name = "standin"
    def __init__(self, dir, schema=None): ...
    def complete(self, chunk_id, prompt):
        req = dir/f"{chunk_id}.request.json"
        write req = {"chunk_id", "system", "user", "json_schema": schema, "answer_file": str(dir/f"{chunk_id}.answer.json")}
        ans = dir/f"{chunk_id}.answer.json"
        if not ans.exists(): raise AnswerPending(...)
        return ans.read_text()
```

Flow: the runner (CLI `--backend standin --standin-dir DIR`) renders chunk k, writes the request, and raises `AnswerPending` when the answer file is missing. The agent loop: run -> read `Ck.request.json` -> subagent writes `Ck.answer.json` -> rerun.

Resume without a rerun of paid or random work: the rerun re-renders C1..Ck-1 from the saved answers (same code, deterministic), so O and rules at chunk k are rebuilt exactly. It is idempotent as long as the saved answers do not change. If an old answer is edited, later requests change. Cheap check: the backend stores the sha256 of each prompt next to the request (`Ck.request.sha`); on rerun, if the stored sha of an answered chunk differs from the new render, raise (the answer was made for a different request).

Changes needed:
1. `run()`: on `AnswerPending`, `finish("pending at Cn")` instead of "aborted at ..." and return normally (so the CLI exits 0 with a clear message). Today every exception is "aborted"; add one `except AnswerPending` branch. Do not wipe drops/warnings of answered chunks: `run()` truncates drops.jsonl and recomputes everything each run, which is fine since it re-applies all answers.
2. `main()`: add `standin` to `--backend` choices; add `--standin-dir`. Never the paid flag. Print "pending: write DIR/Ck.answer.json".
3. `draft_schema()` result goes into the request file so the subagent sees exactly what the real model would be constrained to.
4. Optional: run a schema check on the answer with `jsonschema` if importable, else skip, and write the result to the summary row. Mark "not the Azure strict-mode test".

Subagent isolation (by instruction only): the subagent reads only `Ck.request.json` (system, user, schema). Do not give it the repo path to data/ or tool_table.json. The request holds the full prompt text, so it needs nothing else.

Tests to add (tests/test_extract_stage1.py or a new tests/test_extract_standin.py; standard library only, tmp dirs):
- missing answer: `run` with FileBackend stops at C1, writes `C1.request.json` with keys system/user/json_schema, status "pending at C1", no exception out of `main`.
- request equals prompt: request system/user equal `build_prompt(...)` output byte for byte; schema equals `draft_schema()`.
- resume: put a valid `C1.answer.json`; rerun applies it, then stops at C2; the C2 request contains the items/rules from C1 (O grew).
- bad answer goes through real checks: an answer with an unknown tool in a rule is dropped and logged in drops.jsonl, same as the fake backend gives.
- stale answer: change C1's answer after C2 was requested; the sha check raises.
- no network, no `RealBackend` import (assert `openai` not in sys.modules).
- `tests.test_no_gold_scan` still passes (no domain words in new code).

## 4. Tagger reuse

The tagger will be one LLM call per tool (or a batch) with a system text, user text and a JSON schema for `{tool: read|change}`. If it calls `backend.complete(key, {"system","user"})` with a `schema` argument, `FileBackend` serves it unchanged: key `tag_<domain>` instead of `C<k>`. Needed: make `FileBackend.complete(key, prompt, schema=None)` and let the schema be per call. The tag answer fails closed in the tagger code (missing or unclear -> change). `AnswerPending` is the same stop. Suggest putting `FileBackend` and `AnswerPending` in their own small module, so both stage1 and the tagger import it.

## 5. Dry render at $0 (done, no code change needed)

Command (no network, FakeBackend, out dir in scratch):
`~/venvs/tau-bench/bin/python -B -m tracker.extract.stage1 --domain {airline,retail} --backend fake --out <scratch>/<domain>`
It ran clean from `data/v5/<domain>/O0.json` and `data/policies/<domain>_wiki.txt`.

| domain | chunks | system chars | user chars (range) | tokens ~ (chars/4) per request |
|---|---|---|---|---|
| airline | 6 | 18063 | 12847 - 13575 | 7.7k - 7.9k |
| retail | 8 | 18063 | 12023 - 13223 | 7.5k - 7.8k |

Caveats:
- The fake backend adds no rules or items, so O never grows. These sizes are the floor for each chunk's request. Real requests grow with every added item and earlier rule (the "earlier rules" block and the added items in O). Growth is not measured. Guess: a few hundred tokens per chunk; unverified.
- Total request volume is about 47k tokens (airline) and 61k tokens (retail) at the floor, read by the subagent one request at a time. Each answer is bounded by the 32k output cap of the real backend.
- System text is the same 18k chars for every chunk (prompts/stage1.md method plus question-style lessons).

## 6. Missing / blocking

- Missing: the FileBackend, the `AnswerPending` branch in `run()`, the CLI flag, the tests above. About 1 small brief.
- Not checked locally: Azure strict-schema acceptance of draft_schema.json (never checked by any code); the stand-in run does not test it.
- The prompt template is domain-free (tests enforce it). Not checked here: whether the rendered O text or policy text shows tool lists in a way that tells the subagent what each tool does (relevant to the earlier question "how does the agent know the tools?"). The request would show it, so the coordinator can read C1.prompt.json in scratch.
- Nothing is blocking.
