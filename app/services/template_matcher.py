"""
Demo Template Matcher
-----------------------
Har category ka ek already-bana hua demo website hota hai
(app/data/demo_templates.json mein list hai). Ye service:
1. Lead ki category dekh kar sahi template dhoondta hai
2. Us template ka screenshot leta hai (agar pehle se na li ho — cache
   karte hain taake baar baar screenshot na leni pade)
3. Live URL + screenshot path return karta hai

Isme koi "click karo, submit karo" wala risky automation nahi hai —
sirf ek already-live website ka URL kholna aur screenshot lena hai,
jo 100% reliable hai.
"""

import json
from pathlib import Path
from difflib import get_close_matches
from playwright.async_api import async_playwright

TEMPLATES_FILE = Path("app/data/demo_templates.json")
TEMPLATE_SCREENSHOTS_DIR = Path("template_screenshots")
TEMPLATE_SCREENSHOTS_DIR.mkdir(exist_ok=True)


def load_templates() -> dict:
    return json.loads(TEMPLATES_FILE.read_text(encoding="utf-8"))


def find_matching_template(category: str) -> dict | None:
    """Category ka naam se best-matching template dhoondta hai."""
    templates = load_templates()
    category_key = category.strip().lower()

    # Exact match
    if category_key in templates and templates[category_key]["live_url"]:
        return {"category": category_key, **templates[category_key]}

    # Close match (jaise "dentist" ko "dental clinic" se match kar de)
    available = [k for k, v in templates.items() if v["live_url"]]
    matches = get_close_matches(category_key, available, n=1, cutoff=0.4)
    if matches:
        return {"category": matches[0], **templates[matches[0]]}

    return None


async def get_template_screenshot(category: str, live_url: str) -> str:
    """
    Template ka screenshot leta hai — agar pehle se li hui hai to
    wahi purani file use kar leta hai (cache), naya nahi leta.
    """
    safe_name = category.replace(" ", "_")
    screenshot_path = TEMPLATE_SCREENSHOTS_DIR / f"{safe_name}.png"

    if screenshot_path.exists():
        return str(screenshot_path)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto(live_url, timeout=30000)
        await page.wait_for_timeout(3000)
        await page.screenshot(path=str(screenshot_path), full_page=True)
        await browser.close()

    return str(screenshot_path)
