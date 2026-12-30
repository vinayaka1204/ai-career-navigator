import difflib
import re
from typing import Any, Dict, List, Optional

from app.services.resume_parser import extract_skills

ACTION_VERBS = [
    "achieved", "architected", "automated", "built", "created", "delivered", "designed", "developed",
    "drove", "engineered", "enhanced", "implemented", "improved", "increased", "launched", "led",
    "optimized", "reduced", "resolved", "scaled", "spearheaded", "streamlined", "tested",
]

COMMON_TYPOS = {
    "teh": "the",
    "recieve": "receive",
    "experiance": "experience",
    "managment": "management",
    "developement": "development",
    "responsibilites": "responsibilities",
    "seperate": "separate",
    "occured": "occurred",
    "acheived": "achieved",
    "sucessful": "successful",
    "proficienty": "proficiency",
    "javascirpt": "javascript",
    "pyhton": "python",
    "databse": "database",
    "communcation": "communication",
}


def analyze_resume(
    raw_text: str,
    parsed: Dict[str, Any],
    job_description: Optional[str] = None,
    target_role: Optional[str] = None,
) -> Dict[str, Any]:
    lowered = raw_text.lower()
    word_count = parsed.get("word_count", len(raw_text.split()))
    sections_present = parsed.get("sections_present", [])
    tech_skills = parsed.get("technical_skills", [])
    soft_skills = parsed.get("soft_skills", [])

    # 1. Section completeness score (0-100)
    expected_sections = ["summary", "education", "skills", "experience", "projects", "certifications"]
    found_expected = [s for s in expected_sections if s in sections_present or (s == "experience" and "internships" in sections_present)]
    section_score = round((len(found_expected) / len(expected_sections)) * 100)

    # 2. Contact info check
    contact_score = 0
    if parsed.get("full_name"):
        contact_score += 25
    if parsed.get("email"):
        contact_score += 35
    if parsed.get("phone"):
        contact_score += 25
    if "linkedin" in lowered or "github" in lowered or "portfolio" in lowered:
        contact_score += 15

    # 3. Quantified achievements & action verbs
    metrics_found = re.findall(r"\b\d+\s*(?:%|\+|x|k|m|ms|s|users|customers|projects|hours|days)\b", lowered)
    verbs_found = [v for v in ACTION_VERBS if re.search(r"\b" + v + r"\b", lowered)]
    impact_score = min(100, len(metrics_found) * 14 + len(verbs_found) * 7)

    # 4. Formatting & length score
    length_score = 100
    formatting_tips: List[str] = []
    if word_count < 180:
        length_score = 45
        formatting_tips.append("Your resume appears brief (< 180 words). Expand project impact, skills, and role outcomes.")
    elif word_count > 1200:
        length_score = 70
        formatting_tips.append("Your resume is quite long (> 1200 words). Consider tightening to 1-2 concise pages.")
    else:
        formatting_tips.append("Resume length is in a healthy range for standard screening.")

    if not re.search(r"[•\-*]\s+\w+", raw_text):
        formatting_tips.append("Use consistent bullet points for experience and project entries to improve readability.")
    if not parsed.get("email") or not parsed.get("phone"):
        formatting_tips.append("Ensure both email address and phone number are placed clearly in the header.")
    if "linkedin" not in lowered and "github" not in lowered:
        formatting_tips.append("Add links to your LinkedIn profile, GitHub, or portfolio where relevant.")

    # 5. Grammar / spelling checks
    grammar_suggestions: List[Dict[str, str]] = []
    for wrong, right in COMMON_TYPOS.items():
        if re.search(r"\b" + re.escape(wrong) + r"\b", lowered):
            grammar_suggestions.append({"issue": wrong, "suggestion": f"Replace '{wrong}' with '{right}'."})
    if re.search(r"\s{3,}", raw_text):
        grammar_suggestions.append({"issue": "Multiple consecutive spaces", "suggestion": "Normalize extra spaces for cleaner ATS parsing."})
    if re.search(r"\b(i |my |me )\b", lowered):
        grammar_suggestions.append({"issue": "First-person pronouns", "suggestion": "Prefer implied first-person action verbs instead of 'I', 'my', or 'me'."})

    # 6. Job-specific keyword matching
    jd_skills: List[str] = []
    matching_skills: List[str] = []
    missing_skills: List[str] = []
    job_match_score: Optional[int] = None

    if job_description and job_description.strip():
        jd_extracted = extract_skills(job_description)
        jd_skills = jd_extracted["skills"]
        user_skill_set = {s.lower() for s in parsed.get("skills", [])}
        matching_skills = [s for s in jd_skills if s.lower() in user_skill_set]
        missing_skills = [s for s in jd_skills if s.lower() not in user_skill_set]
        if jd_skills:
            job_match_score = round((len(matching_skills) / len(jd_skills)) * 100)
        else:
            job_match_score = 50
    else:
        # Suggest common role baseline missing skills
        baseline = ["Git", "Docker", "REST API", "SQL", "Unit Testing", "CI/CD"]
        user_skill_set = {s.lower() for s in parsed.get("skills", [])}
        missing_skills = [s for s in baseline if s.lower() not in user_skill_set]

    # 7. Overall scores (honest disclaimer included)
    keyword_score = min(100, len(tech_skills) * 8 + len(soft_skills) * 6)
    ats_score = round(
        0.28 * section_score
        + 0.22 * contact_score
        + 0.25 * keyword_score
        + 0.15 * length_score
        + 0.10 * max(0, 100 - len(grammar_suggestions) * 15)
    )
    quality_score = round(
        0.30 * impact_score
        + 0.25 * section_score
        + 0.20 * keyword_score
        + 0.15 * length_score
        + 0.10 * contact_score
    )

    if job_match_score is not None:
        ats_score = round(0.6 * ats_score + 0.4 * job_match_score)

    recommendations: List[str] = []
    if len(tech_skills) < 5:
        recommendations.append("Add a dedicated Technical Skills section grouping languages, frameworks, databases, and tools.")
    if len(metrics_found) < 2:
        recommendations.append("Quantify outcomes in your bullets (e.g., latency reduced, users served, accuracy improved) using verified metrics only.")
    if "summary" not in sections_present:
        recommendations.append("Include a concise 2-3 line summary tailored to your target role.")
    if "projects" not in sections_present:
        recommendations.append("Add 2-3 concrete projects with the tech stack used and outcomes achieved.")
    if missing_skills:
        recommendations.append(f"Consider highlighting or learning missing keywords: {', '.join(missing_skills[:8])}.")
    if target_role:
        recommendations.append(f"Align your headline and project descriptions with terminology used in {target_role} postings.")

    section_analysis = []
    for sec in expected_sections:
        present = sec in sections_present or (sec == "experience" and "internships" in sections_present)
        section_analysis.append(
            {
                "section": sec.title(),
                "present": present,
                "status": "good" if present else "missing",
                "note": "Detected in resume." if present else f"Consider adding a '{sec.title()}' section if applicable.",
            }
        )

    return {
        "ats_score": max(0, min(100, ats_score)),
        "quality_score": max(0, min(100, quality_score)),
        "section_score": section_score,
        "contact_score": contact_score,
        "keyword_score": keyword_score,
        "impact_score": impact_score,
        "job_match_score": job_match_score,
        "technical_skills": tech_skills,
        "soft_skills": soft_skills,
        "matching_skills": matching_skills,
        "missing_skills": missing_skills,
        "action_verbs_found": verbs_found,
        "quantified_metrics_count": len(metrics_found),
        "grammar_suggestions": grammar_suggestions,
        "formatting_recommendations": formatting_tips,
        "section_analysis": section_analysis,
        "improvement_suggestions": recommendations,
        "score_breakdown": [
            {"metric": "ATS Structure", "score": section_score},
            {"metric": "Contact Info", "score": contact_score},
            {"metric": "Keywords", "score": keyword_score},
            {"metric": "Impact & Verbs", "score": impact_score},
            {"metric": "Length & Format", "score": length_score},
        ],
        "disclaimer": (
            "ATS compatibility and quality scores are automated indicators based on structure, "
            "keywords, and formatting best practices. They do not guarantee interview selection or hiring."
        ),
    }


def compare_resume_texts(text_a: str, text_b: str) -> Dict[str, Any]:
    skills_a = set(extract_skills(text_a)["skills"])
    skills_b = set(extract_skills(text_b)["skills"])
    diff_lines = list(
        difflib.unified_diff(
            text_a.splitlines(),
            text_b.splitlines(),
            fromfile="Version A",
            tofile="Version B",
            lineterm="",
            n=2,
        )
    )
    return {
        "added_skills": sorted(skills_b - skills_a),
        "removed_skills": sorted(skills_a - skills_b),
        "common_skills": sorted(skills_a & skills_b),
        "word_count_a": len(text_a.split()),
        "word_count_b": len(text_b.split()),
        "diff": "\n".join(diff_lines[:200]),
    }
