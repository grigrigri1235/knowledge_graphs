# window review 2 (diff 8e7c726..9d8b6cb)

Verdict: **ACCEPT**. Tests: 169 passed, 0 refused paid calls.

| item | done right? |
|---|---|
| fix 1 `has_id` | yes. `re.finditer(re.escape(id_), text, re.IGNORECASE)` on the original text. Boundaries read from `text`, so `"İBK7731"` no longer matches. |
| L-a (F6.48) | yes. Kept only if it has a digit, `_` or `-`, or is all upper case. "John Smith", "mia.li@shop.com" now dropped. |
| L-b | yes. An unreadable file goes to the next one. |

Note (no fix): when no word file can be read, `_system_loaded` stays False. So every `key_ok` call tries to open all files again. Only a cost issue on hosts with no word list. Optional: set `_system_loaded = True` after the loop.
