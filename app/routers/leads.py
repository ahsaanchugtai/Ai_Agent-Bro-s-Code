import sys
import asyncio
import subprocess
from bson import ObjectId
from fastapi import APIRouter, HTTPException, Depends

from app.models.lead import FindLeadsRequest
from app.services.lead_finder import find_businesses
from app.services.website_analyzer import analyze_website
from app.services.ai_report import generate_report
from app.services.email_composer import compose_email
from app.services.email_sender import send_email
from app.services.whatsapp_link import generate_whatsapp_message, build_wa_link
from app.services.auth import get_current_user, require_admin
from app.database import leads_collection

router = APIRouter(prefix="/leads", tags=["Leads"], dependencies=[Depends(get_current_user)])


@router.post("/find")
async def find_leads(request: FindLeadsRequest, current_user: dict = Depends(get_current_user)):
    """
    Niche + location bhejo, ye businesses dhoondh kar MongoDB mein
    save karega aur duplicate leads skip karega.
    """
    try:
        businesses = await find_businesses(
            request.niche, request.location, request.limit
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    saved = 0
    skipped = 0
    for biz in businesses:
        # Duplicate check: same name + same city pehle se hai to skip karo
        exists = await leads_collection.find_one(
            {"business_name": biz["business_name"], "city": biz["city"]}
        )
        if exists:
            skipped += 1
            continue
        biz["created_by"] = current_user["_id"]
        biz["created_by_name"] = current_user["name"]
        await leads_collection.insert_one(biz)
        saved += 1

    return {
        "found": len(businesses),
        "saved_new": saved,
        "skipped_duplicates": skipped,
    }


@router.get("/")
async def list_leads(status: str | None = None, city: str | None = None):
    """Saare leads dekhne ke liye, chaho to status/city se filter karo."""
    query = {}
    if status:
        query["status"] = status
    if city:
        query["city"] = city

    leads = await leads_collection.find(query).to_list(length=500)
    for lead in leads:
        lead["_id"] = str(lead["_id"])
    return leads


@router.post("/{lead_id}/analyze")
async def analyze_lead(lead_id: str):
    """
    Ek lead ki website analyze karta hai + AI report generate karta hai,
    phir result MongoDB mein usi lead ke andar save kar deta hai.
    """
    lead = await leads_collection.find_one({"_id": ObjectId(lead_id)})
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    website_analysis = await analyze_website(lead.get("website"))

    try:
        ai_report = await generate_report(
            lead["business_name"], lead["category"], website_analysis
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI report failed: {e}")

    await leads_collection.update_one(
        {"_id": ObjectId(lead_id)},
        {
            "$set": {
                "website_analysis": website_analysis,
                "ai_report": ai_report,
                "status": "analyzed",
            }
        },
    )

    return {"website_analysis": website_analysis, "ai_report": ai_report}



@router.post("/{lead_id}/assign-template")
async def assign_template(lead_id: str):
    """
    RELIABLE VERSION: koi live automation/clicking nahi — lead ki
    category ke hisaab se pehle se bana hua demo website assign karta
    hai (app/data/demo_templates.json se), uska screenshot leta hai
    (ya cache se deta hai agar pehle li ja chuki ho).
    """
    lead = await leads_collection.find_one({"_id": ObjectId(lead_id)})
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    result = await asyncio.to_thread(
        subprocess.run,
        [sys.executable, "-m", "app.automation.run_single_lead", "template", lead_id],
        capture_output=True,
        text=True,
        timeout=60,
    )

    if result.returncode != 0 or "ERROR" in result.stdout:
        raise HTTPException(
            status_code=400,
            detail=result.stdout or result.stderr,
        )

    updated = await leads_collection.find_one({"_id": ObjectId(lead_id)})
    demo = updated.get("demo", {})
    return {
        "live_url": demo.get("live_url"),
        "screenshot_path": demo.get("screenshot_path"),
        "template_used": demo.get("template_used"),
    }


@router.post("/{lead_id}/send-email")
async def send_lead_email(lead_id: str, to_email: str, current_user: dict = Depends(get_current_user)):
    """
    AI se English mein cold email likhta hai (demo link ke sath) aur
    Gmail se automatically bhej deta hai.
    """
    lead = await leads_collection.find_one({"_id": ObjectId(lead_id)})
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    demo = lead.get("demo", {})
    if not demo.get("live_url"):
        raise HTTPException(
            status_code=400,
            detail="Pehle demo assign karo (/leads/{lead_id}/assign-template)",
        )

    email_content = await compose_email(
        lead["business_name"], lead["category"], lead.get("ai_report", {}), demo["live_url"]
    )

    try:
        send_email(
            to_email,
            email_content["subject"],
            email_content["body"],
            demo.get("screenshot_path"),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Email bhejne mein masla: {e}")

    await leads_collection.update_one(
        {"_id": ObjectId(lead_id)},
        {"$set": {"status": "contacted", "email_sent_to": to_email, "contacted_by": current_user["_id"], "contacted_by_name": current_user["name"]}},
    )

    return {"subject": email_content["subject"], "body": email_content["body"], "sent_to": to_email}


@router.post("/{lead_id}/generate-whatsapp-link")
async def generate_whatsapp_link(lead_id: str, phone: str, current_user: dict = Depends(get_current_user)):
    """
    AI se ek WhatsApp message likhta hai aur ek ready link banata hai —
    us link ko click karoge to WhatsApp khulega, message pehle se
    likha hoga, tumhe sirf "Send" dabana hai (safe — koi bot/ban risk nahi).
    """
    lead = await leads_collection.find_one({"_id": ObjectId(lead_id)})
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    demo = lead.get("demo", {})
    if not demo.get("live_url"):
        raise HTTPException(
            status_code=400,
            detail="Pehle demo assign karo (/leads/{lead_id}/assign-template)",
        )

    result = generate_whatsapp_message(current_user["name"], demo["live_url"])
    wa_link = build_wa_link(phone, result["message"], lead.get("country_code"))

    return {"message": result["message"], "whatsapp_link": wa_link}


@router.post("/{lead_id}/smart-contact")
async def smart_contact(lead_id: str, current_user: dict = Depends(get_current_user)):
    """
    Lead ka data check karta hai aur khud decide karta hai kaise contact
    karna hai:
    - Agar (purani website se mili) email available hai -> email
      automatically bhej deta hai
    - Agar sirf phone number hai -> WhatsApp message + link banata hai
      (tumhe sirf ek click "Send" karna hoga)
    - Agar dono available hain -> dono karta hai
    - Kuch bhi nahi mila -> bata deta hai manually contact karna padega
    """
    lead = await leads_collection.find_one({"_id": ObjectId(lead_id)})
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    demo = lead.get("demo", {})
    if not demo.get("live_url"):
        raise HTTPException(
            status_code=400,
            detail="Pehle demo assign karo (/leads/{lead_id}/assign-template)",
        )

    found_email = lead.get("email") or lead.get("website_analysis", {}).get("found_email")
    phone = lead.get("phone")
    already_emailed = lead.get("email_already_sent", False)
    result = {"email_sent": False, "whatsapp_link": None, "method_used": []}

    if found_email and already_emailed:
        result["email_skipped"] = "Already emailed this lead before — not sending again."

    if found_email and not already_emailed:
        email_content = await compose_email(
            lead["business_name"], lead["category"], lead.get("ai_report", {}), demo["live_url"]
        )
        try:
            send_email(
                found_email,
                email_content["subject"],
                email_content["body"],
                demo.get("screenshot_path"),
            )
            result["email_sent"] = True
            result["sent_to_email"] = found_email
            result["method_used"].append("email")
            await leads_collection.update_one(
                {"_id": ObjectId(lead_id)}, {"$set": {"email_already_sent": True}}
            )
        except Exception as e:
            result["email_error"] = str(e)

    if phone:
        wa_result = generate_whatsapp_message(current_user["name"], demo["live_url"])
        result["whatsapp_link"] = build_wa_link(phone, wa_result["message"], lead.get("country_code"))
        result["whatsapp_message"] = wa_result["message"]
        result["method_used"].append("whatsapp")

    if not found_email and not phone:
        result["note"] = (
            "Is lead ki koi email ya phone nahi mili — manually contact "
            "karna padega (Google se search kar ke)"
        )

    await leads_collection.update_one(
        {"_id": ObjectId(lead_id)}, {"$set": {"status": "contacted", "contacted_by": current_user["_id"], "contacted_by_name": current_user["name"]}}
    )

    return result


@router.patch("/{lead_id}/status")
async def update_status(lead_id: str, status: str):
    """Dashboard se lead ka status manually update karne ke liye."""
    lead = await leads_collection.find_one({"_id": ObjectId(lead_id)})
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    await leads_collection.update_one(
        {"_id": ObjectId(lead_id)}, {"$set": {"status": status}}
    )
    return {"status": status}


@router.get("/analytics/by-user")
async def analytics_by_user(admin: dict = Depends(require_admin)):
    """
    ADMIN ONLY: har user ne kitna kaam kiya — kitni leads dhoondi,
    kitni contact ki, kitni close ki.
    """
    pipeline = [
        {
            "$group": {
                "_id": "$created_by_name",
                "leads_found": {"$sum": 1},
                "contacted": {
                    "$sum": {"$cond": [{"$eq": ["$status", "contacted"]}, 1, 0]}
                },
                "interested": {
                    "$sum": {"$cond": [{"$eq": ["$status", "interested"]}, 1, 0]}
                },
                "closed": {
                    "$sum": {"$cond": [{"$eq": ["$status", "closed"]}, 1, 0]}
                },
            }
        }
    ]
    results = await leads_collection.aggregate(pipeline).to_list(length=100)
    return [
        {
            "user_name": r["_id"] or "Unknown",
            "leads_found": r["leads_found"],
            "contacted": r["contacted"],
            "interested": r["interested"],
            "closed": r["closed"],
        }
        for r in results
    ]


@router.delete("/cleanup/no-contact")
async def cleanup_no_contact_leads(admin: dict = Depends(require_admin)):
    """
    ADMIN ONLY: purani wo leads delete karta hai jinke paas na phone hai
    na email — ye ek dafa chalane wali cleanup hai (purana data saaf
    karne ke liye). Naye searches mein aisi leads ab save hi nahi hongi.
    """
    result = await leads_collection.delete_many(
        {
            "$and": [
                {"$or": [{"phone": None}, {"phone": ""}, {"phone": {"$exists": False}}]},
                {"$or": [{"email": None}, {"email": ""}, {"email": {"$exists": False}}]},
            ]
        }
    )
    return {"deleted_count": result.deleted_count}
