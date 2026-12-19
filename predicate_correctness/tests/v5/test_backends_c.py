"""backends cases BAK-69..115 (FakeBackend, CannedDraftBackend, RealBackend)."""
from __future__ import annotations

import ast
import os
from pathlib import Path

import pytest

from v5 import backends
from v5.backends import (
    BackendError,
    CannedDraftBackend,
    FakeBackend,
    RealBackend,
    request_hash,
)
from v5.paid_gate import PaidCallRefused

REQ_A = {"system": "S", "user": "U"}
REQ_B = {"system": "S", "user": "U2"}


# ---------- FakeBackend B12 ----------

def test_BAK_69_str_answer_every_time():
    b = FakeBackend({"k": "yes"})
    assert [b.complete("k", REQ_A) for _ in range(3)] == ["yes"] * 3


def test_BAK_70_sequence_in_order():
    b = FakeBackend({"k": ["a", "b"]})
    assert b.complete("k", REQ_A) == "a"
    assert b.complete("k", REQ_A) == "b"


def test_BAK_71_sequence_exhausted():
    b = FakeBackend({"k": ["a", "b"]})
    b.complete("k", REQ_A)
    b.complete("k", REQ_A)
    with pytest.raises(BackendError) as ei:
        b.complete("k", REQ_A)
    assert "exhausted" in str(ei.value)


def test_BAK_72_sequence_stays_exhausted():
    b = FakeBackend({"k": ["a", "b"]})
    b.complete("k", REQ_A)
    b.complete("k", REQ_A)
    for _ in range(2):
        with pytest.raises(BackendError, match="exhausted"):
            b.complete("k", REQ_A)


def test_BAK_73_callable_answer():
    b = FakeBackend({"k": lambda r: r["user"] + "!"})
    assert b.complete("k", REQ_A) == "U!"


def test_BAK_74_callable_each_request():
    b = FakeBackend({"k": lambda r: r["user"] + "!"})
    assert b.complete("k", REQ_A) == "U!"
    assert b.complete("k", REQ_B) == "U2!"


def test_BAK_75_interleaved_positions():
    b = FakeBackend({"a": ["a1", "a2"], "b": ["b1"]})
    got = [b.complete("a", REQ_A), b.complete("b", REQ_A), b.complete("a", REQ_A)]
    assert got == ["a1", "b1", "a2"]


def test_BAK_76_tuple_sequence():
    b = FakeBackend({"k": ("x", "y")})
    assert b.complete("k", REQ_A) == "x"
    assert b.complete("k", REQ_A) == "y"


def test_BAK_77_empty_sequence():
    b = FakeBackend({"k": []})
    with pytest.raises(BackendError, match="exhausted"):
        b.complete("k", REQ_A)


def test_BAK_78_empty_str_answer():
    b = FakeBackend({"k": ""})
    assert b.complete("k", REQ_A) == ""
    assert b.complete("k", REQ_A) == ""


def test_BAK_79_str_not_iterated():
    b = FakeBackend({"k": "abc"})
    assert b.complete("k", REQ_A) == "abc"
    assert b.complete("k", REQ_A) == "abc"


# ---------- FakeBackend B13 ----------

def test_BAK_80_unknown_key_loud():
    b = FakeBackend({})
    with pytest.raises(BackendError) as ei:
        b.complete("zz", REQ_A)
    assert "no fake answer for zz" in str(ei.value)


def test_BAK_81_default_str():
    b = FakeBackend({}, default="D")
    assert b.complete("zz", REQ_A) == "D"
    assert b.complete("zz", REQ_A) == "D"


def test_BAK_82_default_callable_gets_request():
    b = FakeBackend({}, default=lambda r: "got " + r["user"])
    assert b.complete("zz", REQ_A) == "got U"


def test_BAK_83_set_answer_beats_default():
    b = FakeBackend({"k": "set"}, default="D")
    assert b.complete("k", REQ_A) == "set"


def test_BAK_84_default_does_not_rescue_exhausted():
    b = FakeBackend({"k": ["a"]}, default="D")
    assert b.complete("k", REQ_A) == "a"
    with pytest.raises(BackendError, match="exhausted"):
        b.complete("k", REQ_A)


def test_BAK_85_no_policy_keyword():
    FakeBackend({})  # valid construction works
    with pytest.raises(TypeError):
        FakeBackend({}, policy="allow")


def test_BAK_86_empty_default_is_not_none():
    b = FakeBackend({}, default="")
    assert b.complete("zz", REQ_A) == ""


# ---------- FakeBackend B14 ----------

def test_BAK_87_calls_records_one():
    b = FakeBackend({"a": "x"})
    b.complete("a", REQ_A)
    assert b.calls == [("a", REQ_A)]


def test_BAK_88_calls_in_order():
    b = FakeBackend({"a": "x"}, default="d")
    b.complete("a", REQ_A)
    b.complete("b", REQ_B)
    b.complete("a", REQ_B)
    assert b.calls == [("a", REQ_A), ("b", REQ_B), ("a", REQ_B)]


def test_BAK_89_failing_unknown_key_recorded():
    b = FakeBackend({})
    with pytest.raises(BackendError):
        b.complete("zz", REQ_A)
    assert b.calls == [("zz", REQ_A)]


def test_BAK_90_exhausted_call_recorded():
    b = FakeBackend({"k": ["a"]})
    b.complete("k", REQ_A)
    with pytest.raises(BackendError):
        b.complete("k", REQ_B)
    assert b.calls == [("k", REQ_A), ("k", REQ_B)]


def test_BAK_91_bad_key_recorded():
    b = FakeBackend({"a": "x"})
    with pytest.raises(BackendError):
        b.complete("", REQ_A)
    assert b.calls == [("", REQ_A)]


def test_BAK_92_fresh_calls_empty():
    assert FakeBackend({"a": "x"}).calls == []


# ---------- FakeBackend B15 ----------

def test_BAK_93_no_files_no_paid(tmp_path, monkeypatch, paid_gate):
    monkeypatch.chdir(tmp_path)
    paid_gate.reset_counter()
    b = FakeBackend({"k": "v"})
    assert b.complete("k", REQ_A) == "v"
    assert paid_gate.count() == 0
    assert list(tmp_path.iterdir()) == []


def test_BAK_94_callable_raises():
    def boom(r):
        raise ValueError("boom")

    b = FakeBackend({"k": boom})
    with pytest.raises((ValueError, BackendError)):
        b.complete("k", REQ_A)
    assert b.calls == [("k", REQ_A)]


# ---------- CannedDraftBackend B16, B17 ----------

def test_BAK_96_str_every_time():
    b = CannedDraftBackend({"stage1_c1": "DRAFT"})
    assert [b.complete("stage1_c1", REQ_A) for _ in range(3)] == ["DRAFT"] * 3


def test_BAK_97_sequence_then_error():
    b = CannedDraftBackend({"k": ["a", "b"]})
    assert b.complete("k", REQ_A) == "a"
    assert b.complete("k", REQ_A) == "b"
    with pytest.raises(BackendError):
        b.complete("k", REQ_A)


def test_BAK_98_unknown_key():
    b = CannedDraftBackend({"k": "x"})
    with pytest.raises(BackendError):
        b.complete("nope", REQ_A)


def test_BAK_99_no_default():
    with pytest.raises(BackendError):
        CannedDraftBackend({}).complete("any", REQ_A)
    with pytest.raises(TypeError):
        CannedDraftBackend({}, default="x")


def test_BAK_100_independent_positions():
    b = CannedDraftBackend({"a": ["a1", "a2"], "b": ["b1", "b2"]})
    got = [b.complete("a", REQ_A), b.complete("b", REQ_A),
           b.complete("b", REQ_A), b.complete("a", REQ_A)]
    assert got == ["a1", "b1", "b2", "a2"]


def test_BAK_101_request_ignored():
    b = CannedDraftBackend({"k": ["a", "b"]})
    assert b.complete("k", REQ_A) == "a"
    assert b.complete("k", REQ_B) == "b"
    c = CannedDraftBackend({"k": "same"})
    assert c.complete("k", REQ_A) == c.complete("k", REQ_B) == "same"


def test_BAK_102_empty_sequence():
    b = CannedDraftBackend({"k": []})
    with pytest.raises(BackendError):
        b.complete("k", REQ_A)


def test_BAK_103_no_files_no_paid(tmp_path, monkeypatch, paid_gate):
    monkeypatch.chdir(tmp_path)
    paid_gate.reset_counter()
    b = CannedDraftBackend({"k": "v"})
    assert b.complete("k", REQ_A) == "v"
    assert list(tmp_path.iterdir()) == []
    assert paid_gate.count() == 0


def test_BAK_105_no_calls_attribute():
    b = CannedDraftBackend({"k": "v"})
    b.complete("k", REQ_A)
    assert not hasattr(b, "calls")


# ---------- RealBackend B18, B19, B25 ----------

def test_BAK_106_constructs():
    RealBackend()


def test_BAK_107_constructs_with_args():
    RealBackend("a", 1, model="m", api_key="k", budget=5, approved=True)


@pytest.mark.usefixtures("drop_deliberate_refusals")
def test_BAK_108_complete_refuses(paid_gate):
    paid_gate.reset_counter()
    with pytest.raises(PaidCallRefused):
        RealBackend().complete("k", REQ_A)


@pytest.mark.usefixtures("drop_deliberate_refusals")
def test_BAK_109_refusal_recorded(paid_gate):
    paid_gate.reset_counter()
    with pytest.raises(PaidCallRefused) as ei:
        RealBackend().complete("k", REQ_A)
    assert str(ei.value) == "RealBackend"
    assert paid_gate.count() == 1
    assert paid_gate.refused()[-1].path == "other"


@pytest.mark.usefixtures("drop_deliberate_refusals")
def test_BAK_110_two_calls_two_refusals(paid_gate):
    paid_gate.reset_counter()
    b = RealBackend()
    for _ in range(2):
        with pytest.raises(PaidCallRefused):
            b.complete("k", REQ_A)
    assert paid_gate.count() == 2


@pytest.mark.usefixtures("drop_deliberate_refusals")
def test_BAK_111_args_ignored():
    b = RealBackend("x", model="m", approved=True, budget=100)
    with pytest.raises(PaidCallRefused):
        b.complete("k", REQ_A)


@pytest.mark.usefixtures("drop_deliberate_refusals")
def test_BAK_113_paid_refused_not_backend_error():
    assert not issubclass(PaidCallRefused, BackendError)
    with pytest.raises(PaidCallRefused):
        try:
            RealBackend().complete("k", REQ_A)
        except BackendError:  # pragma: no cover
            pytest.fail("PaidCallRefused must not be caught as BackendError")


def test_BAK_114_no_paid_path_names():
    RealBackend()  # fails against skeleton: constructor not implemented
    for name in ("approve", "budget", "check_real_mode", "make_client", "make_backend"):
        assert not hasattr(backends, name), name


@pytest.mark.usefixtures("drop_deliberate_refusals")
def test_BAK_115_only_other_refusal(paid_gate):
    paid_gate.reset_counter()
    with pytest.raises(PaidCallRefused):
        RealBackend().complete("k", REQ_A)
    paths = [r.path for r in paid_gate.refused()]
    assert paths == ["other"]
    assert "socket" not in paths
