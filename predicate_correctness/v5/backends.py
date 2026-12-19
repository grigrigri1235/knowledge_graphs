"""One LLM seam: file, fake, canned-draft, refused-real. Contract: backends.md."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Mapping, Protocol, Sequence


class BackendError(Exception):
    pass


class AnswerPending(BackendError):
    key: str
    request_path: Path  # no answer file yet


class StaleAnswer(BackendError):
    key: str
    answer_path: Path  # answer file does not match the request


class Backend(Protocol):
    def complete(self, key: str, request: Mapping[str, Any]) -> str:
        """Return the model text for this call."""
        ...


class FileBackend:
    def __init__(self, dir: Path, *, write_requests: bool = True):
        raise NotImplementedError("backends.FileBackend.__init__: contract B11")

    def complete(self, key: str, request: Mapping[str, Any]) -> str:
        """Return the model text for this call."""
        raise NotImplementedError("backends.FileBackend.complete: contract B6")

    def pending(self) -> list[str]:
        """Keys that raised AnswerPending in this object."""
        raise NotImplementedError("backends.FileBackend.pending: contract B6")


class FakeBackend:
    calls: list[tuple[str, Mapping[str, Any]]]

    def __init__(self, answers: Mapping[str, str | Sequence[str] | Callable[[Mapping[str, Any]], str]], *,
                 default: str | Callable[[Mapping[str, Any]], str] | None = None):
        raise NotImplementedError("backends.FakeBackend.__init__: contract B12")

    def complete(self, key: str, request: Mapping[str, Any]) -> str:
        """Return the model text for this call."""
        raise NotImplementedError("backends.FakeBackend.complete: contract B12")


class CannedDraftBackend:
    def __init__(self, drafts: Mapping[str, str | Sequence[str]]):
        raise NotImplementedError("backends.CannedDraftBackend.__init__: contract B13")

    def complete(self, key: str, request: Mapping[str, Any]) -> str:
        """Return the model text for this call."""
        raise NotImplementedError("backends.CannedDraftBackend.complete: contract B13")


class RealBackend:
    def __init__(self, *args: Any, **kwargs: Any):
        """Always accepts and ignores arguments."""
        raise NotImplementedError("backends.RealBackend.__init__: contract B18")

    def complete(self, key: str, request: Mapping[str, Any]) -> str:
        """Always refuses."""
        raise NotImplementedError("backends.RealBackend.complete: contract B18")


def request_hash(request: Mapping[str, Any]) -> str:
    """sha256 hex of canonical JSON of the request."""
    raise NotImplementedError("backends.request_hash: contract B7")
