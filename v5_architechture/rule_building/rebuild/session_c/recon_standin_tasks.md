# Recon: stand-in run --tasks filter (2026-12-19, Session C part 3)

Source: Explore agent report, written down by lead (agent was read-only). Paths relative to `predicate_correctness/`. Checked by a dry run of `load_saved` (no network). True as of commit 9f0d33c.

## 1. --tasks picks 39 rows, not 10 or 30
- Only `v5.replay` takes `--tasks`. Parsed at `v5/replay.py:280-285,296`. It filters on `row["task_index"]` at `:125-127`. `--limit` then takes the first N at `:128-129`.
- Runbook passes `--data data/partner_runs/luna_val`, the set root. The loader takes every `episodes.jsonl` under it (`:64`).
- `--domain airline` relabels the domain of every file read (`:107`). So the domain check at `:336-339` passes on wrong data.
- Result: 30 airline rows (10 tasks x 3 repeats) plus 9 retail/none rows (tasks 4, 6, 21) labelled airline. Ids collide: `airline/none/4#21`, `6#23`.
- Fix: `--data data/partner_runs/luna_val/airline` gives 30 rows. `--limit 15` gives 15 rows covering all 10 tasks. `--limit 10` drops task 17 and doubles task 4.

## 2. Paid API and cache misses
- All build and replay steps use default `--backend file` (stand-in agent text). No paid call.
- `--backend real` passes the CLI (`build.py:448`) but `RealBackend` always refuses (`backends.py:205-212`), exit 2.
- PROMPT_VERSION `s1-3` (`stage1/prompt.py:15`) makes every answer new. Wrong hash raises `StaleAnswer` (`backends.py:128-131`).
- Stage 1 stops at the first chunk with no answer (`stage1/__init__.py:101-104`). One chunk per re-run.
- Replay fake backend (`replay.py:342-343`) only in the optional sanity run.

## 3. Runbook errors
- §3: wrong `--data` path (see 1).
- §3 table mixes row ids and task ids. Task 21 has no write calls in any row. "baggages+flights+passengers, reward 1" is row 21 = task 4. Task 17 "62 msgs" is row 29 only. Rewards differ between repeats.
- §2 line 17 says `compiled/` stays. Build deletes it each run (`build.py:120-122`). It holds outputs, not answers.
- "real is refused" holds at run time only, not at arg parsing.

## Code smell (not fixed, needs user call)
- `--domain` relabels instead of filtering or failing. Silent wrong data. Candidate fix: filter by path domain, or fail on mismatch.
