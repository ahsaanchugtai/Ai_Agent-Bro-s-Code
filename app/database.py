import certifi
from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

# tlsCAFile=certifi.where() explicitly deta hai taake macOS (khaas kar
# Homebrew Python) pe "CERTIFICATE_VERIFY_FAILED" error na aaye - kyun ke
# system ka default CA bundle hamesha sahi tarah se pymongo ko nahi milta.
client = AsyncIOMotorClient(settings.mongodb_uri, tlsCAFile=certifi.where())
db = client[settings.mongodb_db_name]

# Collections (jaise SQL mein "tables" hote hain)
leads_collection = db["leads"]
users_collection = db["users"]