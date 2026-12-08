"""Answer stores: MemoryStore and JsonlStore (one JSON line per answer). Moved verbatim from questions.py /
questions_v4.py (P4a.2; both merged in questions.py)."""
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
