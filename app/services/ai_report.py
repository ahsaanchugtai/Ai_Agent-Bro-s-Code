"""
AI Report Generator
--------------------
Website analysis ke results Groq (Llama 3.3 70B, free) ko dete hain,
wo ek professional report likhta hai + best package recommend karta hai.
"""

import json
import httpx
from app.config import settings

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

PACKAGES = """
1. Starter Package: Professional Website, Domain & Hosting, WhatsApp Integration, Contact Form, Basic SEO, Google Maps
2. Business Package: Starter + Admin Dashboard, Customer Management, Reports, Appointment System
3. Growth Package: Business + Branding, Logo, Business Cards, Social Media Kit
4. Premium Package: Growth + Facebook/Instagram/Google Ads, Landing Pages, Analytics
5. Enterprise Package: Premium + AI Chatbot, CRM, Email/WhatsApp Automation, API Integrations
"""


async def generate_report(business_name: str, category: str, analysis: dict) -> dict:
    if not settings.groq_api_key:
        raise ValueError("GROQ_API_KEY .env file mein set nahi hai")

    prompt = f"""Tum ek digital marketing consultant ho. Neeche ek business ka website analysis diya hai.

Business Name: {business_name}
Category: {category}
Website Analysis: {json.dumps(analysis, ensure_ascii=False)}

Humari agency (Bro's Code) ke packages:
{PACKAGES}

Sirf JSON return karo (koi extra text nahi), is exact format mein:
{{
  "summary": "2-3 sentence mein business ki online presence ka honest assessment (Roman Urdu mein)",
  "key_problems": ["problem 1", "problem 2", "problem 3"],
  "recommended_package": "package ka naam",
  "recommendation_reason": "1-2 sentence mein kyun (Roman Urdu mein)"
}}"""

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            GROQ_URL,
            headers={
                "Authorization": f"Bearer {settings.groq_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": "llama-3.3-70b-versatile",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.4,
                "response_format": {"type": "json_object"},
            },
        )
        resp.raise_for_status()
        data = resp.json()

    content = data["choices"][0]["message"]["content"]
    return json.loads(content)