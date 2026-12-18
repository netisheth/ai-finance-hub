"""Exercise the Ask My Cards UI in a running Streamlit app with Playwright.

Capture the component's outgoing questions and supply synthetic responses.
No live inference, provider keys, issuer documents or Pinecone index needed.
"""
import os

from playwright.sync_api import expect, sync_playwright


def check(browser, width, height):
    page = browser.new_page(viewport={"width": width, "height": height}, has_touch=width < 500)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(os.environ.get("APP_URL", "http://localhost:8501"))
    frame = page.locator('iframe[title$="finance_hub"]')
    app = frame.content_frame
    app.locator('[data-act="ask:-1"]').click(timeout=15000)
    scope = app.locator('[data-change="scope"]')
    prompt = app.locator("#freeAsk")
    expect(scope).to_have_value("-1")
    # Replace only the transport in this browser, leaving the real chat UI active.
    app.locator("body").evaluate("""() => {
      window.sent = [];
      dispatchQuestion = message => window.sent.push(message);
    }""")

    def request():
        return app.locator("body").evaluate("() => window.sent.at(-1)")

    def reply(req, **data):
        frame.evaluate("""(el, reply) => el.contentWindow.postMessage(
          {type:'streamlit:render', args:{reply}}, location.origin
        )""", {"id": req["id"], **data})

    prompt.fill("   ")
    expect(app.locator("#send")).to_be_disabled()
    app.locator('[data-act="question:0"]').click()
    first = request()
    assert first["scope"] == -1 and "foreign transaction fee" in first["question"]
    expect(app.locator(".loadingAnswer")).to_be_visible()
    expect(app.locator("#send")).to_be_disabled()
    reply(first, answer="Example answer [2].", sources=[
        dict(n=1, card="Card A", title="Terms", page=5, score=0.78, cited=False),
        dict(n=2, card="Card B", title="Guide", page=21, score=0.74, cited=True, quote="Example quote."),
    ])
    app.locator(".cite").click()
    expect(app.locator(".ref")).to_be_focused()
    expect(app.locator(".ref")).to_contain_text("[2] Card B · Guide, p. 21")
    expect(app.locator(".ref blockquote")).to_have_text("Example quote.")
    expect(app.locator(".source tbody tr td:last-child")).to_have_text(["No", "Yes"])
    app.locator(".source summary").click()
    expect(app.locator(".ref")).to_be_hidden()

    scope.select_option("2")
    prompt.fill("What trip delay coverage does the Citi Double Cash have?")
    prompt.press("Enter")
    second = request()
    assert second["scope"] == 2 and second["id"] != first["id"]
    reply(first, error="Stale reply")
    reply(second, refusal="Not in the documents.", reason="Insufficient evidence.")
    expect(app.locator(".declined")).to_contain_text("Not in the documents.")
    expect(app.locator(".chatError")).to_have_count(0)
    expect(app.locator(".exchange .reply > b")).to_have_text(["All 4 cards", "Citi Double Cash"])

    prompt.fill("Another question")
    app.locator("#send").click()
    third = request()
    reply(third, error="Provider unavailable.")
    expect(app.locator(".chatError")).to_contain_text("Provider unavailable.")
    app.get_by_text("Try again", exact=True).click()
    retry = request()
    assert retry == {**third, "id": retry["id"]} and retry["id"] != third["id"]
    reply(retry, refusal="Not in the documents.", reason="Insufficient evidence.")
    app.get_by_text("Clear chat", exact=True).click()
    assert request()["clear"] is True
    expect(app.locator(".exchange")).to_have_count(0)
    expect(scope).to_have_value("2")
    expect(prompt).to_have_value("")
    assert app.locator("#viewport").evaluate("e => e.scrollWidth <= e.clientWidth")
    assert not errors, errors
    print(f"{width}x{height}: citations, scope, stale replies, refusal, errors, retry and clear passed")
    page.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None)
        for size in [(1366, 720), (390, 844)]:
            check(browser, *size)
        browser.close()
