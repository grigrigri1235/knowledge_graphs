"""Stage 1 cases S1-80..S1-132 (request and system prompt)."""
import copy
import json
import re

import pytest

from v5 import draft, formula, ontology
from v5.ontology import names
from v5.splitter import Chunk, Sentence
from v5.stage1 import prompt
from v5.stage1.prompt import PROMPT_VERSION, build_request, system_prompt

O_BASE = {"schema_version": 1, "domain": "library", "about": None,
 "types": [{"name": "loan", "id_field": "loan_id",
            "fields": [{"path": "loan_id", "value_type": "string"},
                       {"path": "renewals", "value_type": "number"}],
            "foreign_keys": {}}],
 "subtypes": [],
 "tools": [
   {"name": "respond", "writes": False, "kind": "respond",
    "args": [{"path": "text", "value_type": "string", "owner": False}]},
   {"name": "renew_loan", "writes": True, "kind": "write",
    "args": [{"path": "loan_id", "value_type": "string", "refers_to": "loan", "owner": False}],
    "effect": "update", "target_type": "loan", "target_arg": "loan_id", "target_source": "foreign_key"}],
 "items": [{"name": "loan__renewals", "kind": "db_field", "provenance": "layer0",
            "sentences": [], "derived_from": [], "type": "loan", "path": "renewals"}]}

ITEM_ID = {"name": "loan__loan_id", "kind": "db_field", "provenance": "layer0",
           "sentences": [], "derived_from": [], "type": "loan", "path": "loan_id"}


def C(i, sents, title=""):
    return Chunk(index=i - 1, title=title, sentences=tuple(Sentence(s, t) for s, t in sents))


CH1 = C(1, [("S1", "A loan may be renewed at most twice.")], title="Renewals")
CH1B = C(1, [("S1", "A loan may be renewed at most three times.")], title="Renewals")


def mk(d=None):
    return ontology.from_dict(copy.deepcopy(d or O_BASE))


def rules_c1():
    return [draft.Rule(id="C1.r1", chunk="C1", action="renew_loan", condition="TRUE",
                       sentences=["S1"], description="d", exception_of=None,
                       exception_subtype=None)]


def sysp():
    return build_request(mk(), CH1, [])["system"]


def has_word(text, w):
    return re.search(r"(?<![A-Za-z0-9_])" + re.escape(w) + r"(?![A-Za-z0-9_])", text) is not None


def test_S1_80_request_shape():
    req = build_request(mk(), CH1, [])
    assert set(req) == {"system", "user", "schema"}
    assert isinstance(req["system"], str) and isinstance(req["user"], str)


def test_S1_81_schema():
    assert build_request(mk(), CH1, [])["schema"] == draft.schema()


def test_S1_82_twice_equal():
    o = mk()
    a, b = build_request(o, CH1, []), build_request(o, CH1, [])
    assert a == b
    assert json.dumps(a, sort_keys=False) == json.dumps(b, sort_keys=False)


def test_S1_83_pure_function():
    assert build_request(mk(), CH1, []) == build_request(mk(), CH1, [])


def test_S1_84_item_order_in_user():
    d1 = copy.deepcopy(O_BASE)
    d1["items"] = d1["items"] + [dict(ITEM_ID)]
    d2 = copy.deepcopy(O_BASE)
    d2["items"] = [dict(ITEM_ID)] + d2["items"]
    u1 = build_request(mk(d1), CH1, [])["user"]
    u2 = build_request(mk(d2), CH1, [])["user"]
    assert u1 != u2
    assert u1.index("loan__renewals") < u1.index("loan__loan_id")
    assert u2.index("loan__loan_id") < u2.index("loan__renewals")


def test_S1_85_prompt_version_change(monkeypatch):
    before = build_request(mk(), CH1, [])["system"]
    monkeypatch.setattr(prompt, "PROMPT_VERSION", "zz")
    after = build_request(mk(), CH1, [])["system"]
    assert after != before
    assert "zz" in after.splitlines()[0]


def test_S1_86_chunk_change():
    o = mk()
    a, b = build_request(o, CH1, []), build_request(o, CH1B, [])
    assert a["user"] != b["user"]
    assert a["system"] == b["system"]


def test_S1_87_rules_change():
    o = mk()
    a, b = build_request(o, CH1, []), build_request(o, CH1, rules_c1())
    assert a["user"] != b["user"]
    assert a["system"] == b["system"]


def test_S1_88_system_prompt_deterministic():
    o = mk()
    assert system_prompt(o) == system_prompt(o)
    d = copy.deepcopy(O_BASE)
    d["items"] = d["items"] + [dict(ITEM_ID)]
    o2 = mk(d)
    # Only the language section may depend on O: calling twice stays equal.
    assert system_prompt(o2) == system_prompt(o2)


def test_S1_89_version_first_line():
    first = sysp().splitlines()[0]
    assert isinstance(PROMPT_VERSION, str) and PROMPT_VERSION
    assert PROMPT_VERSION in first


def test_S1_90_marker_first_line():
    assert "PROMPT_VERSION" in sysp().splitlines()[0]


def _json_objects(text):
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", text):
        try:
            obj, _ = dec.raw_decode(text, m.start())
        except ValueError:
            continue
        yield obj


def test_S1_91_no_example_draft():
    sys_ = sysp()
    # Force the check to run the real builder before scanning.
    for obj in _json_objects(sys_):
        if isinstance(obj, dict) and isinstance(obj.get("rules"), list):
            assert obj["rules"] == []


def test_S1_92_no_rules_list_literal():
    assert '"rules": [{' not in sysp()


def test_S1_100_task_block():
    assert "O so far" in sysp()


def test_S1_101_version_in_system():
    assert PROMPT_VERSION in sysp()


def test_S1_102_draft_keys():
    s = sysp()
    for k in ("no_rule_reason", "code_items", "question_items", "subtypes", "helper_items"):
        assert k in s


def test_S1_103_chunk_id_mentioned():
    assert "chunk_id" in sysp()


def test_S1_104_rules_and_null():
    s = sysp()
    assert "rules" in s and "null" in s


def test_S1_105_one_policy_constraint():
    assert "one policy constraint" in sysp()


def test_S1_106_exception_fields():
    s = sysp()
    assert "exception_of" in s and "exception_subtype" in s


def test_S1_107_condition_words():
    s = sysp()
    for t in ("respond", "TRUE", "FALSE", "NOT", "AND", "OR"):
        assert t in s


def test_S1_108_reserved_names():
    s = sysp()
    missing = [w for w in names.RESERVED if not has_word(s, w)]
    assert missing == []


def test_S1_111_language_section_included():
    s = sysp()
    assert formula.language_section() in s


def test_S1_112_markers_once():
    s = sysp()
    assert s.count(formula.BEGIN_MARK) == 1
    assert s.count(formula.END_MARK) == 1
    assert s.index(formula.BEGIN_MARK) < s.index(formula.END_MARK)


def test_S1_113_no_extra_line_in_markers():
    s = sysp()
    b = s.index(formula.BEGIN_MARK)
    e = s.index(formula.END_MARK) + len(formula.END_MARK)
    section_lines = set(formula.language_section().splitlines())
    extra = [ln for ln in s[b:e].splitlines() if ln not in section_lines]
    assert extra == []


def test_S1_114_language_tokens():
    s = sysp()
    for t in ("x['k']", ".get", "is None", "argument element"):
        assert t in s


def test_S1_116_semantics_tokens():
    s = sysp()
    for t in ("compares letters", "counts 1", "date(x) == today", "midnight"):
        assert t in s


def test_S1_117_no_lists_exactly():
    assert "lists exactly" not in sysp()


def test_S1_118_no_bool_not_number():
    assert "A bool is not a number" not in sysp()


def test_S1_119_derived_from():
    assert "derived_from" in sysp()


def test_S1_120_args_and_not_merely_discouraged():
    pat = "args and args['k'] > 5"
    s = sysp()
    bad = [ln for ln in s.splitlines() if pat in ln and "blocks" not in ln]
    assert bad == []


def test_S1_121_events_tokens():
    s = sysp()
    for t in ("log_event", "events(", "args['k']"):
        assert t in s


def test_S1_122_helper_tokens():
    s = sysp()
    for t in ("helper", "do not change", "True or False", "do not catch"):
        assert t in s


def test_S1_123_question_tokens():
    s = sysp()
    assert '"yes" allows' in s
    assert "Never write `NOT`" in s


def test_S1_124_second_skip_ask():
    s = sysp()
    for t in ("second", "skip", "ask"):
        assert t in s


def test_S1_125_question_style_copied():
    s = sysp()
    for t in ("in any words", "Silence is not agreement", "Second wording"):
        assert t in s


def test_S1_126_no_bracket_pointers():
    s = sysp()
    assert "[docs " not in s and "[code " not in s


def test_S1_127_one_worked_question():
    assert sysp().count("patient_agreed_new_time") == 1


def test_S1_128_summary_tokens():
    s = sysp()
    for t in ("NOT on a question", "wrong key", "events()"):
        assert t in s


def test_S1_129_hole_summary():
    s = sysp()
    for t in (".get", "sum", "today"):
        assert t in s


def test_S1_130_block_order():
    s = sysp()
    toks = ["O so far", "no_rule_reason", "one policy constraint", formula.BEGIN_MARK,
            "argument element", "compares letters", "events(", "do not catch",
            '"yes" allows', "NOT on a question"]
    pos = 0
    for t in toks:
        i = s.find(t, pos)
        assert i >= 0, t
        pos = i


def test_S1_131_blocks_serialized():
    s = sysp()
    assert s.count("\n## ") >= 10
    lines = s.split("\n")
    for n, ln in enumerate(lines):
        if ln.startswith("## ") and n > 0:
            assert lines[n - 1] == ""


def test_S1_132_new_names_rule():
    s = sysp()
    assert "lower case" in s and "tool name" in s
