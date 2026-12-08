# Glossary

Short words used in the code and the docs. Full story: `docs/reports/tracker_v4_report.md`.

| term | meaning |
|---|---|
| **TGR** | The partner's guard (built on ShieldAgent's code). Rules over facts; one big LLM judge sets all facts. Copy in `vendor/tgr/`, never edited. In the paper: **Rules + Judge**. |
| **Rules + Judge** | Paper name of the frozen TGR arm. Name of the arm id in data: `tgr_frozen`. |
| **rule** | A policy line as a formula over facts, tied to a tool (e.g. cancel order). 98 rules. A write is allowed only if its rules hold. Stored in `data/rules/<domain>/`. |
| **fact** | One true/false statement about the world ("the order is pending"). 66 facts. Called *predicate* in older docs and in stored data (`predicate_types`, `predicate_table`). |
| **part / source** | A fact is split in parts; each part has a source: call args, database, tool log, message structure (all code), or a tiny question. See report 3.1. |
| **code fact** | A fact set by code only (40 of 66). No LLM call. |
| **tiny question** | One narrow yes/no LLM question on 1-2 messages picked by code (12 questions). 26 facts use code plus one. In `data/questions/`. |
| **K-id** | Id of a tiny question: K1, K3, K4, K6, K7, K8, K10, K12, K13, K16, K17, K18. K6/K7 share the "ask first, yes once" helper. |
| **two keys** | A fact that lets a write through needs the code part to hold AND the question to say yes. A yes alone never opens a write. |
| **message view** | The conversation seen as typed messages (who said what, ids, words), read by code facts. `tracker/view/`. |
| **given** | A value is *given* when the user typed it or a tool output showed it. The agent must not invent it. |
| **listing** | The agent message that proposes the action and its details, just before asking for a go-ahead. |
| **span** | The messages since the last change to this order or booking. Details must be listed inside it. |
| **screen** | A cheap word check that decides whether a question is asked at all (no hit = no, no LLM call). |
| **replay / state** | Code rebuilds the database just before the action: fresh copy of the start data, then replay every tool call that ran. Blocked calls are not replayed. `tracker/state/`. |
| **block message** | What the agent gets when a rule fails: policy line, missing detail with expected value, one fixing step. Built from the rule table, from code values only. |
| **rule table** | Table of each rule's facts, who can change them, and the fix text. It feeds the block messages. `data/rule_tables/`. |
| **transfer escape** | After two question blocks on the same write, a transfer to a human is allowed. Stops the agent looping. |
| **cap override** | TGR's own escape: after 3 blocks in a row the 4th attempt runs anyway. |
| **arm** | One setup that runs on the same tasks: `none`, `direct`, `tgr_frozen` (Rules + Judge), `tgr_tracker_v4` (our method). Old runs also hold `tgr_tracker_v3` and `direct_facts_v4`. |
| **arm registry** | `guard/arms.py`: `{arm name: factory}`. Runner and offline eval both build guards from it. |
| **online / offline** | Online = live run with an agent, user simulator and real guard calls. Offline = replay of saved conversations (the 200 dev ones) through the guard. |
| **soft stop** | The runner's limit that stops a step before it spends too much (halfway check, budget). `runner/soft_stop.py`. |
| **hold-out / dev** | Dev = the 200 conversations we built and fixed the facts and questions on. Hold-out = data never read while building; a firewall raises `HoldOutData` if code touches it. The partner's 66 test tasks are off limits. |
| **stand-in** | An offline answer backend that uses the old judge's saved answers in place of the tiny questions. Free, deterministic. |
| **sandbox / real** | sandbox = the runner's lock for free runs and dry runs: no network, writes only under `output/eval_v4/dryrun/`. real = a backend or run that calls the model (paid, needs the user's approval words). |
| **CheckContext** | The one small object every fact helper gets (`tool`, `args`, `db`, `initial_db`, `view`, `ask_first_yes`, ...). No reach-ins to private functions. `facts/fact_eval.py`. |
| **guard session** | `guard/session.py`: `open(domain, answers, mode=live|offline|capture)` gives `new_conversation()`, `check()`, `last_message_inputs`, `commit`. It owns the block memory. |
| **B1 / B2 / B3 / H** | Run steps (stored as `B1v4`, `B2v4`...): B1 smoke test, B2 main test, B3 long tasks, H weak agent. |
