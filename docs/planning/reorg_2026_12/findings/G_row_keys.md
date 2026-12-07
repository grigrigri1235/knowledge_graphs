# G. Offline row keys and old-run arms (P0.2)

Branch `refactor/v4-deepening` @ 971008a. Paths relative to `predicate_correctness/`. Rows = `offline_<backend>_rows.jsonl`
written by `v4.scoring.v4_offline_eval` (2164 rows per backend; same key set in every row).

## 1. Top-level row keys and the code that writes them

All keys are assembled in ONE place: `v4/scoring/v4_offline_eval.py:841-855` (`rows.append({...})`, in `check_rows`/the
per-conversation worker). Key-name constants: `v4/scoring/v4_offline_eval.py:75` `MAIN, STANDIN, FROZEN = "v3", "v3sj", "fz"`
(note: `FROZEN` is not used in the append, which spells `"fz"` literally). Keys are stored strings; the plan keeps them (Q14/Q23).

| Row key | Value | Written at | Value computed by | Status in plan |
|---|---|---|---|---|
| `v3` (MAIN) | v4 guard's compact result (`short_v4`) | v4_offline_eval.py:851 (`MAIN: main`; `main` built 833-840) | `short_v4` v4_offline_eval.py:701-731 reads `rec["v3"]` (facts, state/fact errors, message, switches) from `v3/guard/tgr_tracker_v3.py:395` (`rec["v3"] = self._v3_part(...)`) and `rec["v4"]` / `rec["blocking_facts"]` from `v4/guard/tgr_tracker_v4.py:492-499`; `asks`/`parts`/`status` from `asks_since` v4_offline_eval.py:522-536; `world` from `v3_labels.world_values` (v3/scoring/v3_labels.py:601); `fix` from `fix_check` | **Kept**. The key name `v3` is historical: it is the *v4 tiny-hook arm*, NOT the `tgr_tracker_v3` arm. All code feeding it is merged into the live tracker/scoring modules (P4b/P4c). |
| `v3sj` (STANDIN) | stand-in-judge arm result (`short_v4`), None for backend `standin` | v4_offline_eval.py:852 | same `short_v4`; guard built by `Ctx.guard("standin")` v4_offline_eval.py:748-759 | **Kept** (value `None` on backend standin). Same name caveat as `v3`. |
| `fz` | frozen-TGR result (`E._short`), None if `--no-frozen` | v4_offline_eval.py:851 (`"fz": E._short(rf)`; `rf` from `O.decide(ch, "frozen")` 833-834) | `v3/scoring/v3_offline_eval.py:376` `_short` (+ `_vals` 357, `_setters` 361, `v3_audit._rule_ids` 523); `"frozen"` guard registered at `base/fork/offline_v3.py:551` | **Kept.** `_short/_vals/_setters/_rule_ids` are listed live in findings D (item 2, -> `decision_audit.py`); `register_guard("frozen")` stays. |
| `v2` | always `None` in v4 rows | v4_offline_eval.py:851 (literal `"v2": None`) | none (constant) | Literal stays (key must remain for row identity) or is dropped only if the user accepts a changed rows file. Code behind the real v2 value is deleted (see 3). |
| `saved` | saved check data (d, blocked, cap, judged, viol, vals, setter, judge_skipped, asked_judge) | v4_offline_eval.py:846-850 | saved episode via `SavedConversation.checks()` (`base/fork/offline_v3.py`), `E._vals/_setters`, `A._rule_ids` | Kept (dataset reader + merged helpers). |
| `judge` | values the main arm asked | v4_offline_eval.py:853-854 | `judged` = `ch.saved_judge()` | Kept. |
| `label` | write-check label | 851 (`lab`) | `v3/scoring/v3_labels.py:402` `conversation_labels` | Kept (-> `labels.py`). |
| `ck conv pos i ds part agent dom src tool write bin hl task reward` | identity/meta | 842-845 | `A.part_of` (v3_audit.py:155), `L.task_key` (v3_labels.py:210), `L.load_index` (v3_labels.py:320), saved episode fields | Kept. `part_of`/`task_key` are live helpers (D item 1/2). |

### Sub-key hazards inside the rows (not top-level)
- `v3.v4.frozen` and `v3.v4.manifest_sha256` (True / sha in all 2164 rows on this VM): written at
  `v4/guard/tgr_tracker_v4.py:496-497` from `self.freeze` (default `{manifest_sha256: None, frozen: False}`, line 388).
  **Slated for deletion in P1.1 (freeze machinery).** After that these two sub-keys vanish, so the G1 normalizer drops
  them (`ROW_DROP_PATHS` in `scripts/proof_gates.sh`). Same for `v3sj.v4.*`.
- `asks[][4]` (`cached`, v4_offline_eval.py:533): shard race for fake/count backends; dropped by the normalizer.
- **`src` carries the string `"v2"`** (1108 of 2164 rows: datasets `stage_a.luna.tgr_tracker` 572 and
  `ours.p10_luna_train` 536; the other 1056 rows are `"frozen"`). It comes from `SAVED_TO_GUARD` at
  `base/fork/offline_v3.py:90` (`"tgr_tracker": "v2"`) via `source_guard` (offline_v3.py:240-242). The "v2 guard mode"
  deletion (findings B D3) must keep this *data string* (rename nothing in rows), or `src` changes and G1 fails.
  The `"v2"` guard factory itself (offline_v3.py:552) is only used when something calls `decide(ch)` with no explicit
  guard on a v2-source check; the v4 rows only call `O.decide(ch, "frozen")`, so deleting the factory does not touch rows.
- `asks[]` entries and `where_of(...,"tgr_tracker_v4")` (v4_offline_eval.py:615/834-ish): the arm string
  `tgr_tracker_v4` is passed to the answer store key but does not appear in rows (grep: 0 rows contain
  `tgr_tracker_v3`, `direct_facts_v4` or `tgr_tracker_v4`).

## 2. Is any row key produced by code slated for deletion?

- **No top-level key is written by code that the plan deletes.** The v4 writer (v4_offline_eval.py:841-855) is kept.
- Slated for deletion and relevant to rows:
  1. Freeze fields `v3.v4.frozen` / `manifest_sha256` (tgr_tracker_v4.py:496-497, P1.1): sub-keys disappear (normalized away in G1).
  2. v2 guard mode: `register_guard("v2")` offline_v3.py:552, `OfflineTrackerTGR`, `facts="v2"`: row key `v2` stays `None`;
     keep the `"v2"` string in `SAVED_TO_GUARD` (it feeds `src`).
  3. `tgr_tracker_v3` arm: no offline row field uses it (rows have 0 mentions). Only online code (ARMS/BASELINE_ARMS/POINT_PAIRS) knows it.
- v3-only writers of the SAME key names, all in files deleted by Q2/Q21 (they never touch v4 rows):
  `v3/scoring/v3_offline_eval.py:433` (`fz`, `v2`), `:443/452/454` (`row["v3"]`, `["world"]`), `v3/scoring/v3_p12_offline.py:498-500` (`fz`, `v2`, `v3sj`), and readers `v3_p12_offline.py:848,890,957-958`.
- Readers of the keys (must follow any rename, string values stay): `Ana`, `two_keys`, `dev_check`, `decision_audit.sec_*`,
  tests via `OE.MAIN` (findings D H1).
- Row-key caveat for the plan's tree: `rec["v3"]` (guard *record* key, tgr_tracker_v3.py:395) is read by `short_v4` for the
  `v3.f/serr/ferr/fb/unknown/switches` row fields; the `_v3_part` code merged into the tracker must keep producing the same record content.

## 3. Old online runs: arms `direct_facts_v4` and `tgr_tracker_v3`

Scanned every `output/eval_v3/*/*`, `output/eval_v4/*/*` run dir with a `run.json` (episode records per arm dir), plus
`output/online` and `output/logs`.

| Run (step) | arm dirs : episode records |
|---|---|
| eval_v3/B1/B1_20261023T153359Z_77ce4c14 (B1) | direct 2, direct_facts_v3 2, none 2, tgr_frozen 2, **tgr_tracker_v3 2** |
| eval_v3/B2/B2_20261023T155537Z_c842d895 (B2) | direct 297, direct_facts_v3 297, none 297, tgr_frozen 297, **tgr_tracker_v3 297** |
| eval_v3/B3/B3_20261023T190740Z_9bf882c0 (B3) | direct 49, direct_facts_v3 49, none 49, tgr_frozen 49, **tgr_tracker_v3 49** |
| eval_v4/B1v4/ (3 runs: ...084443Z_e46c1d37, ...095533Z_9d669f8f, ...101513Z_733d6495) | **direct_facts_v4 2**, tgr_tracker_v4 2 each; no tgr_tracker_v3 |
| eval_v4/B2v4/B2v4_20261024T084752Z_bc5a159d | **direct_facts_v4 297**, tgr_tracker_v4 297; **no tgr_tracker_v3** |
| eval_v4/B3v4/B3v4_20261024T084809Z_7a13130e | direct 15, none 15, tgr_frozen 15, **tgr_tracker_v3 15**, **direct_facts_v4 64**, tgr_tracker_v4 64 |
| eval_v4/Hv4/Hv4_20261024T084820Z_e597371c | direct 98, none 98, tgr_frozen 98, **tgr_tracker_v3 99**, **direct_facts_v4 98**, tgr_tracker_v4 98 |

Per-record fields: `step` = the run's step (B3v4 / Hv4) and `arm` = the dir name; no error records in the v4 arms scanned.
- `direct_facts_v4` is in **every v4 run (B1v4, B2v4, B3v4, Hv4)**. v3 runs (B1/B2/B3) have the older `direct_facts_v3` instead
  (the plan's "direct_facts" arm covers both ids; `direct_facts_v3` records are the same story for eval_v3).
- `tgr_tracker_v3` is in the v3 runs (B1, B2, B3), and in **B3v4 (15 records) and Hv4 (99 records)** only; B2v4 and B1v4 do not have it.
  B3v4 has 64 tgr_tracker_v4 but only 15 of the other arms (so only 15 complete groups; complete-group scoring depends on that),
  and Hv4 has 99 tgr_tracker_v3 vs 98 for the others (one extra record), which is why G2 ("complete group" with arm set) matters (hazard H2).
- `output/online`: no records of either arm. `output/logs`: matches are text logs only (v4_dry_*_{B1v4,B2v4,B3v4,Hv4,DEV20v4}.txt dry-run
  plans, test/grep dumps) and `eval_v4/v4_freeze.json*`, `runner_v4.md`, `dryrun/identity_*` driver files, not episode records.
  The one eval_v3 hit for `direct_facts_v4` is `eval_v3/dryrun/equality_check_test/.../run.json` (a dry-run config).

Consequence for P1.2: readers (metrics, report, `BASELINE_ARMS`, `baseline_check`, audit recompute) must keep reading both arm
ids from B3v4/Hv4 (and `direct_facts_v3`/`tgr_tracker_v3` from eval_v3 B1-B3) for G2 to stay byte-identical.
