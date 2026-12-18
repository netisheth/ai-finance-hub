"""Retake the screenshots in docs/images/screenshots/.

Start the dashboard first (streamlit run app/classic.py), then run:

    uv run --no-project --with playwright python scripts/classic_screenshots.py

Options (environment variables):
    APP_URL      where the dashboard runs (default http://localhost:8501)
    CHROME_PATH  a Chrome or Chromium binary, if Playwright's own browser is not installed

Streamlit scrolls inside the page, so a normal "full page" screenshot only shows the top.
This script measures the content height and grows the window to fit before each shot.
"""
import asyncio
import os
from pathlib import Path

from playwright.async_api import async_playwright

URL = os.environ.get("APP_URL", "http://localhost:8501").rstrip("/")
OUT = Path(__file__).resolve().parent.parent / "docs" / "images" / "screenshots"
WIDTH = 1440

# (file name, path and query, optional button to click after loading)
# "00-hero" is only the top of Home, at a normal window size, for the README.
SHOTS = [
    ("00-hero", "/?hh=H2", None),
    ("01-home-young-family", "/?hh=H2", None),
    ("02-home-single-professional", "/?hh=H1", None),
    ("03-home-retired-couple", "/?hh=H3", None),
    ("04-explore", "/explore?hh=H2", None),
    ("05-explore-groceries", "/explore?hh=H2&cat=Groceries", None),
    ("06-recurring-and-fees", "/recurring?hh=H2", None),
    ("07-card-rewards", "/card-rewards?hh=H2", None),
    ("08-recap-month", "/recap?hh=H2", None),
    ("09-recap-year", "/recap?hh=H2", "Year"),
    ("10-transactions", "/transactions?hh=H2", None),
]


async def content_height(page) -> int:
    return await page.evaluate(
        """() => {
            const m = document.querySelector('[data-testid="stMain"]') || document.body;
            return Math.max(m.scrollHeight, document.body.scrollHeight);
        }"""
    )


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    launch = {"executable_path": os.environ["CHROME_PATH"]} if os.environ.get("CHROME_PATH") else {}
    async with async_playwright() as p:
        browser = await p.chromium.launch(**launch)
        only = os.environ.get("ONLY")  # e.g. ONLY=09 retakes just the shots whose name starts with 09
        for name, path, click in SHOTS:
            if only and not name.startswith(only):
                continue
            page = await browser.new_page(viewport={"width": WIDTH, "height": 1000}, device_scale_factor=2)
            await page.goto(URL + path)
            await page.wait_for_selector('[data-testid="stMain"]')
            await page.wait_for_timeout(7000)
            if click:
                await page.locator('[data-testid="stButtonGroup"]').get_by_text(click, exact=True).first.click()
                await page.wait_for_timeout(7000)
            text = await page.inner_text("body")
            if "Traceback" in text:
                print(f"!! {name}: the page shows an error")
            height = 900 if name == "00-hero" else min(await content_height(page) + 40, 9000)
            await page.set_viewport_size({"width": WIDTH, "height": height})
            await page.wait_for_timeout(2500)
            await page.screenshot(path=str(OUT / f"{name}.png"))
            print(f"saved {name}.png ({WIDTH}x{height})")
            await page.close()
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
