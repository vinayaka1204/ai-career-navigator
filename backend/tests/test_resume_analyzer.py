from app.services.resume_analyzer import analyze_resume, compare_resume_texts
from app.services.resume_parser import parse_resume_text

SAMPLE_RESUME = """
Aarav Sharma
aarav.sharma@example.com | +91 9876543210 | linkedin.com/in/aarav | github.com/aarav

SUMMARY
Full stack software engineer experienced in building web applications with Python, FastAPI, React, and MongoDB.

TECHNICAL SKILLS
Python, FastAPI, React, TypeScript, MongoDB, Docker, Git, SQL, REST API

EXPERIENCE
Software Engineer Intern - Acme Tech (2023 - 2024)
- Built REST APIs in FastAPI serving 5000+ daily users and reduced response latency by 35%.
- Implemented automated pytest checks and Docker deployments.

PROJECTS
AI Resume Helper
- Developed a PDF parser using Python and React.

EDUCATION
B.Tech in Computer Science, 2024
"""


def test_parse_resume_extracts_core_fields():
    parsed = parse_resume_text(SAMPLE_RESUME)
    assert parsed["email"] == "aarav.sharma@example.com"
    assert "Python" in parsed["technical_skills"]
    assert "React" in parsed["technical_skills"]
    assert "skills" in parsed["sections_present"]
    assert "education" in parsed["sections_present"]


def test_analyze_resume_includes_scores_and_disclaimer():
    parsed = parse_resume_text(SAMPLE_RESUME)
    analysis = analyze_resume(SAMPLE_RESUME, parsed, job_description="Looking for Python, FastAPI, Kubernetes, AWS developer.")
    assert 0 <= analysis["ats_score"] <= 100
    assert 0 <= analysis["quality_score"] <= 100
    assert "Python" in analysis["matching_skills"]
    assert "Kubernetes" in analysis["missing_skills"]
    assert "guarantee" in analysis["disclaimer"].lower()


def test_compare_resume_texts_detects_added_skills():
    v2 = SAMPLE_RESUME + "\nAdditional skills: Kubernetes, AWS"
    diff = compare_resume_texts(SAMPLE_RESUME, v2)
    assert "Kubernetes" in diff["added_skills"]
    assert "AWS" in diff["added_skills"]
