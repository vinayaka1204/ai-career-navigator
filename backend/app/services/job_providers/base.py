import hashlib
import re
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from html import unescape
from typing import Any, Dict, List, Optional

from app.services.resume_parser import extract_skills


def strip_html(raw: str) -> str:
    if not raw:
        return ""
    text = re.sub(r"<br\s*/?>", "\n", raw, flags=re.IGNORECASE)
    text = re.sub(r"</p>|</li>|</div>|</h\d>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = unescape(text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def infer_work_mode(title: str, location: str, description: str) -> str:
    blob = f"{title} {location} {description[:500]}".lower()
    if "remote" in blob or "work from home" in blob or "distributed" in blob:
        if "hybrid" in blob:
            return "hybrid"
        return "remote"
    if "hybrid" in blob:
        return "hybrid"
    return "onsite"


def infer_experience_level(title: str, description: str) -> str:
    t = title.lower()
    if any(k in t for k in ("intern", "internship", "co-op", "trainee")):
        return "internship"
    if any(k in t for k in ("senior", "sr.", "staff", "principal", "lead", "architect", "manager", "director", "vp ")):
        return "senior"
    if any(k in t for k in ("junior", "jr.", "entry", "fresher", "new grad", "graduate", "associate")):
        return "fresher"
    d = description[:800].lower()
    if any(k in d for k in ("0-1 year", "0-2 year", "new graduate", "entry level")):
        return "fresher"
    return "mid"


def make_job_fingerprint(title: str, company: str, location: str) -> str:
    key = f"{title.strip().lower()}|{company.strip().lower()}|{location.strip().lower()}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]


def normalize_job(
    *,
    external_id: str,
    source: str,
    title: str,
    company: str,
    location: str,
    description: str,
    apply_url: str,
    company_logo: Optional[str] = None,
    employment_type: str = "Full-time",
    salary_min: Optional[float] = None,
    salary_max: Optional[float] = None,
    salary_currency: Optional[str] = None,
    salary_text: Optional[str] = None,
    posted_at: Optional[datetime] = None,
    work_mode: Optional[str] = None,
    experience_level: Optional[str] = None,
    supports_direct_apply: bool = False,
    country: Optional[str] = None,
) -> Dict[str, Any]:
    clean_desc = strip_html(description)
    skills = extract_skills(f"{title}\n{clean_desc}")["technical_skills"]
    wm = work_mode or infer_work_mode(title, location, clean_desc)
    exp = experience_level or infer_experience_level(title, clean_desc)
    now = datetime.now(timezone.utc)

    return {
        "external_id": str(external_id),
        "source": source,
        "fingerprint": make_job_fingerprint(title, company, location),
        "title": title.strip(),
        "company": company.strip(),
        "company_logo": company_logo,
        "location": (location or "Not specified").strip(),
        "country": country,
        "work_mode": wm,
        "employment_type": employment_type or "Full-time",
        "experience_level": exp,
        "description": clean_desc,
        "required_skills": skills[:25],
        "salary_min": salary_min,
        "salary_max": salary_max,
        "salary_currency": salary_currency,
        "salary_text": salary_text,
        "apply_url": apply_url,
        "supports_direct_apply": supports_direct_apply,
        "posted_at": posted_at,
        "last_checked_at": now,
        "is_active": True,
        "is_expired": False,
        "is_duplicate": False,
        "availability_status": "available",
        "updated_at": now,
    }


class BaseJobProvider(ABC):
    provider_name: str = "base"

    @abstractmethod
    async def fetch_jobs(self, boards: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Fetch real job postings from the external provider."""

    @abstractmethod
    def status(self) -> Dict[str, Any]:
        """Return integration status without exposing secrets."""
