"""window, slice F (WN-193..WN-200): code review 1 rulings. Blind: contract + cases only."""
from __future__ import annotations

import builtins
import io
import os
import pathlib

from v5.conversation import Call, Step, Talk
from v5.ontology import Arg, Tool
from v5.window import Pending, has_id, windows


# ---------- fakes ----------
class FakeConv:
    def __init__(self, talks, calls=()):
        self._talks = list(talks)
        self._calls = list(calls)

    def talk_before(self, i):
        return [t for t in self._talks if t.index < i]

    def executed_before(self, step):
        return list(self._calls)


def _tool(name, original, kind, effect, target_arg, args, target_type=None):
    return Tool(name=name, writes=(kind == "write"), kind=kind, args=args,
                original=original, effect=effect, target_type=target_type,
                target_arg=target_arg)


TOOLS = [
    _tool("update_booking", "UpdateBooking", "write", "update", "booking_id",
          [Arg("booking_id", "string", refers_to="booking"), Arg("note", "string")],
          target_type="booking"),
    _tool("get_booking", "GetBooking", "read", None, None,
          [Arg("booking_id", "string", refers_to="booking")]),
    _tool("create_ticket", "CreateTicket", "write", "create", "parent_id",
          [Arg("parent_id", "string", refers_to="ticket"),
           Arg("customer_id", "string", refers_to="customer")],
          target_type="ticket"),
    _tool("update_misc", "UpdateMisc", "write", "update", None,
          [Arg("ref_id", "string", refers_to="thing")]),
    _tool("respond", "respond", "respond", None, None, []),
]


class FakeO:
    def tool(self, name):
        for t in TOOLS:
            if t.name == name:
                return t
        return None

    def tool_by_real(self, real):
        for t in TOOLS:
            if (t.original or t.name) == real:
                return t
        return None


def run(action, args=None, *, calls=(), words=(), talk=None):
    talk = talk if talk is not None else [Talk(0, "user", "hi")]
    conv = FakeConv(talk, calls)
    kind = "reply" if action == "respond" else "call"
    step = Step(index=10, pos=0, kind=kind, name=action, args=args, call=None)
    pending = Pending(action, dict(args or {}), None)
    return windows(conv, step, pending, FakeO(), words=None if words is None else list(words))


def call(real, args, *, index=2, done=True, output="out"):
    return Call(index=index, pos=0, call_id=f"c{index}", name=real, args=args,
                args_error=None, output=output, executed=True, done=done)


# ---------- cases ----------
def test_wn_193_has_id_dotted_capital_i():
    assert has_id("İBK7731", "BK7731") is False


def test_wn_194_update_floor_same_target_beats_later_other_target():
    calls = [call("UpdateBooking", {"booking_id": "BK7731"}, index=2),
             call("UpdateBooking", {"booking_id": "ZZ9999"}, index=4)]
    w = run("update_booking", {"booking_id": "BK7731"}, calls=calls)
    assert w.floor == 2


def test_wn_195_update_floor_ignores_call_not_in_o():
    calls = [call("GhostTool", {"booking_id": "BK7731"}, index=2)]
    w = run("update_booking", {"booking_id": "BK7731"}, calls=calls)
    assert w.floor is None


def test_wn_196_read_floor_failed_write_never_sets_it():
    calls = [call("UpdateBooking", {"booking_id": "BK7731"}, index=2, done=True),
             call("UpdateBooking", {"booking_id": "BK7731"}, index=4, done=False)]
    w = run("get_booking", {"booking_id": "BK7731"}, calls=calls)
    assert w.floor == 2


def test_wn_197_create_target_arg_value_is_not_a_match_id():
    w = run("create_ticket", {"parent_id": "PARENT77", "customer_id": "CUST4411"})
    assert w.match_ids == ("CUST4411",)


def test_wn_198_key_filter_drops_letters_with_spaces_or_dots():
    assert run("update_booking", {"booking_id": "John Smith"}).match_ids == ()
    assert run("update_booking", {"booking_id": "mia.li@shop.com"}).match_ids == ()


def test_wn_199_update_without_target_arg_floor_is_last_same_tool_call():
    calls = [call("UpdateMisc", {"ref_id": "AAAA11"}, index=2),
             call("UpdateMisc", {"ref_id": "BBBB22"}, index=4)]
    w = run("update_misc", {"ref_id": "THING77"}, calls=calls)
    assert w.match_ids == ()
    assert w.floor == 4


def test_wn_200_unreadable_first_word_file_second_is_used(monkeypatch):
    # seam: monkeypatch file access (the contract has no seam for the system word list)
    first = "/usr/share/dict/words"
    second = "/usr/share/dict/american-english"
    third = "/usr/share/dict/british-english"
    real_open, real_exists = builtins.open, os.path.exists

    def norm(p):
        return os.fspath(p)

    def fake_open(file, *a, **k):
        f = norm(file) if isinstance(file, (str, os.PathLike)) else file
        if f == first:
            raise PermissionError(f)
        if f == second:
            return io.StringIO("abcdef\nother\n")
        if f == third:
            raise FileNotFoundError(f)
        return real_open(file, *a, **k)

    def fake_exists(p):
        return norm(p) in (first, second) or real_exists(p)

    monkeypatch.setattr(builtins, "open", fake_open)
    monkeypatch.setattr(io, "open", fake_open)
    monkeypatch.setattr(os.path, "exists", fake_exists)
    monkeypatch.setattr(os.path, "isfile", fake_exists)
    monkeypatch.setattr(pathlib.Path, "exists", lambda self, *a, **k: fake_exists(self))
    monkeypatch.setattr(pathlib.Path, "is_file", lambda self, *a, **k: fake_exists(self))
    monkeypatch.setattr(pathlib.Path, "open", lambda self, *a, **k: fake_open(str(self), *a, **k))

    def read_text(self, *a, **k):
        if str(self) == first:
            raise PermissionError(str(self))
        if str(self) == second:
            return "abcdef\nother\n"
        raise FileNotFoundError(str(self))

    monkeypatch.setattr(pathlib.Path, "read_text", read_text)
    w = run("update_booking", {"booking_id": "ABCDEF"}, words=None)
    assert w.match_ids == ()
