"""File-based stand-in backend: lets a person or a subagent play the model, one request file at a time.

Interface (all backends): name (str) and complete(key, messages, schema=None) -> str, where messages is
{"system": str, "user": str}. `key` is a chunk id ("C3") or any other key (e.g. "tag_<domain>").
No network, no paid call, standard library only.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, Optional


class AnswerPending(RuntimeError):
    """The request is written; the answer file is not there yet. Not an error: write it, then rerun."""

    def __init__(self, key: str, request_path: Path, answer_path: Path):
        super().__init__(f"pending at {key}: read {request_path}, write {answer_path}, then rerun")
        self.key, self.request_path, self.answer_path = key, request_path, answer_path


class StaleAnswer(RuntimeError):
    """An answer exists, but it was written for a different request than the one rendered now."""


def request_sha(messages: Dict[str, str], schema: Optional[dict]) -> str:
    blob = json.dumps({"system": messages["system"], "user": messages["user"], "json_schema": schema},
                      sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


class FileBackend:
    """Writes <key>.request.json, returns <key>.answer.json text, raises AnswerPending when it is missing.
    A rerun replays saved answers, so the state at request k is rebuilt exactly. A stored sha of the request an
    answer belongs to is checked: a changed earlier answer makes later answers stale (StaleAnswer)."""
    name = "standin"

    def __init__(self, directory: Any, schema: Optional[dict] = None):
        self.dir = Path(directory)
        self.schema = schema

    def complete(self, key: str, messages: Dict[str, str], schema: Optional[dict] = None) -> str:
        schema = schema if schema is not None else self.schema
        self.dir.mkdir(parents=True, exist_ok=True)
        req, ans = self.dir / f"{key}.request.json", self.dir / f"{key}.answer.json"
        sha = request_sha(messages, schema)
        if ans.exists() and req.exists():
            try:
                old = json.loads(req.read_text(encoding="utf-8")).get("sha256")
            except ValueError:
                old = None
            if old != sha:
                raise StaleAnswer(f"{key}: {ans.name} was written for another request (stored sha {old}, now "
                                  f"{sha}); an earlier answer changed. Delete {ans.name} and answer again.")
        req.write_text(json.dumps({"key": key, "system": messages["system"], "user": messages["user"],
                                   "json_schema": schema, "answer_file": str(ans), "sha256": sha},
                                  indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if not ans.exists():
            raise AnswerPending(key, req, ans)
        return ans.read_text(encoding="utf-8")
