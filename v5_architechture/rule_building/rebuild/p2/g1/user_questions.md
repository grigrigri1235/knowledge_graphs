# G1 user questions

Only questions that change what the guard blocks or allows, the cost, or the run shape.

## UQ-G1-1 (run shape, odd domains only)
A domain tool named `respond` clashes with the generic `respond` tool. Today's contracts make the build stop (exit 2). Recommendation: exempt the generic `respond` from the ontology B16 original-name check, so the domain tool becomes `respond_tool` and the build goes on. See AR-stage0-1.
