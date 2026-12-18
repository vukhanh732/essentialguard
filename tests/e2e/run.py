import os
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROME"))
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(3500)
    page.goto("http://localhost:8000/", wait_until="networkidle")
    page.emulate_media(reduced_motion="reduce")
    page.get_by_role("heading", name="Verify Windows remediation with evidence").wait_for()

    def click(label):
        page.get_by_text(label, exact=True).first.click()

    click("Open work queue")
    page.screenshot(path="docs/screenshots/queue.png")
    click("Try a sample case")
    page.get_by_text("Step 1 of 5", exact=True).wait_for()
    page.get_by_role("heading", name="Confirm the finding").wait_for()
    page.get_by_text("Where to look", exact=True).click()
    page.get_by_role("link", name="Original inventory snapshot").wait_for()
    click("Start work")
    page.get_by_role("heading", name="Plan and apply the update").wait_for()
    page.get_by_text("Step 2 of 5", exact=True).wait_for()
    click("Record fix")
    page.get_by_text("Step 3 of 5", exact=True).wait_for()
    click("Check evidence")
    page.get_by_text("This inventory was collected", exact=False).first.wait_for()
    page.get_by_role("heading", name="Collect another inventory").wait_for()
    sample = page.get_by_label("Sample", exact=True)
    sample.select_option("wrong-device")
    click("Check evidence")
    page.get_by_role("heading", name="Confirm the asset ID").wait_for()
    sample.select_option("fresh")
    click("Check evidence")
    page.get_by_role("button", name="Verify and close").wait_for()
    page.get_by_role("heading", name="Review the comparison and sign off").wait_for()
    page.evaluate("window.scrollTo(0, 0)")
    page.screenshot(path="docs/screenshots/comparison.png")
    page.get_by_text("Step 4 of 5", exact=True).wait_for()
    click("Verify and close")
    page.get_by_text("Step 5 of 5", exact=True).wait_for()
    page.get_by_role("link", name="Download evidence record").wait_for()
    page.reload(wait_until="networkidle")
    page.get_by_role("link", name="Download evidence record").wait_for()
    page.evaluate("window.scrollTo(0, 0)")
    page.screenshot(path="docs/screenshots/verified.png")
    assert not errors, errors
    import pymupdf

    with page.expect_download() as download:
        page.get_by_role("link", name="Download evidence record").click()
    pdf = pymupdf.open(download.value.path(), filetype="pdf")
    assert len(pdf) == 1 and "EG-1042" in pdf[0].get_text()
    pdf[0].get_pixmap().save("docs/screenshots/pdf.png")
    assert all(
        part in pdf[0].get_text()
        for part in (
            "Decision summary",
            "Inventory comparison",
            "SHA-256",
            "Papertrail Reader",
            "4.9.1",
        )
    )
    page.get_by_text("Practice run complete", exact=True).wait_for()
    completed_url = page.url
    click("Exit demo")
    page.get_by_role("button", name="Try the 90-second demo").focus()
    page.keyboard.press("Enter")
    page.get_by_text("Step 1 of 5", exact=True).wait_for()
    assert page.url != completed_url
    original_replay = page.url
    click("Restart demo")
    page.wait_for_url(lambda url: url != original_replay and "/findings/" in url)
    guide = urlparse(page.url).path
    page.get_by_text("Step 1 of 5", exact=True).wait_for()
    click("Exit demo")
    click("Open work queue")
    page.get_by_label("Search", exact=True).fill("missing-case")
    page.get_by_text("No matching cases.", exact=False).wait_for()
    click("Clear")
    for width in [360, 390, 768, 1024, 1440]:
        page.set_viewport_size({"width": width, "height": 850})
        for route in [
            "findings",
            "devices",
            "evidence",
            "reports",
            "activity",
            "about",
            "intake",
            guide,
        ]:
            page.goto("http://localhost:8000/" + route.lstrip("/"), wait_until="domcontentloaded")
            page.locator("h1").wait_for()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (width, route)
            if width == 390 and route == "findings":
                page.screenshot(path="docs/screenshots/mobile.png")
            if width == 390 and route == guide:
                page.screenshot(path="docs/screenshots/guide-mobile.png")
            if width == 1440 and route in ("intake", "about"):
                page.screenshot(path=f"docs/screenshots/{route}.png", full_page=True)
            if width == 1440:
                page.evaluate(open("web/node_modules/axe-core/axe.min.js").read())
                issues = page.evaluate(
                    "async()=> (await axe.run()).violations.map(v=>[v.id,v.nodes[0].target])"
                )
                assert not issues, (route, issues)
    assert not errors, errors
    page.goto("http://localhost:8000/findings", wait_until="networkidle")
    click("Review inventory (1)")
    page.locator("form select[name=owner]").select_option("Oliver Reed")
    page.get_by_role("button", name="Create finding").click()
    page.get_by_text("Update Papertrail Reader on OPS-LT-027", exact=True).wait_for()
    intake_url = page.url
    click("Edit assignment")
    page.locator("aside select").select_option("Mia Chen")
    click("Save assignment")
    page.get_by_text("Assignment updated", exact=True).wait_for()
    page.goto(completed_url, wait_until="networkidle")
    click("Restart demo")
    page.get_by_text("Step 1 of 5", exact=True).wait_for()
    assert page.url != completed_url
    page.goto(intake_url, wait_until="networkidle")
    page.get_by_text("Assignment updated", exact=True).wait_for()
    page.goto("http://localhost:8000/findings", wait_until="networkidle")
    page.get_by_text("Review administrative access", exact=False).first.click()
    page.get_by_role("heading", name="Resolution guide").wait_for()
    page.get_by_text("Full checklist", exact=True).click()
    page.get_by_text("Compare request with actual access", exact=True).wait_for()
    click("Submit for review")
    page.get_by_text("Review submitted", exact=True).wait_for()
    page.get_by_label("Simulate role").select_option("reviewer")
    page.locator("select[name=result]").select_option("Approve")
    page.get_by_label("Reviewer comments").fill("Checked the role register")
    click("Save review")
    page.get_by_text("Download evidence record").wait_for()
    page.goto("http://localhost:8000/reports", wait_until="networkidle")
    page.get_by_role("heading", name="Banksia Studio report").wait_for()
    page.get_by_role("heading", name="Case status").wait_for()
    page.get_by_role("heading", name="Case activity").wait_for()
    click("View daily counts")
    assert page.locator(".chart-data tbody tr").count() == 7
    click("View daily counts")
    page.screenshot(path="docs/screenshots/report-web.png")
    with page.expect_download() as summary:
        click("Download PDF")
    report = pymupdf.open(summary.value.path(), filetype="pdf")
    assert len(report) > 1 and all("Banksia Studio" in p.get_text() for p in report)
    report[0].get_pixmap().save("docs/screenshots/summary.png")
    page.get_by_label("Client", exact=True).select_option(label="Coral Works")
    page.get_by_role("heading", name="Coral Works report").wait_for()
    assert page.url.endswith("/reports")
    assert page.get_by_role("link", name="7 Unresolved").is_visible()
    assert page.get_by_role("link", name="3 Verified").is_visible()
    assert not page.get_by_text("EG-1042", exact=False).count()
    with page.expect_download() as coral_summary:
        click("Download PDF")
    coral_report = pymupdf.open(coral_summary.value.path(), filetype="pdf")
    assert "Coral Works" in coral_report[0].get_text()
    assert "Case activity" in coral_report[0].get_text()
    regression = page.get_by_role("link", name="EG-2051 · Update Windows 11 24H2 on CW-LT-010")
    regression.click()
    page.get_by_text("Regression snapshot", exact=True).wait_for()
    page.get_by_text("New inventory fell below the baseline.", exact=False).first.wait_for()
    page.go_back(wait_until="networkidle")
    page.screenshot(path="docs/screenshots/report-coral.png")
    page.get_by_role("link", name="7 Unresolved").click()
    page.get_by_text("Coral Works · Field services").wait_for()
    page.get_by_text("EG-2042", exact=False).wait_for()
    page.get_by_text("EG-2042", exact=False).click()
    page.get_by_text("Analyst permission required.", exact=True).wait_for()
    page.get_by_label("Client", exact=True).select_option(label="Banksia Studio")
    page.get_by_text("Banksia Studio · Design studio").wait_for()
    page.get_by_text("EG-1042", exact=False).wait_for()
    assert not errors, errors
    # Delay and stretch only the display fixture, after all real writes are complete.
    import time

    def slow_workspace(route):
        response = route.fetch()
        payload = response.json()
        payload["cases"][0]["title"] = "Update Papertrail Reader on " + "FIN-" + "A" * 70
        payload["cases"][0]["due"] = "9999-12-31"
        time.sleep(0.35)
        route.fulfill(response=response, json=payload)

    page.route("**/api/v1/findings", slow_workspace)
    page.set_viewport_size({"width": 360, "height": 800})
    page.goto("http://localhost:8000/findings", wait_until="domcontentloaded")
    page.get_by_text("Opening your workspace…").wait_for()
    page.get_by_text("9999", exact=False).first.wait_for()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors, errors
    page.unroute("**/api/v1/findings")
    page.on("dialog", lambda dialog: dialog.accept())
    page.get_by_label("Reset sandbox").click()
    page.get_by_role("button", name="Try a sample case").wait_for()
    assert not page.get_by_text("OPS-LT-027", exact=False).count()
    print(
        "Passed guided replay, evidence decisions, permission boundaries, PDFs, 40 responsive checks and 8 axe scans"
    )
    browser.close()
