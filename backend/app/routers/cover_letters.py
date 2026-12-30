from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response

from app.database import get_db
from app.deps import get_current_user, serialize_doc
from app.models.schemas import CoverLetterGenerateRequest, CoverLetterUpdateRequest
from app.services.ai_service import generate_llm_response
from app.services.pdf_generator import generate_pdf_bytes

router = APIRouter(prefix="/cover-letters", tags=["Cover Letters"])


@router.get("")
async def list_cover_letters(user: dict = Depends(get_current_user)):
    db = get_db()
    docs = [serialize_doc(d) async for d in db.cover_letters.find({"user_id": user["id"]}).sort("created_at", -1)]
    return {"cover_letters": docs}


@router.post("/generate", status_code=status.HTTP_201_CREATED)
async def generate_cover_letter(payload: CoverLetterGenerateRequest, user: dict = Depends(get_current_user)):
    db = get_db()
    profile = await db.candidate_profiles.find_one({"user_id": user["id"]}) or {}
    resume = None
    if payload.resume_id and ObjectId.is_valid(payload.resume_id):
        resume = await db.resumes.find_one({"_id": ObjectId(payload.resume_id), "user_id": user["id"]})
    else:
        resume = await db.resumes.find_one({"user_id": user["id"]}, sort=[("created_at", -1)])

    skills = sorted(set((profile.get("skills") or []) + ((resume.get("parsed") or {}).get("skills") or [] if resume else [])))
    candidate_name = profile.get("full_name") or user.get("full_name") or "Candidate"
    email = user.get("email", "")
    phone = profile.get("phone", "")
    years = profile.get("years_of_experience") or 0

    system_prompt = (
        "You are an expert career writer. Draft a compelling, concise cover letter. "
        "CRITICAL: Never invent achievements, employers, degrees, or metrics not provided by the candidate."
    )
    user_prompt = (
        f"Tone: {payload.tone}\n"
        f"Candidate: {candidate_name} ({email}{', ' + phone if phone else ''})\n"
        f"Years of experience: {years}\n"
        f"Verified skills: {', '.join(skills[:15])}\n"
        f"Company: {payload.company_name}\n"
        f"Job Title: {payload.job_title}\n"
        f"Job Description: {payload.job_description[:2000]}\n"
    )
    content = await generate_llm_response(system_prompt, user_prompt, max_tokens=600)
    used_llm = content is not None

    if not content:
        skill_str = ", ".join(skills[:6]) if skills else "software development and problem solving"
        exp_line = (
            f"With {years} years of experience, I bring hands-on familiarity with {skill_str}."
            if years and float(years) > 0
            else f"I am eager to apply my skills in {skill_str} to contribute meaningfully to your team."
        )
        content = (
            f"Dear Hiring Manager,\n\n"
            f"I am writing to express my interest in the {payload.job_title} position at {payload.company_name}. "
            f"{exp_line}\n\n"
            f"After reviewing the responsibilities for this role, I am particularly excited about the opportunity to collaborate with "
            f"the {payload.company_name} team, continue growing my technical depth, and deliver reliable, user-focused results.\n\n"
            f"Thank you for considering my application. I would welcome the opportunity to discuss how my background aligns with your needs.\n\n"
            f"Sincerely,\n{candidate_name}\n"
            + (f"{email}\n" if email else "")
            + (f"{phone}\n" if phone else "")
        )

    now = datetime.now(timezone.utc)
    doc = {
        "user_id": user["id"],
        "job_id": payload.job_id,
        "resume_id": payload.resume_id,
        "title": f"{payload.job_title} - {payload.company_name}",
        "company_name": payload.company_name,
        "job_title": payload.job_title,
        "tone": payload.tone,
        "content": content,
        "used_llm": used_llm,
        "created_at": now,
        "updated_at": now,
    }
    res = await db.cover_letters.insert_one(doc)
    doc["_id"] = res.inserted_id
    return {"cover_letter": serialize_doc(doc)}


@router.put("/{letter_id}")
async def update_cover_letter(letter_id: str, payload: CoverLetterUpdateRequest, user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(letter_id):
        raise HTTPException(status_code=400, detail="Invalid ID")
    db = get_db()
    updates = {k: v for k, v in payload.model_dump(exclude_none=True).items()}
    updates["updated_at"] = datetime.now(timezone.utc)
    await db.cover_letters.update_one({"_id": ObjectId(letter_id), "user_id": user["id"]}, {"$set": updates})
    doc = await db.cover_letters.find_one({"_id": ObjectId(letter_id), "user_id": user["id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Cover letter not found")
    return {"cover_letter": serialize_doc(doc)}


@router.get("/{letter_id}/download-pdf")
async def download_cover_letter_pdf(letter_id: str, user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(letter_id):
        raise HTTPException(status_code=400, detail="Invalid ID")
    db = get_db()
    doc = await db.cover_letters.find_one({"_id": ObjectId(letter_id), "user_id": user["id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Cover letter not found")
    pdf_bytes = generate_pdf_bytes(
        title=doc.get("title") or "Cover Letter",
        subtitle=f"{doc.get('company_name', '')} | {doc.get('job_title', '')}",
        content=doc.get("content") or "",
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="cover_letter.pdf"'},
    )


@router.delete("/{letter_id}")
async def delete_cover_letter(letter_id: str, user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(letter_id):
        raise HTTPException(status_code=400, detail="Invalid ID")
    db = get_db()
    await db.cover_letters.delete_one({"_id": ObjectId(letter_id), "user_id": user["id"]})
    return {"message": "Cover letter deleted"}
