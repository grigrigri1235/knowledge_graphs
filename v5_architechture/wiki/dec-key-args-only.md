# Decision: the question names only key arguments

Category: Decisions. Related: [window rule](dec-window-rule.md), [no few-shots](dec-no-few-shots.md), [sub: runtime v5](sub-runtime-v5.md).

- On 2026-12-18, the user decided: the question names only the 1-2 key arguments, not the full call. This overrides `council_window/agreed2.md` item 6 ("Question contains the call's full arguments") and plan.md window rule 7 (decisions.md, "User decisions 2026-12-18").
- Reason in the lessons: showing a whole call made the judge read a detail as a change in 14 cases (`lessons/question_style.md`, rule 9).
- Stage 0 and the draft carry `key_args` (0-2 call_arg or target_id items of one action).
- P9b built `render_call` with key args first, then every other arg. The review, 2026-12-18 (finding 9), flagged that as a mismatch. A later fix log line says, on 2026-12-18, that the call text showed only the action name and its key args (respond: the reply text).
- Related rule 15 in `question_style.md`, 2026-12-18: approval questions ask about THIS change (from agreed3 D). The call header reads "The change being checked".

- Update 2026-12-18: the user's decision is final. It supersedes "full arguments" in `council_window/agreed2.md` and plan.md. The rendered call is labelled as the specific change being checked (council point D, `agreed3.md`).
