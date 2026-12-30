from app.services.matching_engine import calculate_job_match


def test_matching_engine_scores_high_for_matching_profile():
    profile = {
        "profile_type": "fresher",
        "years_of_experience": 1,
        "location": "Bengaluru",
        "preferred_locations": ["Bengaluru"],
        "preferred_work_modes": ["remote", "hybrid"],
        "target_roles": ["Backend Developer"],
        "skills": ["Python", "FastAPI", "MongoDB", "Docker"],
        "education": [{"degree": "B.Tech", "field_of_study": "Computer Science"}],
    }
    job = {
        "title": "Junior Backend Developer",
        "location": "Bengaluru, India",
        "work_mode": "hybrid",
        "experience_level": "fresher",
        "required_skills": ["Python", "FastAPI", "MongoDB", "Redis"],
        "description": "Build backend APIs using Python, FastAPI, MongoDB, and Redis.",
    }
    result = calculate_job_match(profile, ["Git"], job)
    assert result["match_score"] >= 70
    assert "Python" in result["matching_skills"]
    assert "Redis" in result["missing_skills"]
    assert result["explanation"]
