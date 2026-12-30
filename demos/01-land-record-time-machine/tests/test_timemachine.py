import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pytest
from generate_village import VILLAGE, build
from model import OPEN_END
from timemachine import TimeMachine


@pytest.fixture(scope="module")
def tm():
    return TimeMachine(build(":memory:", seed=7))


def test_walks_back_across_the_resurvey_boundary(tm):
    """342 in the 2027 epoch was 112/2 before the resurvey, and 112 before
    the 2009 partition. This is the hop manual reconstruction cannot make."""
    assert tm.rebuild(VILLAGE, "342", "2027", "2029-01-01").resolved_dag == "342"
    assert tm.rebuild(VILLAGE, "342", "2027", "2020-01-01").resolved_dag == "112/2"
    assert tm.rebuild(VILLAGE, "342", "2027", "2007-01-01").resolved_dag == "112"


def test_chain_carries_order_numbers(tm):
    """The chain is built walking backwards, so the most recent event comes
    first. The certificate reverses it to read chronologically."""
    r = tm.rebuild(VILLAGE, "342", "2027", "2007-01-01")
    assert [s.edge_type for s in r.chain] == ["RENUMBER", "SPLIT"]
    assert all(s.has_order for s in r.chain)
    cert = tm.certificate(r)
    assert cert.index("split out of") < cert.index("renumbered from")


def test_nothing_is_ever_overwritten(tm):
    """A superseded row stays readable in record-time for ever."""
    rows = tm.store.conn.execute(
        "SELECT COUNT(*) FROM parcel_state WHERE record_to != ?", (OPEN_END,)
    ).fetchone()[0]
    assert rows > 0, "corrections should close rows in record-time"


def test_two_readings_can_differ(tm):
    """Where a correction was recorded late, what the register said at the
    time and what is now believed about that time are different answers."""
    found = False
    for _, dag, epoch in tm.store.all_parcels(VILLAGE):
        for on in ("2008-01-01", "2012-01-01", "2016-01-01"):
            r = tm.rebuild(VILLAGE, dag, epoch, on)
            if r.as_registered and r.as_believed:
                if r.as_registered[0]["pattadar"] != r.as_believed[0]["pattadar"]:
                    found = True
    assert found, "the bitemporal store should produce at least one divergence"


def test_grades_are_all_reachable(tm):
    grades = {tm.rebuild(VILLAGE, d, e, "2016-01-01").grade
              for _, d, e in tm.store.all_parcels(VILLAGE)}
    assert grades == {"A", "B", "C"}


def test_grade_c_is_never_certifiable(tm):
    for _, d, e in tm.store.all_parcels(VILLAGE):
        r = tm.rebuild(VILLAGE, d, e, "2016-01-01")
        if r.grade == "C":
            assert not r.certifiable
            assert "NOT ISSUABLE" in tm.certificate(r)


def test_certificate_disclaims_title(tm):
    r = tm.rebuild(VILLAGE, "342", "2027", "2007-01-01")
    assert "NOT a certificate of title" in tm.certificate(r)
