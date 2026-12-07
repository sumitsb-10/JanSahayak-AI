"""Capture real screenshots of the running JanSahayak AI app.

Requires the FastAPI backend on :8000 and the Vite dev server on :5173.
Usage: python submission/tools/capture_screenshots.py
"""
from __future__ import annotations

import os
import pathlib
import sys

from playwright.sync_api import Page, sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "submission" / "screenshots"
BASE = os.getenv("DEMO_BASE_URL", "http://localhost:4173")


def shot(page: Page, name: str, full: bool = False) -> None:
    page.wait_for_timeout(700)
    page.screenshot(path=str(OUT / name), full_page=full)
    print(f"saved {name}")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(
            viewport={"width": 1440, "height": 960},
            device_scale_factor=2,
        )
        page = context.new_page()
        page.set_default_timeout(45_000)

        # 1. Landing page
        page.goto(f"{BASE}/", wait_until="networkidle")
        shot(page, "01-landing.png")
        shot(page, "01-landing-full.png", full=True)

        # 2. Dashboard (live /schemes + /cases calls)
        page.goto(f"{BASE}/dashboard", wait_until="networkidle")
        page.wait_for_timeout(1500)
        shot(page, "02-dashboard.png", full=True)

        # 3. Scheme discovery
        page.click('a[href="/schemes"]')
        page.wait_for_timeout(1200)
        shot(page, "03-scheme-discovery.png", full=True)

        # 4. Citizen profile wizard, filled with a real farmer scenario
        page.click('a[href="/profile"]')
        page.get_by_placeholder("e.g. Sunita Devi").fill("Ramesh Kumar")
        page.get_by_placeholder("e.g. 34").fill("40")
        page.locator("select").nth(0).select_option("Man")
        page.locator("select").nth(1).select_option("OBC")
        shot(page, "04-profile-step1.png", full=True)

        page.get_by_role("button", name="Continue").click()
        page.locator("select").nth(0).select_option("Maharashtra")
        page.get_by_role("button", name="Rural", exact=True).click()
        page.get_by_placeholder("e.g. 4").fill("5")
        page.get_by_role("button", name="Continue").click()

        page.get_by_placeholder("e.g. Small farmer, Street vendor, Student, Carpenter").fill(
            "Small farmer"
        )
        page.locator("select").nth(0).select_option("Below Rs. 1 lakh (BPL)")
        page.get_by_role("button", name="Continue").click()

        page.locator("select").nth(0).select_option("Up to Class 10")
        page.locator("label", has_text="Land Ownership Records").click()
        page.get_by_placeholder(
            "e.g. Owns 2 acres of agricultural land, or has a municipality vending ID card..."
        ).fill(
            "I own 2 acres of cultivable agricultural land in a rural area. "
            "I have land ownership records and a bank account."
        )
        shot(page, "05-profile-step4.png", full=True)

        # 5. Run the real assessment against the live backend.
        # dispatch_event avoids Playwright re-resolving the button after React
        # swaps its label to "Running AI Assessment...".
        page.locator('button:has-text("Run Eligibility Assessment")').dispatch_event("click")
        page.wait_for_url("**/results", timeout=150_000)
        page.wait_for_timeout(1200)
        shot(page, "06-eligibility-results.png", full=True)

        # Mobile view of the results page (React state still active)
        page.set_viewport_size({"width": 430, "height": 900})
        page.wait_for_timeout(700)
        shot(page, "06b-mobile-results.png", full=True)
        page.set_viewport_size({"width": 1440, "height": 960})
        page.wait_for_timeout(500)

        # 6-8. Navigate client-side so the React state (active result) is preserved
        page.click('a[href="/evidence"]')
        page.wait_for_timeout(900)
        shot(page, "07-evidence-explorer.png", full=True)

        page.click('a[href="/documents"]')
        page.wait_for_timeout(900)
        shot(page, "08-document-readiness.png", full=True)

        page.click('a[href="/guide"]')
        page.wait_for_timeout(900)
        shot(page, "09-application-guide.png", full=True)

        page.click('a[href="/cases"]')
        page.wait_for_timeout(1200)
        shot(page, "10-my-cases.png", full=True)

        context.close()
        browser.close()

    print(f"done: {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
