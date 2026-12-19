"""formula.language_spec: prompt language section. Contract: formula B37-B40."""
from __future__ import annotations

from typing import Any

BEGIN_MARK: str = "<<<EXPRESSION LANGUAGE>>>"  # TODO(contract B37): exact marker text not in Interface
END_MARK: str = "<<<END EXPRESSION LANGUAGE>>>"
PROMPT_CLAIMS: tuple[tuple[str, str, str | None], ...] = ()
RUNTIME_CLAIMS: tuple[tuple[str, str, Any, "bool | str"], ...] = ()


def language_section() -> str:
    """The prompt text, generated from the tables above."""
    raise NotImplementedError("formula.language_section: contract B37")
