from playwright.sync_api import sync_playwright
import json

BASE = "http://localhost:4173"

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 1440, "height": 960})
    captured = {}
    page.on("request", lambda r: captured.update(body=r.post_data) if r.url.endswith("/query") and r.method == "POST" else None)
    page.goto(f"{BASE}/profile")
    page.get_by_placeholder("e.g. Sunita Devi").fill("Ramesh Kumar")
    page.get_by_placeholder("e.g. 34").fill("40")
    page.locator("select").nth(0).select_option("Man")
    page.locator("select").nth(1).select_option("OBC")
    page.get_by_role("button", name="Continue").click()
    page.locator("select").nth(0).select_option("Maharashtra")
    page.get_by_role("button", name="Rural", exact=True).click()
    page.get_by_placeholder("e.g. 4").fill("5")
    page.get_by_role("button", name="Continue").click()
    page.get_by_placeholder("e.g. Small farmer, Street vendor, Student, Carpenter").fill("Small farmer")
    page.locator("select").nth(0).select_option("Below Rs. 1 lakh (BPL)")
    page.get_by_role("button", name="Continue").click()
    page.wait_for_timeout(600)
    print("after continue2, action button:", page.get_by_role("button", name="Run Eligibility Assessment").count())
    page.locator("select").nth(0).select_option("Up to Class 10")
    page.locator("label", has_text="Land Ownership Records").click()
    page.get_by_placeholder("e.g. Owns 2 acres of agricultural land, or has a municipality vending ID card...").fill(
        "I own 2 acres of cultivable agricultural land in a rural area. I have land ownership records and a bank account."
    )
    page.locator('button:has-text("Run Eligibility Assessment")').dispatch_event("click")
    page.wait_for_url("**/results", timeout=150000)
    body = json.loads(captured["body"])
    prof = body["profile"]
    print("URL:", page.url)
    print("education:", prof["education_level"], "| docs:", prof["available_documents"])
    print("has land notes:", "cultivable" in body["description"])
    print("submitted docs include land:", "Land Ownership Records" in prof["available_documents"])
    b.close()
