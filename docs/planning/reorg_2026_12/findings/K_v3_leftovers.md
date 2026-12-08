# K. v3 leftovers after P7: what uses them, what it costs to remove them

Read-only study at HEAD c12df76 (`refactor/v4-deepening`). Paths are relative to `predicate_correctness/`.
**No gate was run.** Every "no output change" below comes from reading the code and data. The gate named in each row
would confirm it.

## 0. Three P7 premises are wrong or incomplete

1. **`labels.world_values` does NOT read the v3 facts.** Its only caller is `scoring/offline/offline_eval.py:785`, and
   that call always passes `docs[dom]`. `docs` comes from `load_docs()` (`offline_eval.py:866-888`), which loads the
   **v4** files through `tracker.load_checked_facts`. The v3 default `FF.load_facts(domain)` at `labels.py:488` never
   runs. `dev_check` (D3 two_keys) also uses `OE.load_docs()`, so v4 as well (`dev_check.py:382`). P7's blocker
   "v3 facts feed world_values (offline G1)" is not real.
2. **`meaning=tiny` is the LIVE switch**, not an ablation. `guard/session.py:34`
   `LIVE_SWITCHES = {"facts": "v4", "meaning": "tiny", ...}` is what tgr_tracker_v4 online runs with, and the offline
   main arm uses the same switch (`session.py:47`). Both hooks are `QuestionsV4`:
   - online: `runner/answers.py:154`;
   - offline: `offline_eval.make_questions` (`:584`) and `cases.py:301`.

   `tracker.check_switches` (`guard/tracker.py:101-105`) only needs an object with `ask()` that is not a stand-in.
   The v3 `Questions(...)` class is built directly only in tests (`test_guard.py:124`, `test_session.py:87`,
   `test_feedback.py:84`, `test_questions.py:145,310`) and in the v3 CLI (`questions.py:936`).

   But `QuestionsV4(Questions)`, `StatsV4(Stats)`, `FakeBackendV4(FakeBackend)` and `RealBackendV4(RealBackend)`
   **inherit** from the v3 classes. So the "v3 hook" cannot simply be deleted: it has to be merged into the v4
   class. QuestionsV4 uses only `Questions.__init__` (store, model, effort, lock, inflight), `where` and `exhaustive`.
   It overrides `key`, `ask`, `_as_read` and `_finish`.
3. **The v3 helper `ask_first_yes` is LIVE.** `data/facts/facts_airline.json` calls `ask_first_yes('K6', ...)` and
   `ask_first_yes('K7', ...)`. That is the v3 function `h_ask_first_yes_once` (`questions.py:733`), kept on purpose by
   plan decision **Q25** ("keep the K6/K7 helper exactly as today, no re-ask, under a new name"). It runs on every
   airline online check that reaches K6 or K7. Its chain must stay:
   - `_ask_rec` (696), `_build_inputs` (636), `question` (205);
   - `value_of` (594), `_as_messages`, `_doc_of` (692).

   Note: a grep for callers cannot see registry dispatch, so "0 callers" proves nothing for helpers.

## 1. Hidden live read of `questions_v3.json` (must fix before deleting the file)

`_doc_of(hook)` (`questions.py:692`) returns `hook.doc`, or **`load_questions()` = `data/questions/questions_v3.json`**.
- `Probe` (`guard/fact_pass.py:47`, the lazy first pass, live and offline) has no `.doc`.
- `StandInAnswers` (`questions.py:605`, the meaning=saved_judge arm: G1 standin, the G1b message check, the v3sj row) has
  no `.doc`.
- `CountingHook.doc` (`fact_pass.py:108`) passes through the inner hook's `.doc`, which is `None` for these two.

So whenever the K6/K7 facts run under Probe or StandInAnswers, `_build_inputs` reads the **v3** question file to get
the K6/K7 input specs. I checked the K6/K7 `inputs` (name, type, optional, from, render) in v3 and v4: they are
**identical** (one `message` input).

- **Fix:** make the `_doc_of` fallback `load_questions_v4()`, or give Probe and StandInAnswers a `doc`. This is
  removable with no output change; confirm with G1 standin/saved, G1b and G4.
- **If questions_v3.json is deleted without this fix:** K6/K7 turn into `fact_error` in standin/probe passes, so G1
  rows, G1b and live behaviour all change.

## 2. Item table

| # | Item | Who uses it (file:line) | What v4 needs | Removal option | Output effect | Verdict |
|---|---|---|---|---|---|---|
| a1 | `V3_STORE` + `DevOnlyStore` + `StoredKeys` + the ChainStore second store | `offline_eval.py:63,377,465,472,588,604,611-616,716,1031,1242`; `dev_answers.py:157`; `answer_stores.py:74` (ChainStore); `questions.py:1444` `_stores`; `runner/answers.py:96` docstring | Nothing. The v3 store keys are all `q<n>.s1`. Every question in `data/questions/questions.json` is `system_version 2` (keys `q<n>.s2`). The version is inside the sha, so **no v4 key can ever hit v3** (also P4a: 0 of 783 saved keys). | count/saved: `MemoryStore(v4 recs)` without ChainStore. real: `JsonlStore(V4_STORE)` alone. Drop `dev_stores`' second path and the `DevOnlyStore` class. Keep `V3_STORE` / `V3_OUT` only in `outputs()`'s write refusal, or keep the refusal as a literal path. | **G1 rows: none** (no hit is possible; rows carry no store field, and `asks` = key/qid/fact/part/cached/wording). Changes: `offline_<tag>_meta.json` `store.stores` loses the v3 entry (path/bytes/sha/indexed). `cfg["stores"]` and meta `stores` become 1-tuples. The ask-log `store` field stays `"v4"`/None (the online `ConversationStore.store_of` already does this). `dev_answers` report loses its v3 line. G1 hashes only rows, G1b/G2/G4 do not touch it. | **removable, no gated output change** (ungated meta only) |
| a2 | v3 `Questions` base class (the "hook meaning=tiny needs") | Base of `QuestionsV4` (`:1595`). Built directly only in tests and the CLI (see §0.2). | `__init__` fields, `where`, `exhaustive` | Fold these into QuestionsV4 (then rename it `Questions`). Drop v3 `ask/_as_read/_finish/key`. Same for `Stats`→StatsV4 (`fact_pass.py:55` uses `Q.Stats`). Move `RealBackend`/`FakeBackend` bases from `answer_backends.py` into the V4 classes, or keep them as plain bases without the v3 doc default (`answer_backends.py:265` loads v3 when `doc=None`; V4 always passes `doc`). | None for live/offline (same methods run). Tests that build `Q.Questions(Q.FakeBackend)` over v3 facts must move to QuestionsV4 + the v4 fixture: `test_guard`, `test_session`, `test_feedback`, `test_questions` (G3 counts change). | **removable, no output change** (test rewrite) |
| a3 | v3 render path (`render`, `_v3_shim`, system-1 branch `render_v4:1327`) | `questions_fixture.json` K4/K10/K12 = system 1, built by `tests/fixtures/build_questions_fixture.py:33,145` from `Q.load_questions()`. Tests: `test_system1_render_byte_equal_to_v3`, `test_system1_must_be_v3`, `test_unchanged_questions_keep_v3_keys`. | Nothing live: all 12 production questions are system 2. | Rebuild the fixture with system-2 K4/K10/K12, drop the branch and `render`. Keep `systems["1"]` inside `questions.json` untouched; just drop the `V3_SYSTEM_SHA256` check (`:1066`) and `v3_identity_problems_v4` (tests only). | None (no production question takes the branch). | **removable, no output change** (fixture + tests) |
| a4 | Other v3-only code in questions.py | `QUESTIONS_PATH`, `load_questions`, `check_doc`, `key_version`, `quote_in/quote_pieces/answer_status/saved_answer/saved_status` (v3 quote check), `h_ask`, `h_offer_kind`, `h_offer_amount_ok`, `_first_yes_soft`, v3 `HELPERS` entries ask/offer_kind/offer_amount_ok, `sample_inputs`, `main` CLI, module docstring | `load_questions` only through the `_doc_of` fallback (§1). The rest: no non-v3 caller. | Delete after §1 and a2. Keep the shared pieces: canonical, sha256_text, question_hash, system_hash (system_hash_v4), cache_key, normalized_inputs, check_inputs, quote_form, clean_quote, message_text, quote_sources, amounts_in (`:2024`), estimate_tokens, `StandInAnswers` (live saved_judge), `_standin_value`. Keep `ANSWERS_PATH` as a refusal constant (`runner/answers.py:134`, `QuestionsV4:1607`). | None, if §1 is fixed first. | **removable, no output change** |
| b1 | `data/facts/facts_v3_{airline,retail}.json` | `fact_file.facts_path` default (`fact_file.py:51`). Callers: `labels.world_values` default (dead, §0.1), the fact_file CLI (`:368`), tests: `test_go_ahead:31`, `test_code_facts:51`, `test_feedback:48`, `test_listing:538,562`, `test_guard:169,676`, `test_question_texts:302`, `test_no_gold_import:386,445`. **`tests/fixtures/guard/facts_{airline,retail}.json` are byte copies of the v3 files** (`test_fixtures_are_v3_copies`). `test_guard` and `test_session` run the Tracker (facts="v4" switch) on these v3 copies with the v3 hook. | Nothing (block_message, tracker and offline_eval read `facts_<d>.json`). | Point `facts_path` at `facts_<d>.json` (or delete it in favour of `tracker.default_facts_path`). Make world_values' default the v4 file. Swap the guard fixtures for v4 copies (or the real file) and rewrite the tests. Delete both files. Update the no-gold scan lists and floors. | None on G1/G1b/G2/G4. G3 test counts and no-gold floors change. | **removable, no output change** (biggest cost: test rewrite) |
| b2 | `data/questions/questions_v3.json` | §1 fallback (live, hidden). `Questions.__init__` / `RealBackend` defaults, CLI, `build_questions_fixture.py`, `test_questions:42`, `test_question_texts:27`, no-gold lists | Only the K6/K7 input specs, identical in v4 | First fix §1, then a2-a4, then delete | None **only after §1**. Deleting it first changes G1 standin rows, G1b and live K6/K7. | **removable after §1, no output change** |
| c1 | `ask_v4`, `offer_kind_v4`, `offer_amount_ok_v4`, `user_named_airport_v4` | v3 twins `ask`, `offer_kind`, `offer_amount_ok` (`questions.py:877-881`) and `user_named_airport` (`view/message_view.py:1328,1508`) are used **only** by `facts_v3_*.json` and the v3-copy guard fixtures. v4 names: `facts_<d>.json`, `block_message.py:351` `ASK_HELPERS`, `fact_eval.py:641`, `test_questions:71`, `test_code_facts`, `test_unclear`, `test_go_ahead`, `cases.py:162` comment. | The v4 functions | After b1: unregister the twins, rename the 4 in python, the registry, `facts_<d>.json` and `ASK_HELPERS`. Keep reading the old names through `RENAMED_HELPERS` for the stored overlays. | **G1 rows / G1b: none** (rows and details hold no helper names; checked in the baseline). **G4: `facts_sha256` of both domains changes**, so another sed like `G4_P5_SED` is needed. New runs' run.json `guard_info.facts_sha256` differs from old runs. | **removable, changes only the facts sha (G4 label)** |
| c2 | `ask_first_yes_v4` vs live `ask_first_yes` (K6/K7) | `facts_airline.json` K6/K7 → `h_ask_first_yes_once` (Q25). `fact_eval.CheckContext.ask_first_yes` binds to `ask_first_yes_v4` (`:641`). | Both are live | (i) Keep both: rename only the python names (e.g. `h_ask_first_yes_once` stays, registry `ask_first_yes` stays). (ii) Rename the registry pair, e.g. `ask_first_yes` → `ask_first_yes_once` in the JSON and `ask_first_yes_v4` → `ask_first_yes`: facts sha changes (G4 sed). (iii) Switch K6/K7 to the v4 helper: adds a re-ask (K6/K7 have a `second` wording and on_unclear=block). | (i) none. (ii) G4 facts sha only. (iii) **behaviour change**: G1 fake-unclear/count rows (extra K6b/K7b asks, reask counts), live airline spend and decisions. It also goes against Q25. | **must stay (Q25)**; name choice open |
| d1 | v3-only structure helpers in `view/message_view.py:1478-1513` | `call_details, change_listing_pairs, change_listings, confirm_pairs, data_output_exists, insurance_pick, listing_candidates, other_person_screen, payment_confirm_pairs, reply_after, route_listing_pairs, route_user_messages, screen` are registered and used only by the v3 fact files. Some are still called as **python** by v4 code (`helpers_go_ahead.py:129` `MV.call_details`, `:589` `MV.reply_after`). 13 more registered names are used by no data file (agent_messages, agent_wrote, call_key_ids, listing_missing_count, listing_window, messages_naming, no_after, pending_reply, reply_is_no, reply_names_other_db_user, short_go_ahead, shown_forms, tool_output_has): check their python callers before removing any. | Some as python | After b1: unregister the v3-only ones, delete the functions with no python caller | None (not used by the v4 facts). The registry count changes (90 → fewer; a test asserts the names). | **removable, no output change** (optional) |
| d2 | Code names with v3 that name no stored string | `guard/tracker.py:138` `self._v3tls` (15 uses, attribute only); `runner/meters.py:141-155` `_v3_judge_meter` / `_v3_inner` (marks on a patched function); `fact_file.py:357` CLI text "v3 fact files"; docstrings in `helpers_db.py:3`, `fact_eval.py:4`, `block_message.py:49`, `fact_file.py:4`, `questions.py:1-70`; `labels.world_value` docstring "one v3 fact"; `offline_eval.py:703` comment | n/a | Rename to `_tls`, `_judge_meter`/`_inner`, fix the texts | None | **removable, no output change** |
| d3 | v3 names that DO name stored data: keep | `V3_STORE`/`V3_OUT` (path of stored v3 output), `metrics.V3_RUN_ROOT`/`V3T`, `audit_online_recompute.V3T/V3_BASELINE` (baseline runs), `report.V3_REPORT/V3_FULL_REPORT/v3_numbers/V3_ARM/V3_B2_NONE_HARM/V3_TINY_CALLS_B2` (the v3 report numbers the v4 report compares with), `common.V3_VERSION`, `DROPPED_ARMS`, `record.v3_part` (builds row key `v3`), tasks `written_by` | n/a | none | n/a | **must stay** (stored data / old-run readers) |

## 3. Per gate (if a1-a4, b1-b2, c1, d1-d2 are done as described)

- **G1** (standin, saved, count-yes, fake-yes, fake-unclear rows): unchanged, provided §1 is fixed before deleting
  `questions_v3.json`, and K6/K7 keep the no-re-ask helper.
- **G1b** (message check): unchanged. It runs saved_judge / capture with no Questions hook. The block messages read
  `facts_<d>.json` (v4). Helper names are not in its JSON or md.
- **G2** (metrics, recompute, points, report): unchanged. These read stored runs and import only `facts.tool_check`.
- **G4** (dry-run plans): unchanged by a/b/d. With c1/c2(ii), `facts_sha256` of the edited `facts_<d>.json` changes,
  so a sed is needed as in P5.
- **G3**: test files and counts change (test_guard, test_session, test_feedback, test_questions,
  test_question_texts, test_go_ahead, test_code_facts, test_listing, test_no_gold_import, test_run_online
  ChainStore test).
- **Ungated:** `offline_<tag>_meta.json` `store` info.

## 4. Decisions for the user

1. **K6/K7 helper naming (c2).** Recommend (i): keep the registry name `ask_first_yes` and the `_v4` suffix on its
   sibling, and rename only the python. No sha change. Option (iii) changes behaviour and goes against Q25.
2. **Rename the other 4 `_v4` helpers (c1)?** Recommend **yes, in the same commit as deleting the v3 facts**, and
   accept one G4 facts-sha sed (P5 precedent). Option: leave the names and save the sha churn.
3. **Meta `store` info losing the v3 entry (a1).** Recommend accepting it. It is ungated and describes a store that
   can never hit.
4. **Order:** §1 fallback fix → a1 → a2/a3/a4 → b1/b2 (tests) → c1 → d. Each step is light-gate checkable.
   §1 first is required.
