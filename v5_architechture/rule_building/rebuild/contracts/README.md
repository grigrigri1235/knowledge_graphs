# contracts/: how to read these files

## Truth rule
1. Current truth for a module is its file here plus its rows in `../amendments.md`.
2. A ruling (`../session_c/ar_rulings_*.md`, `../seam_decisions.md`) or an amendments row newer than the file wins. Tell the lead, so the file gets fixed.
3. `../contracts.md` and `../interfaces_digest.md` are superseded stubs. Interfaces are the "Interface" section of each module file.

## Tags
A tag in square brackets names where a clause came from. Look it up only when you need the reason.

| tag | meaning | where to look |
|---|---|---|
| `[A1-Xn]`, `[A2-Xn]`, `[B-Xn]` | council fix row n of slice A1, A2 or B | `../council/fixes_A1.md`, `fixes_A2.md`, `fixes_B.md` |
| `[Ln]` | council lead ruling n. It beats the rows it names. | `../council/fixes.md` |
| `[1e:n]` | user batch 1e, item n (answer A) | `../user_batch/answers_1e.md` |
| `[Sn]` | seam decision n | `../seam_decisions.md` |
| `[Gn-An]`, `[AR-Gn-...]`, `[AR-<module>-n]` | build-group rulings (groups G1-G3) | `../session_c/ar_rulings_g1.md`, `ar_rulings_g23.md` |
| `[D-Gn-m]` | dispute m of build group Gn | `../disputes.md`, `../p2/g<n>/disputes.md` |
| `[AR-Cn-Rm]` | Session C ruling Rm | `../session_c/ar_rulings_c<n>.md` |
| `[SC-On-m]` | Session C lead ruling | `../session_c/log.md` |
| `[P4-x]` | part 4 fix item | `../session_c/ar_rulings_part4.md` |
| `[ref X]` | text taken from source X (a spec sheet section, or the v4 formats) | the named source |

## History
Old wording and why it changed live in `../amendments.md` and in git.
A note inside a row such as "was X" or "superseded" is history. Skip it. The rest of the row is current.
