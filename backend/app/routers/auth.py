from datetime import datetime, timedelta, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.config import get_settings
from app.database import get_db
from app.deps import get_current_user, serialize_doc
from app.models.schemas import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    GoogleAuthRequest,
    LoginRequest,
    NotificationPreferences,
    ResetPasswordRequest,
    SignupRequest,
)
from app.security import (
    create_access_token,
    create_refresh_token,
    generate_reset_token,
    hash_password,
    verify_password,
)
from app.services.notification_service import create_notification, send_email_if_configured

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _safe_user(user: dict) -> dict:
    data = serialize_doc(user) or {}
    data.pop("hashed_password", None)
    data.pop("reset_token", None)
    data.pop("reset_token_expires", None)
    return data


@router.post("/signup", status_code=status.HTTP_201_CREATED)
async def signup(payload: SignupRequest):
    db = get_db()
    email = payload.email.lower().strip()
    if await db.users.find_one({"email": email}):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists")

    now = datetime.now(timezone.utc)
    user_doc = {
        "email": email,
        "full_name": payload.full_name.strip(),
        "hashed_password": hash_password(payload.password),
        "role": "user",
        "profile_type": payload.profile_type,
        "is_active": True,
        "email_verified": False,
        "auth_provider": "local",
        "notification_preferences": NotificationPreferences().model_dump(),
        "created_at": now,
        "updated_at": now,
    }
    res = await db.users.insert_one(user_doc)
    user_id = str(res.inserted_id)

    await db.candidate_profiles.insert_one(
        {
            "user_id": user_id,
            "full_name": payload.full_name.strip(),
            "profile_type": payload.profile_type,
            "phone": "",
            "location": "",
            "headline": "",
            "summary": "",
            "target_roles": [],
            "preferred_locations": [],
            "preferred_work_modes": ["remote", "hybrid", "onsite"],
            "expected_salary": "",
            "years_of_experience": 0,
            "skills": [],
            "soft_skills": [],
            "education": [],
            "experience": [],
            "projects": [],
            "certifications": [],
            "achievements": [],
            "linkedin_url": "",
            "github_url": "",
            "portfolio_url": "",
            "completion_percentage": 15,
            "created_at": now,
            "updated_at": now,
        }
    )

    await create_notification(
        user_id,
        "Welcome to AI Career Navigator",
        "Upload your resume and sync real job boards to start receiving AI-powered recommendations.",
        category="welcome",
        link="/resumes/upload",
    )

    user_doc["_id"] = res.inserted_id
    access_token = create_access_token(user_id, "user")
    refresh_token = create_refresh_token(user_id, "user")
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": _safe_user(user_doc),
    }


@router.post("/login")
async def login(payload: LoginRequest):
    db = get_db()
    email = payload.email.lower().strip()
    user = await db.users.find_one({"email": email})
    if not user or not user.get("hashed_password") or not verify_password(payload.password, user["hashed_password"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if not user.get("is_active", True):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your account has been deactivated")

    user_id = str(user["_id"])
    access_token = create_access_token(user_id, user.get("role", "user"))
    refresh_token = create_refresh_token(user_id, user.get("role", "user"))
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": _safe_user(user),
    }


@router.post("/google")
async def google_login(payload: GoogleAuthRequest):
    settings = get_settings()
    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google login is not configured on this server. Set GOOGLE_CLIENT_ID in .env.",
        )
    import httpx

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            "https://oauth2.googleapis.com/tokeninfo",
            params={"id_token": payload.credential},
        )
    if resp.status_code != 200:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Google credential")
    info = resp.json()
    if info.get("aud") != settings.GOOGLE_CLIENT_ID:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google token audience mismatch")

    email = info.get("email", "").lower().strip()
    full_name = info.get("name") or email.split("@")[0]
    db = get_db()
    user = await db.users.find_one({"email": email})
    now = datetime.now(timezone.utc)
    if not user:
        user_doc = {
            "email": email,
            "full_name": full_name,
            "hashed_password": "",
            "role": "user",
            "profile_type": payload.profile_type,
            "is_active": True,
            "email_verified": True,
            "auth_provider": "google",
            "notification_preferences": NotificationPreferences().model_dump(),
            "created_at": now,
            "updated_at": now,
        }
        res = await db.users.insert_one(user_doc)
        user_doc["_id"] = res.inserted_id
        user = user_doc
        await db.candidate_profiles.insert_one(
            {
                "user_id": str(res.inserted_id),
                "full_name": full_name,
                "profile_type": payload.profile_type,
                "skills": [],
                "education": [],
                "experience": [],
                "projects": [],
                "certifications": [],
                "completion_percentage": 15,
                "created_at": now,
                "updated_at": now,
            }
        )

    user_id = str(user["_id"])
    return {
        "access_token": create_access_token(user_id, user.get("role", "user")),
        "refresh_token": create_refresh_token(user_id, user.get("role", "user")),
        "token_type": "bearer",
        "user": _safe_user(user),
    }


@router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    return {"user": _safe_user(user)}


@router.post("/forgot-password")
async def forgot_password(payload: ForgotPasswordRequest):
    db = get_db()
    settings = get_settings()
    email = payload.email.lower().strip()
    user = await db.users.find_one({"email": email})
    if user:
        token = generate_reset_token()
        expires = datetime.now(timezone.utc) + timedelta(hours=1)
        await db.users.update_one(
            {"_id": user["_id"]},
            {"$set": {"reset_token": token, "reset_token_expires": expires}},
        )
        reset_link = f"{settings.FRONTEND_URL}/forgot-password?token={token}"
        send_email_if_configured(
            email,
            "AI Career Navigator - Password Reset",
            f"Reset your password using this link (valid for 1 hour):\n\n{reset_link}",
        )
        resp = {"message": "If an account exists for that email, a password reset link has been sent."}
        if settings.DEBUG and not settings.SMTP_HOST:
            resp["dev_reset_token"] = token
        return resp
    return {"message": "If an account exists for that email, a password reset link has been sent."}


@router.post("/reset-password")
async def reset_password(payload: ResetPasswordRequest):
    db = get_db()
    user = await db.users.find_one({"reset_token": payload.token})
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token")
    expires = user.get("reset_token_expires")
    if expires:
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires < datetime.now(timezone.utc):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset token has expired")
    await db.users.update_one(
        {"_id": user["_id"]},
        {
            "$set": {"hashed_password": hash_password(payload.new_password), "updated_at": datetime.now(timezone.utc)},
            "$unset": {"reset_token": "", "reset_token_expires": ""},
        },
    )
    return {"message": "Password reset successful. You can now sign in."}


@router.post("/change-password")
async def change_password(payload: ChangePasswordRequest, user: dict = Depends(get_current_user)):
    db = get_db()
    if user.get("hashed_password") and not verify_password(payload.current_password, user["hashed_password"]):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")
    await db.users.update_one(
        {"_id": ObjectId(user["id"])},
        {"$set": {"hashed_password": hash_password(payload.new_password), "updated_at": datetime.now(timezone.utc)}},
    )
    return {"message": "Password updated successfully"}


@router.put("/notification-preferences")
async def update_notification_preferences(prefs: NotificationPreferences, user: dict = Depends(get_current_user)):
    db = get_db()
    await db.users.update_one(
        {"_id": ObjectId(user["id"])},
        {"$set": {"notification_preferences": prefs.model_dump(), "updated_at": datetime.now(timezone.utc)}},
    )
    return {"notification_preferences": prefs.model_dump()}


@router.post("/logout")
async def logout():
    return {"message": "Logged out successfully"}
