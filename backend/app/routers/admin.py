from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException

from app.database import get_db
from app.deps import require_admin, serialize_doc
from app.models.schemas import AdminProviderUpdateRequest, AdminUserUpdateRequest
from app.services.ai_service import ai_provider_status
from app.services.job_providers.manager import sync_all_providers, sync_provider

router = APIRouter(prefix="/admin", tags=["Admin"])


async def _log_admin_action(admin: dict, action: str, target: str, details: str = ""):
    db = get_db()
    await db.admin_logs.insert_one(
        {
            "admin_id": admin["id"],
            "admin_email": admin.get("email"),
            "action": action,
            "target": target,
            "details": details,
            "created_at": datetime.now(timezone.utc),
        }
    )


@router.get("/overview")
async def admin_overview(admin: dict = Depends(require_admin)):
    db = get_db()
    return {
        "stats": {
            "total_users": await db.users.count_documents({}),
            "total_resumes": await db.resumes.count_documents({}),
            "active_jobs": await db.jobs.count_documents({"is_active": True}),
            "duplicate_jobs": await db.jobs.count_documents({"is_duplicate": True}),
            "expired_jobs": await db.jobs.count_documents({"is_expired": True}),
            "reported_jobs": await db.jobs.count_documents({"is_reported": True}),
            "total_applications": await db.applications.count_documents({}),
        },
        "ai_status": ai_provider_status(),
        "sources": [serialize_doc(s) async for s in db.job_sources.find().sort("provider", 1)],
        "recent_syncs": [serialize_doc(l) async for l in db.synchronization_logs.find().sort("started_at", -1).limit(15)],
        "admin_logs": [serialize_doc(l) async for l in db.admin_logs.find().sort("created_at", -1).limit(20)],
    }


@router.get("/users")
async def list_users(admin: dict = Depends(require_admin)):
    db = get_db()
    users = []
    async for u in db.users.find().sort("created_at", -1).limit(200):
        d = serialize_doc(u)
        d.pop("hashed_password", None)
        d.pop("reset_token", None)
        users.append(d)
    return {"users": users}


@router.patch("/users/{user_id}")
async def update_user(user_id: str, payload: AdminUserUpdateRequest, admin: dict = Depends(require_admin)):
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=400, detail="Invalid user ID")
    db = get_db()
    updates = {k: v for k, v in payload.model_dump(exclude_none=True).items()}
    updates["updated_at"] = datetime.now(timezone.utc)
    await db.users.update_one({"_id": ObjectId(user_id)}, {"$set": updates})
    await _log_admin_action(admin, "update_user", user_id, str(updates))
    return {"ok": True}


@router.put("/providers/{provider}")
async def update_provider(provider: str, payload: AdminProviderUpdateRequest, admin: dict = Depends(require_admin)):
    db = get_db()
    updates = {k: v for k, v in payload.model_dump(exclude_none=True).items()}
    updates["updated_at"] = datetime.now(timezone.utc)
    res = await db.job_sources.update_one({"provider": provider}, {"$set": updates})
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Provider not found")
    await _log_admin_action(admin, "update_provider", provider, str(updates))
    return {"ok": True}


@router.post("/sync")
async def admin_sync(provider: str = "", admin: dict = Depends(require_admin)):
    if provider:
        res = [await sync_provider(provider, triggered_by=f"admin:{admin.get('email')}")]
    else:
        res = await sync_all_providers(triggered_by=f"admin:{admin.get('email')}")
    await _log_admin_action(admin, "sync_jobs", provider or "all", f"{len(res)} providers processed")
    return {"results": res}


@router.get("/reported-jobs")
async def reported_jobs(admin: dict = Depends(require_admin)):
    db = get_db()
    jobs = [serialize_doc(j) async for j in db.jobs.find({"is_reported": True}).sort("updated_at", -1).limit(50)]
    return {"jobs": jobs}


@router.delete("/jobs/{job_id}")
async def delete_job(job_id: str, admin: dict = Depends(require_admin)):
    if not ObjectId.is_valid(job_id):
        raise HTTPException(status_code=400, detail="Invalid job ID")
    db = get_db()
    await db.jobs.delete_one({"_id": ObjectId(job_id)})
    await _log_admin_action(admin, "delete_job", job_id)
    return {"message": "Job removed"}
