# Wiki index: v5 ground-first rule extraction

History log, not a status page. Sources are cited by path and never copied. All claims are dated. Code was uncommitted on 2026-12-18 at creation. Session 2 commits on branch v5-extract: a3e01fb, 9365db7, c276ad6, cbd4385, 8e2bd1a; later docs work is working tree, 2026-12-18. Created 2026-12-18, session 2 ingest 2026-12-18.

## Method
- [how-we-work](how-we-work.md): subagent rules, token budget, councils, build log, open items, session 2 method, lint list.
- [method-ground-first](method-ground-first.md): the flow (code builds O, LLM writes rules, gaps join O) and how it replaced the first workflow.
- [method-o-type-tree](method-o-type-tree.md): what O is, its two edge types, items, exceptions.
- [method-pipeline-stages](method-pipeline-stages.md): Stages 0 to 3, inputs and outputs, paths.

## Decisions
- [dec-new-rules](dec-new-rules.md): new rules, not TGR's 98.
- [dec-no-fix-loop](dec-no-fix-loop.md): one pass, no repair loop.
- [dec-full-automation](dec-full-automation.md): no person in the pipeline.
- [dec-chunked-growing-o](dec-chunked-growing-o.md): policy in chunks, O grows.
- [dec-window-rule](dec-window-rule.md): the id-match window rule, three versions with status.
- [council-window](council-window.md): the three window councils and what the user chose.
- [dec-retry-flow](dec-retry-flow.md): one merged retry, at most 2 calls.
- [dec-guard-every-action](dec-guard-every-action.md): check every tool and `respond`.
- [dec-model-helpers](dec-model-helpers.md): the model writes pure Python helpers.
- [dec-live-db](dec-live-db.md): live DB instead of replay.
- [dec-arithmetic](dec-arithmetic.md): `+ - * /` added to the expression language.
- [dec-no-few-shots](dec-no-few-shots.md): no examples in questions, use "No:" lists.
- [dec-key-args-only](dec-key-args-only.md): questions name only 1-2 key arguments.
- [dec-drop-policy](dec-drop-policy.md): built behaviour for failed draft parts.
- [council-drops](council-drops.md): APPROVED 2026-12-18. Stubs for failed parts.
- [dec-no-v4-domain-data](dec-no-v4-domain-data.md): no hand-made v4 file on the v5 path, and the proof test.
- [dec-tagger-effect](dec-tagger-effect.md): the LLM tags read, update, create; code checks; unknown fails closed.
- [council-effect](council-effect.md): create vs update council and the independent Fable tie-break.
- [dec-formula-language](dec-formula-language.md): cap removed, new operators, None compare reverted, field check, derived_from computed (D1), args per rule (D2).
- [council-formula](council-formula.md): the layer-2 language council (2 Fable, 1 Opus, three phases).

## Problems
- [prob-token-budget](prob-token-budget.md): four subagent runs over 100k tokens.
- [prob-parallel-edits](prob-parallel-edits.md): parallel agents breaking each other's tests.
- [prob-window-fallback](prob-window-fallback.md): measured fallback rates, airline case.
- [prob-review-gaps](prob-review-gaps.md): the 14 findings of the P11a review and their status.
- [prob-prompt-checker-drift](prob-prompt-checker-drift.md): the prompt did not say what the checker enforces.
- [prob-fake-answers](prob-fake-answers.md): the fake question backend decides most e2e blocks (19 of 20 in run 2c).
- [res-standin-runs](res-standin-runs.md): stand-in runs 1, 2, 2b and 2c, numbers, causes, the C3.r5 catch.
- [prob-silent-rule-loss](prob-silent-rule-loss.md): dropped or never-written rules pass every gate; G4 lists.
- [prob-source-conflicts](prob-source-conflicts.md): contradictions and drift between sources.

## User preferences
- [pref-writing-style](pref-writing-style.md): calm, plain, one idea per sentence.
- [pref-short-chat](pref-short-chat.md): extremely short chat messages.
- [pref-output-format](pref-output-format.md): tex and PDF for the user, md for agents.
- [pref-councils](pref-councils.md): Fable, Opus, Sonnet councils with two phases.
- [pref-doc-style](pref-doc-style.md): readable one-page documents, shared style file.
- [pref-general-method](pref-general-method.md): general method, not tuned to tau-bench.
- [pref-approval-paid-runs](pref-approval-paid-runs.md): approval before plans, edits and paid runs.
- [pref-delegation](pref-delegation.md): tiny parts, parallel subagents, 100k tokens each.

## Subsystems (code in predicate_correctness/; commit per page)
- [sub-ontology](sub-ontology.md): O format and validator.
- [sub-stage0](sub-stage0.md): layer 0 builder.
- [sub-splitter](sub-splitter.md): policy chunks and sentence ids.
- [sub-window](sub-window.md): window picker.
- [sub-draft](sub-draft.md): Stage 1 draft format and validator.
- [sub-helpers](sub-helpers.md): helper safety check and scoped loader.
- [sub-facts-expr](sub-facts-expr.md): v4 expression hooks edited for v5.
- [sub-stage1](sub-stage1.md): Stage 1 prompt and runner.
- [sub-stage2-rules](sub-stage2-rules.md): rules compiler.
- [sub-stage2-facts](sub-stage2-facts.md): facts and questions compiler.
- [sub-runtime-v5](sub-runtime-v5.md): run-time question flow.
- [sub-live-db](sub-live-db.md): live DB state source.
- [sub-arm-v5](sub-arm-v5.md): guard arm `tracker_v5` and runner wiring.
- [sub-smoke](sub-smoke.md): $0 smoke tests.
- [sub-tagger](sub-tagger.md): LLM tool tagger (read, update, create, unclear).
- [sub-file-backend](sub-file-backend.md): stand-in FileBackend, pending and stale answers.
- [sub-standin-driver](sub-standin-driver.md): `scripts/v5_standin.py`, the stub-rate gate, dropped and uncited lists (G4).
- [sub-language-spec](sub-language-spec.md): prompt language section generated from the checker.
- [sub-question-style](sub-question-style.md): question-writing lessons file.
