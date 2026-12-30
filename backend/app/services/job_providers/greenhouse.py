import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
import httpx

from app.config import get_settings
from app.services.job_providers.base import BaseJobProvider, normalize_job

logger = logging.getLogger(__name__)


class GreenhouseProvider(BaseJobProvider):
    provider_name = "greenhouse"

    def status(self) -> Dict[str, Any]:
        settings = get_settings()
        return {
            "provider": self.provider_name,
            "configured": bool(settings.greenhouse_board_list),
            "requires_credentials": False,
            "boards": settings.greenhouse_board_list,
        }

    async def fetch_jobs(self, boards: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        settings = get_settings()
        target_boards = boards if boards is not None else settings.greenhouse_board_list
        results: List[Dict[str, Any]] = []

        async with httpx.AsyncClient(timeout=20.0) as client:
            for slug in target_boards:
                url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"
                try:
                    resp = await client.get(url)
                    if resp.status_code != 200:
                        logger.warning("Greenhouse board '%s' returned %s", slug, resp.status_code)
                        continue
                    payload = resp.json()
                    for item in payload.get("jobs", []):
                        loc = (item.get("location") or {}).get("name") or "Remote / Unspecified"
                        updated_raw = item.get("updated_at")
                        posted_at = None
                        if updated_raw:
                            try:
                                posted_at = datetime.fromisoformat(updated_raw.replace("Z", "+00:00"))
                            except ValueError:
                                posted_at = None
                        results.append(
                            normalize_job(
                                external_id=f"{slug}:{item.get('id')}",
                                source=self.provider_name,
                                title=item.get("title") or "Untitled Role",
                                company=slug.replace("-", " ").title(),
                                location=loc,
                                description=item.get("content") or "",
                                apply_url=item.get("absolute_url") or "",
                                posted_at=posted_at,
                                supports_direct_apply=False,
                            )
                        )
                except Exception as exc:
                    logger.warning("Greenhouse fetch failed for '%s': %s", slug, exc)
        return results
