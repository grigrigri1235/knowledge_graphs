"""Tests for splitter, slice b: SPL-35..82, SPL-126..129 (SPL-48 removed)."""
from v5.splitter import split


def _texts(chunks):
    return [s.text for c in chunks for s in c.sentences]


def _shape(chunks):
    return [(c.title, [s.text for s in c.sentences]) for c in chunks]


def _check_ids(chunks):
    ids = [s.id for c in chunks for s in c.sentences]
    assert ids == ["S%d" % i for i in range(1, len(ids) + 1)]


def test_SPL_35_list_dash():
    chunks = split("# T\n- Cancel.\n- Refund.")
    assert _texts(chunks) == ["Cancel.", "Refund."]
    _check_ids(chunks)


def test_SPL_36_single_item():
    chunks = split("# T\n- Cancel.")
    assert _texts(chunks) == ["Cancel."]
    _check_ids(chunks)


def test_SPL_37_star_plus():
    chunks = split("# T\n* Star item.\n+ Plus item.")
    assert _texts(chunks) == ["Star item.", "Plus item."]
    _check_ids(chunks)


def test_SPL_38_num_dot():
    chunks = split("# T\n1. First step.\n2. Second step.")
    assert _texts(chunks) == ["First step.", "Second step."]
    _check_ids(chunks)


def test_SPL_39_num_paren():
    chunks = split("# T\n1) First step.\n2) Second step.")
    assert _texts(chunks) == ["First step.", "Second step."]
    _check_ids(chunks)


def test_SPL_40_indented():
    chunks = split("# T\n   - Indented item.")
    assert _texts(chunks) == ["Indented item."]
    _check_ids(chunks)


def test_SPL_41_no_space_marker():
    chunks = split("# T\n-Cancel.")
    assert _texts(chunks) == ["-Cancel."]
    _check_ids(chunks)


def test_SPL_42_plain_run_join():
    chunks = split("# T\nPlain one\nplain two.")
    assert _texts(chunks) == ["Plain one plain two."]
    _check_ids(chunks)


def test_SPL_43_item_then_plain():
    chunks = split("# T\nIntro line.\n- Item.\nAfter.")
    assert _texts(chunks) == ["Intro line.", "Item.", "After."]
    _check_ids(chunks)


def test_SPL_44_blank_ends_unit():
    chunks = split("# T\n- Item one\n\nPlain text.")
    assert _texts(chunks) == ["Item one", "Plain text."]
    _check_ids(chunks)


def test_SPL_45_num_after_plain():
    chunks = split("Intro.\nThe fee is\n25. Refunds are allowed.")
    assert _texts(chunks) == ["Intro.", "The fee is 25.", "Refunds are allowed."]
    _check_ids(chunks)


def test_SPL_46_num_after_blank():
    chunks = split("# T\n\n25. Refunds are allowed.")
    assert _texts(chunks) == ["Refunds are allowed."]
    _check_ids(chunks)


def test_SPL_47_num_after_heading():
    chunks = split("# T\n25. Refunds are allowed.")
    assert _texts(chunks) == ["Refunds are allowed."]
    _check_ids(chunks)


def test_SPL_49_continuation_50():
    chunks = split("# T\n- You may refund at most\n50.")
    assert _texts(chunks) == ["You may refund at most 50."]
    _check_ids(chunks)


def test_SPL_50_continuation_indent():
    chunks = split("# T\n- A thing\n  continues here.\n- Next.")
    assert _texts(chunks) == ["A thing continues here.", "Next."]
    _check_ids(chunks)


def test_SPL_51_two_continuations():
    chunks = split("# T\n- You may refund at most\n  two bags\n  per trip.")
    assert _texts(chunks) == ["You may refund at most two bags per trip."]
    _check_ids(chunks)


def test_SPL_52_continuation_then_cut():
    chunks = split("# T\n- Item one.\nNext.")
    assert _texts(chunks) == ["Item one.", "Next."]
    _check_ids(chunks)


def test_SPL_53_num_continuation():
    chunks = split("# T\n1. You may refund at most\n50.")
    assert _texts(chunks) == ["You may refund at most 50."]
    _check_ids(chunks)


def test_SPL_54_qmark_excl():
    chunks = split("Is it ok? Yes! Done.")
    assert _texts(chunks) == ["Is it ok?", "Yes!", "Done."]
    _check_ids(chunks)


def test_SPL_55_closing_quote():
    chunks = split('He said "stop." Then left.')
    assert _texts(chunks) == ['He said "stop."', 'Then left.']
    _check_ids(chunks)


def test_SPL_56_closing_bracket():
    chunks = split("Cancel (see fees.) Then pay.")
    assert _texts(chunks) == ["Cancel (see fees.)", "Then pay."]
    _check_ids(chunks)


def test_SPL_57_inner_period_url():
    chunks = split("See www.example.com now.")
    assert _texts(chunks) == ["See www.example.com now."]
    _check_ids(chunks)


def test_SPL_58_trailing_spaces():
    chunks = split("# T\nDone.   ")
    assert _texts(chunks) == ["Done."]
    _check_ids(chunks)


def test_SPL_59_no_end_punct():
    chunks = split("# T\nNo end punctuation here")
    assert _texts(chunks) == ["No end punctuation here"]
    _check_ids(chunks)


def test_SPL_60_no_whitespace_after():
    chunks = split("Really?Yes.")
    assert _texts(chunks) == ["Really?Yes."]
    _check_ids(chunks)


def test_SPL_61_eg():
    chunks = split("Use e.g. a card.")
    assert _texts(chunks) == ["Use e.g. a card."]
    _check_ids(chunks)


def test_SPL_62_ie():
    chunks = split("Pay, i.e. in cash.")
    assert _texts(chunks) == ["Pay, i.e. in cash."]
    _check_ids(chunks)


def test_SPL_63_etc():
    chunks = split("Cards, cash, etc. Then pay.")
    assert _texts(chunks) == ["Cards, cash, etc. Then pay."]
    _check_ids(chunks)


def test_SPL_64_vs():
    chunks = split("Gold vs. silver fares.")
    assert _texts(chunks) == ["Gold vs. silver fares."]
    _check_ids(chunks)


def test_SPL_65_mr():
    chunks = split("Ask Mr. Lee today.")
    assert _texts(chunks) == ["Ask Mr. Lee today."]
    _check_ids(chunks)


def test_SPL_66_mrs():
    chunks = split("Ask Mrs. Lee today.")
    assert _texts(chunks) == ["Ask Mrs. Lee today."]
    _check_ids(chunks)


def test_SPL_67_ms():
    chunks = split("Ask Ms. Lee today.")
    assert _texts(chunks) == ["Ask Ms. Lee today."]
    _check_ids(chunks)


def test_SPL_68_dr():
    chunks = split("Ask Dr. Lee today.")
    assert _texts(chunks) == ["Ask Dr. Lee today."]
    _check_ids(chunks)


def test_SPL_69_no_upper():
    chunks = split("Gate No. 5 is open.")
    assert _texts(chunks) == ["Gate No. 5 is open."]
    _check_ids(chunks)


def test_SPL_70_st():
    chunks = split("Go to St. Louis today.")
    assert _texts(chunks) == ["Go to St. Louis today."]
    _check_ids(chunks)


def test_SPL_71_lower_no_cuts():
    chunks = split("The answer is no. Cancel only with consent.")
    assert _texts(chunks) == ["The answer is no.", "Cancel only with consent."]
    _check_ids(chunks)


def test_SPL_72_no_at_start_limit():
    chunks = split("No. Cancel it.")
    assert _texts(chunks) == ["No. Cancel it."]
    _check_ids(chunks)


def test_SPL_73_lower_mr_cuts():
    chunks = split("Ask mr. Lee today.")
    assert _texts(chunks) == ["Ask mr.", "Lee today."]
    _check_ids(chunks)


def test_SPL_74_adr_cuts():
    chunks = split("Call Adr. Then wait.")
    assert _texts(chunks) == ["Call Adr.", "Then wait."]
    _check_ids(chunks)


def test_SPL_75_abbrev_line_join():
    chunks = split("# T\nSee e.g.\nfees.")
    assert _texts(chunks) == ["See e.g. fees."]
    _check_ids(chunks)


def test_SPL_76_initial():
    chunks = split("Ask J. Smith today.")
    assert _texts(chunks) == ["Ask J. Smith today."]
    _check_ids(chunks)


def test_SPL_77_dr_initial():
    chunks = split("Ask Dr. A. Lee today.")
    assert _texts(chunks) == ["Ask Dr. A. Lee today."]
    _check_ids(chunks)


def test_SPL_78_lower_initial_cuts():
    chunks = split("Ask j. Smith today.")
    assert _texts(chunks) == ["Ask j.", "Smith today."]
    _check_ids(chunks)


def test_SPL_79_decimal():
    chunks = split("It costs 3.5 dollars.")
    assert _texts(chunks) == ["It costs 3.5 dollars."]
    _check_ids(chunks)


def test_SPL_80_version():
    chunks = split("Use version 2.0.1 now.")
    assert _texts(chunks) == ["Use version 2.0.1 now."]
    _check_ids(chunks)


def test_SPL_81_digit_period_space():
    chunks = split("It costs 3. Then it ends.")
    assert _texts(chunks) == ["It costs 3.", "Then it ends."]
    _check_ids(chunks)


def test_SPL_82_one_line_two_sentences():
    chunks = split("The answer is no. Cancel only with consent.")
    assert _texts(chunks) == ["The answer is no.", "Cancel only with consent."]
    _check_ids(chunks)


def test_SPL_127_plan_b_literal():
    chunks = split("Plan B. Next step.")
    assert _texts(chunks) == ["Plan B. Next step."]
    _check_ids(chunks)


def test_SPL_128_ellipsis():
    chunks = split("Wait... Then go.")
    assert _texts(chunks) == ["Wait...", "Then go."]
    _check_ids(chunks)


def test_SPL_129_qmark_bang():
    chunks = split("Really?! Yes.")
    assert _texts(chunks) == ["Really?!", "Yes."]
    _check_ids(chunks)


def test_SPL_126_heading_ends_list_item():
    chunks = split("# T\n- Item one\n# Next\nBody.")
    assert _shape(chunks) == [("T", ["Item one"]), ("Next", ["Body."])]
    _check_ids(chunks)
