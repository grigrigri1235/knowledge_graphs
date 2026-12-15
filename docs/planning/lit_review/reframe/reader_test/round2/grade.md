# Grade: reader test round 2, "Ideas to take"

S = Sonnet, H = Haiku. Both readers now state every catch, and the catch matches the key in all 15 ideas. The round 1 global issue (no catches) is fixed.

| # | Idea | Verdict | Missing or misread | One-line fix |
|---|------|---------|--------------------|--------------|
| 1 | Latency | PASS | none | - |
| 2 | Rule audit | PASS | Method open: S asks how an only-if error is found without the policy text | Optional: "the check compares each rule with the policy line it came from" |
| 3 | Record-only | PASS | none | - |
| 4 | Labels | PASS | Who sets labels guessed (minor) | - |
| 5 | Name argument | PASS | none | - |
| 6 | Injection test | PASS | Trial count guessed (minor) | - |
| 7 | Plug-in | PASS | S: interface guessed; "the user builds it" in Table 1 unclear | Optional: say what "the user builds it" means in Table 1 |
| 8 | Commitment | PASS | S: does code or the LLM question read the yes? | Optional: "our consent question still reads the reply" |
| 9 | Generate code | PASS | none | - |
| 10 | Finish hook | PASS | Where the report goes guessed (minor) | - |
| 11 | Priority | PASS | S guessed what "weights all equal" means in TGR's code | - |
| 12 | Before | PASS | Both: "same IDs" not defined | Optional: "same order or user ID in the arguments" |
| 13 | Fixed question | PASS | S: link to idea 8 unclear (both use a fixed message) | Optional: one clause that idea 8 also uses a fixed message |
| 14 | Provenance | PASS | Exact or fuzzy match guessed (minor) | - |
| 15 | Cedar | REVISE | H misread the core change: "TGR's decision code stays as it is". So "we would leave TGR's decision code" reads as "keep" | Catch: "we would stop using TGR's decision code for the rules that move" |

## Compared with round 1

- Round 1 REVISE: 2, 6, 8, 10, 11, 14, 15.
- Now pass: 2, 6, 8, 10, 11, 14. The fixes from round 1 (today lines, flip rate, fixed message, report-only end check, equal weights, tag setting) all landed.
- 15: the round 1 problem ("our own code" vs shared rules, gain unsaid) is fixed. A new misread replaces it: "leave" has two meanings.
- No other new failures.
- Fact check: every "today" line matches today_claims.md. The note on shared decision code is moot. The text says "TGR's decision code" everywhere.

## Coherence of the whole PDF

Read all of main.pdf (pdftotext). I found no update-log language. No "earlier version", "revised", "as before", "now changed", "we cut" or "we added". Words like "already" and "yet" refer to the guard's current state or future work, not to a draft:

- "Our block message already names the missing detail and a fix" (Soteria). Fine. It contrasts with the idea.
- "We have not yet compared it with a plain LLM classifier per fact" (Microsoft note). Fine. It is future work.

One borderline line:

- "We ran no new search for this review." (Goal). "New" assumes an earlier search the reader has not seen. Fix: "The entries come from a fixed list of published guards, with no extra search."

One loose claim (not a revision trace):

- "On cost, we have shown that our guard is much cheaper than one large LLM judge" (Microsoft note). It points to results that are not in this document. Fix: add a pointer or "in our experiments".

Verdict: the document reads as one piece.
