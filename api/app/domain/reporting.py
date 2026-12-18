"""Aggregates shared by the client dashboard and its PDF export."""

from collections import Counter
from datetime import timedelta

from app.domain.rules import SYDNEY


def report_metrics(cases, events, today):
    counts = Counter(case.status for case in cases)
    days = {today - timedelta(days=offset): [0, 0] for offset in range(6, -1, -1)}
    actions = {"Opened": 0, "Verified": 1}
    for event in events:
        if event.action in actions:
            date = event.at.astimezone(SYDNEY).date()
            if date in days:
                days[date][actions[event.action]] += 1
    return {
        "total": len(cases),
        "unresolved": len(cases) - counts["Verified"],
        "overdue": sum(case.overdue for case in cases),
        "awaiting_evidence": counts["Awaiting evidence"],
        "statuses": [
            {"label": label, "count": counts[label]}
            for label in ("Open", "In progress", "Awaiting evidence", "Verified")
        ],
        "activity": [
            {"date": date.isoformat(), "opened": counts[0], "verified": counts[1]}
            for date, counts in days.items()
        ],
    }
