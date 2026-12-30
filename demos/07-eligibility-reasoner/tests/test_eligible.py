import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import eligible  # noqa: E402

SCHEME = {
    "name": "test",
    "criteria": [
        {"id": "C1", "label": "Holding", "field": "ha", "operator": "<=",
         "value": 2.0, "legal_ref": "cl.1", "evidence": "extract"},
        {"id": "C2", "label": "Dispute", "field": "dispute", "operator": "==",
         "value": False, "legal_ref": "cl.2", "evidence": "court register"},
    ],
}


def test_all_met_is_eligible():
    d = eligible.evaluate(SCHEME, {"ha": 0.5, "dispute": False})
    assert d.status == eligible.ELIGIBLE


def test_failure_carries_the_clause():
    d = eligible.evaluate(SCHEME, {"ha": 5.0, "dispute": False})
    assert d.status == eligible.NOT_ELIGIBLE
    assert d.deciding.legal_ref == "cl.1"


def test_missing_field_is_not_a_refusal():
    """The whole point: an unknown must never be read as a no."""
    d = eligible.evaluate(SCHEME, {"ha": 0.5})
    assert d.status == eligible.UNDETERMINED
    assert d.status != eligible.NOT_ELIGIBLE


def test_missing_field_names_the_evidence_needed():
    d = eligible.evaluate(SCHEME, {"ha": 0.5, "dispute": None})
    assert d.missing[0]["field"] == "dispute"
    assert "court register" in d.missing[0]["evidence"]


def test_unknown_outranks_failure():
    """A blank plus a failure stays undetermined: the applicant may yet
    supply something that changes the picture, and must get the chance."""
    d = eligible.evaluate(SCHEME, {"ha": 5.0})
    assert d.status == eligible.UNDETERMINED


def test_but_the_known_failure_is_still_reported():
    d = eligible.evaluate(SCHEME, {"ha": 5.0})
    assert any(f.outcome == "failed" for f in d.findings)


def test_every_failing_criterion_is_listed_not_just_the_first():
    scheme = {"name": "t", "criteria": SCHEME["criteria"]}
    d = eligible.evaluate(scheme, {"ha": 5.0, "dispute": True})
    assert len([f for f in d.findings if f.outcome == "failed"]) == 2


def test_wrong_type_is_undetermined_not_refused():
    d = eligible.evaluate(SCHEME, {"ha": "half a bigha", "dispute": False})
    assert d.status == eligible.UNDETERMINED
