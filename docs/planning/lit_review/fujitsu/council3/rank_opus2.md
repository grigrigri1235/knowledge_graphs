# Council 3 ranking: opus2

1. **3 Report latency**: Cheap to measure. It closes a gap we admit ("latency not measured"). Partners ask for it first.
2. **7 Rule audit**: Our rules are inherited and never checked. A one-time code check fixes a real weakness at a moderate cost.
3. **4 Record-only mode**: A small switch in the code. It gives the partner a no-risk way to trial the guard on live traffic.
4. **2 Rule labels**: Cheap to do. The counts show how much of the work code can do and where the LLM questions are still needed.
5. **15 Injection test**: A small experiment. It tests whether a quote-checked yes/no question resists planted text. Security reviewers will ask about this.
6. **12 Name the breaking argument**: A small change to the block message. It likely helps the agent fix the call on its next try and makes logs easier to read.
7. **9 Questions as plug-in classifier**: Mostly framing, so low effort. It positions our questions as a part that fits other engines, which suits the partner.
8. **1 Fact code from tool schema**: It goes after our main cost, the per-domain fact work. But it needs real engineering and the tests are hard to trust.
9. **11 Finish-time hook**: It catches a real failure type (steps promised but never done). The catch is that it needs new facts, and we check before each write, not at the end of the conversation.
10. **13 Commitment match**: It could cut harm. But it means storing what the user saw and recomputing effects, which is heavy work.
11. **10 Before predicates**: A tidy refactor of the tool-log facts. It adds little the partner can see.
12. **8 Rule priority**: Most rules (82/98) use one fact and collisions are rare, so there is little to gain.
13. **5 Fixed question to the user**: It changes the conversation and adds friction for the user. It saves only cheap calls, since ours already cost little.
14. **14 Provenance tags**: High effort to track sources through the tools. It is weakly tied to customer-service policy rules.
15. **6 Cedar engine + our questions**: A big rebuild of the decision code. Our rules already run as exact code, so the gain is small.
