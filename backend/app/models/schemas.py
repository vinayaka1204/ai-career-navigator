from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, EmailStr, Field


# --- Auth ---
class SignupRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    profile_type: Literal["student", "fresher", "experienced"] = "fresher"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class GoogleAuthRequest(BaseModel):
    credential: str
    profile_type: Literal["student", "fresher", "experienced"] = "fresher"


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)


class NotificationPreferences(BaseModel):
    email_alerts: bool = True
    daily_alerts: bool = False
    weekly_recommendations: bool = True
    interview_reminders: bool = True
    deadline_reminders: bool = True
    job_closure_alerts: bool = True
    min_match_score: int = Field(default=60, ge=0, le=100)


# --- Profile ---
class EducationItem(BaseModel):
    institution: str = ""
    degree: str = ""
    field_of_study: str = ""
    start_year: str = ""
    end_year: str = ""
    grade: str = ""


class ExperienceItem(BaseModel):
    company: str = ""
    title: str = ""
    location: str = ""
    start_date: str = ""
    end_date: str = ""
    current: bool = False
    description: str = ""


class ProjectItem(BaseModel):
    name: str = ""
    description: str = ""
    technologies: List[str] = Field(default_factory=list)
    url: str = ""


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    headline: Optional[str] = None
    summary: Optional[str] = None
    profile_type: Optional[Literal["student", "fresher", "experienced"]] = None
    target_roles: Optional[List[str]] = None
    preferred_locations: Optional[List[str]] = None
    preferred_work_modes: Optional[List[str]] = None
    expected_salary: Optional[str] = None
    years_of_experience: Optional[float] = None
    skills: Optional[List[str]] = None
    soft_skills: Optional[List[str]] = None
    education: Optional[List[EducationItem]] = None
    experience: Optional[List[ExperienceItem]] = None
    projects: Optional[List[ProjectItem]] = None
    certifications: Optional[List[str]] = None
    achievements: Optional[List[str]] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None


# --- Resumes ---
class ResumeImproveRequest(BaseModel):
    resume_id: str
    target_role: Optional[str] = None
    job_id: Optional[str] = None
    job_description: Optional[str] = None


class ResumeSaveVersionRequest(BaseModel):
    title: str
    content: str
    target_role: Optional[str] = None


# --- Jobs & Applications ---
class JobReportRequest(BaseModel):
    reason: str = Field(..., min_length=5, max_length=500)


class ApplicationCreateRequest(BaseModel):
    job_id: str
    resume_id: Optional[str] = None
    applicant_name: str
    applicant_email: EmailStr
    applicant_phone: str = ""
    cover_letter: str = ""
    answers: Dict[str, Any] = Field(default_factory=dict)
    application_method: Literal["direct", "external"] = "external"
    notes: str = ""


class ApplicationUpdateRequest(BaseModel):
    status: Optional[
        Literal[
            "Saved",
            "Applied",
            "Application submitted",
            "Under review",
            "Shortlisted",
            "Interview scheduled",
            "Selected",
            "Rejected",
        ]
    ] = None
    notes: Optional[str] = None
    interview_date: Optional[str] = None
    follow_up_date: Optional[str] = None


# --- Career & AI ---
class CareerRoadmapRequest(BaseModel):
    target_role: str = Field(..., min_length=2, max_length=120)
    current_level: Literal["beginner", "intermediate", "advanced"] = "beginner"
    timeline_weeks: int = Field(default=12, ge=4, le=52)


class SkillGapRequest(BaseModel):
    target_role: str = Field(..., min_length=2, max_length=120)
    resume_id: Optional[str] = None


class ChatMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: Optional[str] = None
    job_id: Optional[str] = None
    resume_id: Optional[str] = None


class InterviewGenerateRequest(BaseModel):
    job_id: Optional[str] = None
    role: str = "Software Engineer"
    company: str = ""
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    interview_type: Literal["mixed", "technical", "hr", "coding"] = "mixed"
    count: int = Field(default=8, ge=3, le=15)


class InterviewAnswerSubmitRequest(BaseModel):
    question_id: str
    question: str
    answer: str
    category: str = "technical"


class CoverLetterGenerateRequest(BaseModel):
    job_id: Optional[str] = None
    resume_id: Optional[str] = None
    company_name: str
    job_title: str
    job_description: str = ""
    tone: Literal["professional", "enthusiastic", "concise"] = "professional"


class CoverLetterUpdateRequest(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None


# --- Admin ---
class AdminUserUpdateRequest(BaseModel):
    is_active: Optional[bool] = None
    role: Optional[Literal["user", "admin"]] = None


class AdminProviderUpdateRequest(BaseModel):
    enabled: Optional[bool] = None
    boards: Optional[List[str]] = None
