from typing import Any, Dict, List

ROLE_SKILL_MAP: Dict[str, List[str]] = {
    "software engineer": ["Python", "Java", "SQL", "Git", "REST API", "Docker", "System Design", "Unit Testing", "CI/CD", "Agile"],
    "backend developer": ["Python", "FastAPI", "Node.js", "PostgreSQL", "MongoDB", "Redis", "Docker", "REST API", "Microservices", "JWT"],
    "frontend developer": ["JavaScript", "TypeScript", "React", "HTML", "CSS", "Tailwind", "Redux", "Vite", "Jest", "Git"],
    "full stack developer": ["TypeScript", "React", "Node.js", "Python", "FastAPI", "MongoDB", "PostgreSQL", "Docker", "REST API", "Git"],
    "data scientist": ["Python", "SQL", "Pandas", "NumPy", "Scikit-Learn", "Machine Learning", "PyTorch", "NLP", "Data Analysis", "Tableau"],
    "machine learning engineer": ["Python", "PyTorch", "TensorFlow", "Scikit-Learn", "Docker", "MLOps", "NLP", "Hugging Face", "AWS", "SQL"],
    "ai engineer": ["Python", "LLM", "RAG", "LangChain", "Hugging Face", "FastAPI", "Docker", "Sentence Transformers", "OpenAI", "Vector DB"],
    "devops engineer": ["Linux", "Docker", "Kubernetes", "Terraform", "AWS", "CI/CD", "GitHub Actions", "Jenkins", "Python", "Nginx"],
    "cloud engineer": ["AWS", "Azure", "GCP", "Terraform", "Kubernetes", "Docker", "Linux", "Networking", "CI/CD", "Security"],
    "data analyst": ["SQL", "Excel", "Python", "Pandas", "Power BI", "Tableau", "Data Analysis", "Statistics", "ETL", "Communication"],
}

DEFAULT_RESOURCES = {
    "Python": "Official Python Tutorial & CS50P",
    "TypeScript": "TypeScript Handbook (typescriptlang.org)",
    "React": "Official React Docs (react.dev)",
    "FastAPI": "FastAPI Official Tutorial (fastapi.tiangolo.com)",
    "Docker": "Docker Getting Started Guide & Play with Docker",
    "Kubernetes": "Kubernetes Interactive Tutorials (kubernetes.io)",
    "SQL": "SQLBolt & PostgreSQL Tutorial",
    "MongoDB": "MongoDB University Free Courses",
    "AWS": "AWS Cloud Practitioner Essentials",
    "System Design": "System Design Primer (GitHub)",
    "Machine Learning": "Andrew Ng Machine Learning Specialization",
    "NLP": "Hugging Face NLP Course (free)",
    "RAG": "DeepLearning.AI RAG Short Courses",
    "Git": "Pro Git Book & Learn Git Branching",
    "CI/CD": "GitHub Actions Quickstart Documentation",
}


def get_role_required_skills(target_role: str) -> List[str]:
    role_l = target_role.lower().strip()
    for key, skills in ROLE_SKILL_MAP.items():
        if key in role_l or role_l in key:
            return skills
    if "front" in role_l or "ui" in role_l:
        return ROLE_SKILL_MAP["frontend developer"]
    if "back" in role_l or "api" in role_l:
        return ROLE_SKILL_MAP["backend developer"]
    if "full" in role_l:
        return ROLE_SKILL_MAP["full stack developer"]
    if "data" in role_l:
        return ROLE_SKILL_MAP["data scientist"]
    if "ml" in role_l or "ai" in role_l:
        return ROLE_SKILL_MAP["ai engineer"]
    if "devops" in role_l or "sre" in role_l:
        return ROLE_SKILL_MAP["devops engineer"]
    if "cloud" in role_l:
        return ROLE_SKILL_MAP["cloud engineer"]
    return ROLE_SKILL_MAP["software engineer"]


def analyze_skill_gap(user_skills: List[str], target_role: str) -> Dict[str, Any]:
    required = get_role_required_skills(target_role)
    user_lower = {s.lower().strip() for s in user_skills}
    matched = [s for s in required if s.lower() in user_lower]
    missing = [s for s in required if s.lower() not in user_lower]
    readiness = round((len(matched) / len(required)) * 100) if required else 0

    courses = [
        {"skill": s, "resource": DEFAULT_RESOURCES.get(s, f"Hands-on tutorial and official documentation for {s}")}
        for s in missing
    ]
    projects = [
        {
            "title": f"{target_role} Capstone Project",
            "description": f"Build and deploy a production-style application incorporating {', '.join(missing[:3] or required[:3])}.",
            "skills": (missing[:3] or required[:3]),
        },
        {
            "title": "Automated Testing & CI/CD Pipeline",
            "description": "Add unit tests, linting, Docker packaging, and a GitHub Actions workflow to an existing portfolio project.",
            "skills": ["Unit Testing", "Docker", "CI/CD"],
        },
    ]
    certifications = [
        f"Cloud Foundations (AWS Cloud Practitioner / Azure Fundamentals)" if any(k in required for k in ("AWS", "Azure", "GCP")) else f"Verified {target_role} Specialization Certificate",
        "Git & Agile Development Essentials",
    ]
    return {
        "target_role": target_role,
        "readiness_score": readiness,
        "required_skills": required,
        "matched_skills": matched,
        "missing_skills": missing,
        "recommended_courses": courses,
        "recommended_projects": projects,
        "recommended_certifications": certifications,
    }


def build_roadmap(
    user_skills: List[str],
    target_role: str,
    current_level: str,
    timeline_weeks: int,
) -> Dict[str, Any]:
    gap = analyze_skill_gap(user_skills, target_role)
    focus_skills = gap["missing_skills"] or gap["required_skills"]
    num_phases = min(4, max(2, timeline_weeks // 3))
    weeks_per_phase = max(1, timeline_weeks // num_phases)

    phases = []
    chunk_size = max(1, (len(focus_skills) + num_phases - 1) // num_phases)
    for i in range(num_phases):
        slice_skills = focus_skills[i * chunk_size : (i + 1) * chunk_size]
        if not slice_skills:
            slice_skills = ["System Design", "Portfolio Polish"]
        start_w = i * weeks_per_phase + 1
        end_w = timeline_weeks if i == num_phases - 1 else (i + 1) * weeks_per_phase
        phase_titles = [
            "Core Foundations & Setup",
            "Applied Engineering & APIs",
            "Projects, Testing & Deployment",
            "Interview Readiness & Applications",
        ]
        phases.append(
            {
                "phase": i + 1,
                "title": phase_titles[i % len(phase_titles)],
                "weeks": f"Week {start_w} - Week {end_w}",
                "skills": slice_skills,
                "tasks": [
                    f"Complete structured learning for {', '.join(slice_skills)}",
                    f"Build a mini-feature or lab demonstrating {slice_skills[0]}",
                    "Document learnings and push code to GitHub",
                ],
                "completed": False,
            }
        )

    return {
        "target_role": target_role,
        "current_level": current_level,
        "timeline_weeks": timeline_weeks,
        "readiness_score": gap["readiness_score"],
        "missing_skills": gap["missing_skills"],
        "phases": phases,
        "recommended_courses": gap["recommended_courses"],
        "recommended_projects": gap["recommended_projects"],
        "recommended_certifications": gap["recommended_certifications"],
    }
