import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
import httpx

from app.config import get_settings
from app.services.job_providers.base import BaseJobProvider, normalize_job

logger = logging.getLogger(__name__)


class AdzunaProvider(BaseJobProvider):
    provider_name = "adzuna"

    def status(self) -> Dict[str, Any]:
        settings = get_settings()
        configured = bool(settings.ADZUNA_APP_ID and settings.ADZUNA_APP_KEY)
        return {
            "provider": self.provider_name,
            "configured": configured,
            "requires_credentials": True,
            "boards": settings.adzuna_country_list,
            "note": None if configured else "Set ADZUNA_APP_ID and ADZUNA_APP_KEY in .env to enable Adzuna live job sync.",
        }

    async def fetch_jobs(self, boards: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        settings = get_settings()
        if not (settings.ADZUNA_APP_ID and settings.ADZUNA_APP_KEY):
            logger.info("Adzuna credentials missing; skipping Adzuna sync.")
            return []

        countries = boards if boards is not None else settings.adzuna_country_list
        results: List[Dict[str, Any]] = []

        async with httpx.AsyncClient(timeout=20.0) as client:
            for country in countries:
                url = f"https://api.adzuna.com/v1/api/jobs/{country}/search/1"
                params = {
                    "app_id": settings.ADZUNA_APP_ID,
                    "app_key": settings.ADZUNA_APP_KEY,
                    "results_per_page": 25,
                    "what": "software developer",
                    "content-type": "application/json",
                }
                try:
                    resp = await client.get(url, params=params)
                    if resp.status_code != 200:
                        logger.warning("Adzuna (%s) returned %s", country, resp.status_code)
                        continue
                    payload = resp.json()
                    for item in payload.get("results", []):
                        loc = (item.get("location") or {}).get("display_name") or country.upper()
                        comp_name = (item.get("company") or {}).get("display_name") or "Unknown Company"
                        created = item.get("created")
                        posted_at = None
                        if created:
                            try:
                                posted_at = datetime.fromisoformat(created.replace("Z", "+00:00"))
                            except ValueError:
                                posted_at = None
                        s_min = item.get("salary_min")
                        s_max = item.get("salary_max")
                        currency = "INR" if country == "in" else ("GBP" if country == "gb" else "USD")
                        sal_text = None
                        if s_min or s_max:
                            sal_text = f"{currency} {int(s_min or 0):,} - {int(s_max or s_min or 0):,}"
                        results.append(
                            normalize_job(
                                external_id=f"{country}:{item.get('id')}",
                                source=self.provider_name,
                                title=item.get("title") or "Untitled Role",
                                company=comp_name,
                                location=loc,
                                country=country.upper(),
                                description=item.get("description") or "",
                                apply_url=item.get("redirect_url") or "",
                                salary_min=s_min,
                                salary_max=s_max,
                                salary_currency=currency,
                                salary_text=sal_text,
                                posted_at=posted_at,
                                supports_direct_apply=False,
                            )
                        )
                except Exception as exc:
                    logger.warning("Adzuna fetch failed for '%s': %s", country, exc)
        return results
