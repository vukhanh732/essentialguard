from datetime import date
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Software(Strict):
    product_id: str = Field(pattern=r"^[a-z0-9-]{1,80}$")
    version: str = Field(min_length=1, max_length=80)


class Inventory(Strict):
    schema_version: Literal[1]
    asset_id: str = Field(pattern=r"^[A-Z0-9-]{1,80}$")
    collected_at: AwareDatetime
    source: Literal["synthetic", "local-lab"]
    software: list[Software] = Field(max_length=500)

    @field_validator("collected_at", mode="before")
    @classmethod
    def require_iso_string(cls, value):
        if not isinstance(value, str) or "T" not in value:
            raise ValueError("Supply an ISO timestamp with timezone.")
        return value

    @model_validator(mode="after")
    def unique_products(self):
        if len({s.product_id for s in self.software}) != len(self.software):
            raise ValueError("Duplicate product IDs are not allowed.")
        return self


class Change(Strict):
    version: int = Field(ge=1)


class Assign(Change):
    owner: Literal["Mia Chen", "Oliver Reed"]
    due: date


class Fix(Change):
    note: str = Field(min_length=8, max_length=1000)


class Verify(Change):
    evidence_id: str


class Sample(Strict):
    kind: Literal[
        "fresh", "pre-fix", "outdated", "wrong-device", "stale", "future", "missing-product"
    ]


class SelectOrg(Strict):
    organisation_id: str


class Simulate(Strict):
    role: Literal["viewer", "analyst", "reviewer"]


class ReviewSubmission(Change):
    basis: str = Field(min_length=15, max_length=1000)
    comments: str = Field(max_length=1000)
    reviewed_at: AwareDatetime
    expires_at: AwareDatetime


class Review(Change):
    accept: bool
    comments: str = Field(min_length=5, max_length=1000)


class Guide(Strict):
    restart: bool = False


class Intake(Strict):
    evidence_id: str
    policy_id: str | None = None
    priority: Literal["High", "Medium", "Low"]
    due: date
    owner: Literal["Mia Chen", "Oliver Reed"]
