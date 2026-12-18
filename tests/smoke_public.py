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
    panel = app.locator("#qa")
    examples = panel.locator(".suggestion")
    selector = panel.get_by_label("Ask about", exact=True)
    for scope in range(-1, 4):
        selector.select_option(str(scope))
        expect(examples).to_have_count(3)
        for index in range(3):
            prompt = examples.nth(index).inner_text()
            examples.nth(index).click()
            expect(panel.locator(".reply")).to_contain_text("Saved example")
            expect(panel.locator(".userText")).to_have_text(prompt)
            expect(panel.locator(".source table")).to_have_count(0)
            if panel.locator(".declined").count():
                expect(panel.locator(".declined")).to_contain_text("Not in the documents.")
            else:
                expect(panel.locator(".responseCopy")).to_be_visible()
                panel.locator(".cite").first.click()
                expect(panel.locator(".ref").first).to_be_visible()
                assert "p. null" not in panel.inner_text()
            if scope == -1 and index == 0:
                expect(panel.locator(".responseCopy")).to_contain_text("3%")
                expect(panel.locator(".ref").first).to_contain_text("American Express")
                expect(panel.locator(".ref").first).to_contain_text("p. 21")
                expect(panel.locator(".ref").last).to_contain_text("p. 5")
                assert panel.locator("#history").evaluate("e => e.scrollHeight <= e.clientHeight + 1")
                if os.getenv("SMOKE_DIR"):
                    out = Path(os.environ["SMOKE_DIR"])
                    out.mkdir(exist_ok=True, parents=True)
                    panel.screenshot(path=out / f"wallet-{width}.png")
            if scope == -1 and index == 1:
                expect(panel.locator(".declined")).to_contain_text("Not in the documents.")
            assert app.locator("body").evaluate("e => e.scrollWidth <= innerWidth")
            panel.get_by_role("button", name="Clear chat", exact=True).click()
            expect(panel.locator(".exchange")).to_have_count(0)

    # Each benefit link must select the intended card and open a saved example.
    for card in range(4):
        app.get_by_text("Compare card benefits", exact=True).click()
        app.locator(f'[data-act="benefit:{card}"]').click()
        expect(selector).to_have_value(str(card))
        expect(panel.locator(".reply").last).to_contain_text("Saved example")
        expect(panel.locator(".exchange").last.locator(".cite").first).to_be_visible()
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
