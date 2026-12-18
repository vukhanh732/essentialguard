import os
from datetime import datetime, timedelta, timezone

from app import schemas as dto
from app import services as svc
from app.db.models import (
    Attempt,
    Audit,
    Device,
    Evidence,
    Finding,
    Organisation,
    Policy,
    Verification,
    utcnow,
)
from app.db.session import get_db
from app.domain.products import product_name, sample_version
from app.domain.reporting import report_metrics
from app.domain.rules import SYDNEY, overdue
from app.routes.session import context, demo
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select

router = APIRouter(dependencies=[Depends(context)])


def check_capacity(db, s):
    if len(rows(db, Evidence, s)) >= 100:
        raise HTTPException(429, "Inventory limit reached. Reset this sandbox.")


def rows(db, model, s):
    return db.scalars(select(model).where(model.org_id == s.active_org)).all()


def one(db, model, s, id):
    item = db.scalar(select(model).where(model.org_id == s.active_org, model.id == id))
    if not item:
        raise HTTPException(404, "Record unavailable in this client.")
    return item


def require(s, role="analyst"):
    if s.role != role:
        raise HTTPException(403, f"This action requires the {role} role.")


def edit(db, s, id, b, role="analyst"):
    require(s, role)
    f = one(db, Finding, s, id)
    svc.check_version(f, b.version)
    if f.status == "Verified":
        raise HTTPException(409, "Case already verified.")
    return f


def save(db, s, f, action, details):
    svc.event(db, s.active_org, f.id, s.actor, action, details, utcnow())
    db.commit()


@router.get("/findings")
def workspace(db=Depends(get_db), s=Depends(context)):
    now = utcnow()
    cases = sorted(rows(db, Finding, s), key=lambda f: f.code)
    guided = [f for f in cases if f.parent_id]
    practice_ids = {f.id for f in guided}
    practice_devices = {f.device_id for f in guided}
    normal = [f for f in cases if not f.parent_id]
    today = now.astimezone(SYDNEY).date()
    events = sorted(rows(db, Audit, s), key=lambda a: a.at, reverse=True)
    for f in cases:
        f.overdue = overdue(f.due, f.status, now)
    orgs = (
        db.execute(
            select(Organisation.id, Organisation.name)
            .where(Organisation.sandbox_id == s.id)
            .order_by(Organisation.name)
        )
        .mappings()
        .all()
    )
    result = dict(
        intake=options(db, s, now),
        hours=int(os.getenv("FRESHNESS_HOURS", "24")),
        orgs=[dict(o, **svc.CLIENT_PROFILES.get(o.name, {})) for o in orgs],
        report=report_metrics(
            normal, [e for e in events if e.finding_id not in practice_ids], today
        ),
        org=s.active_org,
        actor=s.actor,
        role=s.role,
        demo=demo,
        now=now,
        today=today,
        cases=normal,
        guided_cases=guided,
        practice_devices=sorted(practice_devices),
        devices=rows(db, Device, s),
        policies=[svc.policy_data(p) for p in rows(db, Policy, s)],
        events=events,
        evidence=sorted(rows(db, Evidence, s), key=lambda a: a.received_at, reverse=True),
        attempts=sorted(rows(db, Attempt, s), key=lambda a: a.at, reverse=True),
        decisions=sorted(rows(db, Verification, s), key=lambda a: a.at, reverse=True),
    )
    db.commit()
    return result


@router.post("/demo/guide")
def guide(b: dto.Guide, db=Depends(get_db), s=Depends(context)):
    require(s)
    if not demo:
        raise HTTPException(403, "Guided practice is only available in the synthetic demo.")
    case = svc.guided_case(db, s, b.restart, utcnow())
    db.commit()
    return {"id": case.id}


@router.post("/findings/{id}/start")
def start(id: str, b: dto.Assign, db=Depends(get_db), s=Depends(context)):
    f = edit(db, s, id, b)
    if f.status != "Open":
        raise HTTPException(409, "Already started.")
    f.owner = b.owner
    f.due = b.due
    f.status = "In progress"
    svc.event(db, s.active_org, id, s.actor, "Assigned", f"{b.owner}, due {b.due}", utcnow())
    save(db, s, f, "Started", "Work in progress.")


@router.post("/findings/{id}/record-fix")
def fix(id: str, b: dto.Fix, db=Depends(get_db), s=Depends(context)):
    f = edit(db, s, id, b)
    if f.status != "In progress" or f.kind != "application" or len(b.note.strip()) < 8:
        raise HTTPException(422, "Describe the update in at least eight characters.")
    f.fixed_at = utcnow()
    f.status = "Awaiting evidence"
    db.add(Attempt(org_id=s.active_org, finding_id=id, actor=s.actor, note=b.note, at=f.fixed_at))
    save(db, s, f, "Fix recorded", b.note)


@router.post("/findings/{id}/sample")
def sample(id: str, b: dto.Sample, db=Depends(get_db), s=Depends(context)):
    require(s)
    f = one(db, Finding, s, id)
    device = one(db, Device, s, f.device_id)
    now = utcnow()
    if not demo:
        raise HTTPException(403, "Use a local lab inventory.")
    if f.kind != "application":
        raise HTTPException(409, "Inventory samples apply to update cases only.")
    policy = one(db, Policy, s, f.policy_id)
    baseline = one(db, Evidence, s, f.before_id)
    installed = next(
        (
            p["version"]
            for p in baseline.snapshot["software"]
            if p["product_id"] == policy.product_id
        ),
        policy.minimum,
    )
    if b.kind == "future":
        raise HTTPException(422, "Collection is in the future.")
    if b.kind == "wrong-device":
        device = next(d for d in rows(db, Device, s) if d.id != device.id)
    at = {
        "pre-fix": (f.fixed_at or now) - timedelta(minutes=1),
        "stale": now - timedelta(hours=26),
    }.get(b.kind, now)
    data = dict(
        schema_version=1,
        asset_id=device.asset_id,
        collected_at=at.isoformat(),
        source="synthetic",
        software=[]
        if b.kind == "missing-product"
        else [
            dict(
                product_id=policy.product_id,
                version=installed if b.kind in ("outdated", "pre-fix") else sample_version(policy),
            )
        ],
    )
    check_capacity(db, s)
    e, _ = svc.add_evidence(db, s.active_org, f.device_id, data, now)
    result = dict(id=e.id, **preview(db, s, f, data))
    db.commit()
    return result


def preview(db, s, f, data):
    return dict(snapshot=data, decision=svc.assess(db, f, Evidence(snapshot=data), utcnow()))


@router.post("/findings/{id}/verify")
def verify(id: str, b: dto.Verify, db=Depends(get_db), s=Depends(context)):
    f = edit(db, s, id, b)
    decision = svc.verify(db, f, one(db, Evidence, s, b.evidence_id), s.actor, utcnow())
    db.commit()
    return decision


@router.post("/findings/{id}/submit")
def submit(id: str, b: dto.ReviewSubmission, db=Depends(get_db), s=Depends(context)):
    f = edit(db, s, id, b)
    now = utcnow()
    if (
        f.kind != "manual"
        or f.status not in ("In progress", "Awaiting evidence")
        or b.reviewed_at > now
        or b.expires_at <= now
        or len(b.basis.strip()) < 15
    ):
        raise HTTPException(422, "Provide a current basis and future expiry.")
    db.add(
        Attempt(
            org_id=s.active_org,
            finding_id=id,
            actor=s.actor,
            note=b.comments,
            at=now,
            review=dict(
                b.model_dump(mode="json"),
                reviewed_at=b.reviewed_at.isoformat(),
                expires_at=b.expires_at.isoformat(),
            ),
        )
    )
    f.status = "Awaiting evidence"
    f.version += 1
    save(db, s, f, "Review submitted", b.basis)


@router.post("/findings/{id}/review")
def review(id: str, b: dto.Review, db=Depends(get_db), s=Depends(context)):
    f = edit(db, s, id, b, "reviewer")
    if f.kind != "manual":
        raise HTTPException(409, "Manual cases only.")
    svc.approve(db, f, s.actor, b.accept, b.comments, utcnow())
    db.commit()


@router.post("/evidence/{mode}")
def inventory(mode: str, b: dto.Inventory, db=Depends(get_db), s=Depends(context)):
    require(s)
    if demo:
        raise HTTPException(403, "Only built-in samples are available.")
    device = next((d for d in rows(db, Device, s) if d.asset_id == b.asset_id), None)
    now = utcnow()
    if b.collected_at > now or mode not in ("preview", "import"):
        raise HTTPException(422, "Check the asset alias and collection time.")
    data = b.model_dump(mode="json")
    data["collected_at"] = b.collected_at.astimezone(timezone.utc).isoformat()
    data["software"].sort(key=lambda x: x["product_id"])
    for existing in rows(db, Evidence, s):
        if (
            device
            and existing.device_id == device.id
            and datetime.fromisoformat(existing.snapshot["collected_at"]) == b.collected_at
            and data != existing.snapshot
        ):
            raise HTTPException(409, "Conflicting inventory for that collection time.")
    if mode == "preview":
        return data
    check_capacity(db, s)
    if not device:
        device = Device(
            org_id=s.active_org, asset_id=b.asset_id, owner="Local lab", windows="Unreported"
        )
        db.add(device)
        db.flush()
    e, new = svc.add_evidence(db, s.active_org, device.id, data, now)
    if new:
        svc.detect_regressions(db, s.active_org, e, now)
        svc.event(db, s.active_org, None, s.actor, "Imported", device.asset_id, now, e.id)
    db.commit()
    return {"id": e.id}


@router.post("/findings/{id}/inspect/{eid}")
def inspect(id: str, eid: str, db=Depends(get_db), s=Depends(context)):
    require(s)
    f = one(db, Finding, s, id)
    e = one(db, Evidence, s, eid)
    return dict(id=e.id, **preview(db, s, f, e.snapshot))


def options(db, s, now):
    return svc.intake_options(
        rows(db, Device, s),
        rows(db, Evidence, s),
        rows(db, Finding, s),
        rows(db, Policy, s),
        now,
        int(os.getenv("FRESHNESS_HOURS", "24")),
    )


@router.post("/findings")
def create_case(b: dto.Intake, db=Depends(get_db), s=Depends(context)):
    require(s)
    now = utcnow()
    item = one(db, Evidence, s, b.evidence_id)
    matches = [
        o
        for o in options(db, s, now)
        if o["id"] == item.id and (b.policy_id is None or o["policy_id"] == b.policy_id)
    ]
    if len(matches) != 1:
        raise HTTPException(409, "Choose an available inventory and product policy.")
    policy = one(db, Policy, s, matches[0]["policy_id"])
    number = max(int(f.code.split("-")[1]) for f in rows(db, Finding, s) if not f.parent_id) + 1
    f = Finding(
        org_id=s.active_org,
        device_id=item.device_id,
        code=f"EG-{number}",
        before_id=item.id,
        policy_id=policy.id,
        title=f"Update {product_name(policy.product_id)} on {item.snapshot['asset_id']}",
        priority=b.priority,
        owner=b.owner,
        due=b.due,
    )
    db.add(f)
    db.flush()
    svc.event(
        db,
        s.active_org,
        f.id,
        s.actor,
        "Opened",
        f"Inventory below {policy.minimum} under {policy.reference}.",
        now,
        item.id,
    )
    save(db, s, f, "Assigned", f"{b.owner}, due {b.due}")
    return {"id": f.id}


@router.post("/findings/{id}/assign")
def handover(id: str, b: dto.Assign, db=Depends(get_db), s=Depends(context)):
    f = edit(db, s, id, b)
    if (f.owner, f.due) == (b.owner, b.due):
        raise HTTPException(422, "Choose a new owner or due date.")
    change = f"{f.owner or 'Unassigned'} to {b.owner}. Due date changed from {f.due} to {b.due}."
    f.owner, f.due = b.owner, b.due
    save(db, s, f, "Assignment updated", change)
