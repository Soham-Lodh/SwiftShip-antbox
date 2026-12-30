"""Exercise the report examples without opening a Gmail account or sending email."""

from pathlib import Path
import os
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.getenv("CHROME"))
    ctx = b.new_context(
        viewport={"width": 1440, "height": 960},
        permissions=["clipboard-read", "clipboard-write"],
    )
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(8000)
    ctx.route(
        "https://mail.google.com/**",
        lambda route: route.fulfill(
            content_type="text/html", body="Compose navigation intercepted"
        ),
    )
    page.goto("http://127.0.0.1:5173")

    def click(name):
        page.get_by_role("button", name=name, exact=True).first.click()

    for s in ("erp", "tracking", "billing"):
        page.get_by_label(s, exact=True).set_input_files(
            Path(__file__).resolve().parents[1]
            / "data"
            / "samples"
            / "dirty"
            / (s + ".csv")
        )
    page.locator("input[type=datetime-local]").fill("2026-12-30T00:00")
    click("Validate files")
    click("Generate report")
    click("Reports")
    assert page.locator(".draft-picker option").count() == 122
    for i, order in enumerate(["SS-0119", "SS-0180", "SS-0189"]):
        page.locator(".case-tools").nth(i).get_by_text("Email draft").click()
        dialog = page.get_by_role("dialog")
        subject = dialog.locator(".draft-subject strong").inner_text()
        body = dialog.locator(".draft-body").inner_text()
        assert order in subject
        for label, expected in [
            ("Copy body", body),
            ("Copy subject", subject),
            ("Copy draft", "Subject: " + subject + "\n\n" + body),
        ]:
            dialog.get_by_text(label, exact=True).click()
            assert page.evaluate("navigator.clipboard.readText()") == expected
        with page.expect_popup() as tab:
            dialog.get_by_text("Open in Gmail").click()
        gmail = tab.value
        assert parse_qs(urlparse(gmail.url).query) == {
            "su": [subject],
            "body": [body],
            "fs": ["1"],
            "view": ["cm"],
        }
        gmail.close()
        page.bring_to_front()
        click("Close draft")
        page.locator(".case-tools").nth(i).get_by_text("Explain with copilot").click()
        reply = page.locator(".bubble.assistant").nth(i)
        expect(reply).to_contain_text("Next step:")
        expect(reply).to_contain_text(order)
        click("Minimize assistant")
    click("Exceptions")
    page.locator("tbody").get_by_text("Email draft").first.click()
    click("Close draft")
    page.locator("tbody button").first.click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_text("Email draft").click()
    dialog.get_by_text("Open in Gmail").wait_for()
    dialog.get_by_text("Explain with copilot").click()
    expect(page.locator(".bubble.assistant").nth(3)).to_contain_text("Next step:")
    assert not errors, errors
    print("Case actions passed")
    b.close()
