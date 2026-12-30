import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.getenv("CHROME"))
    context = b.new_context(viewport={"width": 1380, "height": 940})
    page = context.new_page()
    page.set_default_timeout(int(os.getenv("BROWSER_TIMEOUT_MS", "7000")))
    errors = []
    page.on("pageerror", lambda e: (print(e), errors.append(str(e))))
    page.goto(os.getenv("APP_URL", "http://localhost:5173"))
    page.locator(".pitch").get_by_role("link", name="Start scan").click()

    def click(label):
        page.get_by_role("button", name=label, exact=True).first.click()

    def see(label):
        page.get_by_text(label, exact=False).first.wait_for()

    see("Import your data")
    assert page.evaluate("!sessionStorage.swift")
    click("Open SwiftShip assistant")
    page.get_by_label("Question").fill("SLA full form")
    click("Send")
    see("Service Level Agreement")
    assert page.evaluate("!sessionStorage.swift")
    click("Minimize assistant")
    page.reload()
    page.wait_for_timeout(500)
    if os.getenv("SAVE_SCREENSHOTS"):
        page.screenshot(path="intake.png", full_page=True)
    for name in ["erp", "tracking", "billing"]:
        page.get_by_label(name, exact=True).set_input_files(
            Path(__file__).resolve().parents[1]
            / "backend" / "data"
            / "samples"
            / "dirty"
            / (name + ".csv")
        )
    page.locator("input[type=datetime-local]").fill("2026-12-30T00:00")
    click("Validate files")
    click("Generate report")
    page.locator(".verification").wait_for(state="hidden")
    page.locator(".metrics").wait_for()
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
    click("Data health")
    page.get_by_text("Workspace history",exact=True).click()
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
    click("Open SwiftShip assistant")

    def delayed(route):
        response = route.fetch()
        page.wait_for_timeout(800)
        route.fulfill(response=response)

    page.route("**/api/chat?*", delayed, times=1)
    page.get_by_label("Question").fill("Total at risk")
    click("Send")
    click("Overview")
    click("Minimize assistant")
    click("Open SwiftShip assistant")
    see("USD 9933.73")
    click("Reports")
    click("Minimize assistant")
    click("Open SwiftShip assistant")
    see("USD 9933.73")
    page.reload()
    click("Open SwiftShip assistant")
    see("USD 9933.73")
    page.get_by_label("Question").fill("What about Atlas?")
    click("Send")
    see("2190.76")
    page.wait_for_timeout(500)
    replies = page.locator(".bubble.assistant")
    assert replies.count() == 2
    assert (
        replies.first.bounding_box()["y"]
        > page.locator(".threadTitle").bounding_box()["y"] + 40
    )
    assert replies.last.bounding_box()["y"] > replies.first.bounding_box()["y"]
    if os.getenv("SAVE_SCREENSHOTS"):
        page.screenshot(path="chat.png")
    for question, expected in [
        ("What is the final analysis", "Total identified exposure"),
        ("What the orphan records say", "6 records have no matching"),
        ("what to do now", "Check the unmatched bills"),
        ("who are you", "SwiftShip’s operations assistant"),
        ("What is SLA", "Service Level Agreement"),
        ("what is this sla actually explain that term", "Service Level Agreement"),
        ("What is our SLA breach rate", "eligible orders breached"),
        ("Tell me a joke about football", "scoped to the SwiftShip Control Tower"),
        ("this is f***u***c***k", "Please rephrase your question professionally"),
    ]:
        page.get_by_label("Question").fill(question)
        click("Send")
        see(expected)
    assert page.locator(".footnotes details").count() >= 4
    click("Minimize assistant")
    fresh = page.context.new_page()
    fresh.goto(page.url)
    fresh.get_by_text("Import your data", exact=False).first.wait_for()
    assert fresh.evaluate("!sessionStorage.swift && !sessionStorage.thread")
    fresh.set_viewport_size({"width": 390, "height": 844})
    assert fresh.evaluate("document.body.scrollWidth<=innerWidth")
    if os.getenv("SAVE_SCREENSHOTS"):
        fresh.screenshot(path="mobile.png", full_page=True)
    fresh.close()
    click("Data health")
    click("Simulate dirty feed")
    see("Dirty feed complete")
    page.locator("details").last.locator("summary").click()
    box = page.locator("details[open] textarea").last
    box.fill(box.input_value().replace("invalid", "1250"))
    click("Validate & replay")
    see("Replay complete")
    click("Open SwiftShip assistant")
    see("2190.76")
    click("Minimize assistant")
    click("New report")
    for s in ["erp", "tracking", "billing"]:
        page.get_by_label(s, exact=True).set_input_files(
            Path(__file__).resolve().parents[1]
            / "backend" / "data"
            / "samples"
            / "golden"
            / (s + ".json")
        )
    click("Validate files")
    click("Confirm replacement & analyze")
    page.locator(".verification").wait_for(state="hidden")
    page.locator(".metrics").wait_for()
    see("$160.00")
    assert page.evaluate("!sessionStorage.thread")
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(600)
    assert page.evaluate("document.body.scrollWidth<=innerWidth")
    click("Open SwiftShip assistant")
    click("What is the final analysis?")
    see("USD 160.00")
    click("Hide conversation")
    assert not errors, errors
    print("Browser smoke passed")
    b.close()
