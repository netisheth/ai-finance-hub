"""Optional browser check. Start the examples-only demo on localhost:8501 first.

Requires Playwright and its Chromium browser. CHROME_PATH selects another Chromium.
Only loopback addresses are supported to keep this check away from deployed apps.
"""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright, expect


def check(browser, width, height):
    page = browser.new_page(viewport={"width": width, "height": height})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f'http://127.0.0.1:{int(os.getenv("DEMO_PORT", "8501"))}')
    app = page.frame_locator('iframe[title$="finance_hub"]')
    expect(app.get_by_role("heading", name="Household overview")).to_be_visible(timeout=30000)
    expect(app.get_by_text("$6,765.39", exact=True).first).to_be_visible()
    app.get_by_role("button", name="Ask my cards", exact=True).click()
    expect(app.locator("#freeAsk")).to_have_count(0)
    expect(app.locator('input[type="file"]')).to_have_count(0)
    first = app.locator(".suggestion").first
    first.click()
    expect(app.locator(".reply")).to_contain_text("Saved example")
    expect(app.locator(".responseCopy")).to_contain_text("3%")
    app.locator(".cite").first.click()
    expect(app.locator(".ref").first).to_contain_text("p. 21")
    expect(app.locator(".ref").first).to_contain_text("American Express")
    expect(app.locator(".source table")).to_have_count(0)
    if os.getenv("SMOKE_DIR"):
        page.screenshot(path=Path(os.environ["SMOKE_DIR"]) / f"wallet-{width}.png")
    app.get_by_role("button", name="Clear chat", exact=True).click()
    expect(app.locator(".exchange")).to_have_count(0)
    app.locator(".suggestion").nth(1).click()
    expect(app.locator(".declined")).to_contain_text("Not in the documents.")
    for i in range(4):
        app.get_by_role("button", name="Clear chat", exact=True).click()
        app.get_by_label("Ask about", exact=True).select_option(str(i))
        first.click()
        expect(app.locator(".reply")).to_contain_text("Saved example")
        expect(app.locator(".responseCopy")).to_be_visible()
        app.locator(".cite").first.click()
        expect(app.locator(".ref").first).to_be_visible()
        assert "p. null" not in app.locator(".ref").first.inner_text()
        assert app.locator("body").evaluate("e => e.scrollWidth <= innerWidth")
    for title in ("Overview", "Explore", "Opportunities", "My wallet"):
        app.get_by_role("link", name=title, exact=True).click()
        heading = "Household overview" if title == "Overview" else title
        expect(app.get_by_role("heading", name=heading).first).to_be_visible()
    assert not errors, errors
    page.close()
    print(f"{width} x {height} passed")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None)
        for viewport in ((1440, 900), (390, 844)):
            check(browser, *viewport)
        browser.close()
