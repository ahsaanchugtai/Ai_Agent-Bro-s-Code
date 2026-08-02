import secrets
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, HTTPException, Depends

from app.models.user import (
    UserSignup,
    UserLogin,
    ForgotPasswordRequest,
    ResetPasswordRequest,
)
from app.database import users_collection
from app.services.auth import hash_password, verify_password, create_token, get_current_user
from app.services.email_sender import send_plain_notice_email
from app.config import settings

router = APIRouter(prefix="/auth", tags=["Auth"])

# 5 galat attempts ke baad account 30 minute ke liye freeze ho jayega
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 30

# Reset password link 30 minute tak valid rahega
RESET_TOKEN_EXPIRY_MINUTES = 30


@router.post("/signup")
async def signup(data: UserSignup):
    existing = await users_collection.find_one({"email": data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    # Sabse pehla user automatically ADMIN banega, baaki sab normal "user"
    is_first_user = await users_collection.count_documents({}) == 0

    user_doc = {
        "name": data.name,
        "email": data.email,
        "password_hash": hash_password(data.password),
        "is_admin": is_first_user,
        "created_at": datetime.now(timezone.utc),
        "failed_login_attempts": 0,
        "locked_until": None,
        "reset_token": None,
        "reset_token_expires": None,
    }
    result = await users_collection.insert_one(user_doc)
    token = create_token(str(result.inserted_id))

    return {
        "token": token,
        "user": {
            "id": str(result.inserted_id),
            "name": data.name,
            "email": data.email,
            "is_admin": is_first_user,
        },
    }


@router.post("/login")
async def login(data: UserLogin):
    user = await users_collection.find_one({"email": data.email})
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # Account abhi lock hai?
    locked_until = user.get("locked_until")
    if locked_until and locked_until > datetime.now(timezone.utc):
        minutes_left = max(1, int((locked_until - datetime.now(timezone.utc)).total_seconds() // 60) + 1)
        raise HTTPException(
            status_code=403,
            detail=f"Too many failed attempts. Account locked — try again in {minutes_left} minute(s).",
        )

    if not verify_password(data.password, user["password_hash"]):
        attempts = user.get("failed_login_attempts", 0) + 1
        update = {"failed_login_attempts": attempts}
        if attempts >= MAX_FAILED_ATTEMPTS:
            update["locked_until"] = datetime.now(timezone.utc) + timedelta(minutes=LOCKOUT_MINUTES)
            update["failed_login_attempts"] = 0
            await users_collection.update_one({"_id": user["_id"]}, {"$set": update})
            raise HTTPException(
                status_code=403,
                detail=f"Too many failed attempts. Account locked for {LOCKOUT_MINUTES} minutes.",
            )
        await users_collection.update_one({"_id": user["_id"]}, {"$set": update})
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # Sahi password — attempts/lock reset kar do
    await users_collection.update_one(
        {"_id": user["_id"]},
        {"$set": {"failed_login_attempts": 0, "locked_until": None}},
    )

    token = create_token(str(user["_id"]))
    return {
        "token": token,
        "user": {
            "id": str(user["_id"]),
            "name": user["name"],
            "email": user["email"],
            "is_admin": user.get("is_admin", False),
        },
    }


@router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    return {
        "id": user["_id"],
        "name": user["name"],
        "email": user["email"],
        "is_admin": user.get("is_admin", False),
    }


@router.post("/forgot-password")
async def forgot_password(data: ForgotPasswordRequest):
    """
    Email diya gaya address registered hai to reset link us mail pe
    bhej dete hain. Security ke liye response hamesha same generic
    message deta hai — isse pata nahi chalta ke email registered hai
    ya nahi (kisi ko doosron ke accounts guess karne se rokne ke liye).
    """
    user = await users_collection.find_one({"email": data.email})
    if user:
        token = secrets.token_urlsafe(32)
        expires = datetime.now(timezone.utc) + timedelta(minutes=RESET_TOKEN_EXPIRY_MINUTES)
        await users_collection.update_one(
            {"_id": user["_id"]},
            {"$set": {"reset_token": token, "reset_token_expires": expires}},
        )
        reset_link = f"{settings.app_base_url}/app?reset_token={token}"
        body = (
            f"Hello {user['name']},\n\n"
            "We received a request to reset your Bro's Code account password. "
            f"Click the link below to set a new password (valid for {RESET_TOKEN_EXPIRY_MINUTES} minutes):\n\n"
            f"{reset_link}\n\n"
            "If you didn't request this, you can safely ignore this email — "
            "your password will not be changed.\n\n"
            "- Bro's Code Team"
        )
        try:
            send_plain_notice_email(user["email"], "Reset your Bro's Code password", body)
        except Exception:
            # Email bhejne mein masla ho (SMTP down waghera) to bhi user ko
            # ye pata nahi chalna chahiye ke email exist karta hai ya nahi —
            # isliye yahan silently ignore kar rahe hain, generic message hi jayega.
            pass

    return {"message": "If that email is registered, a reset link has been sent."}


@router.post("/reset-password")
async def reset_password(data: ResetPasswordRequest):
    user = await users_collection.find_one({"reset_token": data.token})
    if not user:
        raise HTTPException(status_code=400, detail="Invalid or expired reset link.")

    expires = user.get("reset_token_expires")
    if not expires or expires < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="This reset link has expired. Please request a new one.")

    if len(data.new_password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters.")

    await users_collection.update_one(
        {"_id": user["_id"]},
        {
            "$set": {
                "password_hash": hash_password(data.new_password),
                "reset_token": None,
                "reset_token_expires": None,
                "failed_login_attempts": 0,
                "locked_until": None,
            }
        },
    )
    return {"message": "Password updated successfully. You can now log in with your new password."}
