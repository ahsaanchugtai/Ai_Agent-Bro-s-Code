"""
WhatsApp Link Generator
--------------------------
WhatsApp par bina permission bulk-automated messages bhejna account-ban
ka risk hai. Isliye safe tareeqa: ek fixed, proven template use karte
hain (AI se nahi likhwate, taake message hamesha consistent rahe), aur
ek "WhatsApp Web" link banate hain jisme wo message pehle se bhara hota
hai — tum sirf ek click karke "Send" dabate ho.
"""

import urllib.parse
from app.services.country_codes import get_dial_code


def generate_whatsapp_message(sender_name: str, demo_url: str) -> dict:
    """
    Fixed template — sender ka naam aur demo link dynamic hain (jo bhi
    user login hai, usi ka naam message mein aayega).
    """
    message = f"""Hello! I hope you're doing well.
My name is {sender_name}, and I'm reaching out on behalf of Bro's Code.
I came across your business and felt there was a great opportunity to strengthen your online presence. Nowadays, many customers discover businesses through Google and social media, and a professional website along with the right digital solutions can help attract more customers and build credibility.
We offer complete digital solutions, including:
• Professional Business Websites
• Online Booking & Appointment Systems
• Custom Business Management Systems
• AI Automation Solutions
• Branding & Logo Design
• SEO & Performance Optimization
We've already created a FREE, no-obligation demo website for your business — you can check it out here:
{demo_url}
There's absolutely no commitment — it's simply an opportunity for you to see what's possible.
If you'd like to learn more, just reply to this message on WhatsApp. We'd be delighted to discuss how we can help your business grow.
Thank you! 🌹
{sender_name}
Bro's Code"""

    return {"message": message}


def build_wa_link(phone: str, message: str, country_code: str | None = None) -> str:
    """
    Phone number + message se WhatsApp DESKTOP APP ka direct link banata
    hai — agar tumhare computer mein WhatsApp app install hai, ye seedha
    usi mein khulega (browser tab mein nahi).

    country_code: lead ke shehar/desh se pata chala ISO code (jaise 'PK',
    'GB') — isse sahi dial code (92, 44, etc) lagaya jata hai, kisi ek
    desh ka number hardcode nahi kiya gaya.
    """
    clean_phone = "".join(ch for ch in phone if ch.isdigit())
    dial_code = get_dial_code(country_code)

    if dial_code and clean_phone.startswith("0"):
        clean_phone = dial_code + clean_phone[1:]
    elif dial_code and not clean_phone.startswith(dial_code):
        clean_phone = dial_code + clean_phone

    encoded_message = urllib.parse.quote(message)
    return f"whatsapp://send?phone={clean_phone}&text={encoded_message}"
