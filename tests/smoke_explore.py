"""Run python tests/smoke_explore.py against a running Streamlit app with Playwright.

Uses the synthetic household only. APP_URL and CHROME_PATH override local defaults.
"""
import os

from playwright.sync_api import expect, sync_playwright


def check(browser, width, height):
    page = browser.new_page(viewport={"width": width, "height": height}, has_touch=width < 500)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(os.environ.get("APP_URL", "http://localhost:8501"))
    app = page.frame_locator('iframe[title$="finance_hub"]')
    detail = app.locator(".categoryDetail")
    category = app.locator('[data-change="category"]')
    expect(app.get_by_text("$6,765.39", exact=True).first).to_be_visible(timeout=15000)

    def click(action):
        app.locator(f'[data-act="{action}"]').first.click()

    def totals(amount, count):
        expect(detail.locator(".monthValue")).to_have_text(amount)
        expect(app.locator(".ledger .count")).to_have_text(str(count))
        assert app.locator("#viewport").evaluate("e => e.scrollWidth <= e.clientWidth")

    click("nav:1")
    click("filterCat:Shopping")
    totals("$1,155.60", 21)
    expect(detail.locator(".monthBars button")).to_have_count(12)
    click("monthBar:22")
    totals("$1,477.29", 26)
    click("monthBar:23")
    click("split:merchant")
    expect(detail.locator(".note")).to_contain_text("Target")
    expect(detail.locator(".note")).to_contain_text("$214.64")
    expect(detail.locator(".rankRow").first).to_contain_text("60.9%")
    click("merchant:Amazon.com")
    totals("$704.07", 16)
    expect(app.locator(".ledger .merch strong")).to_have_text(["Amazon.com"] * 8)
    click("merchant:Amazon.com")

    click("split:card")
    click("filterCard:3")
    totals("$761.03", 13)
    expect(app.locator('[data-change="card"]')).to_have_value("3")
    click("filterCard:3")
    click("split:member")
    click("filterMember:Sara")
    totals("$880.71", 16)
    expect(app.locator('[data-change="member"]')).to_have_value("Sara")
    click("filterMember:Sara")
    totals("$1,155.60", 21)

    click("split:merchant")
    category.select_option("Subscriptions")
    totals("$270.91", 10)
    expect(detail.locator(".note")).to_contain_text("Amazon Prime")
    expect(detail.locator(".note")).to_contain_text("$139")

    # A longer merchant list should never push the chart away from its total.
    def chart_gap():
        return detail.evaluate("""panel => {
          const box = selector => panel.querySelector(selector).getBoundingClientRect();
          return box('.historyPlot').top - box('.changeText').bottom;
        }""")

    gap = chart_gap()
    assert 0 <= gap <= 24, gap
    detail.locator("summary").click()
    expect(detail.locator(".rankRow").last).to_be_visible()
    assert abs(chart_gap() - gap) < 1
    app.locator("#search").fill("no such merchant")
    expect(app.locator(".ledger .count")).to_have_text("0")
    expect(app.locator("button.txRow")).to_have_count(0)
    click("reset")
    expect(category).to_have_value("")
    expect(app.locator("#search")).to_have_value("")
    expect(app.locator(".ledger .count")).to_have_text("73")
    expect(detail).to_have_count(0)

    click("nav:2")
    click("issue:1")
    expect(app.locator("#detail .number")).to_have_text("$215.88")
    click("evidence:1")
    expect(app.locator(".ledger .merch strong")).to_have_text(["Netflix", "Netflix"])
    expect(app.locator(".chargeEvidence > .spread .money")).to_have_text("$42.98")
    click("exploreCategory:Subscriptions")
    totals("$270.91", 10)
    expect(detail.locator(".note")).to_contain_text("Amazon Prime")
    assert not errors, errors
    print(f"{width}x{height}: Explore totals, breakdowns, insights and reset passed")
    page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None)
        for size in [(1366, 720), (390, 844)]:
            check(browser, *size)
        browser.close()
