import logging
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING, TEXT

from app.config import get_settings

logger = logging.getLogger(__name__)

# All 17 required MongoDB collections
COLLECTIONS = [
    "users",
    "candidate_profiles",
    "resumes",
    "resume_analysis",
    "jobs",
    "job_sources",
    "job_matches",
    "saved_jobs",
    "applications",
    "interviews",
    "notifications",
    "career_roadmaps",
    "chatbot_history",
    "cover_letters",
    "interview_results",
    "admin_logs",
    "synchronization_logs",
]


class Database:
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None


db_manager = Database()


async def connect_to_mongo() -> None:
    import certifi

    settings = get_settings()
    logger.info("Connecting to MongoDB at %s (db=%s)", settings.MONGODB_URI, settings.MONGODB_DB_NAME)
    db_manager.client = AsyncIOMotorClient(
        settings.MONGODB_URI,
        serverSelectionTimeoutMS=5000,
        tls=True if settings.MONGODB_URI.startswith("mongodb+srv://") or "mongodb.net" in settings.MONGODB_URI else None,
        tlsCAFile=certifi.where() if settings.MONGODB_URI.startswith("mongodb+srv://") or "mongodb.net" in settings.MONGODB_URI else None,
    )
    db_manager.db = db_manager.client[settings.MONGODB_DB_NAME]
    await create_indexes()
    await bootstrap_defaults()


async def close_mongo_connection() -> None:
    if db_manager.client is not None:
        db_manager.client.close()
        db_manager.client = None
        db_manager.db = None
        logger.info("Closed MongoDB connection")


def get_db() -> AsyncIOMotorDatabase:
    if db_manager.db is None:
        raise RuntimeError("Database is not initialized. Call connect_to_mongo() first.")
    return db_manager.db


async def create_indexes() -> None:
    db = get_db()
    try:
        # users
        await db.users.create_index([("email", ASCENDING)], unique=True)
        await db.users.create_index([("role", ASCENDING)])
        await db.users.create_index([("reset_token", ASCENDING)], sparse=True)

        # candidate_profiles
        await db.candidate_profiles.create_index([("user_id", ASCENDING)], unique=True)
        await db.candidate_profiles.create_index([("profile_type", ASCENDING)])

        # resumes
        await db.resumes.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
        await db.resumes.create_index([("version", ASCENDING)])

        # resume_analysis
        await db.resume_analysis.create_index([("resume_id", ASCENDING)])
        await db.resume_analysis.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])

        # jobs
        await db.jobs.create_index([("external_id", ASCENDING), ("source", ASCENDING)], unique=True)
        await db.jobs.create_index([("fingerprint", ASCENDING)])
        await db.jobs.create_index([("is_active", ASCENDING), ("posted_at", DESCENDING)])
        await db.jobs.create_index([("company", ASCENDING)])
        await db.jobs.create_index([("location", ASCENDING)])
        await db.jobs.create_index([("work_mode", ASCENDING)])
        await db.jobs.create_index([("experience_level", ASCENDING)])
        await db.jobs.create_index([("required_skills", ASCENDING)])
        await db.jobs.create_index(
            [("title", TEXT), ("company", TEXT), ("description", TEXT), ("location", TEXT)],
            name="jobs_text_search",
        )

        # job_sources
        await db.job_sources.create_index([("provider", ASCENDING)], unique=True)

        # job_matches
        await db.job_matches.create_index([("user_id", ASCENDING), ("job_id", ASCENDING)], unique=True)
        await db.job_matches.create_index([("user_id", ASCENDING), ("match_score", DESCENDING)])

        # saved_jobs
        await db.saved_jobs.create_index([("user_id", ASCENDING), ("job_id", ASCENDING)], unique=True)

        # applications
        await db.applications.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
        await db.applications.create_index([("job_id", ASCENDING)])
        await db.applications.create_index([("status", ASCENDING)])

        # interviews & results
        await db.interviews.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
        await db.interview_results.create_index([("user_id", ASCENDING), ("interview_id", ASCENDING)])

        # notifications
        await db.notifications.create_index([("user_id", ASCENDING), ("is_read", ASCENDING), ("created_at", DESCENDING)])

        # career_roadmaps
        await db.career_roadmaps.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])

        # chatbot_history
        await db.chatbot_history.create_index([("user_id", ASCENDING), ("session_id", ASCENDING), ("created_at", ASCENDING)])

        # cover_letters
        await db.cover_letters.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])

        # admin_logs & synchronization_logs
        await db.admin_logs.create_index([("created_at", DESCENDING)])
        await db.synchronization_logs.create_index([("started_at", DESCENDING)])
        logger.info("MongoDB indexes ensured across all %d collections", len(COLLECTIONS))
    except Exception as exc:
        logger.warning("Index creation encountered an issue: %s", exc)


async def bootstrap_defaults() -> None:
    """Seed provider metadata and optional default admin account (no fake jobs)."""
    from datetime import datetime, timezone
    from app.security import hash_password

    db = get_db()
    settings = get_settings()
    now = datetime.now(timezone.utc)

    # Ensure job_sources records exist with accurate configuration state
    providers = [
        {
            "provider": "adzuna",
            "name": "Adzuna API",
            "description": "Global job aggregator supporting India (in), US, UK and more.",
            "requires_credentials": True,
            "is_configured": bool(settings.ADZUNA_APP_ID and settings.ADZUNA_APP_KEY),
            "supports_direct_apply": False,
            "boards": settings.adzuna_country_list,
            "status": "configured" if (settings.ADZUNA_APP_ID and settings.ADZUNA_APP_KEY) else "missing_credentials",
        },
        {
            "provider": "greenhouse",
            "name": "Greenhouse Job Board API",
            "description": "Public employer job boards (no API key required for public boards).",
            "requires_credentials": False,
            "is_configured": bool(settings.greenhouse_board_list),
            "supports_direct_apply": False,
            "boards": settings.greenhouse_board_list,
            "status": "configured" if settings.greenhouse_board_list else "disabled",
        },
        {
            "provider": "lever",
            "name": "Lever Postings API",
            "description": "Public employer job postings feed (no API key required).",
            "requires_credentials": False,
            "is_configured": bool(settings.lever_board_list),
            "supports_direct_apply": False,
            "boards": settings.lever_board_list,
            "status": "configured" if settings.lever_board_list else "disabled",
        },
        {
            "provider": "ashby",
            "name": "Ashby Public Job Posting API",
            "description": "Public Ashby HQ job posting API (no API key required).",
            "requires_credentials": False,
            "is_configured": bool(settings.ashby_board_list),
            "supports_direct_apply": False,
            "boards": settings.ashby_board_list,
            "status": "configured" if settings.ashby_board_list else "disabled",
        },
    ]

    for p in providers:
        await db.job_sources.update_one(
            {"provider": p["provider"]},
            {
                "$set": {
                    "name": p["name"],
                    "description": p["description"],
                    "requires_credentials": p["requires_credentials"],
                    "is_configured": p["is_configured"],
                    "supports_direct_apply": p["supports_direct_apply"],
                    "boards": p["boards"],
                    "status": p["status"],
                    "updated_at": now,
                },
                "$setOnInsert": {
                    "enabled": True,
                    "last_synced_at": None,
                    "last_sync_count": 0,
                    "total_jobs_fetched": 0,
                    "last_error": None,
                    "created_at": now,
                },
            },
            upsert=True,
        )

    # Bootstrap admin user if configured and missing
    if settings.DEFAULT_ADMIN_EMAIL and settings.DEFAULT_ADMIN_PASSWORD:
        existing_admin = await db.users.find_one({"email": settings.DEFAULT_ADMIN_EMAIL.lower()})
        if not existing_admin:
            admin_doc = {
                "email": settings.DEFAULT_ADMIN_EMAIL.lower(),
                "full_name": "Platform Administrator",
                "hashed_password": hash_password(settings.DEFAULT_ADMIN_PASSWORD),
                "role": "admin",
                "profile_type": "experienced",
                "is_active": True,
                "email_verified": True,
                "auth_provider": "local",
                "notification_preferences": {
                    "email_alerts": True,
                    "daily_alerts": False,
                    "weekly_recommendations": True,
                    "interview_reminders": True,
                    "deadline_reminders": True,
                    "job_closure_alerts": True,
                    "min_match_score": 60,
                },
                "created_at": now,
                "updated_at": now,
            }
            res = await db.users.insert_one(admin_doc)
            await db.candidate_profiles.insert_one(
                {
                    "user_id": str(res.inserted_id),
                    "full_name": "Platform Administrator",
                    "profile_type": "experienced",
                    "headline": "AI Career Navigator Admin",
                    "skills": [],
                    "education": [],
                    "experience": [],
                    "projects": [],
                    "certifications": [],
                    "preferences": {},
                    "completion_percentage": 20,
                    "created_at": now,
                    "updated_at": now,
                }
            )
            logger.info("Bootstrapped default admin user: %s", settings.DEFAULT_ADMIN_EMAIL)
