"""Stage 1 prompt text and request."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from v5.draft import Rule
    from v5.ontology import O
    from v5.splitter import Chunk

PROMPT_VERSION: str = "0"  # bumped on every prompt edit


def system_prompt(o: "O") -> str:
    """Static blocks + generated language section + reserved names."""
    raise NotImplementedError("stage1.prompt.system_prompt: contract Prompt")


def user_prompt(o: "O", chunk: "Chunk", rules: "list[Rule]") -> str:
    """Chunk, O so far, earlier rules."""
    raise NotImplementedError("stage1.prompt.user_prompt: contract Prompt")


def build_request(o: "O", chunk: "Chunk", rules: "list[Rule]") -> dict:
    """{"system": str, "user": str, "schema": dict} handed to Backend.complete."""
    raise NotImplementedError("stage1.prompt.build_request: contract Prompt")
