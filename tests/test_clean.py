import pytest

from sentineldesk.clean import clean, contains_placeholder


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("<name>, thank you for reaching out.", ", thank you for reaching out."),
        ("Sehr geehrter <name>,", "Sehr geehrter,"),
        ("Call us at <tel_num> for help.", "Call us at for help."),
        ("Your account <acc_num> is active.", "Your account is active."),
        ("Email us at <email> anytime.", "Email us at anytime."),
        ("Dear [Name], welcome back.", "Dear, welcome back."),
        ("Dear [name], welcome.", "Dear, welcome."),
        ("Hello <Name>, your order shipped.", "Hello, your order shipped."),
    ],
)
def test_clean_strips_scrub_tokens(raw, expected):
    out = clean(raw)
    assert not contains_placeholder(out)
    assert out == expected


def test_clean_br_tags_become_newlines():
    out = clean("line one<br>line two<br/>line three<br />end")
    assert "<br" not in out.lower()
    assert out == "line one\nline two\nline three\nend"


def test_clean_literal_backslash_n():
    out = clean("first line\\nsecond line\\r\\nthird")
    assert "\\n" not in out
    assert out == "first line\nsecond line\nthird"


def test_clean_handles_none_and_empty():
    assert clean(None) == ""
    assert clean("") == ""
    assert clean("   ") == ""


def test_clean_preserves_normal_text():
    text = "My VPN fails since 9am. Error code 403, version 2.1 <= 3."
    assert clean(text) == text


def test_clean_collapses_whitespace_artifacts():
    out = clean("Thanks  <name>  ,   see you")
    assert "  " not in out
    assert not contains_placeholder(out)


def test_contains_placeholder_detects_all_families():
    assert contains_placeholder("hi <name>")
    assert contains_placeholder("call <tel_num>")
    assert contains_placeholder("Dear [Name]")
    assert contains_placeholder("row<br>break")
    assert contains_placeholder("text with literal \\n inside")
    assert not contains_placeholder("perfectly clean text")
    assert not contains_placeholder(None)
    assert not contains_placeholder("maths: 2 < 3 and 5 > 4")


def test_hundred_sampled_outputs_have_zero_placeholders():
    """G7 on synthetic templated outputs: zero tokens in 100 cleaned samples."""
    templates = [
        "<name>, thank you for contacting us. Call <tel_num>.",
        "Dear [Name],<br>your account <acc_num> was updated.\\nRegards",
        "Sehr geehrter <name>, bitte rufen Sie <tel_num> an.",
        "Hello <Name>, email <email> for details.<br/>Thanks",
        "Plain answer with no placeholders at all.",
    ]
    outputs = [clean(templates[i % len(templates)] + f" ref {i}") for i in range(100)]
    assert sum(contains_placeholder(o) for o in outputs) == 0
