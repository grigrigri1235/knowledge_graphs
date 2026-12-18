# P4 — Fable: final vote

I give ground. Start at the **latest** id mention that has a user reply after it.

Reason: it gives the smallest window in the common case. "Earliest" sends all 8 messages whenever the chat is mostly about one item.

One addition. "Latest" has a known miss: the agent proposes, the user asks a side question naming the id, the agent answers, the user says "go". The window loses the proposal, and the judge says "no".

So: if the judge says "no" and an earlier id mention exists inside the cap, ask once more with the window starting at the earliest mention. Still "no": block.

Cost: one call in the normal case. Two calls only on a "no", which should be rare. A wider window cannot turn a real "no" into "yes", because used approvals sit behind the floor.
