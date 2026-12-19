# state code review 1 (Opus, 2026-12-19)

Code: `predicate_correctness/v5/state.py` at `2e8d267` (312 lines). Tests: `tests/v5/test_state_*.py`, 130 passed, $0 guard: 0 refused calls.
Read: contract `RB/contracts/state.md`, facts F3.14–F3.17, `RB/cases/state.md`, `RB/p2/g3/notes/state.md`, `lead_rulings.md`, stage0 B16–B20, guard B31, skeleton `ontology`/`conversation` types.

## Verdict: FIX

Allow/block logic is correct on every path I traced. Replay order, done-call filtering, the stale rule, `ReadUnknown` paths and the three labels all match the contract.
The fix list is about cost and run shape (items 1 and 2), plus one fail-open read (item 3).

## What was checked and holds
- Replay order: `executed_before(step)` sorted by `(index, pos)` (l.81). Same-message lower-`pos` calls come from `conversation` (B7).
- Done filter: only `c.done` calls are replayed (l.92). Failed calls still appear in `events` and `shown` (B8, B22, ST-083).
- A done call with `args` None raises `StateError` before any replay (l.93-97, ST-056). `run_tool` errors become `StateError` naming step and call (l.113-118, B11). The cache is dropped on both.
- Args are deep-copied into `run_tool` and into the cache key (l.114, 119). A tool that mutates its args cannot poison the key.
- Cache: prefix match by `(name, args)` over done calls only (l.98-101, B12). Shorter or different prefix restarts from `fresh_db()` (B13).
- Shared DB vs live views: before an in-place extension, every still-latest view that holds the shared DB gets a private copy (l.122-127). So view A of conversation A cannot see calls replayed for conversation B. Traced by hand; no test covers it (see missing cases).
- Stale rule: per conversation object, checked first in all five reads, on all labels (l.171-173, B14, ST-064..068, ST-113).
- Live: reads `live_env.data` at each read (l.186, B5). Returns deep copies; `_with_id` copies before adding a key, so live data is never written (B6).
- `empty_db`: `db`/`db_all` raise `ReadUnknown` after the stale check (l.224, 235, B15). `shown`, `shown_all`, `events`, `today` work (B16).
- Unknown kind raises `ReadUnknown` in `db`, `db_all`, `shown`, `shown_all` (l.175-182, B17, B21). Missing table raises `ReadUnknown` (ST-024).
- `today`: first match, invalid date gives None, no fall-through (l.32-39, B25, ST-107).
- No import of other modules' code beyond `formula.ReadUnknown`. No file, network or paid call.

## Fix list

1. `state.py:79-89, 103-104, 122-127`: one full DB deep copy per cache extension, for nothing. `at()` calls `_replay` before `_register`. So during `_detach_views` the previous view of the *same* conversation still counts as latest and gets `copy.deepcopy(cache.db)`. That view goes stale a few lines later. In a normal replay (one `at()` per step, each adding calls) every step pays a full DB copy. `fresh_db()` is itself a deep copy of the start data, so the cache saves the replays but not the copy cost (B12 intent: "replays only the new calls"). On tau airline-size DBs this is the main cost of a check. Fix: before detaching, drop the current conversation's previous view from the latest set (or skip views whose conversation is `conv`). Behavior does not change: that view is stale either way.

2. `state.py:70, 75-77, 57`: memory grows with the number of conversations. `_latest` holds a strong reference to every conversation object and its last view forever. Each last view pins a whole DB: either the old shared DB (after a cache reset) or a private copy (after a detach). One `StateSource` per run over N conversations keeps N DBs alive. `cache.views` also grows while `at()` repeats at the same prefix. `_is_latest` and `_register` are linear scans over all conversations, so reads get slower as the run goes on. Fix: hold views by weak reference (for example a `weakref.WeakValueDictionary` keyed by `id(conv)`, checking view identity), and keep `cache.views` as weak refs too. A view nobody holds needs no stale protection. Contract B14 still holds.

3. `state.py:138-144, 202, 215-218`: a table that exists but is not a dict or list (for example `None` or a string) yields no records. So `db()` returns None, a "missing row". That is an answer the DB did not give. An absence test (`db(...) is None`, `exists`) then takes the non-blocking value on some rules. Contract: "A read that cannot be answered raises formula.ReadUnknown. A missing row is not an error: None." Fix: a top-level table value that is neither dict nor list raises `ReadUnknown`. Non-dict items inside a valid table can stay skipped (ST-033 covers nested entries only).

4. `state.py:274` (low): event args are keyed `getattr(a, "name", None) or a.path`. Lead ruling (guard LEAD-4) says the key is `Arg.path`, and fact_eval reads the same key. The skeleton `Arg` has no `name`, so today both give `path`. If `Arg` ever gains a `name`, events and `Pending.args` split and `log_event` matches go wrong silently. Fix: key by `a.path` only.

## Notes for the lead (no fix in state now)
- L1. `_at_path` (l.147-154) cannot resolve arg paths with `[]` (`passengers[].first_name`, `flight_ids[]`). Such args are left out of event `args`. Stage0 B24/B26 make such args, and `refers_to` can sit on them. guard B31 builds `Pending.args` "the same way" but says nothing about `[]`. Pick one rule (likely: list of values, or left out) and give guard and state one shared helper. Otherwise a `log_event` with such an `arg` behaves differently in events vs pending.
- L2. B19 nested walk with a trailing `[]` segment (`nested_in.path = "x[]"`) treats each expanded record as a container and collects its dict-valued fields. That returns wrong rows. Stage0 B19 never makes such a path (container path, test runs before the 20-key rule), so this is not a fix now. If stage1 may edit `nested_in`, add a case.
- L3. `json.loads` / `_scan` (l.290-312) can raise `RecursionError` on deeply nested output. It escapes `shown()` as a non-`ReadUnknown`, non-`StateError` error. Tool outputs come from env code, so low risk. If guard catches only the contract errors, it crashes the conversation.
- L4. Cache key compares args with `==`, so `{"n": 1}`, `{"n": 1.0}` and `{"n": True}` count as the same prefix. Very low risk.
- L5. After a failed `at()` (StateError) the previous view of that conversation stays valid. The caller stops the conversation anyway, so no effect.

## Missing cases (ideas for the lead)
- ST-119: conv A and conv B share prefix `[c1]`. `vA = at(A, s)`, then `at(B, s')` with `[c1, c2]` replays only `c2`. `vA` still shows the DB without `c2` and is not stale. (Covers the detach path, untested today.)
- ST-120: same as ST-119 but B extends twice. `vA` stays equal to its own check.
- ST-121: top-level table value is `None` or a string → `db`/`db_all` raise `ReadUnknown` (after fix 3).
- ST-122: a replayed tool mutates its `args` dict → the next `at()` still reuses the cache (key unchanged) and the conversation's `Call.args` is unchanged.
- ST-123: `run_tool` raises on the second of two new calls → `StateError`; the next `at()` restarts from `fresh_db()` and a still-latest view of another conversation keeps its own data.
- ST-124 (perf, optional): count deep copies or use a DB object that records `__deepcopy__` calls. Extending the same conversation step by step makes no copy of the shared DB (after fix 1).
