import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import audit  # noqa: E402

SOURCES = {"S1": {"id": "S1", "title": "A real document", "url": "http://x", "retrieved": "2026-01-01"}}


def run(text, sources=None):
    return audit.adjudicate(audit.extract(text), sources if sources is not None else SOURCES)


def test_bare_figure_is_unsourced():
    claims = run("The fund needs a corpus of Rs 5 crore.")
    assert len(claims) == 1
    assert claims[0].status == "UNSOURCED"


def test_cited_figure_passes():
    claims = run("The outlay is Rs 565.50 crore [S1].")
    assert claims[0].status == "SOURCED"


def test_marker_pointing_nowhere_is_broken_not_sourced():
    """A dangling marker is worse than none: it reads as sourced."""
    claims = run("Bulk access costs Rs 0.40 per call [S9].")
    assert claims[0].status == "BROKEN"


def test_web_source_without_retrieved_date_is_broken():
    bad = {"S1": {"id": "S1", "title": "A page", "url": "http://x"}}
    claims = run("The figure is 42 per cent [S1].", bad)
    assert claims[0].status == "BROKEN"


def test_citation_on_a_later_wrapped_line_still_counts():
    """Markdown wraps sentences; the marker often lands on a different line
    from the figure. Auditing line by line produces false positives."""
    text = "More than 85 per cent of holdings are small,\nwith an average of 0.36 hectares [S1]."
    claims = run(text)
    assert [c.status for c in claims] == ["SOURCED", "SOURCED"]


def test_section_numbers_are_not_claims():
    claims = run("Under section 4 the appeal lies to the officer.")
    assert claims == []


def test_bare_year_is_not_a_claim():
    claims = run("The Act was passed in 2012 and amended later.")
    assert claims == []


def test_plural_units_are_not_truncated():
    claims = run("The limit is 15 days.")
    assert claims[0].quantity == "15 days"


def test_trailing_punctuation_is_trimmed():
    claims = run("A fee of Rs 300, payable once.")
    assert claims[0].quantity == "Rs 300"
