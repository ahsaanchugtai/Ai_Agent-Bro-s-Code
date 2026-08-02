"""
Auth Service
-------------
- Password hashing (bcrypt) — kabhi bhi plain password DB mein save nahi hota
- JWT token banana aur verify karna (login ke baad ek "token" milta hai jo
  har request ke sath bhejna hota hai, taake pata chale kaun request kar raha hai)
- get_current_user: FastAPI dependency, jo route mein use karo to automatically
  check ho jata hai ke user logged in hai ya nahi
- require_admin: sirf admin users ko allow karta hai
"""

import bcrypt
import jwt
from datetime import datetime, timedelta, timezone
from bson import ObjectId
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.config import settings
from app.database import users_collection

JWT_ALGORITHM = "HS256"
TOKEN_EXPIRY_DAYS = 30

# HTTPBearer security scheme use karne se Swagger UI mein asli "Authorize"
# button (lock icon) show hota hai - phir token sirf ek dafa dalo aur
# wo saare protected endpoints ke liye automatically bhej dega. Pehle
# plain Header() use ho raha tha jismein Swagger UI ka bug tha - field
# mein value dalne ke bawajood request ke sath nahi jaati thi.
security_scheme = HTTPBearer()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())


def create_token(user_id: str) -> str:
    payload = {
        "user_id": user_id,
        "exp": datetime.now(timezone.utc) + timedelta(days=TOKEN_EXPIRY_DAYS),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=JWT_ALGORITHM)


async def get_current_user(
    creds: HTTPAuthorizationCredentials = Depends(security_scheme),
) -> dict:
    """
    Har protected route iss dependency ko use karega. Swagger UI ke
    "Authorize" button se token daalne par ye automatically har request
    ke sath chala jata hai (Bearer prefix khud handle ho jata hai).
    """
    token = creds.credentials
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Session expired, please login again")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

    user = await users_collection.find_one({"_id": ObjectId(payload["user_id"])})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    user["_id"] = str(user["_id"])
    return user


async def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Admin access only")
    return user