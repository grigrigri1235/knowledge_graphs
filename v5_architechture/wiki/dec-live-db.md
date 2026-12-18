# Decision: live DB at check time

Category: Decisions. Related: [sub: live DB](sub-live-db.md), [ground first](method-ground-first.md).

- On 2026-12-17/18, the user dropped v4's private DB copy (replay). The guard reads the live DB at check time. Reasons logged: not our area, messier comparison, a source of error, not part of the main contribution (`decisions.md`, "O design").
- Effect on v4: v4 must be rerun with the live DB for a fair comparison. Not done as of 2026-12-18.
- Build, 2026-12-18 (P5): new module, no v4 file edited. Only `db_get` and `db_all` are live. `shown`, `events`, `today` and `pending` still come from saved messages. No tool is replayed, since a replay would write into the live DB.
- Offline runs (no env) use the DB rebuilt from the saved run. It equals a live read for one agent.
- Review, 2026-12-18: live reads resolve types through `data/tool_table.json`, not O (finding 6). See [review gaps](prob-review-gaps.md).

- Update, 2026-12-18 (commit a3e01fb): the finding 6 line above is SUPERSEDED. Live reads take kinds from O ([live DB](sub-live-db.md)).
