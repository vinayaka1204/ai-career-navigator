from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends

from app.database import get_db
from app.deps import get_current_user

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/market")
async def market_analytics():
    db = get_db()
    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(days=7)

    total_jobs = await db.jobs.count_documents({"is_active": True, "is_duplicate": {"$ne": True}})
    new_jobs_7d = await db.jobs.count_documents({"is_active": True, "created_at": {"$gte": week_ago}})
    remote_jobs = await db.jobs.count_documents({"is_active": True, "work_mode": "remote"})

    async def _agg_count(field: str, limit: int = 8):
        pipeline = [
            {"$match": {"is_active": True, "is_duplicate": {"$ne": True}, field: {"$nin": [None, ""]}}},
            {"$group": {"_id": f"${field}", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
            {"$limit": limit},
        ]
        return [{"name": d["_id"], "count": d["count"]} async for d in db.jobs.aggregate(pipeline)]

    top_locations = await _agg_count("location", 8)
    top_companies = await _agg_count("company", 8)
    by_experience = await _agg_count("experience_level", 6)
    by_work_mode = await _agg_count("work_mode", 5)
    by_source = await _agg_count("source", 6)
    by_employment = await _agg_count("employment_type", 6)

    skills_pipeline = [
        {"$match": {"is_active": True, "is_duplicate": {"$ne": True}}},
        {"$unwind": "$required_skills"},
        {"$group": {"_id": "$required_skills", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 12},
    ]
    top_skills = [{"name": d["_id"], "count": d["count"]} async for d in db.jobs.aggregate(skills_pipeline)]

    return {
        "summary": {
            "total_jobs": total_jobs,
            "new_jobs_7d": new_jobs_7d,
            "remote_jobs": remote_jobs,
            "remote_percentage": round((remote_jobs / total_jobs) * 100) if total_jobs else 0,
        },
        "top_locations": top_locations,
        "top_companies": top_companies,
        "by_experience": by_experience,
        "by_work_mode": by_work_mode,
        "by_source": by_source,
        "by_employment_type": by_employment,
        "top_skills": top_skills,
        "data_coverage": "Statistics reflect only genuine jobs currently stored from connected job sources.",
        "updated_at": now.isoformat(),
    }


@router.get("/dashboard")
async def user_dashboard(user: dict = Depends(get_current_user)):
    db = get_db()
    uid = user["id"]
    profile = await db.candidate_profiles.find_one({"user_id": uid}) or {}
    resume_count = await db.resumes.count_documents({"user_id": uid})
    latest_resume = await db.resumes.find_one({"user_id": uid}, sort=[("created_at", -1)])
    saved_count = await db.saved_jobs.count_documents({"user_id": uid})
    apps_count = await db.applications.count_documents({"user_id": uid})
    interviews_count = await db.interviews.count_documents({"user_id": uid})
    total_live_jobs = await db.jobs.count_documents({"is_active": True, "is_duplicate": {"$ne": True}})
    unread_notifs = await db.notifications.count_documents({"user_id": uid, "is_read": False})

    app_status_pipeline = [
        {"$match": {"user_id": uid}},
        {"$group": {"_id": "$status", "count": {"$sum": 1}}},
    ]
    app_breakdown = [{"name": d["_id"], "count": d["count"]} async for d in db.applications.aggregate(app_status_pipeline)]

    return {
        "stats": {
            "profile_completion": profile.get("completion_percentage", 15),
            "resume_count": resume_count,
            "latest_ats_score": latest_resume.get("ats_score") if latest_resume else None,
            "saved_jobs": saved_count,
            "applications": apps_count,
            "interviews": interviews_count,
            "total_live_jobs": total_live_jobs,
            "unread_notifications": unread_notifs,
        },
        "application_breakdown": app_breakdown,
    }
