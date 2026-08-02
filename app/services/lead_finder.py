"""
Lead Finder Service
--------------------
Ye service OpenStreetMap ki free Overpass API use karti hai taake
kisi bhi shehar/region/desh mein kisi bhi "niche" (dental clinic, gym,
restaurant, etc) ke businesses dhoond sake — bilkul free, koi API key
nahi chahiye.

Fixed radius (jaise "15km") ki jagah location ka ASAL bounding box
(Nominatim se milta hai) use karte hain — isliye chhota area (ek
mohalla) ho ya bada (pura desh), dono automatically sahi tarah cover
hote hain.

Google Places API zyada accurate hai lekin paid hai. Jab chaho baad mein
switch kar sakte hain (services/lead_finder.py sirf yehi file change hogi).
"""

import httpx

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.openstreetmap.ru/api/interpreter",
]

# Niche ko OpenStreetMap ki category (tag) se map karna
NICHE_TAG_MAP = {
    "dental clinic": "amenity=dentist",
    "gym": "leisure=fitness_centre",
    "restaurant": "amenity=restaurant",
    "pharmacy": "amenity=pharmacy",
    "cafe": "amenity=cafe",
    "salon": "shop=hairdresser",
    "clinic": "amenity=clinic",
}


async def get_location_bounds(location: str) -> tuple[float, float, float, float, str]:
    """
    Location ka naam de kar uska bounding box (south, west, north, east)
    aur country code nikalna. Chhota area ho (shehar) ya bada (pura
    desh), Nominatim khud sahi size ka box deta hai.
    """
    async with httpx.AsyncClient(headers={"User-Agent": "BrosCodeAI/1.0"}) as client:
        resp = await client.get(
            NOMINATIM_URL,
            params={"q": location, "format": "json", "limit": 1, "addressdetails": 1},
        )
        resp.raise_for_status()
        data = resp.json()
        if not data:
            raise ValueError(f"Location not found: {location}")

        country_code = data[0].get("address", {}).get("country_code", "")
        south, north, west, east = map(float, data[0]["boundingbox"])
        return south, west, north, east, country_code.upper()


async def find_businesses(niche: str, location: str, limit: int = 20) -> list[dict]:
    """
    Niche + location le kar businesses ki list return karta hai.
    Example: find_businesses("dental clinic", "Lahore", 20)
    """
    niche_key = niche.strip().lower()
    tag = NICHE_TAG_MAP.get(niche_key)
    if not tag:
        raise ValueError(
            f"'{niche}' abhi supported nahi. Available: {list(NICHE_TAG_MAP.keys())}"
        )

    south, west, north, east, country_code = await get_location_bounds(location)
    key, value = tag.split("=")

    # Bahut bada area (jaise pura desh) ho to free Overpass servers
    # timeout ho kar khaali result de dete hain — behtar hai turant
    # bata dena, bina koshish kiye time zaya kiye
    area_size = (north - south) * (east - west)
    if area_size > 5:
        raise ValueError(
            f"'{location}' bohot bada area hai (jaise pura desh/state) — free "
            "Overpass servers itni badi search handle nahi kar pate. "
            "Kisi specific shehar ka naam try karo (jaise 'USA' ki jagah "
            "'New York' ya 'Los Angeles' likho)."
        )

    query_timeout = 25 if area_size < 1 else 45

    query = f"""
    [out:json][timeout:{query_timeout}];
    node["{key}"="{value}"]({south},{west},{north},{east});
    out body {limit};
    """

    elements = []
    last_error = None
    for overpass_url in OVERPASS_URLS:
        try:
            async with httpx.AsyncClient(
                timeout=query_timeout + 15,
                headers={"User-Agent": "BrosCodeAI/1.0", "Accept": "application/json"},
            ) as client:
                resp = await client.post(overpass_url, data={"data": query})
                resp.raise_for_status()
                elements = resp.json().get("elements", [])
                break  # kaam ho gaya, aage aur try karne ki zaroorat nahi
        except Exception as e:
            last_error = e
            continue  # is server ne mana kiya, timeout hua, ya koi aur masla — agla try karo

    if not elements and last_error:
        raise ValueError(
            "OpenStreetMap ke saare free servers abhi busy hain. "
            "1-2 minute baad dobara try karo."
        )

    businesses = []
    for el in elements:
        tags = el.get("tags", {})
        name = tags.get("name")
        if not name:
            continue  # bina naam wale entries skip

        phone = tags.get("phone") or tags.get("contact:phone")
        email = tags.get("email") or tags.get("contact:email")
        if not phone and not email:
            continue  # phone AND email dono na hon to ye lead kaam ki nahi — pipeline mein hi nahi aani chahiye

        businesses.append(
            {
                "business_name": name,
                "category": niche,
                "city": location,
                "address": tags.get("addr:full") or tags.get("addr:street"),
                "phone": phone,
                "website": tags.get("website") or tags.get("contact:website"),
                "email": email,
                "latitude": el.get("lat"),
                "longitude": el.get("lon"),
                "country_code": country_code,
                "status": "new",
            }
        )

    return businesses