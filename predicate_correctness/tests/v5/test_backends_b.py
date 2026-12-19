"""backends slice b: BAK-42..68, BAK-116..127."""
from __future__ import annotations

import ast
import hashlib
import json
import os
import time
from pathlib import Path

import pytest

from v5.backends import (
    AnswerPending,
    BackendError,
    CannedDraftBackend,
    FakeBackend,
    FileBackend,
    StaleAnswer,
)

REQ_A = {"system": "S", "user": "U"}
REQ_B = {"system": "S", "user": "U2"}
REQ_STAGE1 = {"system": "S", "user": "U", "schema": {"type": "object"}}


def request_hash(req):  # B21 reference (local, so import-time works on the skeleton)
    return hashlib.sha256(json.dumps(
        req, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()


H_A = request_hash(REQ_A)
H_B = request_hash(REQ_B)
BAD_KEYS = ["", "a/b", "a b", "../x", "é", "a:b", "a\n", None, 5]


def write_answer(D, key, rh, text):
    D.mkdir(parents=True, exist_ok=True)
    (D / f"{key}.answer.json").write_text(
        json.dumps({"request_hash": rh, "text": text}), encoding="utf-8")


def write_raw_answer(D, key, raw):
    D.mkdir(parents=True, exist_ok=True)
    (D / f"{key}.answer.json").write_text(raw, encoding="utf-8")


def not_pending_or_stale(e):
    return not isinstance(e, (AnswerPending, StaleAnswer))


@pytest.fixture
def D(tmp_path):
    return tmp_path / "bk"


def _stale(D, **kw):
    write_answer(D, "k", H_A, "old")
    return FileBackend(D, **kw)


def test_BAK_42_stale_raises(D):
    fb = _stale(D)
    with pytest.raises(StaleAnswer) as ei:
        fb.complete("k", REQ_B)
    assert ei.value.key == "k"
    assert Path(ei.value.answer_path) == D / "k.answer.json"


def test_BAK_43_stale_rewrites_request(D):
    fb = _stale(D)
    with pytest.raises(StaleAnswer):
        fb.complete("k", REQ_B)
    data = json.loads((D / "k.request.json").read_text(encoding="utf-8"))
    assert data["request"] == REQ_B
    assert data["request_hash"] == H_B


def test_BAK_44_stale_no_write_requests(D):
    fb = _stale(D, write_requests=False)
    with pytest.raises(StaleAnswer):
        fb.complete("k", REQ_B)
    assert not (D / "k.request.json").exists()


def test_BAK_45_stale_never_returns_old_text(D):
    fb = _stale(D)
    result = None
    with pytest.raises(StaleAnswer):
        result = fb.complete("k", REQ_B)
    assert result is None


def test_BAK_46_stale_replaces_old_request_file(D):
    fb = _stale(D)
    D.mkdir(parents=True, exist_ok=True)
    (D / "k.request.json").write_text(
        json.dumps({"key": "k", "request_hash": H_A, "request": REQ_A}), encoding="utf-8")
    with pytest.raises(StaleAnswer):
        fb.complete("k", REQ_B)
    data = json.loads((D / "k.request.json").read_text(encoding="utf-8"))
    assert data["request"] == REQ_B
    assert data["request_hash"] == H_B


def test_BAK_47_stale_twice_mtime_unchanged(D):
    fb = _stale(D)
    with pytest.raises(StaleAnswer):
        fb.complete("k", REQ_B)
    p = D / "k.request.json"
    old = time.time() - 100
    os.utime(p, (old, old))
    m1 = p.stat().st_mtime_ns
    with pytest.raises(StaleAnswer):
        fb.complete("k", REQ_B)
    assert p.stat().st_mtime_ns == m1


def test_BAK_48_stale_answer_bytes_unchanged(D):
    fb = _stale(D)
    before = (D / "k.answer.json").read_bytes()
    with pytest.raises(StaleAnswer):
        fb.complete("k", REQ_B)
    assert (D / "k.answer.json").read_bytes() == before


def test_BAK_49_uppercase_hash_is_stale(D):
    write_answer(D, "k", H_A.upper(), "t")
    fb = FileBackend(D)
    with pytest.raises(StaleAnswer):
        fb.complete("k", REQ_A)


def test_BAK_50_stale_not_in_pending(D):
    fb = _stale(D)
    with pytest.raises(StaleAnswer):
        fb.complete("k", REQ_B)
    assert "k" not in fb.pending()


def _bad_answer(D, raw):
    write_raw_answer(D, "k", raw)
    fb = FileBackend(D)
    with pytest.raises(BackendError) as ei:
        fb.complete("k", REQ_A)
    assert not_pending_or_stale(ei.value)


def test_BAK_51_not_json(D):
    _bad_answer(D, "not json")


def test_BAK_52_no_hash(D):
    _bad_answer(D, json.dumps({"text": "x"}))


def test_BAK_53_no_text(D):
    _bad_answer(D, json.dumps({"request_hash": H_A}))


def test_BAK_54_text_int(D):
    _bad_answer(D, json.dumps({"request_hash": H_A, "text": 5}))


def test_BAK_55_text_null(D):
    _bad_answer(D, json.dumps({"request_hash": H_A, "text": None}))


def test_BAK_56_not_object(D):
    _bad_answer(D, json.dumps(["a"]))


def test_BAK_57_non_str_hash(D):
    write_raw_answer(D, "k", json.dumps({"request_hash": 7, "text": "x"}))
    fb = FileBackend(D)
    result = None
    with pytest.raises(BackendError):
        result = fb.complete("k", REQ_A)
    assert result != "x"


def test_BAK_58_empty_text_returned(D):
    write_answer(D, "k", H_A, "")
    assert FileBackend(D).complete("k", REQ_A) == ""


def test_BAK_59_truncated_json(D):
    _bad_answer(D, '{"request_hash": "zz", ')


@pytest.mark.parametrize("bad", BAD_KEYS, ids=[repr(k) for k in BAD_KEYS])
def test_BAK_60_filebackend_bad_key(D, bad):
    fb = FileBackend(D)
    with pytest.raises(BackendError) as ei:
        fb.complete(bad, REQ_A)
    assert not isinstance(ei.value, AnswerPending)
    assert list(D.iterdir()) == []


@pytest.mark.parametrize("bad", BAD_KEYS, ids=[repr(k) for k in BAD_KEYS])
def test_BAK_61_fake_bad_key(bad):
    with pytest.raises(BackendError):
        FakeBackend({"a": "x"}).complete(bad, REQ_A)


def test_BAK_62_canned_empty_key():
    with pytest.raises(BackendError):
        CannedDraftBackend({"a": "x"}).complete("", REQ_A)


def test_BAK_63_filebackend_unserialisable(D):
    fb = FileBackend(D)
    with pytest.raises(BackendError):
        fb.complete("k", {"x": object()})
    assert not (D / "k.request.json").exists()


def test_BAK_64_valid_keys(D):
    fb = FileBackend(D)
    for i, key in enumerate(["tag_library", "stage1_c0.1-a_b", "A9"]):
        write_answer(D, key, H_A, f"t{i}")
        assert fb.complete(key, REQ_A) == f"t{i}"


def test_BAK_65_path_escape(tmp_path):
    D = tmp_path / "bk"
    fb = FileBackend(D)
    with pytest.raises(BackendError):
        fb.complete("../escape", REQ_A)
    assert not (tmp_path / "escape.request.json").exists()
    assert not (tmp_path / "escape.answer.json").exists()
    assert list(D.iterdir()) == []


def test_BAK_66_fake_unserialisable():
    with pytest.raises(BackendError):
        FakeBackend({"k": "x"}).complete("k", {"x": object()})


def test_BAK_67_return_type_str(D):
    write_answer(D, "k", request_hash(REQ_STAGE1), "ok")
    r = FileBackend(D).complete("k", REQ_STAGE1)
    assert isinstance(r, str)


def test_BAK_68_any_valid_key(D):
    fb = FileBackend(D)
    for key in ["tag_library", "stage1_c1", "q_ab12"]:
        write_answer(D, key, H_A, "T-" + key)
        assert fb.complete(key, REQ_A) == "T-" + key


# ---- cross-cutting B22-B27 ----

def test_BAK_116_subclasses():
    assert issubclass(AnswerPending, BackendError)
    assert issubclass(StaleAnswer, BackendError)


def test_BAK_117_except_backenderror_catches_pending(D):
    fb = FileBackend(D)
    with pytest.raises(AnswerPending):
        try:
            fb.complete("k", REQ_A)
        except BackendError as e:
            assert isinstance(e, AnswerPending)
            raise


def test_BAK_118_except_order_stale(D):
    fb = _stale(D)
    branch = None
    try:
        fb.complete("k", REQ_B)
    except AnswerPending:
        branch = "pending"
    except BackendError as e:
        assert isinstance(e, StaleAnswer)
        branch = "backend"
    assert branch == "backend"


def test_BAK_119_distinct():
    assert not issubclass(AnswerPending, StaleAnswer)
    assert not issubclass(StaleAnswer, AnswerPending)


def test_BAK_120_complete_returns_str(D):
    write_answer(D, "k", H_A, "t")
    assert isinstance(FileBackend(D).complete("k", REQ_A), str)
    assert isinstance(FakeBackend({"k": "t"}).complete("k", REQ_A), str)
    assert isinstance(CannedDraftBackend({"k": "t"}).complete("k", REQ_A), str)


def test_BAK_121_positional_and_keyword():
    fb = FakeBackend({"k": "t"})
    assert fb.complete("k", REQ_A) == "t"
    assert fb.complete(key="k", request=REQ_A) == "t"


def test_BAK_122_no_vendor_imports():
    path = Path(__file__).resolve().parents[2] / "v5" / "backends.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    banned = {"openai", "anthropic", "litellm", "azure", "vendor"}
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.append(node.module)
    for n in names:
        assert n.split(".")[0] not in banned, n


def test_BAK_123_no_retry():
    calls = []

    def f(req):
        calls.append(req)
        return "x"

    fb = FakeBackend({"k": f})
    fb.complete("k", REQ_A)
    assert len(calls) == 1


def test_BAK_124_missing_answer_returns_at_once(D):
    fb = FileBackend(D)
    t0 = time.monotonic()
    with pytest.raises(AnswerPending):
        fb.complete("k", REQ_A)
    assert time.monotonic() - t0 < 1.0


def test_BAK_125_zero_paid_calls(D, paid_gate):
    paid_gate.reset_counter()
    write_answer(D, "hit", H_A, "t")
    write_answer(D, "stale", H_A, "old")
    fb = FileBackend(D)
    assert fb.complete("hit", REQ_A) == "t"
    with pytest.raises(AnswerPending):
        fb.complete("pend", REQ_A)
    with pytest.raises(StaleAnswer):
        fb.complete("stale", REQ_B)
    assert paid_gate.count() == 0


def test_BAK_126_stale_then_fixed(D):
    fb = _stale(D)
    with pytest.raises(StaleAnswer):
        fb.complete("k", REQ_B)
    write_answer(D, "k", H_B, "new")
    assert fb.complete("k", REQ_B) == "new"


def test_BAK_127_blank_then_answer(D):
    write_raw_answer(D, "k", "")
    fb = FileBackend(D)
    with pytest.raises(AnswerPending):
        fb.complete("k", REQ_A)
    write_answer(D, "k", H_A, "t")
    assert fb.complete("k", REQ_A) == "t"
    assert fb.pending() == ["k"]
