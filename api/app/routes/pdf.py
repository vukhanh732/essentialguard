from datetime import date, datetime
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
        draw_evidence_record(c, data, f, y)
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


def australian_time(value):
    return value.astimezone(SYDNEY).strftime("%d %b %Y, %H:%M %Z").lstrip("0")


def draw_evidence_record(canvas, data, finding, top):
    ink, teal, muted = "#14263d", "#006b61", "#475569"

    def text(value, x, y, width=80, size=10, colour=ink, bold=False, limit=4):
        canvas.setFillColor(colour)
        canvas.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        lines = wrap(str(value), width=width)
        if len(lines) > limit:
            lines = lines[:limit]
            lines[-1] = lines[-1].rstrip() + "…"
        for part in lines:
            canvas.drawString(x, y, part)
            y -= size + 5
        return y

    y = text(finding.code, 40, top, size=12, bold=True, colour=teal)
    y = text(finding.title, 40, y - 3, width=47, size=17, bold=True)
    due = finding.due.strftime("%d %b %Y").lstrip("0") if finding.due else "Unscheduled"
    y = text(
        f"{finding.status}   /   Owner: {finding.owner or 'Unassigned'}   /   Due: {due}",
        40,
        y - 2,
        colour=muted,
    )
    if finding.parent_id:
        y = text("Guided practice record", 40, y, colour=muted)

    decision = next((v for v in data["decisions"] if v.finding_id == finding.id), None)
    attempt = next((a for a in data["attempts"] if a.finding_id == finding.id), None)
    policy = next(p for p in data["policies"] if p["id"] == finding.policy_id)
    historical = decision and finding.status != "Verified" and decision.result.get("eligible")
    y = text("Decision summary", 40, y - 17, size=12, bold=True)
    if historical:
        y = text(
            "Case reopened or returned to review. The previous decision is shown for reference.",
            40,
            y - 1,
            colour=muted,
        )
    if decision:
        y = text(decision.result["observation"], 40, y - 1, colour=teal, bold=True)
        y = text(decision.result["reason"], 40, y - 1, width=94)
        y = text(f"{decision.actor}   /   {australian_time(decision.at)}", 40, y - 1, colour=muted)
    else:
        y = text("No evidence decision recorded.", 40, y - 1, colour=muted)

    snapshots = []
    if finding.kind == "application":
        y = text("Inventory comparison", 40, y - 14, size=12, bold=True)
        evidence = {e.id: e for e in data["evidence"]}
        snapshots = [
            ("Original", evidence[finding.before_id]),
            (
                "Previous check" if historical else "Checked",
                evidence.get(decision.evidence_id) if decision else None,
            ),
        ]
        for column, (heading, item) in enumerate(snapshots):
            x = 40 + column * 264
            canvas.setFillColor("#eff5f5" if column else "#f3f6f9")
            canvas.roundRect(x, y - 115, 250, 114, 6, stroke=0, fill=1)
            line = text(heading, x + 11, y - 18, bold=True)
            if not item:
                text("No snapshot checked yet", x + 11, line - 3, colour=muted)
                continue
            snapshot = item.snapshot
            installed = next(
                (
                    p["version"]
                    for p in snapshot["software"]
                    if p["product_id"] == policy["product_id"]
                ),
                "Missing",
            )
            line = text(installed, x + 11, line - 1, width=24, size=14, bold=True, limit=1)
            line = text(
                f"{snapshot['asset_id']} / {policy['product']}",
                x + 11,
                line - 1,
                width=39,
                size=9,
                limit=2,
            )
            line = text(
                australian_time(datetime.fromisoformat(snapshot["collected_at"])),
                x + 11,
                line,
                size=9,
                colour=muted,
            )
            text(f"Source: {snapshot['source']}", x + 11, line, size=9, colour=muted)
        y -= 119

    if attempt:
        y = text(
            "Access review submission" if attempt.review else "Remediation note",
            40,
            y - 15,
            size=11,
            bold=True,
        )
        y = text(f"{attempt.actor}   /   {australian_time(attempt.at)}", 40, y - 1, colour=muted)
        message = attempt.review["basis"] if attempt.review else attempt.note
        y = text(message, 40, y, width=94, limit=2)
        if attempt.review:
            y = text(
                "Expires " + australian_time(datetime.fromisoformat(attempt.review["expires_at"])),
                40,
                y,
                colour=muted,
            )

    y = text("Technical evidence", 40, y - 14, size=11, bold=True)
    reference = (
        decision.policy_reference
        if decision
        else "LAB-ADM-01 v1"
        if finding.kind == "manual"
        else policy["reference"]
    )
    revision = (
        decision.rule_version
        if decision
        else "independent-review-v1"
        if finding.kind == "manual"
        else "numeric-v1"
    )
    minimum = (
        decision.minimum
        if decision
        else "Independent review"
        if finding.kind == "manual"
        else policy["minimum"]
    )
    y = text(
        f"Policy {reference}   /   Rule {revision}   /   Baseline {minimum}",
        40,
        y,
        size=9,
        colour=muted,
    )
    for heading, item in snapshots:
        if item:
            y = text(f"{heading} snapshot {item.id}", 40, y, size=8, colour=muted)
            y = text(f"SHA-256 {item.digest}", 40, y, size=8, colour=muted)
    text(
        "Scope: selected checks only. Inventory does not establish installation history or patch timeliness."
        if finding.kind == "application"
        else "Scope: the submitted access request and its independent review.",
        40,
        y - 6,
        width=103,
        size=8,
        colour=muted,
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
