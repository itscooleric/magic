"""Optional offline smoke test with Python Playwright and Chromium.

Usage: python3 lab/calculator_browser.py [path/to/calculator.html]
Set CHROMIUM_PATH to use an existing browser binary.
"""

import os
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright


def check(page, url, touch):
    """Replay the manual, including theme changes mid-calculation and mixed input."""
    errors, external = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: external.append(request.url)
            if request.url.startswith(("http:", "https:")) else None)
    page.goto(url)
    result = page.locator("#result")
    tape = page.locator("#tape button")
    activate = page.tap if touch else page.click

    def keypad(sequence):
        for key in sequence:
            activate(f'[data-key="{key}"]')

    keypad("12+3=")
    assert result.inner_text() == "15"
    keypad("*")
    for theme in ("winter", "tokyo", "synthwave"):
        page.select_option("#theme", theme)
        assert page.locator("html").get_attribute("data-theme") == theme
        assert page.locator("#caption").inner_text() == "15 ×"
        assert tape.count() == 1
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    keypad("2=")
    assert page.locator("#tape strong").all_text_contents() == ["30", "15"]
    activate("#tape li:nth-child(2) button")
    keypad("-4=")
    assert result.inner_text() == "11"
    activate("#clear")
    assert tape.count() == 0 and result.inner_text() == "11"
    keypad("/0=")
    assert result.inner_text() == "Error" and tape.count() == 0
    page.keyboard.type("1.59")
    page.keyboard.press("Backspace")
    activate('[data-key="sign"]')
    page.keyboard.type("/3")
    page.keyboard.press("Enter")
    assert result.inner_text() == "−0.5"
    activate('[data-key="AC"]')
    assert tape.count() == 1 and result.inner_text() == "0"
    page.keyboard.type("12+3")
    page.focus("#theme")
    page.select_option("#theme", "winter")
    page.keyboard.type("0")
    page.keyboard.press("Enter")
    assert result.inner_text() == "42"
    page.reload()
    assert tape.count() == 0 and result.inner_text() == "0"
    assert not errors and not external, (errors, external)


if __name__ == "__main__":
    default = Path(__file__).resolve().parents[1] / "example/app/index.html"
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else default
    with sync_playwright() as driver:
        browser = driver.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        for width, touch in [(1200, False), (360, True)]:
            tab = browser.new_page(viewport={"width": width, "height": 820}, has_touch=touch)
            check(tab, target.resolve().as_uri(), touch)
            print(f"{width}px, touch={touch} passed on Chromium {browser.version}")
            tab.close()
        browser.close()
