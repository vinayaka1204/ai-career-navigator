import re
from pathlib import Path
from typing import Any, Dict, List

TECHNICAL_SKILLS_DB = [
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "golang", "rust", "ruby", "php", "kotlin", "swift", "scala", "r",
    "react", "react.js", "next.js", "vue", "angular", "html", "css", "tailwind", "tailwindcss", "bootstrap", "redux", "vite", "webpack",
    "node.js", "nodejs", "express", "fastapi", "django", "flask", "spring boot", "spring", "asp.net", "graphql", "rest api", "restful",
    "mongodb", "postgresql", "postgres", "mysql", "sqlite", "redis", "elasticsearch", "dynamodb", "oracle", "sql", "nosql", "firebase",
    "aws", "azure", "gcp", "google cloud", "docker", "kubernetes", "k8s", "terraform", "ansible", "jenkins", "github actions", "ci/cd", "linux",
    "git", "github", "gitlab", "jira", "postman", "nginx", "apache", "kafka", "rabbitmq", "celery",
    "machine learning", "deep learning", "nlp", "natural language processing", "computer vision", "tensorflow", "pytorch", "scikit-learn",
    "pandas", "numpy", "spacy", "hugging face", "langchain", "rag", "llm", "openai", "transformers", "sentence transformers",
    "data analysis", "data science", "data engineering", "spark", "hadoop", "airflow", "etl", "tableau", "power bi", "excel",
    "microservices", "system design", "agile", "scrum", "unit testing", "pytest", "jest", "cypress", "selenium", "playwright",
    "cybersecurity", "oauth", "jwt", "owasp", "blockchain", "solidity", "flutter", "react native", "android", "ios",
]

SOFT_SKILLS_DB = [
    "communication", "leadership", "teamwork", "collaboration", "problem solving", "problem-solving",
    "critical thinking", "time management", "adaptability", "creativity", "attention to detail",
    "project management", "mentoring", "presentation", "analytical thinking", "stakeholder management",
    "negotiation", "decision making", "conflict resolution", "ownership", "self-motivated",
]

SECTION_HEADERS = {
    "summary": ["summary", "objective", "professional summary", "about me", "profile"],
    "education": ["education", "academic background", "academics", "qualifications"],
    "skills": ["skills", "technical skills", "core competencies", "technologies", "tech stack"],
    "experience": ["experience", "work experience", "employment", "professional experience", "career history"],
    "internships": ["internship", "internships", "industrial training"],
    "projects": ["projects", "personal projects", "academic projects", "key projects"],
    "certifications": ["certifications", "certificates", "licenses", "courses"],
    "achievements": ["achievements", "awards", "honors", "accomplishments", "publications"],
}


def extract_text_from_file(file_path: str) -> str:
    path = Path(file_path)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        import fitz  # PyMuPDF

        parts: List[str] = []
        with fitz.open(str(path)) as doc:
            for page in doc:
                parts.append(page.get_text("text"))
        return "\n".join(parts).strip()
    if suffix in (".docx", ".doc"):
        from docx import Document

        doc = Document(str(path))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    paragraphs.append(row_text)
        return "\n".join(paragraphs).strip()
    raise ValueError(f"Unsupported file type: {suffix}. Only PDF and DOCX are supported.")


def _find_email(text: str) -> str:
    match = re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", text)
    return match.group(0) if match else ""


def _find_phone(text: str) -> str:
    match = re.search(r"(?:\+?\d{1,3}[\s\-]?)?(?:\(?\d{3,5}\)?[\s\-]?)\d{3,5}[\s\-]?\d{4}", text)
    return match.group(0).strip() if match else ""


def _guess_name(text: str, email: str) -> str:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    for line in lines[:5]:
        if email and email in line:
            continue
        if any(ch.isdigit() for ch in line):
            continue
        words = line.split()
        if 2 <= len(words) <= 4 and all(w.replace(".", "").isalpha() for w in words):
            return line.title()
    return ""


def extract_skills(text: str) -> Dict[str, List[str]]:
    lowered = text.lower()
    tech: List[str] = []
    for skill in TECHNICAL_SKILLS_DB:
        pattern = r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9])"
        if re.search(pattern, lowered):
            label = skill.upper() if skill in ("sql", "aws", "gcp", "nlp", "rag", "llm", "etl", "jwt", "html", "css", "ios") else skill.title()
            if label not in tech:
                tech.append(label)

    soft: List[str] = []
    for skill in SOFT_SKILLS_DB:
        if skill in lowered:
            label = skill.title()
            if label not in soft:
                soft.append(label)

    return {
        "technical_skills": sorted(tech),
        "soft_skills": sorted(soft),
        "skills": sorted(set(tech + soft)),
    }


def split_sections(text: str) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = {k: [] for k in SECTION_HEADERS}
    sections["other"] = []
    current = "other"

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        cleaned = re.sub(r"[:\-_|#]+", "", line).strip().lower()
        matched_section = None
        if len(cleaned) <= 35:
            for sec, aliases in SECTION_HEADERS.items():
                if cleaned in aliases:
                    matched_section = sec
                    break
        if matched_section:
            current = matched_section
            continue
        sections[current].append(line)

    return sections


def parse_resume_text(text: str) -> Dict[str, Any]:
    email = _find_email(text)
    phone = _find_phone(text)
    full_name = _guess_name(text, email)
    skills_info = extract_skills(text)
    sections = split_sections(text)

    # Estimate years of experience from year ranges
    years = [int(y) for y in re.findall(r"\b(20\d{2}|19\d{2})\b", text)]
    exp_lines = sections.get("experience", [])
    est_years = 0.0
    if exp_lines and len(years) >= 2:
        span = max(years) - min(years)
        if 0 < span <= 40:
            est_years = float(min(span, 25))

    return {
        "full_name": full_name,
        "email": email,
        "phone": phone,
        "skills": skills_info["skills"],
        "technical_skills": skills_info["technical_skills"],
        "soft_skills": skills_info["soft_skills"],
        "education": sections.get("education", [])[:12],
        "projects": sections.get("projects", [])[:20],
        "internships": sections.get("internships", [])[:15],
        "work_experience": sections.get("experience", [])[:25],
        "certifications": sections.get("certifications", [])[:15],
        "achievements": sections.get("achievements", [])[:15],
        "summary": " ".join(sections.get("summary", []))[:600],
        "estimated_years_experience": est_years,
        "sections_present": [k for k, v in sections.items() if k != "other" and len(v) > 0],
        "word_count": len(text.split()),
        "line_count": len([ln for ln in text.splitlines() if ln.strip()]),
    }
