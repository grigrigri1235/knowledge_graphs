# G3 user_questions

Q1 (window, G3-A6). A tool call whose name is not in O: should any arg value equal to a match id set the read/reply floor? Recommend yes (F6.39: doubt counts as a write). Effect: stricter windows, more unclear answers.
Q2 (replay, G3-A5). Fake runs with `--policy allow|block`: apply it as set answers for every compiled question. Recommend yes. Effect: fake runs only.
Q3 (questions, G3-A2). Accept a ```json fence around the model's answer. Recommend yes. Effect: fewer unclear blocks when the model wraps its JSON.

## User answers (2026-12-19, via planning session): Q1 yes, Q2 yes, Q3 yes. G3-A5/A6 provisional readings confirmed; G3-A2 (```json fence accepted) to be applied.

Q4 (guard, review L1). In a live run, when one agent message holds two tool calls, the guard checks call 2 against the DB state from before call 1 ran. Should call 2 see call 1's effect? Recommend: yes for replay (state rebuilds in order); for live runs keep the current state and note it. Effect: a call 2 that depends on call 1 (cancel after change) may get the wrong verdict.
