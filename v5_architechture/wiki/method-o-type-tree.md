# Method: O, the type tree

Category: Method. Related: [ground first](method-ground-first.md), [chunked growing O](dec-chunked-growing-o.md), [sub: ontology](sub-ontology.md), [sub: stage0](sub-stage0.md), [model-written helpers](dec-model-helpers.md).

## History
- On 2026-12-17/18 (rounds 4-5 of the grilling), the user and coordinator settled O as a type tree (`v5_architechture/rule_building/decisions.md`, "O design"). The user called it a "predicates tree".
- Nodes are types taken from DB kinds (user, reservation, order). Two edge types:
  - "subtype of": VIP customer under customer. Rules flow down.
  - "derived from": fare difference from old fare and new fare.
- A subtype is a type plus a test. The test is usually code and sometimes semantic (non-code).
- Items the LLM adds are either code (an expression over O) or non-code (a yes/no question, with an optional code skip).
- Policy constants (max 5 passengers, 24h) stay literals in expressions. They are not O items.
- Unused added items stay in O.
- On 2026-12-18, P1 stored edges nowhere. `subtype_of` is the subtype's parent. `derived_from` is on the item. `edges()` builds the list (decisions.md, "Build log", P1).
- Layer 0 (code only): DB fields, the pending call's arguments, target id per write tool from foreign keys, tool log events ("X was looked up"). See [Stage 0](sub-stage0.md).
- On 2026-12-18, after the F1a fix-up, O also holds all tools (read, write) and a generic `respond(text)` action, plus a `helper` item kind. See [guard every action](dec-guard-every-action.md) and [model-written helpers](dec-model-helpers.md).
- Exceptions (rounds 6-7): a looser rule names its parent rule. Code rewrites the parent to `action IMPLIES parent_cond OR (subtype_test AND exception_cond)`. No link: the parent stays, so the guard blocks (safe).
- Spec: `v5_architechture/rule_building/specs/O_format.md`. Research notes on what the guard can read: `v5_architechture/rule_building/research_O.md` (DB kinds, tools, tool log, message structure, the 66 TGR facts). Code: working tree, uncommitted, 2026-12-18: `predicate_correctness/tracker/extract/ontology.py`.
