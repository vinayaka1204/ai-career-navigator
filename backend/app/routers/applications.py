from datetime import datetime, timezone
from typing import Optional
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.database import get_db
from app.deps import get_current_user, serialize_doc
from app.models.schemas import ApplicationCreateRequest, ApplicationUpdateRequest
from app.services.notification_service import create_notification

router = APIRouter(prefix="/applications", tags=["Applications"])


@router.get("")
async def list_applications(
    status_filter: Optional[str] = Query(None, alias="status"),
    q: Optional[str] = Query(None),
    user: dict = Depends(get_current_user),
):
    db = get_db()
    query: dict = {"user_id": user["id"]}
    if status_filter and status_filter.strip():
        query["status"] = status_filter.strip()
    if q and q.strip():
        regex = {"$regex": q.strip(), "$options": "i"}
        query["$or"] = [{"job_title": regex}, {"company": regex}]

    docs = [serialize_doc(d) async for d in db.applications.find(query).sort("updated_at", -1)]
    status_counts: dict = {}
    async for d in db.applications.find({"user_id": user["id"]}, {"status": 1}):
        st = d.get("status", "Saved")
        status_counts[st] = status_counts.get(st, 0) + 1
    return {"applications": docs, "status_counts": status_counts}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_application(payload: ApplicationCreateRequest, user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(payload.job_id):
        raise HTTPException(status_code=400, detail="Invalid job ID")
    db = get_db()
    job = await db.jobs.find_one({"_id": ObjectId(payload.job_id)})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    now = datetime.now(timezone.utc)
    # Honest Method A vs Method B enforcement
    supports_direct = bool(job.get("supports_direct_apply"))
    if payload.application_method == "direct" and supports_direct:
        method = "direct"
        app_status = "Application submitted"
        submission_message = "Application submitted via employer integration."
    else:
        method = "external"
        app_status = "Applied"
        submission_message = (
            "This employer does not expose a direct submission API. "
            "Your application details are tracked here; complete submission on the official company website."
        )

    doc = {
        "user_id": user["id"],
        "job_id": payload.job_id,
        "job_title": job.get("title", ""),
        "company": job.get("company", ""),
        "location": job.get("location", ""),
        "source": job.get("source", ""),
        "apply_url": job.get("apply_url", ""),
        "resume_id": payload.resume_id,
        "applicant_name": payload.applicant_name,
        "applicant_email": payload.applicant_email,
        "applicant_phone": payload.applicant_phone,
        "cover_letter": payload.cover_letter,
        "answers": payload.answers,
        "application_method": method,
        "supports_direct_apply": supports_direct,
        "submission_reference": f"ACN-{str(ObjectId())[-8:].upper()}" if method == "direct" else None,
        "status": app_status,
        "status_source": "integration" if method == "direct" else "manual",
        "notes": payload.notes,
        "interview_date": None,
        "follow_up_date": None,
        "history": [{"status": app_status, "note": submission_message, "timestamp": now}],
        "created_at": now,
        "updated_at": now,
    }
    res = await db.applications.insert_one(doc)
    await create_notification(
        user["id"],
        f"Application logged: {job.get('title')}",
        submission_message,
        category="application",
        link="/applications",
    )
    doc["_id"] = res.inserted_id
    return {"application": serialize_doc(doc), "message": submission_message}


@router.put("/{app_id}")
async def update_application(app_id: str, payload: ApplicationUpdateRequest, user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(app_id):
        raise HTTPException(status_code=400, detail="Invalid application ID")
    db = get_db()
    existing = await db.applications.find_one({"_id": ObjectId(app_id), "user_id": user["id"]})
    if not existing:
        raise HTTPException(status_code=404, detail="Application not found")

    now = datetime.now(timezone.utc)
    updates = payload.model_dump(exclude_none=True)
    updates["updated_at"] = now
    mongo_update: dict = {"$set": updates}
    if "status" in updates and updates["status"] != existing.get("status"):
        mongo_update["$push"] = {
            "history": {
                "status": updates["status"],
                "note": "Updated manually by candidate.",
                "timestamp": now,
            }
        }

    await db.applications.update_one({"_id": ObjectId(app_id)}, mongo_update)
    updated = await db.applications.find_one({"_id": ObjectId(app_id)})
    return {"application": serialize_doc(updated)}


@router.delete("/{app_id}")
async def delete_application(app_id: str, user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(app_id):
        raise HTTPException(status_code=400, detail="Invalid application ID")
    db = get_db()
    res = await db.applications.delete_one({"_id": ObjectId(app_id), "user_id": user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Application not found")
    return {"message": "Application removed"}
