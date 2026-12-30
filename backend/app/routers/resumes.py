import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import Response

from app.config import get_settings
from app.database import get_db
from app.deps import get_current_user, serialize_doc
from app.models.schemas import ResumeImproveRequest, ResumeSaveVersionRequest
from app.services.ai_service import generate_llm_response
from app.services.pdf_generator import generate_pdf_bytes
from app.services.resume_analyzer import analyze_resume, compare_resume_texts
from app.services.resume_parser import extract_text_from_file, parse_resume_text

router = APIRouter(prefix="/resumes", tags=["Resumes"])

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc"}


@router.get("")
async def list_resumes(user: dict = Depends(get_current_user)):
    db = get_db()
    cursor = db.resumes.find({"user_id": user["id"]}).sort("created_at", -1)
    items = [serialize_doc(doc) async for doc in cursor]
    return {"resumes": items}


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    target_role: Optional[str] = Form(None),
    job_description: Optional[str] = Form(None),
    user: dict = Depends(get_current_user),
):
    settings = get_settings()
    filename = file.filename or "resume.pdf"
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF and DOCX resume files are supported.",
        )

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")

    upload_dir = Path(settings.UPLOAD_DIR) / user["id"]
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex}{ext}"
    stored_path = upload_dir / stored_name
    stored_path.write_bytes(content)

    try:
        raw_text = extract_text_from_file(str(stored_path))
    except Exception as exc:
        if stored_path.exists():
            os.remove(stored_path)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Could not extract text from resume: {exc}",
        )

    if not raw_text.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No readable text was found in this file. If it is a scanned PDF, please upload a text-based PDF or DOCX.",
        )

    parsed = parse_resume_text(raw_text)
    analysis = analyze_resume(raw_text, parsed, job_description=job_description, target_role=target_role)

    db = get_db()
    count = await db.resumes.count_documents({"user_id": user["id"]})
    now = datetime.now(timezone.utc)
    resume_doc = {
        "user_id": user["id"],
        "title": title or Path(filename).stem,
        "original_filename": filename,
        "file_path": str(stored_path),
        "file_size": len(content),
        "file_type": ext.lstrip("."),
        "version": count + 1,
        "raw_text": raw_text,
        "parsed": parsed,
        "target_role": target_role or "",
        "ats_score": analysis["ats_score"],
        "quality_score": analysis["quality_score"],
        "created_at": now,
        "updated_at": now,
    }
    res = await db.resumes.insert_one(resume_doc)
    resume_id = str(res.inserted_id)

    analysis_doc = {
        "resume_id": resume_id,
        "user_id": user["id"],
        "target_role": target_role or "",
        "job_description_used": bool(job_description),
        **analysis,
        "created_at": now,
    }
    a_res = await db.resume_analysis.insert_one(analysis_doc)

    # Enrich candidate profile with extracted skills if empty
    if parsed.get("skills"):
        profile = await db.candidate_profiles.find_one({"user_id": user["id"]}) or {}
        merged_skills = sorted(set((profile.get("skills") or []) + parsed["skills"]))
        profile_updates = {"skills": merged_skills, "updated_at": now}
        if not profile.get("phone") and parsed.get("phone"):
            profile_updates["phone"] = parsed["phone"]
        if not profile.get("years_of_experience") and parsed.get("estimated_years_experience"):
            profile_updates["years_of_experience"] = parsed["estimated_years_experience"]
        await db.candidate_profiles.update_one({"user_id": user["id"]}, {"$set": profile_updates}, upsert=True)

    resume_doc["_id"] = res.inserted_id
    analysis_doc["_id"] = a_res.inserted_id
    return {
        "resume": serialize_doc(resume_doc),
        "analysis": serialize_doc(analysis_doc),
    }


@router.get("/compare")
async def compare_resumes(
    version_a: str = Query(...),
    version_b: str = Query(...),
    user: dict = Depends(get_current_user),
):
    if not (ObjectId.is_valid(version_a) and ObjectId.is_valid(version_b)):
        raise HTTPException(status_code=400, detail="Invalid resume IDs")
    db = get_db()
    ra = await db.resumes.find_one({"_id": ObjectId(version_a), "user_id": user["id"]})
    rb = await db.resumes.find_one({"_id": ObjectId(version_b), "user_id": user["id"]})
    if not ra or not rb:
        raise HTTPException(status_code=404, detail="One or both resume versions were not found")
    comparison = compare_resume_texts(ra.get("raw_text", ""), rb.get("raw_text", ""))
    comparison["version_a"] = {"id": str(ra["_id"]), "title": ra.get("title"), "version": ra.get("version"), "ats_score": ra.get("ats_score")}
    comparison["version_b"] = {"id": str(rb["_id"]), "title": rb.get("title"), "version": rb.get("version"), "ats_score": rb.get("ats_score")}
    return comparison


@router.get("/{resume_id}")
async def get_resume(resume_id: str, user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(resume_id):
        raise HTTPException(status_code=400, detail="Invalid resume ID")
    db = get_db()
    resume = await db.resumes.find_one({"_id": ObjectId(resume_id), "user_id": user["id"]})
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    analysis = await db.resume_analysis.find_one({"resume_id": resume_id, "user_id": user["id"]}, sort=[("created_at", -1)])
    return {"resume": serialize_doc(resume), "analysis": serialize_doc(analysis)}


@router.post("/improve")
async def improve_resume(payload: ResumeImproveRequest, user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(payload.resume_id):
        raise HTTPException(status_code=400, detail="Invalid resume ID")
    db = get_db()
    resume = await db.resumes.find_one({"_id": ObjectId(payload.resume_id), "user_id": user["id"]})
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    jd = payload.job_description or ""
    target_role = payload.target_role or resume.get("target_role") or "Target Role"
    if payload.job_id and ObjectId.is_valid(payload.job_id):
        job = await db.jobs.find_one({"_id": ObjectId(payload.job_id)})
        if job:
            jd = job.get("description", "")
            target_role = job.get("title", target_role)

    raw_text = resume.get("raw_text", "")
    parsed = resume.get("parsed") or {}
    analysis = analyze_resume(raw_text, parsed, job_description=jd or None, target_role=target_role)

    system_prompt = (
        "You are an expert technical resume editor. Improve clarity, ATS structure, and action verbs. "
        "CRITICAL: Never fabricate employers, degrees, certifications, metrics, or skills not supported by the candidate's input."
    )
    user_prompt = (
        f"Target role: {target_role}\n"
        f"Missing keywords to consider only if genuinely applicable: {', '.join(analysis['missing_skills'][:10])}\n\n"
        f"Original Resume:\n{raw_text[:5000]}\n\n"
        "Rewrite this resume cleanly in plain text with uppercase section headings and bullet points starting with '- '."
    )
    improved_text = await generate_llm_response(system_prompt, user_prompt, max_tokens=1400)
    used_llm = improved_text is not None

    if not improved_text:
        name = parsed.get("full_name") or user.get("full_name") or "Candidate Name"
        contact = " | ".join(filter(None, [parsed.get("email"), parsed.get("phone")]))
        skills_line = ", ".join(parsed.get("technical_skills") or [])
        soft_line = ", ".join(parsed.get("soft_skills") or [])
        lines = [
            name.upper(),
            contact,
            "",
            "SUMMARY",
            parsed.get("summary")
            or f"Motivated candidate targeting {target_role} roles with strengths in {', '.join((parsed.get('technical_skills') or ['software engineering'])[:4])}.",
            "",
            "TECHNICAL SKILLS",
            f"- Core: {skills_line}" if skills_line else "- Add your verified technical skills here",
        ]
        if soft_line:
            lines.append(f"- Soft Skills: {soft_line}")
        for sec_key, sec_title in [
            ("work_experience", "EXPERIENCE"),
            ("internships", "INTERNSHIPS"),
            ("projects", "PROJECTS"),
            ("education", "EDUCATION"),
            ("certifications", "CERTIFICATIONS"),
            ("achievements", "ACHIEVEMENTS"),
        ]:
            sec_items = parsed.get(sec_key) or []
            if sec_items:
                lines.extend(["", sec_title])
                for item in sec_items:
                    lines.append(f"- {item.lstrip('-•* ').strip()}")
        improved_text = "\n".join(lines)

    return {
        "improved_text": improved_text,
        "used_llm": used_llm,
        "analysis": analysis,
        "note": (
            "Generated using configured LLM API."
            if used_llm
            else "Restructured locally into an ATS-friendly format without inventing credentials. Configure OPENAI_API_KEY or GEMINI_API_KEY for deeper rewriting."
        ),
    }


@router.post("/versions", status_code=status.HTTP_201_CREATED)
async def save_resume_version(payload: ResumeSaveVersionRequest, user: dict = Depends(get_current_user)):
    db = get_db()
    parsed = parse_resume_text(payload.content)
    analysis = analyze_resume(payload.content, parsed, target_role=payload.target_role)
    count = await db.resumes.count_documents({"user_id": user["id"]})
    now = datetime.now(timezone.utc)
    doc = {
        "user_id": user["id"],
        "title": payload.title,
        "original_filename": f"{payload.title.replace(' ', '_')}.pdf",
        "file_path": "",
        "file_size": len(payload.content.encode("utf-8")),
        "file_type": "generated",
        "version": count + 1,
        "raw_text": payload.content,
        "parsed": parsed,
        "target_role": payload.target_role or "",
        "ats_score": analysis["ats_score"],
        "quality_score": analysis["quality_score"],
        "created_at": now,
        "updated_at": now,
    }
    res = await db.resumes.insert_one(doc)
    await db.resume_analysis.insert_one({"resume_id": str(res.inserted_id), "user_id": user["id"], **analysis, "created_at": now})
    doc["_id"] = res.inserted_id
    return {"resume": serialize_doc(doc), "analysis": analysis}


@router.get("/{resume_id}/download-pdf")
async def download_resume_pdf(resume_id: str, user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(resume_id):
        raise HTTPException(status_code=400, detail="Invalid resume ID")
    db = get_db()
    resume = await db.resumes.find_one({"_id": ObjectId(resume_id), "user_id": user["id"]})
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    pdf_bytes = generate_pdf_bytes(
        title=resume.get("title") or "Resume",
        subtitle=f"Version {resume.get('version', 1)} | AI Career Navigator Export",
        content=resume.get("raw_text") or "",
    )
    safe_name = (resume.get("title") or "resume").replace(" ", "_")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}.pdf"'},
    )


@router.delete("/{resume_id}")
async def delete_resume(resume_id: str, user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(resume_id):
        raise HTTPException(status_code=400, detail="Invalid resume ID")
    db = get_db()
    resume = await db.resumes.find_one({"_id": ObjectId(resume_id), "user_id": user["id"]})
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    file_path = resume.get("file_path")
    if file_path and os.path.exists(file_path):
        try:
            os.remove(file_path)
        except OSError:
            pass
    await db.resumes.delete_one({"_id": ObjectId(resume_id)})
    await db.resume_analysis.delete_many({"resume_id": resume_id})
    return {"message": "Resume deleted"}
