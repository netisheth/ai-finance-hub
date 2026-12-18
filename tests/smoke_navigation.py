"""Exercise the real Streamlit frame without provider calls or private data.

Start Streamlit, then run python tests/smoke_navigation.py with Playwright
and Chromium installed. APP_URL and CHROME_PATH override the local defaults.
"""
import os
from decimal import Decimal

from playwright.sync_api import expect, sync_playwright


def dollars(text):
    return Decimal(text.replace("$", "").replace(",", ""))


def check(browser, width, height):
    page = browser.new_page(viewport={"width": width, "height": height}, has_touch=width < 500)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(os.environ.get("APP_URL", "http://localhost:8501"))
    app = page.frame_locator('iframe[title$="finance_hub"]')
    viewport = app.locator("#viewport")
    expect(app.get_by_text("$6,765.39", exact=True).first).to_be_visible(timeout=15000)

    def click(action):
        app.locator(f'[data-act="{action}"]').first.click()

    def bottom():
        # A locator click auto-scrolls even in a broken frame. Use a real wheel
        # event and check visibility before any further interaction.
        page.mouse.move(width * 0.8, height * 0.62)
        page.mouse.wheel(0, 5000)
        expect(app.locator("footer")).to_be_in_viewport(ratio=0.95)
        assert viewport.evaluate("e => e.scrollWidth <= e.clientWidth")

    def check_other():
        display = app.locator(".monthValue")
        bars = app.locator(".monthBars button")
        expect(bars).to_have_count(12)
        values = [dollars(s.split(" · ")[1]) for s in bars.evaluate_all(
            "els => els.map(el => el.getAttribute('aria-label'))"
        )]
        total = dollars(display.inner_text())
        assert sum(values) == total == Decimal("28995.80"), (sum(values), total)
        for i, amount in enumerate(values):
            bars.nth(i).click()
            assert dollars(display.inner_text()) == amount
        click("monthBar:year")
        assert dollars(display.inner_text()) == total

    bottom()
    click("nav:1")
    expect(app.locator(".count")).to_have_text("73")
    bottom()
    click("next")
    expect(app.locator(".pager")).to_contain_text("Page 2 of 10")
    app.locator("button.txRow").first.click()
    expect(app.locator("dialog")).to_be_visible()
    page.keyboard.press("Escape")
    click("monthBar:year")
    app.locator('[data-change="category"]').select_option("Other")
    check_other()
    click("reset")
    click("nav:2")
    for index, count in enumerate([24, 2, 12, 2, 12]):
        click(f"issue:{index}")
        click(f"evidence:{index}")
        expect(app.locator(".count")).to_have_text(str(count))
        bottom()
        if count > 8:
            click("next")
            expect(app.locator(".pager")).to_contain_text("Page 2")
            bottom()
        click(f"issue:{index}")
        expect(app.locator("#detail")).to_be_in_viewport()

    click("nav:3")
    bottom()
    app.locator(".benefits summary").click()
    bottom()
    expect(app.locator(".benefitRow").last).to_be_in_viewport()
    click("nav:1")
    expect(app.locator("header")).to_be_in_viewport()
    viewport.focus()
    page.keyboard.press("End")
    expect(app.locator("footer")).to_be_in_viewport()
    assert not errors, errors
    print(f"{width}x{height}: scrolling, paging, category totals, all findings and wallet passed")
    page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None)
        for size in [(1366, 720), (390, 844)]:
            check(browser, *size)
        browser.close()
