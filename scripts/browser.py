import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.getenv("CHROME"))
    context = b.new_context(viewport={"width": 1380, "height": 940})
    page = context.new_page()
    page.set_default_timeout(7000)
    errors = []
    page.on("pageerror", lambda e: (print(e), errors.append(str(e))))
    page.goto("http://127.0.0.1:5173")

    def click(label):
        page.get_by_role("button", name=label, exact=True).first.click()

    def see(label):
        page.get_by_text(label, exact=False).first.wait_for()

    see("Import your data")
    assert page.evaluate("!sessionStorage.swift")
    page.wait_for_timeout(500)
    if os.getenv("SAVE_SCREENSHOTS"):
        page.screenshot(path="intake.png", full_page=True)
    for name in ["erp", "tracking", "billing"]:
        page.get_by_label(name, exact=True).set_input_files(
            Path(__file__).resolve().parents[1]
            / "data"
            / "samples"
            / "dirty"
            / (name + ".csv")
        )
    page.locator("input[type=datetime-local]").fill("2026-12-30T00:00")
    click("Validate files")
    click("Generate report")
    see("$9,933.73")
    see("Risk composition")
    page.wait_for_timeout(400)
    page.evaluate("window.scrollTo(0,0)")
    if os.getenv("SAVE_SCREENSHOTS"):
        page.screenshot(path="report.png")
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
    click("Overview")
    click("Copilot")
    see("USD 9933.73")
    page.reload()
    click("Copilot")
    see("USD 9933.73")
    page.get_by_label("Question").fill("What about Atlas?")
    click("Send")
    see("2190.76")
    if os.getenv("SAVE_SCREENSHOTS"):
        page.screenshot(path="chat.png")
    fresh = page.context.new_page()
    fresh.goto(page.url)
    fresh.get_by_text("Import your data", exact=False).first.wait_for()
    assert fresh.evaluate("!sessionStorage.swift && !sessionStorage.thread")
    fresh.set_viewport_size({"width": 390, "height": 844})
    assert fresh.evaluate("document.body.scrollWidth<=innerWidth")
    fresh.close()
    click("Data health")
    click("Simulate dirty feed")
    see("Dirty feed complete")
    page.locator("details").last.locator("summary").click()
    box = page.locator("details[open] textarea").last
    box.fill(box.input_value().replace("invalid", "1250"))
    click("Validate & replay")
    see("Replay complete")
    click("Copilot")
    see("2190.76")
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
    assert page.evaluate("!sessionStorage.thread")
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(600)
    assert page.evaluate("document.body.scrollWidth<=innerWidth")
    assert not errors, errors
    print("Browser smoke passed")
    b.close()
