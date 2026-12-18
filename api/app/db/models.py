"""Tenant relationships use composite foreign keys, not just application filters."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def uid():
    return str(uuid.uuid4())


def utcnow():
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Sandbox(Base):
    __tablename__ = "sandboxes"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    token_hash: Mapped[str] = mapped_column(String, unique=True)
    csrf: Mapped[str] = mapped_column(String)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    active_org: Mapped[str] = mapped_column(String)
    actor: Mapped[str] = mapped_column(String, default="Mia Chen")
    role: Mapped[str] = mapped_column(String, default="analyst")


class Organisation(Base):
    __tablename__ = "organisations"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    sandbox_id: Mapped[str] = mapped_column(
        ForeignKey("sandboxes.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String)
    __table_args__ = (UniqueConstraint("sandbox_id", "name"),)


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    sandbox_id: Mapped[str] = mapped_column(ForeignKey("sandboxes.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String)
    __table_args__ = (UniqueConstraint("id", "sandbox_id"),)


class Membership(Base):
    __tablename__ = "memberships"
    sandbox_id: Mapped[str] = mapped_column(String)
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    org_id: Mapped[str] = mapped_column(ForeignKey("organisations.id", ondelete="CASCADE"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(String)
    __table_args__ = (UniqueConstraint("org_id", "user_id"),)


class Device(Base):
    __tablename__ = "devices"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    org_id: Mapped[str] = mapped_column(
        ForeignKey("organisations.id", ondelete="CASCADE"), index=True
    )
    asset_id: Mapped[str] = mapped_column(String)
    owner: Mapped[str] = mapped_column(String)
    windows: Mapped[str] = mapped_column(String, default="Windows 11 24H2")
    __table_args__ = (UniqueConstraint("id", "org_id"), UniqueConstraint("org_id", "asset_id"))


class Policy(Base):
    __tablename__ = "policies"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    org_id: Mapped[str] = mapped_column(ForeignKey("organisations.id", ondelete="CASCADE"))
    reference: Mapped[str] = mapped_column(String, default="LAB-APP-01 v1")
    product_id: Mapped[str] = mapped_column(String, default="papertrail-reader")
    minimum: Mapped[str] = mapped_column(String, default="4.9.0")
    rule_version: Mapped[str] = mapped_column(String, default="numeric-v1")
    __table_args__ = (UniqueConstraint("id", "org_id"),)


class Evidence(Base):
    __tablename__ = "evidence"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    org_id: Mapped[str] = mapped_column(
        ForeignKey("organisations.id", ondelete="CASCADE"), index=True
    )
    device_id: Mapped[str] = mapped_column(String)
    snapshot: Mapped[dict] = mapped_column(JSON)
    digest: Mapped[str] = mapped_column(String)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (
        UniqueConstraint("id", "org_id"),
        UniqueConstraint("org_id", "digest"),
        ForeignKeyConstraint(
            ["device_id", "org_id"], ["devices.id", "devices.org_id"], ondelete="CASCADE"
        ),
    )


class Finding(Base):
    __tablename__ = "findings"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    org_id: Mapped[str] = mapped_column(
        ForeignKey("organisations.id", ondelete="CASCADE"), index=True
    )
    code: Mapped[str] = mapped_column(String)
    device_id: Mapped[str] = mapped_column(String)
    policy_id: Mapped[str] = mapped_column(String)
    before_id: Mapped[str] = mapped_column(String)
    title: Mapped[str] = mapped_column(String)
    kind: Mapped[str] = mapped_column(String, default="application")
    priority: Mapped[str] = mapped_column(String, default="High")
    owner: Mapped[str | None] = mapped_column(String, nullable=True)
    due: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String, default="Open")
    fixed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_collection: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    observation: Mapped[str] = mapped_column(String, default="Below baseline")
    version: Mapped[int] = mapped_column(Integer, default=1)
    parent_id: Mapped[str | None] = mapped_column(String, nullable=True)
    __table_args__ = (
        UniqueConstraint("id", "org_id"),
        UniqueConstraint("org_id", "code"),
        ForeignKeyConstraint(
            ["device_id", "org_id"], ["devices.id", "devices.org_id"], ondelete="CASCADE"
        ),
        ForeignKeyConstraint(
            ["policy_id", "org_id"], ["policies.id", "policies.org_id"], ondelete="CASCADE"
        ),
        ForeignKeyConstraint(
            ["before_id", "org_id"], ["evidence.id", "evidence.org_id"], ondelete="CASCADE"
        ),
        ForeignKeyConstraint(["parent_id", "org_id"], ["findings.id", "findings.org_id"]),
    )
    __mapper_args__ = {"version_id_col": version}


class Attempt(Base):
    __tablename__ = "attempts"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    org_id: Mapped[str] = mapped_column(String)
    finding_id: Mapped[str] = mapped_column(String)
    actor: Mapped[str] = mapped_column(String)
    note: Mapped[str] = mapped_column(String)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    review: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    __table_args__ = (
        ForeignKeyConstraint(
            ["finding_id", "org_id"], ["findings.id", "findings.org_id"], ondelete="CASCADE"
        ),
    )


class Verification(Base):
    __tablename__ = "verifications"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    org_id: Mapped[str] = mapped_column(String)
    finding_id: Mapped[str] = mapped_column(String)
    evidence_id: Mapped[str | None] = mapped_column(String, nullable=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    actor: Mapped[str] = mapped_column(String)
    result: Mapped[dict] = mapped_column(JSON)
    policy_reference: Mapped[str] = mapped_column(String)
    rule_version: Mapped[str] = mapped_column(String)
    minimum: Mapped[str] = mapped_column(String)
    __table_args__ = (
        ForeignKeyConstraint(
            ["finding_id", "org_id"], ["findings.id", "findings.org_id"], ondelete="CASCADE"
        ),
        ForeignKeyConstraint(
            ["evidence_id", "org_id"], ["evidence.id", "evidence.org_id"], ondelete="CASCADE"
        ),
    )


class Audit(Base):
    __tablename__ = "audit"
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    org_id: Mapped[str] = mapped_column(
        ForeignKey("organisations.id", ondelete="CASCADE"), index=True
    )
    finding_id: Mapped[str | None] = mapped_column(String, nullable=True)
    actor: Mapped[str] = mapped_column(String)
    action: Mapped[str] = mapped_column(String)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    details: Mapped[str] = mapped_column(String)
    evidence_id: Mapped[str | None] = mapped_column(String, nullable=True)
    __table_args__ = (
        ForeignKeyConstraint(
            ["finding_id", "org_id"], ["findings.id", "findings.org_id"], ondelete="CASCADE"
        ),
        ForeignKeyConstraint(
            ["evidence_id", "org_id"], ["evidence.id", "evidence.org_id"], ondelete="CASCADE"
        ),
    )
