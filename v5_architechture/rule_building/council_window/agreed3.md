# Council result 3: the window floor (round 4, 2 phases)
- Floor = last SUCCESSFUL executed call of the SAME TOOL on the same target id (creates: same tool). Unanimous.
- (A) Only a successful call sets the floor. Unanimous. (Measured: failed write on M05KNL moved the floor.)
- (B) A user message that mentions the id counts as a start by itself; only agent mentions need a later user reply. Unanimous. (Measured: 7/0|15, 7/1|21.)
- (D) The question asks "did the user approve THIS change (key args below)". Unanimous.
- (C) The question lists the successful writes already executed on that id inside the window (tool name + key args, a few lines). 2-1 yes (Opus, Sonnet). Fable: no for now, the floor already stops repeats; longer text gives a small judge a new way to err; add only if planted tests show the judge accepting a broad "yes".
- Weak spot (Fable): a domain with one generic update tool falls back to today's behaviour (safe, annoying).
- Next: rerun window_rates ($0); expect airline write fallback near retail's (not checked).
- USER DECISION (C): no for now (Fable). Add the executed-writes list only if planted tests show the judge accepting a broad yes that does not cover the call.
