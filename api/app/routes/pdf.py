from datetime import date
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
    name = next(o["name"] for o in data["orgs"] if o["id"] == data["org"])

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
            ("Evidence record" if f else "Client summary")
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
        metrics = data["report"]
        line(
            f"{metrics['unresolved']} unresolved   /   {metrics['overdue']} overdue   /   {metrics['awaiting_evidence']} awaiting evidence",
            True,
        )
        line("Overdue means past the Sydney due date. Both subsets can overlap.")
        draw_charts(c, metrics, y)
        y -= 174
        line("Outstanding actions", True)
        cases = [v for v in data["cases"] if v.status != "Verified"]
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


def draw_charts(canvas, metrics, top):
    """Draw vector charts with selectable counts and date labels."""
    ink = "#14263d"
    slate = "#47658b"
    teal = "#006b61"

    def bar(x, y, width, height, colour):
        if width > 0 and height > 0:
            canvas.setFillColor(colour)
            canvas.rect(x, y, width, height, stroke=0, fill=1)

    def label(x, y, value, size=9, colour=ink, bold=False):
        canvas.setFillColor(colour)
        canvas.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        canvas.drawString(x, y, str(value))

    label(40, top - 10, "Case status", 11, bold=True)
    label(40, top - 24, f"{metrics['total']} cases")
    for index, status in enumerate(metrics["statuses"]):
        y = top - 43 - index * 23
        label(40, y, status["label"])
        label(214, y, status["count"], bold=True)
        bar(40, y - 9, 188, 5, "#e7edf2")
        bar(
            40,
            y - 9,
            188 * status["count"] / max(1, metrics["total"]),
            5,
            teal if status["label"] == "Verified" else slate,
        )

    label(260, top - 10, "Case activity", 11, bold=True)
    bar(260, top - 25, 7, 7, slate)
    label(271, top - 25, "Opened")
    bar(323, top - 25, 7, 7, teal)
    label(334, top - 25, "Verified")
    days = metrics["activity"]
    max_count = max(2, *(max(d["opened"], d["verified"]) for d in days))
    scale = 2 * ((max_count + 1) // 2)
    base, height = top - 137, 87
    for tick in (0, scale // 2, scale):
        y = base + height * tick / scale
        label(256, y - 3, tick, 8)
        canvas.setStrokeColor("#d8e0e7")
        canvas.line(272, y, 552, y)
    for i, bucket in enumerate(days):
        x = 278 + i * 39
        for offset, key, colour in [(0, "opened", slate), (14, "verified", teal)]:
            n = bucket[key]
            bar_height = height * n / scale
            bar(x + offset, base, 11, bar_height, colour)
            if n:
                label(x + offset + 3, base + bar_height + 3, n, 8)
        label(x, base - 14, date.fromisoformat(bucket["date"]).strftime("%d %b"), 8)
