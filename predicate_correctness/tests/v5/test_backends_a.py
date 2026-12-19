"""backends, slice a: BAK-1..41 (request_hash, FileBackend construction, hit, pending)."""
from __future__ import annotations

import hashlib
import json

import pytest

from v5.backends import (
    AnswerPending,
    BackendError,
    FileBackend,
    StaleAnswer,
    request_hash,
)

REQ_A = {"system": "S", "user": "U"}
REQ_B = {"system": "S", "user": "U2"}
REQ_STAGE1 = {"system": "S", "user": "U", "schema": {"type": "object"}}
REQ_UNI = {"system": "säg «hej» 你好", "user": "naïve ✓"}


def H_A():
    return request_hash(REQ_A)


def H_B():
    return request_hash(REQ_B)


def write_answer(D, key, rh, text):
    D.mkdir(parents=True, exist_ok=True)
    p = D / f"{key}.answer.json"
    p.write_text(json.dumps({"request_hash": rh, "text": text}), encoding="utf-8")
    return p


def write_raw_answer(D, key, raw):
    D.mkdir(parents=True, exist_ok=True)
    p = D / f"{key}.answer.json"
    if isinstance(raw, bytes):
        p.write_bytes(raw)
    else:
        p.write_text(raw, encoding="utf-8")
    return p


def sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


@pytest.fixture
def D(tmp_path):
    return tmp_path / "bk"


def _pending(b, key="tag_library", req=REQ_A):
    with pytest.raises(AnswerPending) as ei:
        b.complete(key, req)
    return ei.value


# ---- request_hash ----

def test_BAK_1_hash_known():
    h = request_hash({"a": 1})
    assert h == hashlib.sha256(b'{"a":1}').hexdigest()
    assert len(h) == 64 and h == h.lower()


def test_BAK_2_key_order_independent():
    assert request_hash({"b": 2, "a": 1}) == request_hash({"a": 1, "b": 2})


def test_BAK_3_unicode_not_escaped():
    assert request_hash({"user": "你好é"}) == sha('{"user":"你好é"}')


def test_BAK_4_nested_sorted():
    assert request_hash({"x": {"b": [1, 2], "a": None}}) == sha('{"x":{"a":null,"b":[1,2]}}')


def test_BAK_5_different_requests():
    assert request_hash(REQ_A) != request_hash(REQ_B)


def test_BAK_6_list_order_matters():
    assert request_hash({"k": [1, 2]}) != request_hash({"k": [2, 1]})


def test_BAK_7_unserialisable_raises():
    with pytest.raises((TypeError, ValueError, BackendError)):
        request_hash({"x": object()})


def test_BAK_8_empty_dict():
    assert request_hash({}) == hashlib.sha256(b"{}").hexdigest()


# ---- construction ----

def test_BAK_9_creates_missing_dir(D):
    FileBackend(D)
    assert D.is_dir()


def test_BAK_10_existing_dir_untouched(D):
    D.mkdir()
    f = D / "keep.txt"
    f.write_text("hi")
    FileBackend(D)
    assert f.read_text() == "hi"
    assert [p.name for p in D.iterdir()] == ["keep.txt"]


def test_BAK_11_dir_is_file(tmp_path):
    f = tmp_path / "afile"
    f.write_text("x")
    with pytest.raises(BackendError):
        FileBackend(f)


def test_BAK_12_parents_missing(tmp_path):
    d = tmp_path / "a" / "b" / "c"
    FileBackend(d)
    assert d.is_dir()


def test_BAK_13_new_pending_empty(D):
    assert FileBackend(D).pending() == []


def test_BAK_14_no_network(D, paid_gate):
    paid_gate.reset_counter()
    b = FileBackend(D)
    with pytest.raises(AnswerPending):
        b.complete("tag_library", REQ_A)
    assert paid_gate.count() == 0


# ---- answer hit ----

def test_BAK_15_hit(D):
    write_answer(D, "tag_library", H_A(), '{"tags": {}}')
    assert FileBackend(D).complete("tag_library", REQ_A) == '{"tags": {}}'


def test_BAK_16_hit_stage1(D):
    write_answer(D, "tag_library", request_hash(REQ_STAGE1), "T")
    assert FileBackend(D).complete("tag_library", REQ_STAGE1) == "T"


def test_BAK_17_hit_unicode(D):
    write_answer(D, "k", request_hash(REQ_UNI), "héllo 你好\n")
    assert FileBackend(D).complete("k", REQ_UNI) == "héllo 你好\n"


def test_BAK_18_hit_twice(D):
    write_answer(D, "k", H_A(), "t")
    b = FileBackend(D)
    assert b.complete("k", REQ_A) == "t"
    assert b.complete("k", REQ_A) == "t"
    assert b.pending() == []


def test_BAK_19_order_independent_hit(D):
    req = {"user": "U", "system": "S"}
    write_answer(D, "k", H_A(), "t")
    assert FileBackend(D).complete("k", req) == "t"


def test_BAK_20_no_strip(D):
    write_answer(D, "k", H_A(), "  padded text  ")
    assert FileBackend(D).complete("k", REQ_A) == "  padded text  "


def test_BAK_21_two_keys(D):
    write_answer(D, "k1", H_A(), "one")
    write_answer(D, "k2", H_B(), "two")
    b = FileBackend(D)
    assert b.complete("k1", REQ_A) == "one"
    assert b.complete("k2", REQ_B) == "two"


def test_BAK_22_hit_write_requests(D):
    write_answer(D, "k", H_A(), "t")
    assert FileBackend(D, write_requests=True).complete("k", REQ_A) == "t"


def test_BAK_23_extra_field(D):
    D.mkdir()
    (D / "k.answer.json").write_text(
        json.dumps({"request_hash": H_A(), "text": "t", "note": "x"}), encoding="utf-8")
    assert FileBackend(D).complete("k", REQ_A) == "t"


# ---- pending ----

def test_BAK_24_pending_error(D):
    e = _pending(FileBackend(D))
    assert e.key == "tag_library"
    assert e.request_path == D / "tag_library.request.json"


def test_BAK_25_request_file_content(D):
    _pending(FileBackend(D))
    data = json.loads((D / "tag_library.request.json").read_text(encoding="utf-8"))
    assert data == {"key": "tag_library", "request_hash": H_A(), "request": REQ_A}


def test_BAK_26_request_file_format(D):
    _pending(FileBackend(D))
    text = (D / "tag_library.request.json").read_bytes().decode("utf-8")
    assert text.startswith('{\n  "key": "tag_library",')
    assert list(json.loads(text).keys()) == ["key", "request_hash", "request"]


def test_BAK_27_request_file_unicode(D):
    _pending(FileBackend(D), "k", REQ_UNI)
    data = json.loads((D / "k.request.json").read_bytes().decode("utf-8"))
    assert data["request"] == REQ_UNI
    assert data["request_hash"] == request_hash(REQ_UNI)


def test_BAK_28_pending_once(D):
    b = FileBackend(D)
    _pending(b)
    _pending(b)
    assert b.pending() == ["tag_library"]


def test_BAK_29_pending_order(D):
    b = FileBackend(D)
    _pending(b, "a")
    _pending(b, "b")
    assert b.pending() == ["a", "b"]


def test_BAK_30_pending_stays_after_hit(D):
    b = FileBackend(D)
    _pending(b, "a")
    write_answer(D, "a", H_A(), "txt")
    assert b.complete("a", REQ_A) == "txt"
    assert b.pending() == ["a"]


def test_BAK_31_no_write_requests(D):
    b = FileBackend(D, write_requests=False)
    _pending(b, "k")
    assert list(D.glob("*.request.json")) == []
    assert b.pending() == ["k"]


def test_BAK_33_no_rewrite_mtime(D):
    b = FileBackend(D)
    _pending(b)
    p = D / "tag_library.request.json"
    m = p.stat().st_mtime_ns
    _pending(b)
    assert p.stat().st_mtime_ns == m


def test_BAK_34_request_changed_rewritten(D):
    b = FileBackend(D)
    _pending(b)
    with pytest.raises(AnswerPending):
        b.complete("tag_library", REQ_B)
    data = json.loads((D / "tag_library.request.json").read_text(encoding="utf-8"))
    assert data["request"] == REQ_B
    assert data["request_hash"] == H_B()


def test_BAK_35_no_leftovers(D):
    _pending(FileBackend(D))
    assert sorted(p.name for p in D.iterdir()) == ["tag_library.request.json"]


def test_BAK_36_existing_compact_request_file(D):
    D.mkdir()
    content = {"key": "tag_library", "request_hash": H_A(), "request": REQ_A}
    p = D / "tag_library.request.json"
    p.write_text(json.dumps(content), encoding="utf-8")
    _pending(FileBackend(D))
    assert json.loads(p.read_text(encoding="utf-8")) == content


def test_BAK_37_never_writes_answers(D):
    D.mkdir()
    pb = write_answer(D, "b", H_A(), "old")
    pc = write_raw_answer(D, "c", "")
    before = {pb.name: pb.read_bytes(), pc.name: pc.read_bytes()}
    be = FileBackend(D)
    with pytest.raises(AnswerPending):
        be.complete("a", REQ_A)
    with pytest.raises(StaleAnswer):
        be.complete("b", REQ_B)
    with pytest.raises(AnswerPending):
        be.complete("c", REQ_A)
    answers = {p.name: p.read_bytes() for p in D.glob("*.answer.json")}
    assert answers == before
    assert set(answers) == {"b.answer.json", "c.answer.json"}


def test_BAK_38_empty_answer_pending(D):
    write_raw_answer(D, "k", "")
    b = FileBackend(D)
    e = _pending(b, "k")
    assert not type(e) is BackendError
    assert (D / "k.request.json").exists()
    assert b.pending() == ["k"]


def test_BAK_39_whitespace_answer_pending(D):
    write_raw_answer(D, "k", "   \n\t ")
    _pending(FileBackend(D), "k")
    assert (D / "k.request.json").exists()


def test_BAK_40_empty_answer_no_write_requests(D):
    write_raw_answer(D, "k", "")
    _pending(FileBackend(D, write_requests=False), "k")
    assert list(D.glob("*.request.json")) == []


def test_BAK_41_empty_answer_pending_listed_once(D):
    write_raw_answer(D, "k", "")
    b = FileBackend(D)
    _pending(b, "k")
    assert b.pending().count("k") == 1
