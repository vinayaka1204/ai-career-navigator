from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, Query

from app.database import get_db
from app.deps import get_current_user, serialize_doc
from app.services.matching_engine import calculate_job_match

router = APIRouter(prefix="/recommendations", tags=["Recommendations"])


@router.get("")
async def get_recommendations(
    min_score: int = Query(0, ge=0, le=100),
    limit: int = Query(25, ge=1, le=100),
    user: dict = Depends(get_current_user),
):
    db = get_db()
    profile = await db.candidate_profiles.find_one({"user_id": user["id"]}) or {}
    latest_resume = await db.resumes.find_one({"user_id": user["id"]}, sort=[("created_at", -1)])
    resume_skills = (latest_resume.get("parsed") or {}).get("skills", []) if latest_resume else []

    jobs_cursor = db.jobs.find({"is_active": True, "is_duplicate": {"$ne": True}}).sort("posted_at", -1).limit(200)
    jobs = [j async for j in jobs_cursor]

    if not jobs:
        return {
            "recommendations": [],
            "total_evaluated": 0,
            "message": "No live jobs have been synchronized yet. Sync job sources from Job Search or Admin Dashboard.",
        }

    saved_ids = {s["job_id"] async for s in db.saved_jobs.find({"user_id": user["id"]}, {"job_id": 1})}
    results = []
    now = datetime.now(timezone.utc)

    for job in jobs:
        job_id = str(job["_id"])
        match = calculate_job_match(profile, resume_skills, job)
        await db.job_matches.update_one(
            {"user_id": user["id"], "job_id": job_id},
            {"$set": {**match, "updated_at": now}, "$setOnInsert": {"created_at": now}},
            upsert=True,
        )
        if match["match_score"] >= min_score:
            item = serialize_doc(job)
            item["is_saved"] = job_id in saved_ids
            item["match"] = match
            results.append(item)

    results.sort(key=lambda x: x["match"]["match_score"], reverse=True)
    return {
        "recommendations": results[:limit],
        "total_evaluated": len(jobs),
        "weights": {"skills": 40, "experience": 20, "education": 15, "title": 15, "location": 10},
    }
