import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.getenv("CHROME"))
    page = b.new_page(viewport={"width": 1380, "height": 940})
    page.set_default_timeout(7000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1:5173")

    def click(label):
        page.get_by_role("button", name=label, exact=True).first.click()

    def see(label):
        page.get_by_text(label, exact=False).first.wait_for()

    see("$9,933.73")
    page.locator("tbody button").first.click()
    see("Original · row")
    click("Escalate")
    see("Escalated")
    click("Audit trail")
    see("Open →")
    click("Overview")
    page.get_by_label("carrier", exact=True).select_option("ATLAS")
    see("$2,190.76")
    click("Reset filters")
    see("$9,933.73")
    click("Reports")
    see("Copy draft")
    with page.expect_download() as download:
        click("Full PDF")
    assert download.value.path().read_bytes().startswith(b"%PDF")
    click("Copilot")
    click("Total at risk")
    see("USD 9933.73")
    click("Data health")
    click("Simulate dirty feed")
    see("Dirty feed complete")
    page.locator("details").last.locator("summary").click()
    box = page.locator("textarea").last
    box.fill(box.input_value().replace("invalid", "1250"))
    click("Validate & replay")
    see("Replay complete")
    click("Import data")
    for s in ["erp", "tracking", "billing"]:
        page.get_by_label(s, exact=True).set_input_files(
            Path(__file__).resolve().parents[1]
            / "data"
            / "samples"
            / "golden"
            / (s + ".json")
        )
    click("Validate files")
    click("Confirm replacement & analyze")
    see("$160.00")
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(600)
    assert page.evaluate("document.body.scrollWidth<=innerWidth")
    assert not errors, errors
    print("Browser smoke passed")
    b.close()
