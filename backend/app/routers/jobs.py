from datetime import datetime, timedelta, timezone
from typing import Optional
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import get_db
from app.deps import get_current_user, get_current_user_optional, serialize_doc
from app.models.schemas import JobReportRequest
from app.services.job_providers.manager import sync_all_providers, sync_provider

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.get("/sources")
async def get_job_sources():
    db = get_db()
    sources = [serialize_doc(doc) async for doc in db.job_sources.find().sort("provider", 1)]
    return {"sources": sources}


@router.post("/sync")
async def trigger_job_sync(provider: Optional[str] = Query(None), user: dict = Depends(get_current_user)):
    if provider:
        result = await sync_provider(provider, triggered_by=user.get("email", "user"))
        return {"results": [result]}
    results = await sync_all_providers(triggered_by=user.get("email", "user"))
    return {"results": results}


@router.get("/saved")
async def list_saved_jobs(user: dict = Depends(get_current_user)):
    db = get_db()
    saved_docs = [d async for d in db.saved_jobs.find({"user_id": user["id"]}).sort("created_at", -1)]
    job_ids = [ObjectId(d["job_id"]) for d in saved_docs if ObjectId.is_valid(d.get("job_id", ""))]
    jobs_map = {}
    if job_ids:
        async for job in db.jobs.find({"_id": {"$in": job_ids}}):
            jobs_map[str(job["_id"])] = serialize_doc(job)
    items = []
    for d in saved_docs:
        job = jobs_map.get(d["job_id"])
        if job:
            job["saved_at"] = d.get("created_at")
            job["is_saved"] = True
            items.append(job)
    return {"jobs": items}


@router.get("")
async def search_jobs(
    q: Optional[str] = Query(None),
    company: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    skill: Optional[str] = Query(None),
    experience_level: Optional[str] = Query(None),
    work_mode: Optional[str] = Query(None),
    employment_type: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    country: Optional[str] = Query(None),
    min_salary: Optional[float] = Query(None),
    recent_days: Optional[int] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    user: Optional[dict] = Depends(get_current_user_optional),
):
    db = get_db()
    query: dict = {"is_active": True, "is_duplicate": {"$ne": True}}
    and_clauses: list = []

    if q and q.strip():
        regex = {"$regex": q.strip(), "$options": "i"}
        and_clauses.append({"$or": [{"title": regex}, {"company": regex}, {"description": regex}, {"required_skills": regex}]})
    if company and company.strip():
        query["company"] = {"$regex": company.strip(), "$options": "i"}
    if location and location.strip():
        if location.strip().lower() == "india":
            and_clauses.append({
                "$or": [
                    {"country": "IN"},
                    {"location": {"$regex": "india|bengaluru|bangalore|hyderabad|pune|mumbai|delhi|chennai|noida|gurgaon", "$options": "i"}},
                ]
            })
        else:
            query["location"] = {"$regex": location.strip(), "$options": "i"}
    if skill and skill.strip():
        query["required_skills"] = {"$regex": skill.strip(), "$options": "i"}
    if experience_level and experience_level.strip():
        query["experience_level"] = experience_level.strip().lower()
    if work_mode and work_mode.strip():
        query["work_mode"] = work_mode.strip().lower()
    if employment_type and employment_type.strip():
        query["employment_type"] = {"$regex": employment_type.strip(), "$options": "i"}
    if source and source.strip():
        query["source"] = source.strip().lower()
    if country and country.strip():
        query["country"] = country.strip().upper()
    if min_salary is not None:
        and_clauses.append({"$or": [{"salary_min": {"$gte": min_salary}}, {"salary_max": {"$gte": min_salary}}]})
    if recent_days:
        cutoff = datetime.now(timezone.utc) - timedelta(days=recent_days)
        query["posted_at"] = {"$gte": cutoff}

    if and_clauses:
        query["$and"] = and_clauses

    total = await db.jobs.count_documents(query)
    skip = (page - 1) * limit
    cursor = db.jobs.find(query).sort([("posted_at", -1), ("last_checked_at", -1)]).skip(skip).limit(limit)
    jobs = [serialize_doc(doc) async for doc in cursor]

    saved_ids = set()
    if user:
        async for s in db.saved_jobs.find({"user_id": user["id"]}, {"job_id": 1}):
            saved_ids.add(s["job_id"])
    for j in jobs:
        j["is_saved"] = j["id"] in saved_ids

    return {"jobs": jobs, "total": total, "page": page, "limit": limit, "pages": max(1, (total + limit - 1) // limit)}


@router.get("/{job_id}")
async def get_job_details(job_id: str, user: Optional[dict] = Depends(get_current_user_optional)):
    if not ObjectId.is_valid(job_id):
        raise HTTPException(status_code=400, detail="Invalid job ID")
    db = get_db()
    job = await db.jobs.find_one({"_id": ObjectId(job_id)})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    data = serialize_doc(job)
    data["is_saved"] = False
    if user:
        saved = await db.saved_jobs.find_one({"user_id": user["id"], "job_id": job_id})
        data["is_saved"] = saved is not None
        match = await db.job_matches.find_one({"user_id": user["id"], "job_id": job_id})
        data["match"] = serialize_doc(match) if match else None
    return {"job": data}


@router.post("/{job_id}/save")
async def save_job(job_id: str, user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(job_id):
        raise HTTPException(status_code=400, detail="Invalid job ID")
    db = get_db()
    if not await db.jobs.find_one({"_id": ObjectId(job_id)}):
        raise HTTPException(status_code=404, detail="Job not found")
    await db.saved_jobs.update_one(
        {"user_id": user["id"], "job_id": job_id},
        {"$setOnInsert": {"created_at": datetime.now(timezone.utc)}},
        upsert=True,
    )
    return {"saved": True, "job_id": job_id}


@router.delete("/{job_id}/save")
async def unsave_job(job_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    await db.saved_jobs.delete_one({"user_id": user["id"], "job_id": job_id})
    return {"saved": False, "job_id": job_id}


@router.post("/{job_id}/report")
async def report_job(job_id: str, payload: JobReportRequest, user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(job_id):
        raise HTTPException(status_code=400, detail="Invalid job ID")
    db = get_db()
    await db.jobs.update_one(
        {"_id": ObjectId(job_id)},
        {
            "$push": {
                "reports": {
                    "user_id": user["id"],
                    "reason": payload.reason,
                    "created_at": datetime.now(timezone.utc),
                }
            },
            "$set": {"is_reported": True},
        },
    )
    return {"message": "Thank you. This listing has been flagged for admin review."}
