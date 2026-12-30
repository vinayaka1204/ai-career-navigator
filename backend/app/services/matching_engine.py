from typing import Any, Dict, List

from app.services.ai_service import compute_text_similarity

# Suggested weighting:
# Skill similarity: 40%, Experience: 20%, Education: 15%, Job title similarity: 15%, Location: 10%
WEIGHTS = {
    "skills": 0.40,
    "experience": 0.20,
    "education": 0.15,
    "title": 0.15,
    "location": 0.10,
}


def _education_score(profile: Dict[str, Any], job: Dict[str, Any]) -> float:
    edu_list = profile.get("education") or []
    desc = (job.get("description") or "").lower()
    if not edu_list:
        return 0.55 if "degree" not in desc else 0.35
    edu_text = " ".join(
        str(e) if isinstance(e, str) else f"{e.get('degree', '')} {e.get('field_of_study', '')}"
        for e in edu_list
    ).lower()
    if any(k in edu_text for k in ("master", "m.tech", "m.s", "mba", "phd")):
        return 0.95
    if any(k in edu_text for k in ("bachelor", "b.tech", "b.e", "b.sc", "bca", "computer science", "engineering")):
        return 0.85
    return 0.65


def _experience_score(profile: Dict[str, Any], job: Dict[str, Any]) -> float:
    user_years = float(profile.get("years_of_experience") or 0)
    profile_type = (profile.get("profile_type") or "fresher").lower()
    level = (job.get("experience_level") or "").lower()
    if "intern" in level:
        return 0.95 if (profile_type in ("student", "fresher") or user_years <= 1.5) else 0.6
    if "entry" in level or "fresher" in level or "junior" in level:
        return 0.95 if user_years <= 2.5 else 0.75
    if "senior" in level or "staff" in level or "principal" in level:
        if user_years >= 5:
            return 0.95
        if user_years >= 3:
            return 0.65
        return 0.35
    if "mid" in level:
        if 1.5 <= user_years <= 6:
            return 0.92
        return 0.6
    return 0.75


def _location_score(profile: Dict[str, Any], job: Dict[str, Any]) -> float:
    job_loc = (job.get("location") or "").lower()
    work_mode = (job.get("work_mode") or "").lower()
    pref_locs = [l.lower() for l in (profile.get("preferred_locations") or [])]
    user_loc = (profile.get("location") or "").lower()
    pref_modes = [m.lower() for m in (profile.get("preferred_work_modes") or [])]

    if work_mode == "remote" and (not pref_modes or "remote" in pref_modes):
        return 1.0
    if not pref_locs and not user_loc:
        return 0.7
    candidates = pref_locs + ([user_loc] if user_loc else [])
    for c in candidates:
        if c and (c in job_loc or job_loc in c):
            return 1.0
    return 0.45


def calculate_job_match(
    profile: Dict[str, Any],
    resume_skills: List[str],
    job: Dict[str, Any],
) -> Dict[str, Any]:
    user_skills_raw = list(set((profile.get("skills") or []) + (resume_skills or [])))
    user_skills_lower = {s.lower().strip() for s in user_skills_raw if s}
    job_skills = [s for s in (job.get("required_skills") or []) if s]

    matching_skills = [s for s in job_skills if s.lower().strip() in user_skills_lower]
    missing_skills = [s for s in job_skills if s.lower().strip() not in user_skills_lower]

    if job_skills:
        exact_ratio = len(matching_skills) / len(job_skills)
    else:
        exact_ratio = 0.5

    semantic_skill_sim = compute_text_similarity(
        " ".join(user_skills_raw) + " " + (profile.get("summary") or ""),
        " ".join(job_skills) + " " + (job.get("description") or "")[:1200],
    )
    skill_score = min(1.0, 0.65 * exact_ratio + 0.35 * semantic_skill_sim)

    exp_score = _experience_score(profile, job)
    edu_score = _education_score(profile, job)

    target_titles = " ".join(profile.get("target_roles") or []) or profile.get("headline") or ""
    title_score = compute_text_similarity(target_titles, job.get("title") or "") if target_titles else 0.55
    loc_score = _location_score(profile, job)

    total = (
        WEIGHTS["skills"] * skill_score
        + WEIGHTS["experience"] * exp_score
        + WEIGHTS["education"] * edu_score
        + WEIGHTS["title"] * title_score
        + WEIGHTS["location"] * loc_score
    )
    match_pct = round(max(0.0, min(100.0, total * 100)))

    reasons: List[str] = []
    if matching_skills:
        reasons.append(f"Matches {len(matching_skills)} required skills ({', '.join(matching_skills[:5])}).")
    if exp_score >= 0.85:
        reasons.append("Experience level aligns well with this role.")
    if loc_score >= 0.9:
        reasons.append("Location/remote preference is a strong fit.")
    if missing_skills:
        reasons.append(f"Consider brushing up on: {', '.join(missing_skills[:4])}.")
    if not reasons:
        reasons.append("Partial relevance based on overall profile and job description.")

    alternatives = []
    title_l = (job.get("title") or "").lower()
    if "backend" in title_l:
        alternatives = ["Full Stack Engineer", "API Engineer", "Platform Engineer"]
    elif "frontend" in title_l:
        alternatives = ["UI Engineer", "Full Stack Developer", "Design Engineer"]
    elif "data" in title_l or "ml" in title_l:
        alternatives = ["Analytics Engineer", "ML Engineer", "Python Developer"]
    else:
        alternatives = ["Software Engineer", "Associate Developer", "Technical Analyst"]

    return {
        "match_score": match_pct,
        "skill_score": round(skill_score * 100),
        "experience_score": round(exp_score * 100),
        "education_score": round(edu_score * 100),
        "title_score": round(title_score * 100),
        "location_score": round(loc_score * 100),
        "matching_skills": matching_skills,
        "missing_skills": missing_skills,
        "explanation": " ".join(reasons),
        "alternative_roles": alternatives,
    }
