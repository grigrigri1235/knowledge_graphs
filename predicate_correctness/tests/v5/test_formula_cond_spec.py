"""formula slice cond_spec: FORMULA-85..112 (language section), 350-405, 419-420 (conditions)."""
from __future__ import annotations

import dataclasses

import pytest

import v5.formula.check as chk
from g2_fakes import SC, make_env
from v5.formula import (
    BEGIN_MARK, END_MARK, FUNCTIONS, PROMPT_CLAIMS, REFUSED_FORMS, REFUSED_OPERATORS,
    RUNTIME_CLAIMS, VALUES, And, Atom, Const, Env, FormulaSyntaxError, Not, Or, atoms,
    blocking_direction, check_expr, eval_condition, evaluate, language_section,
    parse_condition, polarity, rename_negated,
)

BLOCK_KINDS = {
    "none_compare", "none_in", "bad_operand", "zero_division", "overflow", "non_finite",
    "complex_result", "not_bool", "missing_record", "missing_field", "bad_index",
    "bad_argument", "empty_sequence", "helper_none_arg", "type_error", "non_plain_result",
    "unbound_name", "read_unknown", "refused", "unsupported", "internal",
}


def _sec():
    return language_section()


# ---------------- 1g. language section (FORMULA-85..112) ----------------

def test_FORMULA_85_marks():
    s = _sec()
    lines = s.splitlines()
    assert s.strip()
    assert lines[0] == BEGIN_MARK and lines[-1] == END_MARK
    assert BEGIN_MARK != END_MARK
    assert isinstance(BEGIN_MARK, str) and isinstance(END_MARK, str)


def test_FORMULA_86_every_function_with_note():
    s = _sec()
    assert FUNCTIONS
    for name, spec in FUNCTIONS.items():
        lines = [ln for ln in s.splitlines() if name in ln and spec.note in ln]
        assert len(lines) >= 1, name


def test_FORMULA_87_new_function_appears(monkeypatch):
    before = _sec()
    assert "zz_fn" not in before and "zz note text" not in before
    monkeypatch.setitem(chk.FUNCTIONS, "zz_fn", chk.FunctionSpec(1, 1, (), "zz note text"))
    after = language_section()
    assert any("zz_fn" in ln and "zz note text" in ln for ln in after.splitlines())


def test_FORMULA_88_changed_note(monkeypatch):
    before = _sec()
    old = chk.FUNCTIONS["len"].note
    monkeypatch.setitem(chk.FUNCTIONS, "len", chk.FUNCTIONS["len"]._replace(note="zz changed note"))
    after = language_section()
    assert "zz changed note" in after
    assert old not in after
    assert before != after


def test_FORMULA_89_not_allowed_line():
    s = _sec()
    assert any(all(op in ln for op in REFUSED_OPERATORS) for ln in s.splitlines())


def test_FORMULA_90_refused_labels():
    s = _sec()
    assert REFUSED_FORMS
    for label in REFUSED_FORMS:
        assert label in s


def test_FORMULA_91_values():
    s = _sec()
    for v in VALUES:
        assert v in s


def test_FORMULA_92_prompt_claims_check():
    _sec()
    assert PROMPT_CLAIMS
    for claim, expr, kind in PROMPT_CLAIMS:
        kinds = [p.kind for p in check_expr(expr, SC)]
        if kind is None:
            assert kinds == [], (claim, expr)
        else:
            assert kind in kinds, (claim, expr)


def test_FORMULA_93_claims_in_section():
    s = _sec()
    assert PROMPT_CLAIMS
    for claim, _e, _k in PROMPT_CLAIMS:
        assert claim in s, claim


def test_FORMULA_94_loop_variable_claim_row():
    _sec()
    rows = [r for r in PROMPT_CLAIMS if "loop variable" in r[0].lower()]
    assert rows
    assert any(r[2] == "refused_form" for r in rows)


def test_FORMULA_95_no_bool_not_a_number():
    assert "A bool is not a number" not in _sec()


def test_FORMULA_96_field_access_text():
    s = _sec()
    for t in ("x['k']", ".get", "exists", "is None", "absen"):
        assert t in s, t


def test_FORMULA_97_letter_by_letter():
    assert "'1000' <= '90'" in _sec()


def test_FORMULA_98_sum_and_bool_refusers():
    s = _sec()
    for t in ("sum", "min", "max", "abs", "round"):
        assert t in s


def test_FORMULA_99_date_today():
    s = _sec()
    assert "date(x) == today" in s and "midnight" in s


def test_FORMULA_100_get_absent():
    assert "x.get('k') != 'v'" in _sec()


def test_FORMULA_101_blocking_statements():
    s = _sec()
    for t in ("NaN", "infinite", "any", "all", "block"):
        assert t in s, t


def test_FORMULA_102_missing_record():
    assert "missing record" in _sec().lower()


def test_FORMULA_103_power_limit():
    s = _sec()
    assert "**" in s and "limit" in s


def test_FORMULA_104_loop_variable_rule():
    assert "loop variable" in _sec().lower()


def test_FORMULA_105_helper_events_db_rules():
    s = _sec()
    for t in ("helper", "tool=", "ok=", "db("):
        assert t in s, t


def test_FORMULA_106_samples_once():
    s = _sec()
    assert s.count("'1000' <= '90'") == 1
    assert s.count("date(x) == today") == 1
    assert s.count("x.get('k') != 'v'") == 1


def test_FORMULA_107_discouraged_example_dropped():
    assert "args and args['k'] > 5" not in _sec()


def test_FORMULA_108_runtime_claims_shape():
    _sec()
    assert RUNTIME_CLAIMS
    for row in RUNTIME_CLAIMS:
        assert len(row) == 4
        claim, expr, env, expected = row
        assert isinstance(claim, str) and isinstance(expr, str)
        assert isinstance(env, Env)
        assert isinstance(expected, bool) or (isinstance(expected, str) and expected in BLOCK_KINDS)


def test_FORMULA_109_runtime_claims_evaluate():
    _sec()
    assert RUNTIME_CLAIMS
    for claim, expr, env, expected in RUNTIME_CLAIMS:
        r = evaluate(expr, env)
        if isinstance(expected, bool):
            assert (r.value, r.blocked, r.kind) == (expected, False, None), claim
        else:
            assert (r.value, r.blocked, r.kind) == (None, True, expected), claim


def test_FORMULA_110_runtime_claims_topics():
    _sec()
    rows = list(RUNTIME_CLAIMS)
    assert rows
    for kind in ("missing_record", "non_finite", "not_bool", "zero_division", "helper_none_arg"):
        assert any(r[3] == kind for r in rows), kind
    assert any("'1000' <= '90'" in r[1] and r[3] is True for r in rows)
    assert any("sum(" in r[1] and r[3] is True for r in rows)
    assert any("today" in r[1] and "date(" in r[1] and r[3] is False for r in rows)


def test_FORMULA_111_args_and_rows():
    _sec()
    expr = "args and args['k'] > 5"
    rows = [r for r in RUNTIME_CLAIMS if r[1] == expr]
    assert any(r[2].args == {} and r[3] == "not_bool" for r in rows)
    assert any(r[2].args == {"other": 1} and r[3] == "not_bool" for r in rows)
    for args in ({}, {"other": 1}):
        r = evaluate(expr, make_env(args=args))
        assert (r.value, r.blocked, r.kind) == (None, True, "not_bool")


def test_FORMULA_112_limits_unchanged():
    r = evaluate("'1000' <= '90'", make_env())
    assert (r.value, r.blocked) == (True, False)
    r = evaluate("date('2025-01-02') == today", make_env())
    assert (r.value, r.blocked) == (False, False)
    r = evaluate("sum([True, True, False]) == 2", make_env())
    assert (r.value, r.blocked) == (True, False)


# ---------------- 3d. condition grammar (FORMULA-350..405, 419, 420) ----------------

A, B, C = Atom("a"), Atom("b"), Atom("c")


def _kind(text):
    with pytest.raises(FormulaSyntaxError) as ei:
        parse_condition(text)
    return ei.value.kind


@pytest.mark.parametrize("pid,text,tree", [
    ("350", "a", A),
    ("351t", "TRUE", Const(True)),
    ("351f", "FALSE", Const(False)),
    ("352", "NOT a", Not(A)),
    ("353", "NOT NOT a", Not(Not(A))),
    ("354", "a AND b", And((A, B))),
    ("355", "a OR b", Or((A, B))),
    ("356", "a OR b AND c", Or((A, And((B, C))))),
    ("357", "a AND b OR c", Or((And((A, B)), C))),
    ("358", "NOT a AND b", And((Not(A), B))),
    ("359", "a AND b AND c", And((A, B, C))),
    ("360", "a OR b OR c", Or((A, B, C))),
    ("361a", "(a OR b) AND c", And((Or((A, B)), C))),
    ("361b", "((a))", A),
    ("362", "(under_renewal_limit) OR (staff_member AND (TRUE))",
     Or((Atom("under_renewal_limit"), And((Atom("staff_member"), Const(True)))))),
    ("363a", "a1", Atom("a1")),
    ("363b", "abc_d2", Atom("abc_d2")),
    ("363c", "a__bv_true", Atom("a__bv_true")),
])
def test_FORMULA_parse_trees(pid, text, tree):
    assert parse_condition(text) == tree


def test_FORMULA_350_atoms_and_362_atoms():
    assert atoms(parse_condition("a")) == ["a"]
    assert atoms(parse_condition("(under_renewal_limit) OR (staff_member AND (TRUE))")) == [
        "under_renewal_limit", "staff_member"]


@pytest.mark.parametrize("text", ["A", "1a", "_a", "a-b", "Ab"])
def test_FORMULA_364_bad_atoms(text):
    assert _kind(text) == "bad_token"


@pytest.mark.parametrize("text", ["a IMPLIES b", "ALWAYS a", "EVENTUALLY a", "NEXT a", "a UNTIL b"])
def test_FORMULA_365_refused_operators(text):
    assert _kind(text) == "refused_operator"


@pytest.mark.parametrize("text", ["", "   "])
def test_FORMULA_366_empty(text):
    assert _kind(text) == "empty"


@pytest.mark.parametrize("text", ["(a", "a)", "((a)", "a ) b", "(a))"])
def test_FORMULA_367_parens(text):
    assert _kind(text) == "parens"


@pytest.mark.parametrize("text", ["a AND", "AND a", "a OR", "NOT", "()"])
def test_FORMULA_368_missing_operand(text):
    assert _kind(text) == "syntax"


@pytest.mark.parametrize("text", ["a b", "a AND AND b", "a OR OR b"])
def test_FORMULA_369_doubled_operand(text):
    assert _kind(text) == "syntax"


@pytest.mark.parametrize("text", ["a and b", "a or b", "not a", "true", "false"])
def test_FORMULA_370_lowercase_words(text):
    assert _kind(text) == "bad_token"


@pytest.mark.parametrize("text", ["a XOR b", "FOO"])
def test_FORMULA_371_other_upper_words(text):
    assert _kind(text) == "bad_token"


@pytest.mark.parametrize("text", ["a AND b c", "(a) b", "(a) (b)"])
def test_FORMULA_372_trailing_text(text):
    assert _kind(text) == "syntax"


# skeleton-green: checks only the skeleton exception class
def test_FORMULA_373_error_attributes():
    e = FormulaSyntaxError("d", "empty")
    assert isinstance(e.kind, str) and isinstance(e.detail, str)
    assert isinstance(e, ValueError)


def test_FORMULA_374_atoms_order():
    assert atoms(parse_condition("b AND a AND b OR c")) == ["b", "a", "c"]


def test_FORMULA_375_atoms_const_only():
    assert atoms(parse_condition("TRUE AND FALSE")) == []


def test_FORMULA_376_atoms_nested():
    assert atoms(parse_condition("(a OR b) AND NOT (c AND NOT d)")) == ["a", "b", "c", "d"]


def test_FORMULA_377_and():
    t = parse_condition("a AND b")
    assert eval_condition(t, {"a": True, "b": False}) is False
    assert eval_condition(t, {"a": True, "b": True}) is True


def test_FORMULA_378_or_not_const():
    assert eval_condition(parse_condition("a OR b"), {"a": False, "b": True}) is True
    assert eval_condition(parse_condition("NOT a"), {"a": True}) is False
    assert eval_condition(parse_condition("NOT a"), {"a": False}) is True
    assert eval_condition(parse_condition("TRUE"), {}) is True
    assert eval_condition(parse_condition("FALSE"), {}) is False


def test_FORMULA_379_callable_once():
    calls = []

    def f():
        calls.append(1)
        return True
    assert eval_condition(parse_condition("a AND a"), {"a": f}) is True
    assert len(calls) == 1


def test_FORMULA_380_short_circuit():
    calls = []

    def fb():
        calls.append("b")
        return True
    assert eval_condition(parse_condition("a AND b"), {"a": False, "b": fb}) is False
    assert eval_condition(parse_condition("a OR b"), {"a": True, "b": fb}) is True
    assert calls == []


def test_FORMULA_381_unneeded_atoms_ignored():
    t = parse_condition("a OR b")
    assert eval_condition(t, {"a": True}) is True
    assert eval_condition(t, {"a": True, "b": 1}) is True


def test_FORMULA_382_left_to_right():
    order = []

    def mk(n):
        def f():
            order.append(n)
            return True
        return f
    assert eval_condition(parse_condition("a AND b AND c"),
                          {"a": mk("a"), "b": mk("b"), "c": mk("c")}) is True
    assert order == ["a", "b", "c"]


@pytest.mark.parametrize("bad", [1, None, "x"])
def test_FORMULA_383_non_bool_value(bad):
    with pytest.raises(TypeError):
        eval_condition(parse_condition("a"), {"a": bad})


def test_FORMULA_384_callable_non_bool():
    with pytest.raises(TypeError):
        eval_condition(parse_condition("a"), {"a": lambda: 1})


def test_FORMULA_385_missing_atom():
    with pytest.raises(KeyError):
        eval_condition(parse_condition("a AND b"), {"a": True})


def test_FORMULA_386_polarity_basic():
    assert polarity(parse_condition("a AND NOT b")) == {"a": "pos", "b": "neg"}


def test_FORMULA_387_polarity_both():
    assert polarity(parse_condition("a OR NOT a")) == {"a": "both"}


def test_FORMULA_388_polarity_nested():
    assert polarity(parse_condition("(a OR b) AND NOT (c AND NOT d)")) == {
        "a": "pos", "b": "pos", "c": "neg", "d": "pos"}


def test_FORMULA_389_double_not():
    assert polarity(parse_condition("NOT NOT a")) == {"a": "pos"}


def test_FORMULA_390_repeat_pos():
    assert polarity(parse_condition("a AND a")) == {"a": "pos"}


def test_FORMULA_391_repeat_neg():
    assert polarity(parse_condition("NOT a AND NOT a")) == {"a": "neg"}


@pytest.mark.parametrize("text", ["TRUE", "FALSE", "TRUE AND FALSE"])
def test_FORMULA_392_polarity_const(text):
    assert polarity(parse_condition(text)) == {}


def test_FORMULA_393_pos():
    assert blocking_direction("pos") is False


def test_FORMULA_394_neg():
    assert blocking_direction("neg") is True


def test_FORMULA_395_both():
    assert blocking_direction("both") is None


@pytest.mark.parametrize("pid,text,atom,new,out", [
    ("396", "a AND NOT b", "b", "b__bv_true", "a AND NOT b__bv_true"),
    ("397", "b OR NOT b", "b", "b__bv_true", "b OR NOT b__bv_true"),
    ("398", "NOT (a AND NOT a)", "a", "a__bv_true", "NOT (a__bv_true AND NOT a)"),
    ("399", "a AND b", "b", "x", "a AND b"),
    ("400", "a  AND   NOT  b", "b", "b__bv_true", "a  AND   NOT  b__bv_true"),
    ("401", "NOT NOT a", "a", "n", "NOT NOT a"),
    ("402", "NOT ab AND NOT a", "a", "n", "NOT ab AND NOT n"),
    ("403a", "NOT a", "a", "n", "NOT n"),
    ("403b", "NOT (a)", "a", "n", "NOT (n)"),
    ("420", "a AND NOT a", "a", "n", "a AND NOT n"),
])
def test_FORMULA_rename_negated(pid, text, atom, new, out):
    assert rename_negated(text, atom, new) == out


# skeleton-green: frozen dataclasses are skeleton constants
@pytest.mark.parametrize("make,field,val", [
    (lambda: Atom("a"), "name", "b"),
    (lambda: Const(True), "value", False),
    (lambda: Not(Atom("a")), "operand", Atom("b")),
    (lambda: And((A, B)), "operands", (B, A)),
    (lambda: Or((A, B)), "operands", (B, A)),
])
def test_FORMULA_404_frozen(make, field, val):
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(make(), field, val)


def test_FORMULA_405_no_raise_on_odd_input():
    assert atoms(parse_condition("a")) == ["a"]
    assert polarity(parse_condition("TRUE")) == {}


def test_FORMULA_419_eval_extra():
    assert eval_condition(parse_condition("NOT a"), {"a": False}) is True
    assert eval_condition(parse_condition("TRUE OR a"), {}) is True
