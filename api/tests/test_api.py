from datetime import timedelta

import pymupdf
from app.db.models import Finding, Sandbox, utcnow
from app.db.session import Session
from app.main import app
from app.routes import work
from app.routes.session import origin
from app.services import seed
from fastapi.testclient import TestClient
from sqlalchemy import select


def visit():
    c = TestClient(app, base_url=origin + "/api/v1/", headers={"origin": origin})
    c.headers["x-csrf"] = c.post("demo/sessions", json={}).json()["csrf"]
    return c


def test_seed():
    c = visit()
    with Session() as db:
        s = db.scalar(select(Sandbox).where(Sandbox.csrf == c.headers["x-csrf"]))
        assert len(seed(db, s, utcnow())) == 2
        assert db.scalar(
            select(Finding).where(Finding.org_id == s.active_org, Finding.code == "EG-1042")
        ).title.endswith("FIN-LT-014")


def data(c):
    return c.get("findings").json()


def test_workflow_and_isolation(monkeypatch):
    c = visit()
    d = data(c)
    assert len(d["devices"]) == 15 and sum(f["overdue"] for f in d["cases"]) == 3
    f = d["cases"][0]
    path = "findings/" + f["id"] + "/"
    start = dict(owner="Mia Chen", due=d["today"], version=1)
    other = visit()
    assert other.post(path + "start", json=start).status_code == 404
    assert other.get(path + "report.pdf").status_code == 404
    assert c.post("organisation", json={"organisation_id": d["orgs"][1]["id"]}).is_success
    assert c.post(path + "start", json=start).status_code == 404
    coral = data(c)
    assert all(a["finding_id"] != f["id"] for a in coral["events"])
    assert coral["orgs"][1]["industry"] == "Field services"
    assert len(coral["devices"]) == 11
    assert sum(case["kind"] == "manual" for case in coral["cases"]) == 4
    assert d["report"]["total"] == 14 and coral["report"]["total"] == 10
    assert (d["report"]["overdue"], coral["report"]["overdue"]) == (3, 1)
    assert d["report"]["statuses"][-1] == {"label": "Verified", "count": 2}
    assert coral["report"]["statuses"][-1] == {"label": "Verified", "count": 3}
    assert sum(day["verified"] for day in coral["report"]["activity"]) == 4
    assert len(coral["report"]["activity"]) == 7
    assert c.get(path + "report.pdf").status_code == 404
    pdf = pymupdf.open(stream=c.get("reports/summary.pdf").content, filetype="pdf")
    assert len(pdf) > 1 and all(
        "Coral Works" in p.get_text() and "EG-1042" not in p.get_text() for p in pdf
    )
    pdf_text = pdf[0].get_text()
    assert all(text in pdf_text for text in ("Case status", "Case activity", "7 unresolved"))
    c.post("organisation", json={"organisation_id": d["org"]})
    c.post("simulate", json={"role": "viewer"})
    assert c.post(path + "start", json=start).status_code == 403
    c.post("simulate", json={"role": "analyst"})
    assert c.post(path + "start", json=start, headers={"x-csrf": "invalid"}).status_code == 403
    assert c.post(path + "start", json=start).is_success
    assert c.post(path + "start", json=start).status_code == 409

    def change(action, **body):
        case = data(c)["cases"][0]
        return c.post(path + action, json=dict(version=case["version"], **body))

    def attempt(kind):
        candidate = c.post(path + "sample", json={"kind": kind}).json()
        return change("verify", evidence_id=candidate["id"]).json()

    assert change("record-fix", note="Updated to 4.9.1").is_success
    assert data(c)["cases"][0]["status"] == "Awaiting evidence"
    for kind in ["wrong-device", "missing-product", "pre-fix", "stale"]:
        assert not attempt(kind)["eligible"]
    assert attempt("outdated")["code"] == "below"
    assert data(c)["cases"][0]["status"] == "In progress"
    change("record-fix", note="Updated to 4.9.1")
    assert attempt("fresh")["eligible"]
    d = data(c)
    assert change("verify", evidence_id=d["decisions"][0]["evidence_id"]).status_code == 409
    assert sum(e["action"] == "Verified" and e["finding_id"] == f["id"] for e in d["events"]) == 1
    pdf = pymupdf.open(stream=c.get(path + "report.pdf").content, filetype="pdf")
    t = pdf[0].get_text()
    assert len(pdf) == 1 and t.index("4.8.2") < t.index("4.9.1") and "Coral" not in t
    sample = dict(
        schema_version=1,
        asset_id="FIN-LT-014",
        source="local-lab",
        collected_at=utcnow().isoformat(),
        software=[dict(product_id="papertrail-reader", version="4.8.2")],
    )
    assert c.post("evidence/import", json=sample).status_code == 403
    monkeypatch.setattr(work, "demo", False)
    for invalid in [
        dict(sample, user="x"),
        dict(sample, software=sample["software"] * 2),
        dict(sample, collected_at="bad"),
        dict(sample, collected_at=(utcnow() + timedelta(days=1)).isoformat()),
    ]:
        assert c.post("evidence/import", json=invalid).status_code == 422
    assert (
        c.post("evidence/import", json=sample).json()
        == c.post("evidence/import", json=sample).json()
    )
    current = data(c)
    assert current["cases"][0]["status"] == "Open" and len(current["decisions"]) == len(
        d["decisions"]
    )
    assert data(other)["cases"][0]["version"] == 1


def test_review_and_expiration(monkeypatch):
    c = visit()
    d = data(c)
    f = d["cases"][5]
    path = "findings/" + f["id"] + "/"
    now = utcnow()
    assert c.post(
        path + "submit",
        json=dict(
            version=f["version"],
            basis="Synthetic role register ADM-31",
            comments="Lab",
            reviewed_at=now.isoformat(),
            expires_at=(now + timedelta(minutes=2)).isoformat(),
        ),
    ).is_success
    body = dict(
        version=data(c)["cases"][5]["version"], accept=True, comments="Role matches register"
    )
    assert c.post(path + "review", json=body).status_code == 403
    c.post("simulate", json={"role": "reviewer"})
    assert c.post(path + "review", json=body).is_success
    assert data(c)["cases"][5]["status"] == "Verified"
    from app.routes import session

    monkeypatch.setattr(session, "utcnow", lambda: now + timedelta(hours=1))
    assert data(c)["cases"][5]["status"] == "Awaiting evidence"
    with Session() as db:
        s = db.scalar(select(Sandbox).where(Sandbox.csrf == c.headers["x-csrf"]))
        key = s.id
        s.expires_at = now
        db.commit()
    assert c.get("findings").status_code == 401
    visit()
    with Session() as db:
        assert db.get(Sandbox, key) is None


def test_intake_and_handover(monkeypatch):
    c = visit()
    d = data(c)
    (option,) = d["intake"]
    body = dict(evidence_id=option["id"], owner="Oliver Reed", priority="High", due=d["today"])
    assert visit().post("findings", json=body).status_code == 404
    c.post("simulate", json={"role": "viewer"})
    assert c.post("findings", json=body).status_code == 403
    c.post("simulate", json={"role": "analyst"})
    case = c.post("findings", json=body).json()["id"]
    assert c.post("findings", json=body).status_code == 409
    assert data(c)["intake"] == []
    assert c.post(
        f"findings/{case}/assign", json=dict(owner="Mia Chen", version=1, due=d["today"])
    ).is_success
    assert data(c)["cases"][-1]["owner"] == "Mia Chen"
    monkeypatch.setattr(work, "demo", False)
    sample = dict(
        schema_version=1,
        asset_id="LAB-021",
        source="local-lab",
        collected_at=utcnow().isoformat(),
        software=[dict(product_id="papertrail-reader", version="4.7.0")],
    )
    assert c.post("evidence/preview", json=sample).is_success
    assert not data(c)["intake"]
    assert c.post("evidence/import", json=sample).is_success
    assert data(c)["intake"][0]["asset"] == "LAB-021"
    sample["collected_at"] = utcnow().isoformat()
    sample["software"][0]["version"] = "4.10.0"
    assert c.post("evidence/import", json=sample).is_success
    assert not data(c)["intake"]


def test_practice_replay_isolated_from_client_work():
    c = visit()
    baseline = data(c)
    initial = baseline["cases"][0]
    guide = c.post("demo/guide", json={}).json()["id"]
    assert c.post("demo/guide", json={}).json()["id"] == guide
    path = f"findings/{guide}/"
    assert (
        visit()
        .post(
            path + "start",
            json={
                "version": 1,
                "owner": "Mia Chen",
                "due": baseline["today"],
            },
        )
        .status_code
        == 404
    )
    assert c.post(
        path + "start",
        json={
            "version": 1,
            "owner": "Mia Chen",
            "due": baseline["today"],
        },
    ).is_success
    assert c.post(
        path + "record-fix", json={"version": 2, "note": "Installed lab update"}
    ).is_success
    evidence = c.post(path + "sample", json={"kind": "fresh"}).json()["id"]
    assert c.post(path + "verify", json={"version": 3, "evidence_id": evidence}).json()["eligible"]
    second = c.post("demo/guide", json={}).json()["id"]
    assert guide != second
    current = data(c)
    assert current["cases"][0] == initial
    assert current["report"] == baseline["report"]
    assert [f["status"] for f in current["guided_cases"]] == ["Verified", "Open"]
    assert c.get(path + "report.pdf").is_success
    assert c.post("simulate", json={"role": "viewer"}).is_success
    assert c.post("demo/guide", json={"restart": True}).status_code == 403


def test_product_specific_samples_and_seeded_evidence():
    c = visit()
    d = data(c)
    endpoint = next(f for f in d["cases"] if f["code"] == "EG-1044")
    path = f"findings/{endpoint['id']}/"
    result = c.post(path + "sample", json={"kind": "fresh"}).json()
    assert result["snapshot"]["software"] == [
        {"product_id": "windows-11-24h2", "version": "26100.2005"}
    ]
    assert c.post(
        path + "verify", json={"version": endpoint["version"], "evidence_id": result["id"]}
    ).json()["eligible"]
    pdf = pymupdf.open(stream=c.get(path + "report.pdf").content, filetype="pdf")
    assert "26100.1000" in pdf[0].get_text() and "26100.2005" in pdf[0].get_text()
    assert any(v["result"]["code"] == "stale" for v in d["decisions"])
    assert c.post("organisation", json={"organisation_id": d["orgs"][1]["id"]}).is_success
    coral = data(c)
    regression = next(f for f in coral["cases"] if f["code"] == "EG-2051")
    assert regression["status"] == "Open"
    assert any(
        event["action"] == "Reopened" and event["finding_id"] == regression["id"]
        for event in coral["events"]
    )
    assert any(
        decision["finding_id"] == regression["id"] and decision["result"]["eligible"]
        for decision in coral["decisions"]
    )
