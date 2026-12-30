import asyncio
import logging
from celery import Celery
from celery.schedules import crontab

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

celery_app = Celery(
    "ai_career_navigator",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "sync-all-job-sources-every-6-hours": {
            "task": "app.tasks.celery_app.sync_jobs_task",
            "schedule": crontab(minute=0, hour="*/6"),
        },
    },
)


@celery_app.task(name="app.tasks.celery_app.sync_jobs_task")
def sync_jobs_task():
    """Synchronize all configured real job sources on a schedule."""
    from app.database import close_mongo_connection, connect_to_mongo
    from app.services.job_providers.manager import sync_all_providers

    async def _run():
        await connect_to_mongo()
        try:
            results = await sync_all_providers(triggered_by="celery_beat")
            logger.info("Scheduled job sync complete: %s", results)
            return results
        finally:
            await close_mongo_connection()

    return asyncio.run(_run())
