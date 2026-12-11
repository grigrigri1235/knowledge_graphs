# Fact-check: "Today our guard ..." claims (read-only check)
R = docs/reports/tracker_v4_report.md. G = predicate_correctness/GLOSSARY.md. T = tracker/ code.

1. Yes/no questions run only inside our guard (Plug-in classifier): TRUE.
   Evidence: questions live in tracker/questions/, called by tracker/guard/tracker.py and fact_pass.py. Only CLI is --show (questions.py:67). No outside interface found.

2. All rules run in our own decision code (Cedar): FALSE as worded.
   R:131 "TGR's decision code applies the rules"; rules frozen, "never edited" (R:133, 10.4); G: TGR copy in vendor/tgr, never edited.
   Fix: "Today all rules run in TGR's decision code, which we kept unchanged."

3. Each meaning fact costs an LLM call (Fixed question): FALSE.
   26 facts use code + a question, 12 questions (R:203, G). Code answers many with no call: screen (word check; no hit = no, no LLM call, G; R:239), shortcuts for "yes"/"no"/"wait" and a named other card (R:3.10), missing message gives False with no question (questions.py:37). Code also sets its part first (two keys).
   Fix: "Today a meaning fact needs an LLM yes/no question unless code settles it first." Or drop "each".

4. Today we do not measure latency (Report latency): MOSTLY TRUE, but sloppy.
   R:727, 10.5 "Latency was not measured"; outline_method.tex:373 plans it. But code logs seconds per check (tracker.py:182, 230, 425; questions.py:1082), so data exists.
   Fix: "Today we do not report latency, though the logs hold seconds per check."

5. Nobody has audited our inherited rules (Rule audit): UNCLEAR.
   R:10.4 says rules never edited. No audit of rules found in R or outline; R:962 mentions a user audit of the extracted policies (the policy extraction, not a clash/never-fires check). Not checked outside these sources.
   Fix: "Today we have not checked the inherited rules for clashes, dead rules or only-if errors."

6. Our guard blocks every write call that breaks a rule (Record-only): FALSE.
   Exceptions: cap override, 4th attempt after 3 blocks runs anyway (R:358, G); transfer allowed after 2 question blocks (R:353); unclear answers on transfer/login (K4,K13,K16) let through and logged (R:334).
   Fix: "Today our guard blocks a write that breaks a rule, except under two escapes (cap override, transfer escape)."

7. Block message: fixed repair hint, names the argument only in some cases (Name the argument): FALSE/UNCLEAR.
   R:3.11: each message names policy line, missing detail with expected value, and one fixing step; L1.9 "Every block message names what is missing". Built per rule from rule table (block_message.py:72-110). Shows up to 3 call arguments (MAX_ARGS, :154). Some parts show no argument (database/arguments parts use "none"-who text, :103).
   Fix: "Today a block message names the missing detail and a fix. It does not always name the call argument."

8. Our guard has no defense against injection in tool output (Injection test): TRUE.
   No injection defense in R, outline, or tracker/. Facts accept tool-output values as "given" (R:234). Caveat: the question reads messages, so a planted tool-output line could matter. Not tested.

9. Consent question asks only whether the user said go ahead (Commitment match): MOSTLY TRUE.
   K1 asks whether the user's messages B tell the agent to go ahead with what message A proposes (R:3.8, example). It is tied to the agent's proposal, and its input includes the rendered call (render_action, questions.py:38). Code adds listing checks. It does not store what the user saw and compare effects.
   Fix: "Today the consent question checks the user's reply against the agent's proposal text; it does not compare recomputed effects."

10. Someone writes the code for each code fact, per domain (Generate fact code): TRUE.
   R:757: "agents and scripts" wrote code facts; 10.2 sorting drafted by an LLM agent, no person checked. So "someone" includes agents.
   Fix: "Today code facts are written per domain (by agents and scripts, with no person's check)."

11. Guard checks only before a write call (Finish-time hook): FALSE as worded.
   R:1.1/3.9: TGR also checks some lookups (login first) and some replies (K12 compensation offer); transfers are checked. No end-of-conversation check found.
   Fix: "Today our guard checks before a write, some lookups and some replies, not at the end."

Also checked, not "today" claims: counts 98/66/40/26/12 match R, G, outline.
