# Problem: the fake question backend decides most e2e results

Category: Problems. Related: [stand-in results](res-standin-runs.md), [runtime v5](sub-runtime-v5.md), [window rule](dec-window-rule.md).

- Found 2026-12-18 (`study/5b_standin_e2e.md`, `study/5d_standin_run2_e2e.md`). The end-to-end runs ($0) use `make_v5_fake`: it answers "yes" with a verbatim quote of the latest message of the required speaker, and "no" when the window has no such message.
- Effect in run 1 (5b): 50 "yes" answers made every `user_confirmed_*` fact true, so blocks that v4 would give for a missing confirmation could not show. The only fake "no" answers were 2 empty-window events.
- Effect in run 2 (5d): of 28 v5 blocks, 19 came from a real rule decided by a fake answer (retail 18: `reply_neutral` answered "no" on the respond rule C1.r19, airline 1). Only 1 of 28 was a real rule on a real DB fact (airline C3.r5, baggage count). 8 came from stubs only. The 18 respond blocks are noise from the fake, not a rule fault (a real model would likely say yes, a guess).
- So agreement numbers with v4's saved decisions mostly measure stubs and fakes. Run 1 agreement 159 of 173 (92%), run 2 146 of 173 (84%). The drop came from the fake respond blocks.
- Earlier bugs in the same fake, 2026-12-18 (log P10b, bug 4): "yes" quoted the first source and ignored `quote_speaker`. Fixed in log 2-S2 (`make_v5_fake`).
- Not covered: the live-DB path (state rebuilt from the saved run), a real judge model.
- A real-model run needs a separate OK ([approval](pref-approval-paid-runs.md)).

## Update: run 2c, 2026-12-18 (`study/5e_standin_run2c_e2e.md`, working tree, 2026-12-18)
- Run 2c has 20 blocks (airline 2, retail 18). 0 come from stubs, 19 come from a real rule decided by a fake answer (airline 1, retail 18), 1 is a real rule on DB facts only (airline C3.r5).
- The 18 retail blocks are `reply_neutral` (K2, rule C1.r19) answered "no" by the fake. Same noise as run 2. A real model would likely say yes (a guess).
- So 19 of 20 blocks depend on the fake. Agreement with v4: 150 of 173 (87%). This number still mostly measures the fake, not the rules.
- Ask branches in run 2c: yes 78, no 7, empty_window 13. Fake yes answers still hide missing-confirmation blocks (guess).
- The one block that does not depend on the fake was checked by hand: see [stand-in results](res-standin-runs.md).
