from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException

from app.database import get_db
from app.deps import get_current_user, serialize_doc
from app.models.schemas import CareerRoadmapRequest, SkillGapRequest
from app.services.career_service import analyze_skill_gap, build_roadmap

router = APIRouter(prefix="/career", tags=["Career Guidance"])


async def _get_user_skills(user_id: str, resume_id: str = None) -> list:
    db = get_db()
    profile = await db.candidate_profiles.find_one({"user_id": user_id}) or {}
    skills = list(profile.get("skills") or [])
    resume = None
    if resume_id and ObjectId.is_valid(resume_id):
        resume = await db.resumes.find_one({"_id": ObjectId(resume_id), "user_id": user_id})
    else:
        resume = await db.resumes.find_one({"user_id": user_id}, sort=[("created_at", -1)])
    if resume:
        skills.extend((resume.get("parsed") or {}).get("skills") or [])
    return sorted(set(skills))


@router.post("/skill-gap")
async def skill_gap(payload: SkillGapRequest, user: dict = Depends(get_current_user)):
    skills = await _get_user_skills(user["id"], payload.resume_id)
    gap = analyze_skill_gap(skills, payload.target_role)
    gap["user_skills"] = skills
    return gap


@router.get("/roadmaps")
async def list_roadmaps(user: dict = Depends(get_current_user)):
    db = get_db()
    docs = [serialize_doc(d) async for d in db.career_roadmaps.find({"user_id": user["id"]}).sort("created_at", -1)]
    return {"roadmaps": docs}


@router.post("/roadmaps")
async def create_roadmap(payload: CareerRoadmapRequest, user: dict = Depends(get_current_user)):
    db = get_db()
    skills = await _get_user_skills(user["id"])
    roadmap = build_roadmap(skills, payload.target_role, payload.current_level, payload.timeline_weeks)
    now = datetime.now(timezone.utc)
    doc = {
        "user_id": user["id"],
        **roadmap,
        "progress_percentage": 0,
        "created_at": now,
        "updated_at": now,
    }
    res = await db.career_roadmaps.insert_one(doc)
    doc["_id"] = res.inserted_id
    return {"roadmap": serialize_doc(doc)}


@router.patch("/roadmaps/{roadmap_id}/phase/{phase_index}")
async def toggle_roadmap_phase(roadmap_id: str, phase_index: int, user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(roadmap_id):
        raise HTTPException(status_code=400, detail="Invalid roadmap ID")
    db = get_db()
    doc = await db.career_roadmaps.find_one({"_id": ObjectId(roadmap_id), "user_id": user["id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Roadmap not found")
    phases = doc.get("phases") or []
    if not (0 <= phase_index < len(phases)):
        raise HTTPException(status_code=400, detail="Invalid phase index")
    phases[phase_index]["completed"] = not phases[phase_index].get("completed", False)
    done = sum(1 for p in phases if p.get("completed"))
    progress = round((done / len(phases)) * 100) if phases else 0
    await db.career_roadmaps.update_one(
        {"_id": ObjectId(roadmap_id)},
        {"$set": {"phases": phases, "progress_percentage": progress, "updated_at": datetime.now(timezone.utc)}},
    )
    updated = await db.career_roadmaps.find_one({"_id": ObjectId(roadmap_id)})
    return {"roadmap": serialize_doc(updated)}
