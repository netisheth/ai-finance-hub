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
    expect(app.locator(".responseScope")).to_have_count(0)
    expect(app.locator("#send")).to_be_disabled()
    quote = 'Example <em>quote</em> & "terms".'
    reply(first, card=None, answer="Example [1][3] and [4]. " + "Long answer. " * 60, sources=[
        dict(n=1, card="Amex Gold", title="Terms", page=5, cited=True, quote="First."),
        dict(n=2, card="Discover it", title="Terms", page=6, cited=False, score=0.78),
        dict(n=3, card="Amex Gold", title="Guide", page=21, cited=True, quote=quote),
        dict(n=4, card="Citi Double Cash", title="Agreement", page=9, cited=True, quote="Last."),
    ])
    expect(app.locator(".responseScope")).to_have_text("Search scope · All 4 cards")
    expect(app.locator(".citedCards")).to_have_text("Cited Amex Gold and Citi Double Cash")
    summary = app.locator(".source summary")
    expect(summary.locator(".sourceToggle")).to_have_text("View sources (3)")
    # Sources must be reachable without scrolling through a long answer on mobile.
    assert summary.evaluate("""e => {
        const box = e.getBoundingClientRect();
        const log = e.closest('#history').getBoundingClientRect();
        const answer = e.closest('.reply').querySelector('.responseCopy').getBoundingClientRect();
        return box.top >= log.top && box.bottom <= Math.min(log.bottom, answer.top);
    }""")
    app.locator('[data-act="source:0-3"]').click()
    ref = app.locator(".ref").nth(1)
    expect(ref).to_be_focused()
    expect(ref).to_contain_text("[3] Amex Gold · Guide, p. 21")
    expect(ref.locator("blockquote")).to_have_text(quote)
    expect(app.locator(".ref")).to_have_count(3)
    expect(app.locator(".source table")).to_have_count(0)
    expect(app.locator(".source")).not_to_contain_text("0.78")
    summary.click()
    expect(ref).to_be_hidden()

    # Detection narrowed the search even though the selector still says all cards.
    prompt.fill("What trip delay coverage does the Citi Double Cash have?")
    prompt.press("Enter")
    second = request()
    assert second["scope"] == -1 and second["id"] != first["id"]
    reply(first, error="Stale reply")
    refusal = "I couldn’t verify this in the saved Citi Double Cash documents."
    reason = "Check the latest card terms or contact the issuer to confirm."
    reply(second, card="Citi Double Cash", refusal=refusal, reason=reason)
    expect(app.locator(".declined")).to_contain_text(refusal)
    expect(app.locator(".declined")).to_contain_text(reason)
    expect(app.locator(".chatError")).to_have_count(0)
    expect(app.locator(".responseScope")).to_have_text([
        "Search scope · All 4 cards", "Search scope · Citi Double Cash",
    ])
    expect(scope).to_have_value("-1")

    scope.select_option("2")
    prompt.fill("Another question")
    app.locator("#send").click()
    third = request()
    assert third["scope"] == 2
    reply(third, error="Provider unavailable.")
    expect(app.locator(".chatError")).to_contain_text("Provider unavailable.")
    expect(app.locator(".responseScope")).to_have_count(2)
    app.get_by_text("Try again", exact=True).click()
    retry = request()
    assert retry == {**third, "id": retry["id"]} and retry["id"] != third["id"]
    reply(retry, card="Citi Double Cash", answer="Example [1].", sources=[
        dict(n=1, card="Citi Double Cash", title="Agreement", page=2, cited=True, quote="Example."),
    ])
    expect(app.locator(".citedCards").last).to_have_text("Cited Citi Double Cash")
    expect(app.locator(".responseScope").last).to_have_text("Search scope · Citi Double Cash")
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
        for size in [(1366, 720), (390, 844), (320, 650)]:
            check(browser, *size)
        browser.close()
