"""Pure local-policy decisions. No network, persistence or implicit clock."""

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

SYDNEY = ZoneInfo("Australia/Sydney")


def version(value: str) -> tuple[int, ...]:
    if not re.fullmatch(r"(0|[1-9][0-9]{0,8})(\.(0|[1-9][0-9]{0,8})){0,5}", value):
        raise ValueError("Only unambiguous dotted numeric versions are supported.")
    parts = tuple(map(int, value.split(".")))
    while len(parts) > 1 and parts[-1] == 0:
        parts = parts[:-1]
    return parts


def overdue(due: date | None, status: str, now: datetime) -> bool:
    if not due or status == "Verified":
        return False
    return now.astimezone(SYDNEY).date() > due


@dataclass(frozen=True)
class Decision:
    observation: str
    code: str
    reason: str
    eligible: bool = False


def evaluate(
    *,
    asset: str,
    product: str,
    minimum: str,
    snapshot: dict,
    fixed_at: datetime | None,
    now: datetime,
    last_collection: datetime | None = None,
    freshness_hours: int = 24,
) -> Decision:
    def insufficient(code, reason):
        return Decision("Insufficient evidence", code, reason)

    if snapshot["asset_id"] != asset:
        return insufficient(
            "wrong_device", f"This inventory belongs to another device. Use {asset}."
        )
    collected = datetime.fromisoformat(snapshot["collected_at"].replace("Z", "+00:00"))
    if collected > now:
        return insufficient(
            "future", "The collection time is in the future. Check the source clock."
        )
    if last_collection and collected <= last_collection:
        return insufficient(
            "older", "An equal or newer decision already exists. Collect a newer inventory."
        )
    if not fixed_at:
        return insufficient("no_fix", "Record the work performed before checking evidence.")
    if collected <= fixed_at:
        return insufficient(
            "pre_fix",
            f"This inventory was collected before the fix. Collect a newer inventory for {asset}.",
        )
    if now - collected > timedelta(hours=freshness_hours):
        return insufficient(
            "stale",
            f"This inventory is older than the local {freshness_hours}-hour freshness window.",
        )
    observations = [s["version"] for s in snapshot["software"] if s["product_id"] == product]
    if not observations:
        return insufficient(
            "missing_product", "The product is missing. This does not prove it was removed."
        )
    if len(observations) != 1:
        return insufficient(
            "conflicting", "Conflicting product observations require manual investigation."
        )
    try:
        meets = version(observations[0]) >= version(minimum)
    except ValueError:
        return Decision(
            "Needs manual review",
            "unsupported_version",
            "The version is ambiguous. A person must investigate.",
        )
    if not meets:
        return Decision(
            "Below baseline",
            "below",
            f"The installed version {observations[0]} is below the local minimum {minimum}. Work is still required.",
        )
    return Decision(
        "Meets baseline",
        "meets",
        f"The fresh inventory meets local minimum {minimum}. This selected check can be verified.",
        True,
    )


def review_eligible(
    submitter: str, reviewer: str, reviewed_at: datetime, expires_at: datetime, now: datetime
) -> Decision:
    if submitter == reviewer:
        return Decision(
            "Needs manual review",
            "self_review",
            "A different reviewer must assess this submission.",
        )
    if reviewed_at > now or expires_at <= now or expires_at <= reviewed_at:
        return Decision(
            "Insufficient evidence",
            "expired",
            "The review is future-dated or expired. Submit a current review.",
        )
    return Decision(
        "Meets baseline",
        "manual",
        "An independent reviewer accepted the stated basis for this selected review.",
        True,
    )
