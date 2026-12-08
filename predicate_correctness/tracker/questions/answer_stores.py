"""Answer stores: MemoryStore, JsonlStore (one JSON line per answer) and ChainStore (a writable store, then a
read-only one). Moved verbatim from questions.py / questions_v4.py (P4a.2; both merged in questions.py)."""
from __future__ import annotations

import collections
import json
import os
import re
import socket
import sys
import threading
import time
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple


# ----------------------------------------------------------------------------------------------- answers: the store

class MemoryStore:
    """Saved answers in memory (fake modes and tests)."""
    path: Optional[str] = None
    writable = True

    def __init__(self):
        self._d: Dict[str, dict] = {}

    def get(self, key: str) -> Optional[dict]:
        return self._d.get(key)

    def put(self, key: str, rec: dict) -> None:
        if key in self._d:
            raise RuntimeError(f"answer {key[:12]} is already saved (an answer is never repeated)")
        self._d[key] = rec

    def __len__(self) -> int:
        return len(self._d)

    def keys(self) -> List[str]:
        return list(self._d)


class JsonlStore(MemoryStore):
    """Saved answers in a JSONL file: one line per answer, appended and flushed at once; read at start. The answers
    file of the project (ANSWERS_PATH) is written only by a hook whose backend is real (Questions checks it)."""

    def __init__(self, path: str, writable: bool = True):
        super().__init__()
        self.path = os.path.abspath(path)
        self.writable = writable
        self.bad_lines = 0
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    try:
                        rec = json.loads(line)
                    except ValueError:
                        self.bad_lines += 1           # a line cut by a crash: the answer is asked again
                        continue
                    if isinstance(rec, dict) and isinstance(rec.get("key"), str):
                        self._d.setdefault(rec["key"], rec)

    def put(self, key: str, rec: dict) -> None:
        if not self.writable:
            raise RuntimeError(f"{self.path}: the store is read-only")
        super().put(key, rec)
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())


class ChainStore:
    """Read the v4 store first, then the v3 store (read-only: never written); write the v4 store only. So a question
    whose key equals v3's is answered from v3's saved answer, and only changed keys are asked."""

    def __init__(self, v4_store: Any, v3_store: Any):
        self.first = v4_store
        self.second = v3_store
        self.path = getattr(v4_store, "path", None)
        self.writable = getattr(v4_store, "writable", True)

    def get(self, key: str) -> Optional[dict]:
        rec = self.first.get(key)
        return rec if rec is not None else self.second.get(key)

    def store_of(self, key: str) -> Optional[str]:
        if self.first.get(key) is not None:
            return "v4"
        return "v3" if self.second.get(key) is not None else None

    def put(self, key: str, rec: dict) -> None:
        if self.second.get(key) is not None:
            raise RuntimeError(f"answer {key[:12]} is already saved in the v3 store (an answer is never repeated)")
        self.first.put(key, rec)

    def __len__(self) -> int:
        return len(set(self.first.keys()) | set(self.second.keys()))

    def keys(self) -> List[str]:
        return list(dict.fromkeys(list(self.first.keys()) + list(self.second.keys())))
