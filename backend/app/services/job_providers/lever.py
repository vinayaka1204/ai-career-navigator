import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import httpx

from app.config import get_settings
from app.services.job_providers.base import BaseJobProvider, normalize_job

logger = logging.getLogger(__name__)


class LeverProvider(BaseJobProvider):
    provider_name = "lever"

    def status(self) -> Dict[str, Any]:
        settings = get_settings()
        return {
            "provider": self.provider_name,
            "configured": bool(settings.lever_board_list),
            "requires_credentials": False,
            "boards": settings.lever_board_list,
        }

    async def fetch_jobs(self, boards: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        settings = get_settings()
        target_boards = boards if boards is not None else settings.lever_board_list
        results: List[Dict[str, Any]] = []

        async with httpx.AsyncClient(timeout=20.0) as client:
            for slug in target_boards:
                url = f"https://api.lever.co/v0/postings/{slug}?mode=json"
                try:
                    resp = await client.get(url)
                    if resp.status_code != 200:
                        logger.warning("Lever board '%s' returned %s", slug, resp.status_code)
                        continue
                    items = resp.json()
                    if not isinstance(items, list):
                        continue
                    for item in items:
                        cats = item.get("categories") or {}
                        loc = cats.get("location") or "Not specified"
                        commitment = cats.get("commitment") or "Full-time"
                        created_ms = item.get("createdAt")
                        posted_at = (
                            datetime.fromtimestamp(created_ms / 1000.0, tz=timezone.utc)
                            if isinstance(created_ms, (int, float))
                            else None
                        )
                        desc = item.get("descriptionPlain") or item.get("description") or ""
                        lists_text = "\n".join(
                            f"{blk.get('text', '')}: {blk.get('content', '')}" for blk in item.get("lists", [])
                        )
                        results.append(
                            normalize_job(
                                external_id=f"{slug}:{item.get('id')}",
                                source=self.provider_name,
                                title=item.get("text") or "Untitled Role",
                                company=slug.replace("-", " ").title(),
                                location=loc,
                                employment_type=commitment,
                                description=f"{desc}\n\n{lists_text}".strip(),
                                apply_url=item.get("applyUrl") or item.get("hostedUrl") or "",
                                posted_at=posted_at,
                                work_mode="remote" if str(item.get("workplaceType", "")).lower() == "remote" else None,
                                supports_direct_apply=False,
                            )
                        )
                except Exception as exc:
                    logger.warning("Lever fetch failed for '%s': %s", slug, exc)
        return results
