"""helpers: helper static check; run with deep copies; any error is a blocking value. Contract: helpers B1-B26."""
from __future__ import annotations

from typing import Any, Iterable, Mapping, Sequence

MAX_LINES: int = 80
MAX_CHARS: int = 4000
MAX_NODES: int = 600
ALLOWED_MODULES: tuple[str, ...] = ("datetime", "math")
ALLOWED_BUILTINS: frozenset[str] = frozenset(
    "abs all any bool dict divmod enumerate filter float int isinstance len list map max min "
    "range reversed round set sorted str sum tuple zip".split()
)
ALLOWED_EXCEPTIONS: frozenset[str] = frozenset(
    "Exception ValueError TypeError KeyError IndexError AttributeError OverflowError ZeroDivisionError".split()
)
REFUSED_NAMES: frozenset[str] = frozenset(
    "__import__ breakpoint builtins compile delattr dir eval exec exit getattr globals help id "
    "importlib input locals memoryview object open os print quit setattr subprocess super sys "
    "type vars".split()
)
REFUSED_ATTRS: frozenset[str] = frozenset(
    "choice choices ctime format format_map func_closure func_code func_globals getrandbits gmtime "
    "localtime monotonic mro now os perf_counter process_time randint random randrange shuffle "
    "sleep strftime_now subprocess sys time time_ns today uniform urandom utcnow with_traceback".split()
)
REFUSED_ATTR_PREFIXES: tuple[str, ...] = ("_", "co_", "f_", "gi_", "cr_", "ag_", "tb_")


def check_helper(src: str, name: str, params: list[str]) -> list[str]:
    """Static problems of one helper source, [] when fine. AST only, nothing runs, never raises."""
    raise NotImplementedError("helpers.check_helper: contract B1")


class HelperError(TypeError):
    """Raised by HelperSet.call for every failure. `.kind` is one of: none_arg, raised, non_plain, non_finite, unknown, arg_count, not_runnable. [A2-X39]"""

    def __init__(self, message: str = "", kind: str = "raised") -> None:
        super().__init__(message)
        self.kind = kind


class HelperSet:
    @classmethod
    def from_o(cls, o) -> "HelperSet":
        """Build from the `helper` items of an O object."""
        raise NotImplementedError("helpers.HelperSet.from_o: contract B16")

    @classmethod
    def from_items(cls, items: Iterable[Mapping]) -> "HelperSet":
        """Build from dicts with keys name, params, python."""
        raise NotImplementedError("helpers.HelperSet.from_items: contract B16")

    def names(self) -> list[str]:
        """Helper names in item order (including ones that failed the check)."""
        raise NotImplementedError("helpers.HelperSet.names: contract B16")

    def has(self, name: str) -> bool:
        """True when the name is a helper of this set."""
        raise NotImplementedError("helpers.HelperSet.has: contract B16")

    def params(self, name: str) -> tuple[str, ...]:
        """Argument names; KeyError when unknown."""
        raise NotImplementedError("helpers.HelperSet.params: contract B16")

    def problems(self) -> dict[str, list[str]]:
        """name -> static problems, only for helpers that failed the check."""
        raise NotImplementedError("helpers.HelperSet.problems: contract B16")

    def call(self, name: str, args: Sequence[Any]) -> Any:
        """Run one helper on deep copies of args; any failure raises HelperError."""
        raise NotImplementedError("helpers.HelperSet.call: contract B19")
