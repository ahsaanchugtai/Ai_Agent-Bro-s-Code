"""
Email Sender
--------------
Gmail App Password use kar ke email bhejta hai (free — Gmail ki normal
sending limit hai 500 emails/din).

SPAM FIX NOTES (pehle ye email spam mein ja rahi thi, ab fix kiya hai):
1. Screenshot attachment hata di hai. Kisi bhi naye/anjaan business ko
   pehli email mein image/file attach karna spam filters ke liye sabse
   bada red flag hota hai — demo link email ke body mein already hai,
   attachment ki zaroorat nahi.
2. Proper "Message-ID", "Date" aur "Reply-To" headers add kiye hain —
   inke bina Gmail/Outlook jaisi services email ko "incomplete/bulk"
   samajh kar spam mein daal deti hain.
3. HTML + plain-text dono versions bhejte hain ab (pehle sirf plain
   text tha) — spam filters aksar sirf-plain-text ya sirf-HTML wali
   cold emails ko suspicious samajhte hain.

Note: Cold outreach (bilkul anjaan business ko pehli baar email) hamesha
kuch had tak spam risk rakhti hai, chahe technical setup kitna bhi sahi
ho — yeh Gmail ke apne spam-detection algorithms pe depend karta hai jo
sender reputation (naya Gmail account, low sending history) ko bhi dekhte
hain. Sending history/reputation build hone mein thora time lagta hai.
"""

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formatdate, make_msgid
from app.config import settings


def send_email(to_email: str, subject: str, body: str, screenshot_path: str | None = None):
    if not settings.gmail_address or not settings.gmail_app_password:
        raise ValueError("GMAIL_ADDRESS ya GMAIL_APP_PASSWORD .env mein set nahi hai")

    msg = MIMEMultipart("alternative")
    msg["From"] = f"Bro's Code <{settings.gmail_address}>"
    msg["To"] = to_email
    msg["Subject"] = subject
    msg["Reply-To"] = settings.gmail_address
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain="gmail.com")

    # Plain text version
    msg.attach(MIMEText(body, "plain"))

    # Simple HTML version (same content, proper paragraph breaks) — having
    # both parts makes the email look "normal" to spam filters instead of
    # a bare plain-text blast.
    html_body = "".join(f"<p>{line}</p>" for line in body.split("\n") if line.strip())
    msg.attach(MIMEText(html_body, "html"))

    # screenshot_path is intentionally NOT attached anymore (spam risk on
    # cold outreach). Parameter kept so existing calls don't break.

    with smtplib.SMTP("smtp.gmail.com", 587) as server:
        server.starttls()
        server.login(settings.gmail_address, settings.gmail_app_password)
        server.send_message(msg)


def send_plain_notice_email(to_email: str, subject: str, body: str):
    """
    System notices ke liye (jaise password reset link) — koi AI-generated
    marketing content nahi, sirf seedha, simple transactional email.
    """
    send_email(to_email, subject, body, screenshot_path=None)