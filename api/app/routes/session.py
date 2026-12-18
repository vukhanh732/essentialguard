import hashlib
import os
import secrets
from datetime import timedelta

from app.db.models import Membership, Organisation, Sandbox, User, utcnow
from app.db.session import get_db
from app.schemas import SelectOrg, Simulate
from app.services import expire_reviews, seed
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import delete, func, select

router = APIRouter()
origin = (
    os.getenv("APP_ORIGIN") or os.getenv("RENDER_EXTERNAL_URL") or "http://localhost:8000"
).rstrip("/")
demo = os.getenv("DEMO_MODE", "true") == "true"
if not demo and not origin.startswith(("http://localhost:", "http://127.0.0.1:")):
    raise RuntimeError("Lab mode requires loopback")


def lookup(request, db):
    digest = hashlib.sha256(request.cookies.get("eg", "").encode()).hexdigest()
    return db.scalar(
        select(Sandbox)
        .where(Sandbox.token_hash == digest, Sandbox.expires_at > utcnow())
        .with_for_update()
    )


def context(request: Request, db=Depends(get_db)):
    s = lookup(request, db)
    if not s:
        raise HTTPException(401, "Session expired. Reload to start again.")
    if request.method == "POST" and request.headers.get("x-csrf") != s.csrf:
        raise HTTPException(403, "Session changed. Reload.")
    if not db.scalar(
        select(Membership.id)
        .join(Organisation)
        .join(User, Membership.user_id == User.id)
        .where(
            Organisation.sandbox_id == s.id,
            User.sandbox_id == s.id,
            Membership.org_id == s.active_org,
            User.name == s.actor,
            Membership.role == s.role,
        )
    ):
        raise HTTPException(403, "No membership.")
    expire_reviews(db, s.active_org, utcnow())
    db.flush()
    return s


def create(db, response):
    now = utcnow()
    db.execute(delete(Sandbox).where(Sandbox.expires_at <= now))
    if db.scalar(select(func.count()).select_from(Sandbox)) >= 300:
        raise HTTPException(429, "Demo capacity reached.")
    token = secrets.token_urlsafe(32)
    s = Sandbox(
        token_hash=hashlib.sha256(token.encode()).hexdigest(),
        csrf=secrets.token_urlsafe(),
        active_org="",
        expires_at=now + timedelta(hours=4),
    )
    db.add(s)
    db.flush()
    seed(db, s, now)
    db.commit()
    response.set_cookie(
        "eg",
        token,
        max_age=14400,
        httponly=True,
        secure=origin.startswith("https:"),
        samesite="strict",
    )
    return s


@router.post("/demo/sessions")
def start(request: Request, response: Response, db=Depends(get_db)):
    s = lookup(request, db) or create(db, response)
    return {"csrf": s.csrf}


@router.post("/demo/reset")
def reset(response: Response, s=Depends(context), db=Depends(get_db)):
    db.delete(s)
    db.flush()
    return {"csrf": create(db, response).csrf}


@router.post("/organisation")
def switch(body: SelectOrg, s=Depends(context), db=Depends(get_db)):
    if not db.scalar(
        select(Organisation.id).where(
            Organisation.sandbox_id == s.id, Organisation.id == body.organisation_id
        )
    ):
        raise HTTPException(404, "Unknown client.")
    s.active_org = body.organisation_id
    db.commit()


@router.post("/simulate")
def role(body: Simulate, s=Depends(context), db=Depends(get_db)):
    if not demo:
        raise HTTPException(403, "Simulation disabled.")
    s.role = body.role
    s.actor = {"analyst": "Mia Chen", "reviewer": "Oliver Reed", "viewer": "Alex Morgan"}[body.role]
    db.commit()
