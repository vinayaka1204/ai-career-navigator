from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends

from app.database import get_db
from app.deps import get_current_user, serialize_doc
from app.models.schemas import ProfileUpdateRequest

router = APIRouter(prefix="/profile", tags=["Profile"])


def compute_completion(profile: dict) -> int:
    checks = [
        bool(profile.get("full_name")),
        bool(profile.get("phone")),
        bool(profile.get("location")),
        bool(profile.get("headline")),
        bool(profile.get("summary")),
        len(profile.get("target_roles") or []) > 0,
        len(profile.get("skills") or []) >= 3,
        len(profile.get("education") or []) > 0,
        len(profile.get("experience") or []) > 0 or len(profile.get("projects") or []) > 0,
        bool(profile.get("linkedin_url") or profile.get("github_url") or profile.get("portfolio_url")),
    ]
    return round((sum(1 for c in checks if c) / len(checks)) * 100)


@router.get("")
async def get_profile(user: dict = Depends(get_current_user)):
    db = get_db()
    profile = await db.candidate_profiles.find_one({"user_id": user["id"]})
    if not profile:
        now = datetime.now(timezone.utc)
        profile = {
            "user_id": user["id"],
            "full_name": user.get("full_name", ""),
            "profile_type": user.get("profile_type", "fresher"),
            "skills": [],
            "education": [],
            "experience": [],
            "projects": [],
            "certifications": [],
            "achievements": [],
            "target_roles": [],
            "preferred_locations": [],
            "preferred_work_modes": ["remote", "hybrid", "onsite"],
            "completion_percentage": 10,
            "created_at": now,
            "updated_at": now,
        }
        await db.candidate_profiles.insert_one(profile)
    profile["completion_percentage"] = compute_completion(profile)
    return {"profile": serialize_doc(profile)}


@router.put("")
async def update_profile(payload: ProfileUpdateRequest, user: dict = Depends(get_current_user)):
    db = get_db()
    updates = {k: v for k, v in payload.model_dump(exclude_none=True).items()}
    now = datetime.now(timezone.utc)
    updates["updated_at"] = now

    existing = await db.candidate_profiles.find_one({"user_id": user["id"]}) or {}
    merged = {**existing, **updates}
    updates["completion_percentage"] = compute_completion(merged)

    await db.candidate_profiles.update_one(
        {"user_id": user["id"]},
        {"$set": updates, "$setOnInsert": {"created_at": now, "user_id": user["id"]}},
        upsert=True,
    )
    if "full_name" in updates or "profile_type" in updates:
        user_updates = {"updated_at": now}
        if "full_name" in updates:
            user_updates["full_name"] = updates["full_name"]
        if "profile_type" in updates:
            user_updates["profile_type"] = updates["profile_type"]
        await db.users.update_one({"_id": ObjectId(user["id"])}, {"$set": user_updates})

    updated = await db.candidate_profiles.find_one({"user_id": user["id"]})
    return {"profile": serialize_doc(updated)}
