# state review 2 (diff 2e8d267..af7657c, fixes 1-3; fix 4 deferred)

Verdict: **ACCEPT**. Tests: 139 passed, 0 refused paid calls.

| fix | done right? |
|---|---|
| 1 extra deep copy | yes. `_detach_views` skips views of the same `conv`. Those go stale at `_register` anyway. |
| 2 memory | yes. `_latest` maps `id(conv)` → weak refs to conv and view. `_is_latest` checks the conv ref is the same object, so a reused `id` cannot pass. `cache.views` is a `WeakSet`. Dead entries pruned past 64. |
| 3 non-table value | yes. Top-level table must be dict or list, else `ReadUnknown`. |

Notes (no fix):
- A view whose conv was collected cannot be latest, so it reads as stale. Nobody holds that conv, so no effect.
- Prune runs on every `_register` while over 64 live entries. Linear, but only with many live conversations.
- Fix 4 (`a.path` key) still open, as deferred.
