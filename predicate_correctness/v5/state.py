"""DB at one check: live, rebuilt (replay), or empty; shown objects, events, today, label."""
from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Literal, Protocol

if TYPE_CHECKING:
    from v5.conversation import Conversation, Step
    from v5.envload import DomainInputs
    from v5.ontology import O

DbLabel = Literal["live", "rebuilt", "empty_db"]


class StateError(Exception): ...


class LiveEnv(Protocol):
    data: dict


def source_for(inputs: DomainInputs, o: O, *, live_env: LiveEnv | None = None) -> StateSource:
    """Pick the DB source: live_env given -> live; inputs has env package -> rebuilt; else empty_db."""
    raise NotImplementedError("state.source_for: contract B1")


class StateSource:
    label: DbLabel

    def at(self, conv: Conversation, step: Step) -> DbView:
        """DB view for the check of `step` of conv. Replays calls before `step` by (index, pos)."""
        raise NotImplementedError("state.StateSource.at: contract B7")


class DbView:
    label: DbLabel
    today: datetime | None

    def db(self, kind: str, oid: str | int) -> dict | None:
        """Record of O type `kind` with that id, or None. Deep copy."""
        raise NotImplementedError("state.DbView.db: contract B17")

    def db_all(self, kind: str) -> list[dict]:
        """All records of O type `kind`. Deep copies."""
        raise NotImplementedError("state.DbView.db_all: contract B18")

    def shown(self, kind: str, oid: str | int) -> dict | None:
        """Latest version of the record shown in an earlier tool output, or None."""
        raise NotImplementedError("state.DbView.shown: contract B21")

    def shown_all(self, kind: str) -> list[dict]:
        """All latest shown records of `kind`, in first-shown order."""
        raise NotImplementedError("state.DbView.shown_all: contract B20")

    def events(self, tool: str | None = None, ok: bool | None = None) -> list[dict]:
        """Earlier executed calls, oldest first, filtered by O action name and success."""
        raise NotImplementedError("state.DbView.events: contract B22")
