import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from app.database import get_db
from app.services.job_providers.adzuna import AdzunaProvider
from app.services.job_providers.ashby import AshbyProvider
from app.services.job_providers.base import BaseJobProvider
from app.services.job_providers.greenhouse import GreenhouseProvider
from app.services.job_providers.lever import LeverProvider

logger = logging.getLogger(__name__)

PROVIDERS: Dict[str, BaseJobProvider] = {
    "adzuna": AdzunaProvider(),
    "greenhouse": GreenhouseProvider(),
    "lever": LeverProvider(),
    "ashby": AshbyProvider(),
}


async def sync_provider(provider_name: str, triggered_by: str = "manual") -> Dict[str, Any]:
    """Synchronize a single real job provider with dedup & expiration tracking."""
    db = get_db()
    provider = PROVIDERS.get(provider_name)
    if not provider:
        return {"provider": provider_name, "status": "error", "error": "Unknown provider"}

    source_doc = await db.job_sources.find_one({"provider": provider_name}) or {}
    if not source_doc.get("enabled", True):
        return {"provider": provider_name, "status": "skipped", "reason": "disabled"}

    status_info = provider.status()
    if not status_info.get("configured"):
        await db.job_sources.update_one(
            {"provider": provider_name},
            {"$set": {"status": "missing_credentials", "is_configured": False, "updated_at": datetime.now(timezone.utc)}},
        )
        return {
            "provider": provider_name,
            "status": "missing_credentials",
            "fetched": 0,
            "inserted": 0,
            "updated": 0,
            "duplicates": 0,
            "note": status_info.get("note", "Provider not configured"),
        }

    started_at = datetime.now(timezone.utc)
    boards = source_doc.get("boards") or status_info.get("boards")
    inserted = 0
    updated = 0
    duplicates = 0
    error_msg: Optional[str] = None

    try:
        jobs = await provider.fetch_jobs(boards=boards)
        seen_external_ids: List[str] = []

        for job in jobs:
            ext_id = job["external_id"]
            seen_external_ids.append(ext_id)
            existing = await db.jobs.find_one({"external_id": ext_id, "source": provider_name})
            if existing:
                await db.jobs.update_one(
                    {"_id": existing["_id"]},
                    {"$set": {**job, "is_active": True, "is_expired": False}},
                )
                updated += 1
            else:
                dup = await db.jobs.find_one(
                    {"fingerprint": job["fingerprint"], "is_active": True, "source": {"$ne": provider_name}}
                )
                job["is_duplicate"] = dup is not None
                if dup is not None:
                    duplicates += 1
                job["created_at"] = started_at
                await db.jobs.insert_one(job)
                inserted += 1

        # Mark previously active jobs from this provider not seen in > 7 days as expired
        expired_cutoff = started_at - timedelta(days=7)
        if seen_external_ids:
            await db.jobs.update_many(
                {
                    "source": provider_name,
                    "is_active": True,
                    "last_checked_at": {"$lt": expired_cutoff},
                },
                {"$set": {"is_active": False, "is_expired": True, "availability_status": "expired"}},
            )

        finished_at = datetime.now(timezone.utc)
        await db.job_sources.update_one(
            {"provider": provider_name},
            {
                "$set": {
                    "status": "connected" if jobs else "connected_empty",
                    "is_configured": True,
                    "last_synced_at": finished_at,
                    "last_sync_count": len(jobs),
                    "last_error": None,
                    "updated_at": finished_at,
                },
                "$inc": {"total_jobs_fetched": inserted},
            },
        )
        log_doc = {
            "provider": provider_name,
            "triggered_by": triggered_by,
            "status": "success",
            "fetched": len(jobs),
            "inserted": inserted,
            "updated": updated,
            "duplicates": duplicates,
            "error": None,
            "started_at": started_at,
            "finished_at": finished_at,
        }
        await db.synchronization_logs.insert_one(log_doc)
        return {k: v for k, v in log_doc.items() if k != "_id"}
    except Exception as exc:
        error_msg = str(exc)
        logger.exception("Sync failed for %s", provider_name)
        finished_at = datetime.now(timezone.utc)
        await db.job_sources.update_one(
            {"provider": provider_name},
            {"$set": {"status": "error", "last_error": error_msg, "updated_at": finished_at}},
        )
        await db.synchronization_logs.insert_one(
            {
                "provider": provider_name,
                "triggered_by": triggered_by,
                "status": "error",
                "fetched": 0,
                "inserted": 0,
                "updated": 0,
                "duplicates": 0,
                "error": error_msg,
                "started_at": started_at,
                "finished_at": finished_at,
            }
        )
        return {"provider": provider_name, "status": "error", "error": error_msg}


async def sync_all_providers(triggered_by: str = "manual") -> List[Dict[str, Any]]:
    results = []
    for name in PROVIDERS:
        results.append(await sync_provider(name, triggered_by=triggered_by))
    return results
