"""F6a: make_v5_answers / make_answers_hook(doc=) review fixes (R3-4, R3-5, R3-12). No LLM call, no network."""
from __future__ import annotations

import copy
import json
import os
import tempfile
import unittest

from tracker.runner import answers as A
from tracker.runner.common import RunRefused


def v4_hook():
    hook, _ = A.make_answers_hook(True, None, "", 1.0, 10, lambda s: None, memory=True)
    return hook


def write_v5(doc, name="x"):
    d = tempfile.mkdtemp()
    with open(os.path.join(d, "questions.json"), "w") as f:
        json.dump(doc, f)
    return d


class V5Answers(unittest.TestCase):
    def test_shared_backend_is_not_changed(self):          # R3-4
        hook = v4_hook()
        before = getattr(hook.backend, "doc", "unset")
        doc = copy.deepcopy(hook.doc)
        d = write_v5(doc)
        out = A.make_v5_answers(hook, "x", d)
        self.assertIs(getattr(hook.backend, "doc", "unset"), before)
        self.assertIs(out.backend, hook.backend)

    def test_v5_doc_with_other_model_is_refused(self):     # R3-4
        hook = v4_hook()
        hook.backend.doc = hook.doc                          # as a real backend carries one
        doc = copy.deepcopy(hook.doc)
        doc["model"] = "another-model"
        with self.assertRaises(RunRefused):
            A.make_v5_answers(hook, "x", write_v5(doc))

    def test_v5_hook_carries_the_v5_doc_flag(self):         # R3-5 / R3-12: arms.build_v5_tracker checks this
        base = v4_hook()
        self.assertFalse(getattr(base, "v5_doc", False))
        d = write_v5(dict(base.doc))
        self.assertIs(A.make_v5_answers(base, "x", d).v5_doc, True)

    def test_unknown_question_is_refused(self):            # R3-5
        hook = v4_hook()
        doc = copy.deepcopy(hook.doc)
        keep = sorted(doc["questions"])[0]
        doc["questions"] = {keep: doc["questions"][keep]}
        out = A.make_v5_answers(hook, "x", write_v5(doc))
        other = [q for q in hook.doc["questions"] if q != keep][0]
        with self.assertRaises(KeyError):
            out.ask(other, {})
        self.assertEqual(out.stats.calls_total() if hasattr(out.stats, "calls_total") else 0, 0)

    def test_hook_builds_from_given_doc_not_v4_file(self):  # R3-12
        from tracker.questions import questions as Q
        doc = copy.deepcopy(Q.load_questions())
        doc["_about"] = "v5 marker"
        orig = Q.load_questions
        Q.load_questions = lambda *a, **k: (_ for _ in ()).throw(AssertionError("v4 file read"))
        try:
            hook, _ = A.make_answers_hook(True, None, "", 1.0, 10, lambda s: None, memory=True, doc=doc,
                                          qmod=Q)
        finally:
            Q.load_questions = orig
        self.assertEqual(hook.doc["_about"], "v5 marker")

    def test_given_doc_model_is_still_checked(self):        # R3-12
        from tracker.questions import questions as Q
        doc = copy.deepcopy(Q.load_questions())
        doc["model"] = "x"
        with self.assertRaises(RunRefused):
            A.make_answers_hook(True, None, "", 1.0, 10, lambda s: None, memory=True, doc=doc)


if __name__ == "__main__":
    unittest.main()
