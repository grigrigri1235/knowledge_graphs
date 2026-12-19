# Build behaviors (blind-test input; public interface: build.run_build/main)

Numbering follows review_build_2.md.

## 1. O.json survives an early stop (B9, B12, Files row O.json "from Stage 0, as grown by Stage 1")
Common setup: the out dir is accepted (passes the B3 check), Stage 0 finished.
- Case a: the splitter fails after Stage 0.
- Case b: the step that lists unknown-effect tools fails.
- Case c: the Stage 1 backend setup fails.
- Case d: Stage 1 raises an internal error (B10, "internal error").
- Case e: Stage 1 is interrupted with no partial result.
- Expect for each: build exits non-zero. The out dir still has `O.json` holding the Stage 0 ontology. It is the last ontology known (after Stage 1 growth if Stage 1 gave a partial or a result). It is saved exactly once.
- Not expected: if the out dir was refused (B3), or Stage 0 did not finish, no `O.json` is written.
- Normal run: `O.json` holds the ontology as grown by Stage 1.
