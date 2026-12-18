"""The tiny-question answers seam: `where` and the conversation id on every answer (thread local), the run's answers
store (ConversationStore, AskLog) and make_answers_hook. tracker.questions is imported lazily (tests stub it)."""
from __future__ import annotations

import collections
import importlib
import os
import threading
from typing import Any, Callable, Dict, List, Optional

from tracker.runner.common import (
    QUESTIONS_FILES, QUESTION_EFFORT, QUESTION_MODEL, QUESTIONS_MODULE, RunRefused, utc_stamp)
from tracker.runner.meters import TinyMeter
from tracker.runner.run_files import write_line


def questions_module() -> Any:
    """tracker/questions/questions.py (Questions, RealBackend, load_questions; v3's stores, FakeBackend and
    exceptions reused). A test may put a stand-in into sys.modules first."""
    return importlib.import_module(QUESTIONS_MODULE)


# ---- `where` and the conversation id on every tiny answer (code_change_map.md section 0.2 item 7; lesson L3.10)
_CONV = threading.local()


def conversation_id(run_id: str, arm: str, domain: str, task: int, trial: int, attempt: int) -> str:
    return f"{run_id}:{arm}:{domain}:{task}:{trial}:a{attempt}"


def unit_where(run_id: str, step: str, domain: str, task: int, trial: int, arm: str, attempt: int) -> dict:
    """The `where` of one unit: {run_id, step, domain, task, trial, arm, check} (check None until a check runs), plus
    the unit attempt and the conversation id."""
    return {"run_id": run_id, "step": step, "domain": domain, "task": task, "trial": trial, "arm": arm,
            "check": None, "attempt": attempt,
            "conversation_id": conversation_id(run_id, arm, domain, task, trial, attempt)}


def set_conversation(where: Optional[dict], answers: Any = None) -> None:
    """The unit the calling thread runs now (run_unit sets it before the episode, clears it after); also the hook's
    per-thread `where`."""
    _CONV.where = dict(where) if where else None
    if answers is not None:
        try:
            answers.where = dict(where) if where else None
        except AttributeError:
            pass


def set_check(index: Any, answers: Any = None) -> dict:
    """The `where` of the check in progress (the unit's where with check = index); set on the hook too."""
    w = dict(getattr(_CONV, "where", None) or {}, check=index)
    _CONV.where = w
    if answers is not None:
        try:
            answers.where = dict(w)
        except AttributeError:
            pass
    return w


def current_where() -> Optional[dict]:
    return getattr(_CONV, "where", None)


def current_conversation() -> Optional[str]:
    return (current_where() or {}).get("conversation_id")


class ConversationStore:
    """Wraps an answers store (questions.JsonlStore / MemoryStore): every new answer record is saved with the
    conversation id and the `where` of the thread that asked it ("conversation_id"; "where" = {run_id, step, domain,
    task, trial, arm, check, attempt, conversation_id}, unless Questions already put a "where" in the record; its
    own "where_first" is kept as it is). Reads are the inner store's."""

    def __init__(self, inner: Any):
        self.inner = inner
        self.path = getattr(inner, "path", None)
        self.writable = getattr(inner, "writable", True)

    def get(self, key: str) -> Optional[dict]:
        return self.inner.get(key)

    def put(self, key: str, rec: dict) -> None:
        out = dict(rec, conversation_id=current_conversation())
        if not isinstance(out.get("where"), dict):
            out["where"] = current_where()
        self.inner.put(key, out)

    def __len__(self) -> int:
        return len(self.inner)

    def keys(self) -> List[str]:
        return self.inner.keys()

    def store_of(self, key: str) -> Optional[str]:
        """The store label of a key: "v4" when stored, else None."""
        return "v4" if self.inner.get(key) is not None else None


class AskLog:
    """questions.Questions.on_ask: one line per ask (a new call or an answer read from the store), with the asking
    thread's `where`, so a reused answer is tied to every conversation that used it. Used only when Questions does
    not write its own ask log (no ask_log keyword). path None: count only."""

    def __init__(self, path: Optional[str]):
        self.path = path
        self.n = collections.Counter()

    def on_ask(self, key: str, qid: str, fact: Optional[str], part: Optional[str], cached: bool) -> None:
        self.n["cached" if cached else "asked"] += 1
        if self.path is not None:
            write_line(self.path, {"where": current_where(), "conversation_id": current_conversation(), "key": key,
                                   "qid": qid, "fact": fact, "part": part, "cached": bool(cached),
                                   "time": utc_stamp()})


def make_answers_hook(sandbox: bool, store_path: Optional[str], approval: str, max_usd: float, max_calls: int,
                      log: Callable[[str], None], fake_policy: Any = "yes", asks_path: Optional[str] = None,
                      memory: bool = False, qmod: Any = None, approval_flag: bool = False, doc: Optional[dict] = None):
    """(Questions hook, TinyMeter). tracker/questions/questions.py: the doc load_questions(); sandbox:
    FakeBackend (the module's FakeBackend); real: RealBackend (the user's approval words, a dollar budget = the
    step's hard limit, a call budget, and approval_flag: True only on the real-run path, after the approval words
    passed; RealBackend refuses without it). The store is fresh, inside the run folder (memory=True: in memory, the dry run); each
    new record gets its conversation id and `where` (ConversationStore). The ask log: Questions's own
    (ask_log=asks_path) when it takes that keyword, else AskLog through on_ask."""
    Qmod = qmod if qmod is not None else questions_module()
    if doc is None:                                            # v4 default; the v5 path passes its own doc (R3-12)
        doc = Qmod.load_questions()
    from tracker.questions import questions as Q3
    if store_path is not None:
        banned = {os.path.abspath(Q3.ANSWERS_PATH)} | {os.path.abspath(p) for p in QUESTIONS_FILES}
        banned |= {os.path.abspath(p) for p in (getattr(Qmod, "ANSWERS_PATH", None),) if p}
        if any(os.path.abspath(store_path) == b for b in banned):
            raise RunRefused("the tiny-question answers of a v4 run never go to a project answers file "
                             "(v3's questions_answers.jsonl or the v4 dev / cases files)")
    if (doc["model"], doc["effort"]) != (QUESTION_MODEL, QUESTION_EFFORT):
        raise RunRefused(f"tiny questions: {doc['model']} / {doc['effort']} != {QUESTION_MODEL} / {QUESTION_EFFORT}")
    fake = Qmod.FakeBackend
    if sandbox:
        if approval_flag:
            raise RunRefused("approval_flag is for a real run only, never a sandbox or a dry run")
        backend = fake(fake_policy)
    else:
        backend = Qmod.RealBackend(approval, max_usd, max_calls, doc=doc, log=log, approval_flag=bool(approval_flag))
    meter = TinyMeter(backend)
    inner = (getattr(Qmod, "MemoryStore", Q3.MemoryStore)() if memory or store_path is None
             else getattr(Qmod, "JsonlStore", Q3.JsonlStore)(store_path))
    kw: Dict[str, Any] = {"doc": doc, "keep_log": False}
    if not memory:
        kw["ask_log"] = asks_path                              # Questions's own ask log
    hook = Qmod.Questions(backend, ConversationStore(inner), **kw)
    if memory:
        hook.on_ask = AskLog(None).on_ask
    return hook, meter


class V5QuestionRefused(KeyError):
    """A v5 hook was asked a question that is not in its v5 questions doc (fail closed: the fact takes its blocking
    value)."""


def _v5_questions_class(Qmod: Any) -> Any:
    class V5Questions(Qmod.Questions):
        """Questions that refuses any question outside its own doc, before any store read or backend call."""
        v5_doc = True

        def ask(self, qid: str, inputs: Dict[str, Any], **kw: Any) -> dict:
            if qid not in (self.doc.get("questions") or {}):
                raise V5QuestionRefused(f"question {qid!r} is not in the v5 questions doc")
            return super().ask(qid, inputs, **kw)
    return V5Questions


def make_v5_answers(hook: Any, domain: str, data_dir: Optional[str] = None, qmod: Any = None) -> Any:
    """The v5 answers hook of one domain: Questions(backend, doc=<data/v5/<domain>/questions.json>), on the v4 hook's
    backend (already metered), store, ask log and on_ask, so the budget and the run's records are shared. The shared
    backend is never changed (Questions passes the v5 doc to every backend call); the v5 doc must carry the model,
    effort and price of the run's backend, else the run is refused. The hook refuses a question outside the v5 doc."""
    import json
    from tracker.guard import arms
    Qmod = qmod if qmod is not None else questions_module()
    with open(arms.v5_files(domain, data_dir)["questions"], encoding="utf-8") as f:
        doc = json.load(f)
    bdoc = getattr(hook.backend, "doc", None)
    ref = bdoc if isinstance(bdoc, dict) and "model" in bdoc else hook.doc
    for k in ("model", "effort", "price"):
        if doc.get(k) != ref.get(k):
            raise RunRefused(f"v5 questions ({domain}): {k} {doc.get(k)!r} != the run's {ref.get(k)!r}")
    kw: Dict[str, Any] = {"doc": doc, "keep_log": False}
    if getattr(hook, "ask_log_path", None):
        kw["ask_log"] = hook.ask_log_path
    out = _v5_questions_class(Qmod)(hook.backend, hook.store, **kw)
    out.on_ask = hook.on_ask
    return out
