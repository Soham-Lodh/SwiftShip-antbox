"""Check routes, motion preferences, loader timing and sample drill-down."""
import os
from playwright.sync_api import sync_playwright, expect

origin = os.getenv("APP_URL", "http://localhost:5173").rstrip("/")
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROME"))
    page = browser.new_page(viewport={"width":390,"height":844})
    errors=[]
    page.on("pageerror",lambda error:errors.append(str(error)))
    page.set_default_timeout(15000)
    assert page.goto(origin+"/unknown/route").status == 404
    page.get_by_role("link",name="Back home").click()
    page.get_by_role("button",name="Pause motion").click()
    expect(page.locator(".highway")).to_have_css("animation-play-state","paused")
    page.get_by_role("button",name="Toggle navigation").click()
    page.get_by_role("navigation").get_by_text("FAQ").click()
    page.locator("#faq summary").first.click()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.locator(".pitch a").first.click()
    page.get_by_text("Import your data").wait_for()
    assert not page.evaluate("sessionStorage.swift")
    page.route("**/api/sample?*",lambda r:r.fulfill(status=422,json={"detail":"Please check the source files."}),times=1)
    page.get_by_text("View demo").click()
    page.get_by_text("Please check the source files.",exact=False).first.wait_for()
    expect(page.locator(".verification")).to_have_count(0)

    def delay(route):
        response=route.fetch()
        page.wait_for_timeout(500)
        assert page.locator(".verification").is_visible()
        assert not page.locator(".departing").count()
        route.fulfill(response=response)

    page.route("**/api/dashboard?*",delay,times=1)
    page.get_by_text("View demo").click()
    page.locator(".departing").wait_for()
    assert not page.locator(".carrier-list").count()
    page.get_by_text("Risk composition").wait_for()
    expect(page.locator(".verification")).to_have_count(0)
    assert not page.locator("nav").get_by_text("Audit trail").count()
    assert not page.get_by_role("button",name="Import guide").count()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.locator(".carrier-list button").filter(has_text="ATLAS").press("Enter")
    expect(page.get_by_label("carrier",exact=True)).to_have_value("ATLAS")
    page.get_by_role("button",name="New report").click()
    page.get_by_text("Start a new scan").wait_for()
    page.get_by_role("button",name="Overview").click()
    expect(page.get_by_label("carrier",exact=True)).to_have_value("ATLAS")
    page.emulate_media(reduced_motion="reduce")
    page.goto(origin)
    expect(page.locator(".highway")).to_have_css("animation-name","none")
    # The homepage demo must import all three bundled files automatically,
    # in a separate tab without replacing the original workspace.
    original_workspace = page.evaluate("sessionStorage.swift")
    with page.expect_popup() as popup:
        page.get_by_role("link", name="View demo").click()
    demo = popup.value
    demo.set_default_timeout(30000)
    demo.on("pageerror", lambda error: errors.append(str(error)))
    demo.get_by_text("Risk composition").wait_for()
    assert demo.evaluate("sessionStorage.swift") != original_workspace
    assert page.evaluate("sessionStorage.swift") == original_workspace
    expect(demo.get_by_role("button", name="Reports", exact=True)).to_be_visible()
    demo.get_by_role("button", name="Reports", exact=True).click()
    expect(demo.get_by_role("heading", name="Reports", exact=True)).to_be_visible()
    demo.reload()
    demo.get_by_text("Risk composition").wait_for()
    assert demo.evaluate("sessionStorage.swift") != original_workspace
    demo.close()
    assert not errors,errors
    browser.close()
    print("Landing and verification passed")
