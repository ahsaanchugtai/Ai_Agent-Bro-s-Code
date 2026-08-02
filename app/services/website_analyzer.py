"""
Website Analyzer
-----------------
Kisi bhi business ki website ka URL le kar check karta hai:
- Website load hoti hai ya nahi
- Mobile responsive hai ya nahi (viewport tag)
- WhatsApp button/link hai ya nahi
- SEO basics (title, meta description) hain ya nahi
- HTTPS (secure) hai ya nahi
- Load time kitna hai
"""

import re
import time
import httpx
from bs4 import BeautifulSoup

EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")


async def analyze_website(url: str | None) -> dict:
    if not url:
        return {
            "has_website": False,
            "issues": ["Koi website hi nahi hai — sabse bada opportunity"],
        }

    if not url.startswith("http"):
        url = "https://" + url

    result = {"has_website": True, "url": url, "issues": []}

    try:
        start = time.time()
        async with httpx.AsyncClient(
            timeout=15, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}
        ) as client:
            resp = await client.get(url)
        load_time = round(time.time() - start, 2)

        result["load_time_seconds"] = load_time
        result["is_https"] = url.startswith("https")
        result["status_code"] = resp.status_code

        if not result["is_https"]:
            result["issues"].append("HTTPS (secure connection) nahi hai")
        if load_time > 3:
            result["issues"].append(f"Website slow hai ({load_time}s load time)")

        soup = BeautifulSoup(resp.text, "html.parser")

        # Mobile responsive check
        viewport = soup.find("meta", attrs={"name": "viewport"})
        result["mobile_responsive"] = viewport is not None
        if not viewport:
            result["issues"].append("Mobile responsive nahi hai")

        # WhatsApp check
        page_text = resp.text.lower()
        result["has_whatsapp"] = "wa.me" in page_text or "whatsapp" in page_text
        if not result["has_whatsapp"]:
            result["issues"].append("WhatsApp button/link nahi hai")

        # SEO basics
        title = soup.find("title")
        result["has_title"] = bool(title and title.text.strip())
        meta_desc = soup.find("meta", attrs={"name": "description"})
        result["has_meta_description"] = bool(
            meta_desc and meta_desc.get("content", "").strip()
        )
        if not result["has_title"] or not result["has_meta_description"]:
            result["issues"].append("Basic SEO missing (title/description tags)")

        # Email dhoondne ki koshish (agar business ki purani website hai
        # to "Contact Us" jaisi jagah email mil sakti hai)
        email_match = EMAIL_REGEX.search(resp.text)
        if email_match:
            result["found_email"] = email_match.group(0)

    except Exception as e:
        result["issues"].append(f"Website load nahi ho rahi (error: {str(e)[:100]})")
        result["load_failed"] = True

    return result