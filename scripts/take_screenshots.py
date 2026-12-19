"""Capture the real four-card UI in Chromium. No model calls or account credentials.

Launch Streamlit first. Install Playwright and its Chromium browser, or set CHROME_PATH.
Override APP_URL if the local app is on a different port.
"""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parents[1] / "docs/images/four-cards"
URL = os.environ.get("APP_URL", "http://localhost:8501")
PAGES = ("Overview", "Explore", "Opportunities", "My wallet")


def capture(browser, phone=False):
    width, height = (390, 844) if phone else (1440, 900)
    page = browser.new_page(viewport={"width": width, "height": height},
                            device_scale_factor=2 if phone else 1, has_touch=phone)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(URL)
    app = page.frame_locator('iframe[title$="finance_hub"]')
    app.get_by_role("heading", name="Household overview").wait_for()
    app.get_by_text("$6,765.39", exact=True).first.wait_for()
    body = app.locator("body")
    body.evaluate("e => document.fonts.ready.then(() => true)")
    for index, title in enumerate(PAGES):
        page.set_viewport_size({"width": width, "height": height})
        if index:
            app.get_by_role("link", name=title, exact=True).click()
            app.get_by_role("heading", name=title, exact=True).first.wait_for()
        if title == "My wallet":
            app.locator("#freeAsk").wait_for()
            app.get_by_text("Compare card benefits", exact=True).click()
        if title == "Explore":
            app.locator('[data-change="category"]').select_option("Shopping")
            app.locator(".categoryDetail").wait_for()
        page.mouse.move(1, 1)
        viewport = app.locator("#viewport")
        viewport.evaluate("e => e.scrollTop = 0")
        size = viewport.evaluate("e => [e.scrollWidth, e.scrollHeight]")
        assert size[0] <= width, (title, size[0], width)
        if phone and title == "Opportunities":
            continue
        # Streamlit wraps the app in an iframe. Grow the viewport to include the footer.
        page.set_viewport_size({"width": width, "height": size[1]})
        body.evaluate("e => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done(true))))")
        name = ("phone-" if phone else "") + title.lower().replace("my ", "")
        page.screenshot(path=OUT / f"{name}.png", animations="disabled")
        print(name, width, size[1])
    assert not errors, errors
    page.close()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None)
        capture(browser)
        capture(browser, phone=True)
        browser.close()
