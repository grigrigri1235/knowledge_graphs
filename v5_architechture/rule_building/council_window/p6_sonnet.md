# Sonnet, round 4 phase 2

- (A) Yes. A failed write spent no approval; the user still wants it. Success = no error flag in the output (generic check).
- (B) Yes. A user message cannot have a later user reply after itself. My rule lost those cases, so I give ground.
- (C) Yes, keep it. It costs a few lines and shows the judge what the "yes" was already spent on. List successful writes only, to match (A).
- (D) Yes. "This change, not some change" is the exact check the judge must do. Fable's wording is right.
