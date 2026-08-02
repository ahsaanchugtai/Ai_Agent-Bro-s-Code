"""
Ye script lead_id le kar sahi template assign karti hai — apne alag,
saaf process mein (FastAPI/uvicorn ke andar nahi), taake Windows ka
event-loop masla na aaye.

Direct chalane ka tareeqa:
    python -m app.automation.run_single_lead template <lead_id>
"""

import asyncio
import sys
from bson import ObjectId

from app.database import leads_collection
from app.services.template_matcher import find_matching_template, get_template_screenshot


async def assign_template(lead_id: str):
    """Lead ki category ke hisaab se pehle se bana demo template assign karta hai."""
    lead = await leads_collection.find_one({"_id": ObjectId(lead_id)})
    if not lead:
        print(f"ERROR: Lead {lead_id} not found")
        return

    template = find_matching_template(lead["category"])
    if not template:
        print(
            f"ERROR: '{lead['category']}' ke liye koi demo template nahi mila. "
            "app/data/demo_templates.json mein us category ka live_url add karo."
        )
        return

    screenshot_path = await get_template_screenshot(
        template["category"], template["live_url"]
    )

    await leads_collection.update_one(
        {"_id": ObjectId(lead_id)},
        {
            "$set": {
                "demo.live_url": template["live_url"],
                "demo.screenshot_path": screenshot_path,
                "demo.template_used": template["name"],
                "status": "demo_built",
            }
        },
    )
    print(f"DONE: {template['live_url']}")


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "template":
        asyncio.run(assign_template(sys.argv[2]))
        