# P6 — Opus: votes

- **(A) Yes.** A failed call changed nothing, so it used up no approval. This matches the M05KNL case.
- **(B) Yes.** A user who names the id is the approval source. Requiring a later user reply drops exactly that message. This matches the cases 7/0|15 and 7/1|21.
- **(C) Yes,** with a limit: list only the writes executed inside the window, as tool name plus key args. That is a few lines, so the cost stays small. It lets the judge see whether this change is still uncovered by the "yes".
- **(D) Yes.** This is the only check against a broad early "yes" covering extra changes, and it costs nothing.
