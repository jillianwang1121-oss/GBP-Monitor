"""Capture privacy-safe screenshots of a locally running GBP Monitor instance."""

import os
from pathlib import Path

from playwright.sync_api import sync_playwright


BASE_URL = os.getenv("GBP_MONITOR_SCREENSHOT_URL", "http://host.docker.internal:8520")
PASSWORD = os.environ["GBP_MONITOR_SCREENSHOT_PASSWORD"]
OUTPUT = Path(os.getenv("GBP_MONITOR_SCREENSHOT_DIR", "/output"))


def sign_in(page, url):
    page.goto(url, wait_until="networkidle")
    page.get_by_label("密码 / Password").fill(PASSWORD)
    page.get_by_role("button", name="登录 / Sign in").click()
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(1500)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)

        desktop = browser.new_context(viewport={"width": 1440, "height": 1000})
        page = desktop.new_page()
        sign_in(page, f"{BASE_URL}/?lang=zh&page=0&direction=sell&amount=10000&mode=reference&auto=0")
        page.screenshot(path=str(OUTPUT / "desktop-market-overview.png"), full_page=True)
        desktop.close()

        mobile = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1)
        page = mobile.new_page()
        sign_in(page, f"{BASE_URL}/?lang=en&page=5&direction=sell&amount=10000&mode=reference&auto=0")
        page.screenshot(path=str(OUTPUT / "mobile-english.png"), full_page=True)
        mobile.close()

        browser.close()


if __name__ == "__main__":
    main()
