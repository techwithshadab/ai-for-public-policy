import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import watch  # noqa: E402

SOURCES = [{"id": "N1", "title": "t", "file": "rtps_services.txt"},
           {"id": "N2", "title": "u", "file": "dilrmp_guidelines.txt"},
           {"id": "N3", "title": "v", "file": "fee_schedule.txt"}]

D1 = dt.date(2026, 12, 1)
D2 = dt.date(2026, 12, 8)
D3 = dt.date(2026, 12, 15)


def fresh():
    if os.path.exists(watch.STATE):
        os.remove(watch.STATE)


def by_id(results):
    return {r["id"]: r for r in results}


def test_first_run_is_new_not_changed():
    """Nothing to diff against. Calling it a change invents a baseline."""
    fresh()
    r = by_id(watch.check(SOURCES, 1, D1, watch.load_differ()))
    assert all(v["status"] == "NEW" for v in r.values())


def test_second_run_detects_the_real_change():
    fresh()
    differ = watch.load_differ()
    watch.check(SOURCES, 1, D1, differ)
    r = by_id(watch.check(SOURCES, 2, D2, differ))
    assert r["N1"]["status"] == "CHANGED"
    assert r["N1"]["substantive"] >= 1


def test_drafting_only_change_is_separated_from_substantive():
    fresh()
    differ = watch.load_differ()
    watch.check(SOURCES, 1, D1, differ)
    r = by_id(watch.check(SOURCES, 2, D2, differ))
    assert r["N2"]["status"] == "CHANGED"
    assert r["N2"]["substantive"] == 0


def test_unfetchable_source_is_stale_never_unchanged():
    """Silence from a monitor reads as 'nothing happened'. It must not."""
    fresh()
    differ = watch.load_differ()
    watch.check(SOURCES, 1, D1, differ)
    r = by_id(watch.check(SOURCES, 2, D2, differ))
    assert r["N3"]["status"] == "STALE"
    assert r["N3"]["status"] != "UNCHANGED"


def test_stale_source_reports_the_age_of_the_last_good_copy():
    fresh()
    differ = watch.load_differ()
    watch.check(SOURCES, 1, D1, differ)
    r = by_id(watch.check(SOURCES, 2, D2, differ))
    assert r["N3"]["age_days"] == 7


def test_a_change_is_reported_once_then_goes_quiet():
    fresh()
    differ = watch.load_differ()
    watch.check(SOURCES, 1, D1, differ)
    watch.check(SOURCES, 2, D2, differ)
    r = by_id(watch.check(SOURCES, 3, D3, differ))
    assert r["N1"]["status"] == "UNCHANGED"


def test_a_source_that_returns_after_going_dark_is_diffed_against_its_last_good_copy():
    fresh()
    differ = watch.load_differ()
    watch.check(SOURCES, 1, D1, differ)
    watch.check(SOURCES, 2, D2, differ)   # N3 missing
    r = by_id(watch.check(SOURCES, 3, D3, differ))
    assert r["N3"]["status"] == "CHANGED"
    assert r["N3"]["substantive"] >= 1


def test_whitespace_only_difference_is_not_a_change():
    assert watch.digest_of("a  b\nc") == watch.digest_of("a b c")
