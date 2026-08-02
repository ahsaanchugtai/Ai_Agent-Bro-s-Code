"""
Email Composer
----------------
Lead ke AI report aur demo link ko dekh kar ek professional, English mein
cold email likhta hai (client ko bhejne ke liye) — Groq (free) use karta hai.
"""

import json
import httpx
from app.config import settings

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"


AGENCY_SERVICES = """
Bro's Code is a full-service digital agency. We don't just build websites —
we provide complete digital transformation:
- Website Development (business sites, e-commerce, landing pages)
- Custom Web Applications (admin dashboards, CRM, management systems,
  booking systems, inventory & billing)
- UI/UX Design
- AI Automation (chatbots, WhatsApp automation, workflow automation)
- Branding & Social Media (logo, brand identity, social setup)
- Digital Marketing (Facebook/Google Ads, SEO, content marketing)
- Hosting, deployment & ongoing technical support
"""


async def compose_email(business_name: str, category: str, ai_report: dict, demo_url: str) -> dict:
    if not settings.groq_api_key:
        raise ValueError("GROQ_API_KEY .env file mein set nahi hai")

    key_problems = ai_report.get("key_problems", [])

    instruction = f"""You are a professional business development consultant at a
digital agency called "Bro's Code". Write a professional cold outreach email
in English to a local business, following this EXACT structure and tone:

---
Hello [Business Name],

I hope you're doing well.

We came across your [category] and noticed an opportunity to strengthen
your online presence and make it easier for potential customers to learn
about your services.

To demonstrate what we can offer, we've created a free, no-obligation demo
website for your business, which you can view here:
[demo link]

At Bro's Code, we provide complete digital solutions for businesses, including:

- Professional websites
- Custom software and management systems
- Branding and design
- Digital marketing
- AI automation solutions

If you find the demo interesting, we'd be happy to schedule a brief call to
discuss how we can create a solution tailored to your business's needs.

We look forward to hearing your thoughts.

Best regards,
Bro's Code Team
---

Business Name: {business_name}
Category: {category}
Their current issues (use this to make the "opportunity" line specific and
genuine, not generic): {json.dumps(key_problems, ensure_ascii=False)}
Demo link to include: {demo_url}

Keep the exact structure, tone, and bullet-list format shown above. Only
personalize the opportunity line based on their specific issues, and use
their actual business name and category naturally.

Return ONLY JSON in this exact format (no extra text):
{{"subject": "short professional subject line", "body": "full email body with proper paragraph breaks and bullet points using - "}}"""

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            GROQ_URL,
            headers={
                "Authorization": f"Bearer {settings.groq_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": "llama-3.3-70b-versatile",
                "messages": [{"role": "user", "content": instruction}],
                "temperature": 0.6,
                "response_format": {"type": "json_object"},
            },
        )
        resp.raise_for_status()
        data = resp.json()

    content = data["choices"][0]["message"]["content"]
    return json.loads(content)
