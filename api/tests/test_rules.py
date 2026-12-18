from datetime import date, datetime, timedelta, timezone

import pytest
from app.domain.rules import evaluate, overdue, review_eligible, version

NOW = datetime(2026, 12, 18, 1, tzinfo=timezone.utc)


def test_numeric_versions():
    assert version("4.10.0") > version("4.9.0")
    assert version("4.9") == version("4.9.0.0")
    for value in ["4.9.0-beta", "", "04.9", "4..9", "1e2", "4.9 ", "4.9.0+build"]:
        with pytest.raises(ValueError):
            version(value)


@pytest.mark.parametrize(
    "change,code",
    [
        ({"asset_id": "OTHER"}, "wrong_device"),
        ({"collected_at": (NOW + timedelta(seconds=1)).isoformat()}, "future"),
        ({"collected_at": (NOW - timedelta(hours=2)).isoformat()}, "pre_fix"),
        ({"software": []}, "missing_product"),
        ({"software": [{"product_id": "reader", "version": "4.8.2"}]}, "below"),
        ({"software": [{"product_id": "reader", "version": "unknown"}]}, "unsupported_version"),
    ],
)
def test_ineligible(change, code):
    snapshot = {
        "asset_id": "FIN",
        "collected_at": NOW.isoformat(),
        "software": [{"product_id": "reader", "version": "4.9.1"}],
    }
    snapshot.update(change)
    result = evaluate(
        asset="FIN",
        product="reader",
        minimum="4.9.0",
        snapshot=snapshot,
        fixed_at=NOW - timedelta(hours=1),
        now=NOW,
    )
    assert result.code == code
    assert not result.eligible


def test_freshness_and_fix_and_older():
    s = {
        "asset_id": "FIN",
        "collected_at": (NOW - timedelta(hours=25)).isoformat(),
        "software": [{"product_id": "reader", "version": "4.9.1"}],
    }
    args = dict(asset="FIN", product="reader", minimum="4.9.0", snapshot=s, now=NOW)
    assert evaluate(**args, fixed_at=None).code == "no_fix"
    assert evaluate(**args, fixed_at=NOW - timedelta(days=2)).code == "stale"
    s["collected_at"] = NOW.isoformat()
    assert evaluate(**args, fixed_at=NOW - timedelta(seconds=1)).eligible
    assert (
        evaluate(**args, fixed_at=NOW - timedelta(seconds=1), last_collection=NOW).code == "older"
    )


def test_sydney_deadline_dst():
    for day, end in [
        (date(2026, 4, 4), "2026-04-04T12:59:59.999999+00:00"),
        (date(2026, 4, 5), "2026-04-05T13:59:59.999999+00:00"),
        (date(2026, 10, 4), "2026-10-04T12:59:59.999999+00:00"),
    ]:
        boundary = datetime.fromisoformat(end)
        assert not overdue(day, "Open", boundary)
        assert overdue(day, "Open", boundary + timedelta(microseconds=1))
        assert not overdue(day, "Verified", boundary + timedelta(days=1))


def test_independent_review_expiry():
    assert review_eligible("a", "a", NOW, NOW + timedelta(days=1), NOW).code == "self_review"
    assert review_eligible("a", "b", NOW - timedelta(days=1), NOW, NOW).code == "expired"
    assert review_eligible("a", "b", NOW, NOW + timedelta(days=1), NOW).eligible
