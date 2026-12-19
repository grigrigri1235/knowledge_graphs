# replay: case reviewer notes (Opus)

Case list: `RB/cases/replay.md`. Rulings on the designer's open points are listed there too.

## AMENDMENT A1: how `main` gets O
- Problem: `main` must call `state.source_for(inputs, o)` [S48, B32] before `Guard.load(dir, backend=, state_source=)`, because `Guard.load` takes the state source. It also must compare the conversation domain with the compiled O domain [B33, B-X34]. The contract names no way for `main` to get `o`. Files says `--compiled` is "read through `Guard.load`", which cannot give O early.
- Proposed: `main` calls `v5.ontology.load(os.path.join(compiled, "O.json"))` (the guard contract's Files table names `O.json`, read through `ontology`). Add this to replay B33 and to the Files table. Tests patch `v5.ontology.load`.
- Blocks: RP-081..RP-094, RP-096..RP-101 (as far as they need this seam). Test writers write them now against the proposed seam. The lead holds the builder on these until the main session rules.

## AMENDMENT A2: `--domain` override vs `load_saved`
- Problem: B7 says `--domain` overrides `domain` "when the path has no such folder". `load_saved(path, *, select=None)` has no domain argument. Every file path has parent folders, so "no such folder" is not defined.
- Proposed: add `domain: str | None = None` to `load_saved`. If given, it sets `SavedConv.domain` for every row and the id uses it. If not given, `domain` is the folder two levels above `episodes.jsonl`; a path with fewer than three parent folders under the given root → `ReplayError`.
- Blocks: RP-025, RP-088.

## AMENDMENT A3: how `--policy allow|block` reaches the guard
- Problem: B23 says `--backend fake` uses `FakeBackend({}, default=<callable from --policy>)` and gives the exact reply only for `unclear`. For `allow`/`block` it says "use set answers (guard `set_answers`) stored as block/allow per question". But `replay(convs, guard, *, out_dir, expect)` has no `set_answers` argument, and the question ids are not named as coming from `guard.compiled.questions`. So two readings exist: (a) `main` builds `set_answers = {qid: policy for qid in guard.compiled.questions["questions"]}` and `replay` passes it to every `guard.check`; (b) the FakeBackend default returns a fixed raw reply for allow/block. They differ in what the guard allows (a set answer skips the window rule and quote check, questions B17).
- This changes what the guard blocks or allows in fake runs, so it may need the user batch as well.
- Proposed: reading (a). Add `set_answers: Mapping[str, str] = {}` to `replay()`, passed unchanged to every `guard.check`. `main` builds it from `guard.compiled` for `allow`/`block`; `unclear` uses `set_answers={}` and the FakeBackend default `{"answer":"unclear"}`.
- Blocks: RP-085. RP-073 is written loosely so it holds under both readings.

## LEAD (no behavior effect; reviewer ruling)
- OP1: row without `task_index` → `task_index=None`; id slot text not fixed. RP-017 does not assert it.
- OP5: an exception from `guard.check` that is not `StateError` or `PaidCallRefused` propagates from `replay()`. It is a bug, not an error row. RP-054.
- OP7: `summary.json["backend"]` when `replay()` is called directly: value in {"file","fake"}, not asserted further. Suggest `"file"` when unknown, or a `backend_name` kwarg if A3 adds kwargs anyway. RP-064.
- OP8: `replay()` creates `out_dir` if missing (`makedirs(exist_ok=True)`). RP-067.
- Seams: `replay.py` must reach `state.source_for`, `guard.Guard.load`, `envload.load_domain`, `paid_gate.install`, `conversation.parse` (and `ontology.load`, A1) through the module attribute at call time. Tell the builder; otherwise the monkeypatch seams miss.
- Slice C patches `paid_gate.install` with a zero-refusal fake gate, because the conftest gate is process-wide. RP-080 uses the real one and asserts only an int return.
- `gate_refused` in `summary.json` is an int (`Gate.count()`, or `len(Gate.refused())`); the contract text `Gate.refused()` returns a list in the skeleton. Suggest the contract say `Gate.count()`.

## Settled from contract/facts
- OP3: `errors.jsonl` is always written (empty when no errors). Only `pending.json` is conditional (Files, B18).
- OP4: `PaidCallRefused` stops the run at once, never an error row (B3). RP-053 accepts propagation or `exit_code==2`.
- OP6: `:stale` is added by `fact_eval` (fact_eval B5: `StaleAnswer` → `pending=(key + ":stale",)`); the guard copies `FactResult.pending` into `CheckRecord.pending` (guard B32). Replay copies keys as is.
