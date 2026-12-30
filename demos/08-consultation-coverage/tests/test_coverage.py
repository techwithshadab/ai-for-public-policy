import os
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import coverage  # noqa: E402

REF = {"A": 50, "B": 50}


def test_even_response_base_scores_near_one():
    r = coverage.analyse(Counter({"A": 50, "B": 50}), REF)
    assert all(abs(row["ratio"] - 1.0) < 0.01 for row in r["scored"])


def test_skew_is_detected():
    """Three strata, because with two equal ones the ratio tops out at 2x
    and nothing could ever cross the over-representation threshold."""
    ref = {"A": 10, "B": 45, "C": 45}
    r = coverage.analyse(Counter({"A": 60, "B": 20, "C": 20}), ref)
    by = {row["stratum"]: row["ratio"] for row in r["scored"]}
    assert by["A"] >= coverage.OVER
    assert by["B"] <= coverage.UNDER


def test_stratum_without_a_denominator_is_not_scored():
    """A missing denominator must not be treated as zero, and the rows must
    not be silently dropped either."""
    r = coverage.analyse(Counter({"A": 50, "B": 50, "C": 9}), REF)
    assert [u["stratum"] for u in r["unscorable"]] == ["C"]
    assert "C" not in [row["stratum"] for row in r["scored"]]


def test_unscorable_rows_are_excluded_from_the_denominator_of_shares():
    r = coverage.analyse(Counter({"A": 50, "B": 50, "C": 100}), REF)
    assert r["scorable_total"] == 100
    assert abs(sum(row["resp_share"] for row in r["scored"]) - 1.0) < 1e-9


def test_unscorable_rows_are_still_counted_in_the_total():
    r = coverage.analyse(Counter({"A": 50, "B": 50, "C": 100}), REF)
    assert r["total_responses"] == 200


def test_silent_strata_are_reported():
    r = coverage.analyse(Counter({"A": 100}), REF)
    assert r["silent"] == ["B"]


def test_thin_cells_are_flagged_rather_than_scored_confidently():
    r = coverage.analyse(Counter({"A": 100, "B": 2}), REF)
    thin = {row["stratum"]: row["thin"] for row in r["scored"]}
    assert thin["B"] is True
    assert thin["A"] is False
