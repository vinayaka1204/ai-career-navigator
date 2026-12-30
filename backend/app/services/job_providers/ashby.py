import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
import httpx

from app.config import get_settings
from app.services.job_providers.base import BaseJobProvider, normalize_job

logger = logging.getLogger(__name__)


class AshbyProvider(BaseJobProvider):
    provider_name = "ashby"

    def status(self) -> Dict[str, Any]:
        settings = get_settings()
        return {
            "provider": self.provider_name,
            "configured": bool(settings.ashby_board_list),
            "requires_credentials": False,
            "boards": settings.ashby_board_list,
        }

    async def fetch_jobs(self, boards: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        settings = get_settings()
        target_boards = boards if boards is not None else settings.ashby_board_list
        results: List[Dict[str, Any]] = []

        async with httpx.AsyncClient(timeout=20.0) as client:
            for slug in target_boards:
                url = f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true"
                try:
                    resp = await client.get(url)
                    if resp.status_code != 200:
                        logger.warning("Ashby board '%s' returned %s", slug, resp.status_code)
                        continue
                    payload = resp.json()
                    for item in payload.get("jobs", []):
                        loc = item.get("location") or "Not specified"
                        pub_raw = item.get("publishedAt")
                        posted_at = None
                        if pub_raw:
                            try:
                                posted_at = datetime.fromisoformat(pub_raw.replace("Z", "+00:00"))
                            except ValueError:
                                posted_at = None
                        comp = item.get("compensation") or {}
                        sal_text = comp.get("compensationTierSummary")
                        is_remote = bool(item.get("isRemote"))
                        results.append(
                            normalize_job(
                                external_id=f"{slug}:{item.get('id')}",
                                source=self.provider_name,
                                title=item.get("title") or "Untitled Role",
                                company=slug.replace("-", " ").title(),
                                location=loc,
                                employment_type=item.get("employmentType") or "Full-time",
                                description=item.get("descriptionPlain") or item.get("descriptionHtml") or "",
                                apply_url=item.get("applyUrl") or item.get("jobUrl") or "",
                                salary_text=sal_text,
                                posted_at=posted_at,
                                work_mode="remote" if is_remote else None,
                                supports_direct_apply=False,
                            )
                        )
                except Exception as exc:
                    logger.warning("Ashby fetch failed for '%s': %s", slug, exc)
        return results
