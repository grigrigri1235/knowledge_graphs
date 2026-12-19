"""One LLM seam: file, fake, canned-draft, refused-real. Contract: backends.md."""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any, Callable, Mapping, Protocol, Sequence

from v5 import paid_gate


class BackendError(Exception):
    pass


_KEY_RE = re.compile(r"[A-Za-z0-9_.-]+")


class AnswerPending(BackendError):
    key: str
    request_path: Path  # no answer file yet

    def __init__(self, key: str, request_path: Path):
        super().__init__(f"answer pending for {key}")
        self.key = key
        self.request_path = request_path


class StaleAnswer(BackendError):
    key: str
    answer_path: Path  # answer file does not match the request

    def __init__(self, key: str, answer_path: Path):
        super().__init__(f"stale answer for {key}")
        self.key = key
        self.answer_path = answer_path


class Backend(Protocol):
    def complete(self, key: str, request: Mapping[str, Any]) -> str:
        """Return the model text for this call."""
        ...


def _canon(request: Mapping[str, Any]) -> str:
    if not isinstance(request, Mapping):
        raise BackendError("request is not a mapping")
    try:
        return json.dumps(request, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as e:
        raise BackendError(f"request not JSON-serialisable: {e}") from e


def _check_key(key: Any) -> None:
    if not isinstance(key, str) or not _KEY_RE.fullmatch(key):
        raise BackendError(f"bad key: {key!r}")


def request_hash(request: Mapping[str, Any]) -> str:
    """sha256 hex of canonical JSON of the request."""
    return hashlib.sha256(_canon(request).encode("utf-8")).hexdigest()


class FileBackend:
    def __init__(self, dir: Path, *, write_requests: bool = True):
        self.dir = Path(dir)
        self.write_requests = write_requests
        if self.dir.exists() and not self.dir.is_dir():
            raise BackendError(f"not a directory: {self.dir}")
        try:
            self.dir.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            raise BackendError(f"cannot create {self.dir}: {e}") from e
        self._pending: list[str] = []

    def _write_request(self, path: Path, key: str, h: str, request: Mapping[str, Any]) -> None:
        text = json.dumps({"key": key, "request_hash": h, "request": request}, indent=2, ensure_ascii=False)
        try:
            if path.exists() and path.read_text(encoding="utf-8") == text:
                return
        except (OSError, UnicodeDecodeError):
            pass
        try:
            fd, tmp = tempfile.mkstemp(dir=self.dir, prefix="." + key + ".", suffix=".tmp")
        except OSError as e:
            raise BackendError(f"cannot write request {path}: {e}") from e
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(text)
            os.replace(tmp, path)
        except BaseException as e:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            if isinstance(e, OSError):
                raise BackendError(f"cannot write request {path}: {e}") from e
            raise

    def _pend(self, key: str, h: str, request: Mapping[str, Any], req_path: Path) -> AnswerPending:
        if self.write_requests:
            self._write_request(req_path, key, h, request)
        if key not in self._pending:
            self._pending.append(key)
        return AnswerPending(key, req_path)

    def complete(self, key: str, request: Mapping[str, Any]) -> str:
        """Return the model text for this call."""
        _check_key(key)
        h = request_hash(request)
        req_path = self.dir / f"{key}.request.json"
        ans_path = self.dir / f"{key}.answer.json"
        if not ans_path.exists():
            raise self._pend(key, h, request, req_path)
        try:
            raw = ans_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as e:
            raise BackendError(f"cannot read {ans_path}: {e}") from e
        if not raw.strip():
            raise self._pend(key, h, request, req_path)
        try:
            ans = json.loads(raw)
        except ValueError as e:
            raise BackendError(f"answer file not valid JSON: {ans_path}") from e
        if not isinstance(ans, dict) or not isinstance(ans.get("request_hash"), str) \
                or not isinstance(ans.get("text"), str):
            raise BackendError(f"answer file malformed: {ans_path}")
        if ans["request_hash"] != h:
            if self.write_requests:
                self._write_request(req_path, key, h, request)
            raise StaleAnswer(key, ans_path)
        return ans["text"]

    def pending(self) -> list[str]:
        """Keys that raised AnswerPending in this object."""
        return list(self._pending)


class FakeBackend:
    calls: list[tuple[str, Mapping[str, Any]]]

    def __init__(self, answers: Mapping[str, str | Sequence[str] | Callable[[Mapping[str, Any]], str]], *,
                 default: str | Callable[[Mapping[str, Any]], str] | None = None):
        self._answers = dict(answers)
        self._pos: dict[str, int] = {}
        self._default = default
        self.calls = []

    def complete(self, key: str, request: Mapping[str, Any]) -> str:
        """Return the model text for this call."""
        self.calls.append((key, request))
        _check_key(key)
        _canon(request)
        if key in self._answers:
            a = self._answers[key]
            if isinstance(a, str):
                return a
            if callable(a):
                return self._str(a(request))
            if not isinstance(a, (list, tuple)):
                raise BackendError(f"fake answer is not str or sequence: {type(a).__name__}")
            i = self._pos.get(key, 0)
            if i >= len(a):
                raise BackendError("exhausted")
            self._pos[key] = i + 1
            return self._str(a[i])
        d = self._default
        if d is None:
            raise BackendError(f"no fake answer for {key}")
        return self._str(d(request)) if callable(d) else self._str(d)

    @staticmethod
    def _str(v: Any) -> str:
        if not isinstance(v, str):
            raise BackendError(f"fake answer is not str: {type(v).__name__}")
        return v


class CannedDraftBackend:
    def __init__(self, drafts: Mapping[str, str | Sequence[str]]):
        self._drafts = dict(drafts)
        self._pos: dict[str, int] = {}

    def complete(self, key: str, request: Mapping[str, Any]) -> str:
        """Return the model text for this call."""
        _check_key(key)
        _canon(request)
        if key not in self._drafts:
            raise BackendError(f"no canned draft for {key}")
        a = self._drafts[key]
        if isinstance(a, str):
            return a
        i = self._pos.get(key, 0)
        if i >= len(a):
            raise BackendError(f"canned drafts exhausted for {key}")
        self._pos[key] = i + 1
        if not isinstance(a[i], str):
            raise BackendError(f"canned draft is not str: {type(a[i]).__name__}")
        return a[i]


class RealBackend:
    def __init__(self, *args: Any, **kwargs: Any):
        """Always accepts and ignores arguments."""

    def complete(self, key: str, request: Mapping[str, Any]) -> str:
        """Always refuses."""
        paid_gate.refuse("RealBackend")
        raise paid_gate.PaidCallRefused("RealBackend")
