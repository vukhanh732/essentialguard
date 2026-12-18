"""Transactional use cases; callers own commit, session and permissions."""

import os
import hashlib
import json
from dataclasses import asdict
from datetime import datetime, timedelta

from app.db.models import (
    Attempt,
    Audit,
    Device,
    Evidence,
    Finding,
    Membership,
    Organisation,
    Policy,
    User,
    Verification,
)
from app.domain.rules import SYDNEY, evaluate, review_eligible, version
from fastapi import HTTPException
from sqlalchemy import select


CLIENT_PROFILES = {
    "Banksia Studio": {
        "industry": "Design studio",
        "summary": "Finance and design laptops with a backlog of Windows application updates.",
    },
    "Coral Works": {
        "industry": "Field services",
        "summary": "Dispatch and field laptops with more privileged access reviews and fewer pending updates.",
    },
}


def event(db, org, finding, actor, action, details, now, evidence=None):
    db.add(
        Audit(
            org_id=org,
            finding_id=finding,
            actor=actor,
            action=action,
            details=details,
            at=now,
            evidence_id=evidence,
        )
    )


def add_evidence(db, org, device, snapshot, now):
    normal = json.dumps(snapshot, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(normal.encode()).hexdigest()
    existing = db.scalar(select(Evidence).where(Evidence.org_id == org, Evidence.digest == digest))
    if existing:
        return existing, False
    row = Evidence(org_id=org, device_id=device, snapshot=snapshot, digest=digest, received_at=now)
    db.add(row)
    db.flush()
    return row, True


def seed(db, sandbox, now):
    """Idempotent per sandbox; no shared mutable fixtures."""
    existing = db.scalars(select(Organisation).where(Organisation.sandbox_id == sandbox.id)).all()
    if existing:
        return existing
    users = []
    for name in ["Mia Chen", "Oliver Reed", "Alex Morgan"]:
        user = User(sandbox_id=sandbox.id, name=name)
        db.add(user)
        db.flush()
        users.append(user)
    orgs = []
    for name in CLIENT_PROFILES:
        banksia = name == "Banksia Studio"
        case_count = 14 if banksia else 9
        manual_indices = {5, 10} if banksia else {3, 5, 6, 8}
        awaiting_indices = {2, 3, 4, 5} if banksia else {2, 5}
        verified_days = {12: 2, 13: 1} if banksia else {1: 4, 4: 2, 7: 1}
        overdue_indices = {1, 2, 5} if banksia else {5}
        departments = (
            ("Finance", "Design", "Operations")
            if banksia
            else ("Dispatch", "Field crew", "Workshop")
        )
        org = Organisation(name=name, sandbox_id=sandbox.id)
        db.add(org)
        db.flush()
        orgs.append(org)
        for user, role in zip(users, ["analyst", "reviewer", "viewer"]):
            db.add(Membership(sandbox_id=sandbox.id, org_id=org.id, user_id=user.id, role=role))
        policy = Policy(org_id=org.id)
        db.add(policy)
        db.flush()
        devices = []
        for i in range(case_count):
            asset = (
                "FIN-LT-014" if banksia and i == 0 else f"{'BS' if banksia else 'CW'}-LT-{i + 1:03}"
            )
            device = Device(org_id=org.id, asset_id=asset, owner=departments[i % len(departments)])
            db.add(device)
            db.flush()
            devices.append(device)
        intake = Device(
            org_id=org.id,
            asset_id="OPS-LT-027" if banksia else "CW-LT-027",
            owner="Operations" if banksia else "Workshop",
        )
        db.add(intake)
        db.flush()
        received = now - timedelta(minutes=25)
        record, _ = add_evidence(
            db,
            org.id,
            intake.id,
            dict(
                schema_version=1,
                asset_id=intake.asset_id,
                collected_at=received.isoformat(),
                source="synthetic",
                software=[dict(product_id="papertrail-reader", version="4.7.3")],
            ),
            received,
        )
        event(
            db, org.id, None, "Inventory service", "Imported", intake.asset_id, received, record.id
        )
        for i in range(case_count):
            device = devices[i]
            manual = i in manual_indices
            status = "Open"
            if i in verified_days:
                status = "Verified"
                verified_at = now - timedelta(days=verified_days[i])
                fixed_at = verified_at - timedelta(hours=18)
            elif i in awaiting_indices:
                status = "Awaiting evidence"
                fixed_at = now - timedelta(days=2)
            else:
                fixed_at = None
            collected = (
                fixed_at - timedelta(hours=12 + (i % 3) * 12)
                if fixed_at
                else now - timedelta(hours=3 + i)
            )
            snapshot = dict(
                schema_version=1,
                asset_id=device.asset_id,
                collected_at=collected.isoformat(),
                source="synthetic",
                software=[
                    dict(product_id="papertrail-reader", version="4.9.1" if manual else "4.8.2")
                ],
            )
            before, _ = add_evidence(db, org.id, device.id, snapshot, collected)
            finding = Finding(
                org_id=org.id,
                code=f"EG-{(1042 if banksia else 2042) + i}",
                device_id=device.id,
                policy_id=policy.id,
                before_id=before.id,
                title=f"Review administrative access on {device.asset_id}"
                if manual
                else f"Update Papertrail Reader on {device.asset_id}",
                kind="manual" if manual else "application",
                priority=["High", "Medium", "High", "Low"][i % 4],
                owner=None
                if banksia and i == 0
                else ["Mia Chen", "Oliver Reed"][(i + int(not banksia)) % 2],
                due=now.astimezone(SYDNEY).date()
                + timedelta(days=-2 if i in overdue_indices else 0 if i == 0 else 2 + i),
                status=status,
                fixed_at=fixed_at if not manual else None,
                observation="Needs manual review" if manual else "Below baseline",
            )
            db.add(finding)
            db.flush()
            event(
                db,
                org.id,
                finding.id,
                "Mia Chen",
                "Opened",
                "Synthetic inventory raised this selected local-policy check.",
                collected + timedelta(minutes=2),
                before.id,
            )
            if finding.fixed_at:
                at = finding.fixed_at
                db.add(
                    Attempt(
                        org_id=org.id,
                        finding_id=finding.id,
                        actor="Mia Chen",
                        note="Installed the lab reader update.",
                        at=at,
                    )
                )
                event(
                    db,
                    org.id,
                    finding.id,
                    "Mia Chen",
                    "Fix recorded",
                    "Installed the lab reader update.",
                    at,
                )
            if status == "Verified":
                good = {
                    **snapshot,
                    "collected_at": verified_at.isoformat(),
                    "software": [dict(product_id="papertrail-reader", version="4.9.1")],
                }
                after, _ = add_evidence(db, org.id, device.id, good, verified_at)
                finding.last_collection = verified_at
                finding.observation = "Meets baseline"
                result = evaluate(
                    asset=device.asset_id,
                    product=policy.product_id,
                    minimum=policy.minimum,
                    snapshot=good,
                    fixed_at=finding.fixed_at,
                    now=verified_at,
                )
                db.add(
                    Verification(
                        org_id=org.id,
                        finding_id=finding.id,
                        evidence_id=after.id,
                        at=verified_at,
                        actor="Mia Chen",
                        result=asdict(result),
                        policy_reference=policy.reference,
                        rule_version=policy.rule_version,
                        minimum=policy.minimum,
                    )
                )
                event(
                    db,
                    org.id,
                    finding.id,
                    "Mia Chen",
                    "Verified",
                    "Synthetic historical verification.",
                    verified_at,
                    after.id,
                )
            if manual and status == "Awaiting evidence":
                db.add(
                    Attempt(
                        org_id=org.id,
                        finding_id=finding.id,
                        actor="Mia Chen",
                        note=f"Review of the lab {device.owner.lower()} administrator group.",
                        at=collected + timedelta(minutes=5),
                        review={
                            "basis": "Fictional access register and documented role requirements reviewed.",
                            "comments": "Synthetic review requires renewal.",
                            "reviewed_at": (collected + timedelta(minutes=5)).isoformat(),
                            "expires_at": (now - timedelta(days=1)).isoformat(),
                        },
                    )
                )
    sandbox.active_org = orgs[0].id
    return orgs


def check_version(finding, expected):
    if finding.version != expected:
        raise HTTPException(409, "This case changed. Reload the case and try again.")


def assess(db, finding, evidence, now):
    policy = db.get(Policy, finding.policy_id)
    device = db.get(Device, finding.device_id)
    result = evaluate(
        asset=device.asset_id,
        product=policy.product_id,
        minimum=policy.minimum,
        snapshot=evidence.snapshot,
        fixed_at=finding.fixed_at,
        now=now,
        last_collection=finding.last_collection,
        freshness_hours=int(os.getenv("FRESHNESS_HOURS", "24")),
    )

    if result.eligible or result.code == "below":
        snapshots = db.scalars(
            select(Evidence.snapshot).where(
                Evidence.org_id == finding.org_id, Evidence.device_id == device.id
            )
        )
        if any(
            datetime.fromisoformat(other["collected_at"])
            > datetime.fromisoformat(evidence.snapshot["collected_at"])
            for other in snapshots
        ):
            return type(result)(
                "Insufficient evidence",
                "older",
                "A newer inventory exists. Check the latest snapshot.",
            )
    return result


def verify(db, finding, evidence, actor, now):
    decision = assess(db, finding, evidence, now)
    if finding.status == "Verified":
        raise HTTPException(
            409, "This case is already verified. Use the inventory view to detect a regression."
        )
    if (
        finding.status != "Awaiting evidence"
        or not finding.fixed_at
        or finding.kind != "application"
    ):
        raise HTTPException(409, "Record a fix for an application case first.")
    policy = db.get(Policy, finding.policy_id)
    db.add(
        Verification(
            org_id=finding.org_id,
            finding_id=finding.id,
            evidence_id=evidence.id,
            at=now,
            actor=actor,
            result=asdict(decision),
            policy_reference=policy.reference,
            rule_version=policy.rule_version,
            minimum=policy.minimum,
        )
    )
    if decision.code != "older":
        finding.observation = decision.observation
    if decision.eligible:
        finding.status = "Verified"
        finding.last_collection = datetime.fromisoformat(evidence.snapshot["collected_at"])
    elif decision.code == "below":
        finding.status = "In progress"
        finding.last_collection = datetime.fromisoformat(evidence.snapshot["collected_at"])
    finding.version += 1
    event(
        db,
        finding.org_id,
        finding.id,
        actor,
        "Verified" if decision.eligible else "Evidence rejected",
        decision.reason,
        now,
        evidence.id,
    )
    return decision


def detect_regressions(db, org, evidence, now):
    """New below-baseline evidence reopens a closed case, retaining decisions."""
    findings = db.scalars(
        select(Finding)
        .where(
            Finding.org_id == org,
            Finding.device_id == evidence.device_id,
            Finding.status == "Verified",
            Finding.kind == "application",
        )
        .with_for_update()
    ).all()
    for finding in findings:
        policy = db.get(Policy, finding.policy_id)
        collected = datetime.fromisoformat(evidence.snapshot["collected_at"])
        if (
            collected > now
            or (finding.last_collection and collected <= finding.last_collection)
            or now - collected > timedelta(hours=int(os.getenv("FRESHNESS_HOURS", "24")))
        ):
            continue
        observations = [
            s["version"]
            for s in evidence.snapshot["software"]
            if s["product_id"] == policy.product_id
        ]
        try:
            below = len(observations) == 1 and version(observations[0]) < version(policy.minimum)
        except ValueError:
            below = False
        if below:
            finding.status = "Open"
            finding.observation = "Below baseline"
            finding.fixed_at = None
            finding.last_collection = collected
            finding.version += 1
            event(
                db,
                org,
                finding.id,
                "Inventory service",
                "Reopened",
                "Newer inventory shows a regression. Previous verification is retained.",
                now,
                evidence.id,
            )


def latest_review(db, finding):
    return db.scalar(
        select(Attempt)
        .where(
            Attempt.org_id == finding.org_id,
            Attempt.finding_id == finding.id,
            Attempt.review.is_not(None),
        )
        .order_by(Attempt.at.desc())
    )


def expire_reviews(db, org, now):
    for finding in db.scalars(
        select(Finding)
        .where(Finding.org_id == org, Finding.kind == "manual", Finding.status == "Verified")
        .with_for_update()
    ).all():
        submission = latest_review(db, finding)
        if submission and datetime.fromisoformat(submission.review["expires_at"]) <= now:
            finding.status = "Awaiting evidence"
            finding.observation = "Needs manual review"
            finding.version += 1
            event(
                db,
                org,
                finding.id,
                "Review service",
                "Review expired",
                "The independent review expired. Submit current evidence.",
                now,
            )


def approve(db, finding, actor, accept, comments, now):
    submission = latest_review(db, finding)
    if not submission or finding.status != "Awaiting evidence":
        raise HTTPException(409, "Submit a current review first.")
    data = submission.review
    decision = review_eligible(
        submission.actor,
        actor,
        datetime.fromisoformat(data["reviewed_at"]),
        datetime.fromisoformat(data["expires_at"]),
        now,
    )
    if not decision.eligible:
        raise HTTPException(422, decision.reason)
    if not accept:
        decision = type(decision)(
            "Needs manual review", "rejected", "Reviewer requested more work."
        )
        finding.status = "In progress"
        finding.observation = "Needs manual review"
    else:
        finding.status = "Verified"
        finding.observation = decision.observation
    finding.version += 1
    db.add(
        Verification(
            org_id=finding.org_id,
            finding_id=finding.id,
            at=now,
            actor=actor,
            result={
                **asdict(decision),
                "accepted": accept,
                "comments": comments,
                "submission_id": submission.id,
            },
            policy_reference="LAB-ADM-01 v1",
            rule_version="independent-review-v1",
            minimum="Manual judgement",
        )
    )
    event(
        db,
        finding.org_id,
        finding.id,
        actor,
        "Verified" if accept else "Review rejected",
        comments,
        now,
    )


def intake_options(devices, inventories, cases, policy, now, hours):
    """Only the latest observation for an untracked device can start work."""
    tracked = {case.device_id for case in cases if case.kind == "application"}
    latest = {}
    for item in inventories:
        at = datetime.fromisoformat(item.snapshot["collected_at"])
        if item.device_id not in latest or at > latest[item.device_id][0]:
            latest[item.device_id] = at, item
    options = []
    for device in devices:
        if device.id in tracked or device.id not in latest:
            continue
        at, item = latest[device.id]
        if not now - timedelta(hours=hours) <= at <= now:
            continue
        observed = next(
            (
                entry["version"]
                for entry in item.snapshot["software"]
                if entry["product_id"] == policy.product_id
            ),
            "",
        )
        try:
            below = version(observed) < version(policy.minimum)
        except ValueError:
            continue
        if below:
            options.append(
                dict(
                    id=item.id,
                    asset=device.asset_id,
                    installed=observed,
                    minimum=policy.minimum,
                    collected=at,
                )
            )
    return options
