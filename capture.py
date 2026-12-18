"""Capture the actual application and PDF in a clean synthetic visitor session."""

from pathlib import Path

from playwright.sync_api import sync_playwright

folder = Path(__file__).parent
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 980}, reduced_motion="reduce")
    page.goto("http://localhost:8000/findings", wait_until="networkidle")

    def click(name):
        page.get_by_text(name, exact=True).first.click()

    def capture(name):
        page.screenshot(path=folder / f"{name}.png", full_page=True)

    capture("queue")
    click("Try a sample case")
    click("Start work")
    page.get_by_text("Record fix", exact=True).wait_for()
    capture("work")
    click("Record fix")
    click("Check evidence")
    page.get_by_text("This inventory was collected", exact=False).first.wait_for()
    capture("rejected")
    page.get_by_label("Sample", exact=True).select_option("fresh")
    click("Check evidence")
    page.get_by_text("Verify and close").wait_for()
    capture("comparison")
    click("Verify and close")
    page.get_by_text("Download evidence record").wait_for()
    capture("verified")
    with page.expect_download() as download:
        click("Download evidence record")
    download.value.save_as(folder / "EG-1042.pdf")
    browser.close()
