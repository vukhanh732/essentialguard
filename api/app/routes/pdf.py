from io import BytesIO
from textwrap import wrap

from app.domain.rules import SYDNEY
from app.routes.work import Finding, context, get_db, one, workspace
from fastapi import APIRouter, Depends, Response
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

router = APIRouter()


@router.get("/findings/{id}/report.pdf")
def case(id: str, s=Depends(context), db=Depends(get_db)):
    return render(workspace(db, s), one(db, Finding, s, id))


@router.get("/reports/summary.pdf")
def summary(s=Depends(context), db=Depends(get_db)):
    return render(workspace(db, s))


def render(data, f=None):
    stream = BytesIO()
    c = Canvas(stream, pagesize=A4)
    name = next(o.name for o in data["orgs"] if o.id == data["org"])

    def header():
        c.setFillColor("#14263d")
        c.rect(0, 735, 596, 108, fill=1, stroke=0)
        c.setFillColorRGB(1, 1, 1)
        c.setFont("Helvetica-Bold", 20)
        c.drawString(40, 790, "EssentialGuard  /  " + name)
        c.setFont("Helvetica", 11)
        c.drawString(
            40,
            759,
            ("Evidence record" if f else "Outstanding actions")
            + data["now"].astimezone(SYDNEY).strftime("     %d %b %Y, %H:%M %Z"),
        )
        c.setFillColor("#475569")
        c.drawString(
            40,
            32,
            "Synthetic data • Selected checks only"
            if data["demo"]
            else "Local lab • Selected checks only",
        )
        c.drawRightString(550, 32, f"Page {c.getPageNumber()}")
        return 700

    y = header()

    def line(value, bold=False):
        nonlocal y
        for part in wrap(str(value), 72 if bold else 85)[:3]:
            if y < 70:
                c.showPage()
                y = header()
            c.setFont("Helvetica-Bold" if bold else "Helvetica", 12 if bold else 10)
            c.setFillColor("#006b61" if bold else "#14263d")
            c.drawString(40, y, part)
            y -= 18
        y -= 7

    if f:
        line(f.code + "   " + f.title, True)
        line(f"{f.status}   /   {f.owner or 'Unassigned'}   /   Due {f.due}")
        decision = next((v for v in data["decisions"] if v.finding_id == f.id), None)
        if f.kind == "application":
            for title, id in [
                ("Before", f.before_id),
                ("Checked", decision and decision.evidence_id),
            ]:
                if not id:
                    continue
                e = next(e for e in data["evidence"] if e.id == id)
                a = e.snapshot
                line(
                    title
                    + "   /   "
                    + a["asset_id"]
                    + "   /   "
                    + next(
                        (
                            p["version"]
                            for p in a["software"]
                            if p["product_id"] == "papertrail-reader"
                        ),
                        "Missing",
                    ),
                    True,
                )
                line(a["collected_at"] + "   " + a["source"])
                line("Reference " + id)
                line("SHA-256 " + e.digest)
        attempt = next((a for a in data["attempts"] if a.finding_id == f.id), None)
        if attempt:
            line(f"{attempt.actor}   {attempt.at.isoformat()}")
            line((attempt.review or {}).get("basis", attempt.note)[:180])
            if attempt.review:
                line("Expires " + attempt.review["expires_at"])
        if decision:
            line(
                decision.policy_reference
                + "   /   "
                + decision.rule_version
                + "   /   "
                + decision.minimum,
                True,
            )
            line(decision.actor + "   " + decision.at.isoformat())
            line(decision.result["reason"])
        line("Limited to this observation. Installation history and patch timeliness are unknown.")
    else:
        cases = [v for v in data["cases"] if v.status != "Verified"]
        line(
            f"{len(cases)} unresolved   /   {sum(v.overdue for v in cases)} overdue   /   {sum(v.status == 'Awaiting evidence' for v in cases)} awaiting evidence",
            True,
        )
        line("Overdue means past the Sydney due date. Both subsets can overlap.")
        for v in cases:
            if y < 140:
                c.showPage()
                y = header()
            line(v.code + "   " + v.title, True)
            line(
                f"{v.owner or 'Unassigned'}   /   {v.status}   /   Due {v.due}   "
                + ("OVERDUE" if v.overdue else "")
            )
            line(v.observation)
    c.save()
    return Response(
        stream.getvalue(),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{f.code if f else "summary"}.pdf"'},
    )
