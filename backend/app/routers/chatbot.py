import uuid
from datetime import datetime, timezone
from typing import Optional
from bson import ObjectId
from fastapi import APIRouter, Depends, Query

from app.database import get_db
from app.deps import get_current_user, serialize_doc
from app.models.schemas import ChatMessageRequest
from app.services.ai_service import (
    ai_provider_status,
    generate_llm_response,
    retrieve_relevant_jobs_for_query,
)
from app.services.career_service import analyze_skill_gap

router = APIRouter(prefix="/chatbot", tags=["AI Career Chatbot"])


@router.get("/status")
async def get_chatbot_status():
    return ai_provider_status()


@router.get("/history")
async def get_chat_history(
    session_id: Optional[str] = Query(None),
    user: dict = Depends(get_current_user),
):
    db = get_db()
    query: dict = {"user_id": user["id"]}
    if session_id:
        query["session_id"] = session_id
    messages = [serialize_doc(d) async for d in db.chatbot_history.find(query).sort("created_at", 1).limit(100)]
    return {"messages": messages}


@router.post("/message")
async def send_chat_message(payload: ChatMessageRequest, user: dict = Depends(get_current_user)):
    db = get_db()
    session_id = payload.session_id or uuid.uuid4().hex
    now = datetime.now(timezone.utc)

    # Gather real user context
    profile = await db.candidate_profiles.find_one({"user_id": user["id"]}) or {}
    resume = None
    if payload.resume_id and ObjectId.is_valid(payload.resume_id):
        resume = await db.resumes.find_one({"_id": ObjectId(payload.resume_id), "user_id": user["id"]})
    else:
        resume = await db.resumes.find_one({"user_id": user["id"]}, sort=[("created_at", -1)])

    user_skills = sorted(set((profile.get("skills") or []) + ((resume.get("parsed") or {}).get("skills") or [] if resume else [])))
    target_role = (profile.get("target_roles") or [profile.get("headline") or "Software Engineer"])[0]

    # Retrieve real jobs from MongoDB for RAG context
    all_jobs = [j async for j in db.jobs.find({"is_active": True}).sort("posted_at", -1).limit(120)]
    relevant_jobs = retrieve_relevant_jobs_for_query(payload.message, all_jobs, top_k=4)

    jobs_context = "\n".join(
        f"- {j.get('title')} at {j.get('company')} ({j.get('location')}, {j.get('work_mode')}) — Skills: {', '.join((j.get('required_skills') or [])[:6])}"
        for j in relevant_jobs
    ) or "No live jobs currently synced in the database."

    system_prompt = (
        "You are AI Career Navigator, a practical, honest career coach. "
        "Use the candidate context and real job listings below. Never invent jobs, salaries, or candidate achievements."
    )
    user_prompt = (
        f"Candidate: {user.get('full_name')} ({profile.get('profile_type', 'fresher')})\n"
        f"Target role: {target_role}\n"
        f"Skills: {', '.join(user_skills[:25]) or 'Not yet added'}\n"
        f"Latest resume ATS score: {resume.get('ats_score', 'N/A') if resume else 'No resume uploaded'}\n\n"
        f"Relevant real job listings from DB:\n{jobs_context}\n\n"
        f"User question: {payload.message}"
    )

    reply = await generate_llm_response(system_prompt, user_prompt, max_tokens=700)
    used_llm = reply is not None

    if not reply:
        q_l = payload.message.lower()
        if "missing" in q_l or "skill" in q_l or "roadmap" in q_l:
            gap = analyze_skill_gap(user_skills, target_role)
            reply = (
                f"Based on your profile targeting **{target_role}** (current readiness: **{gap['readiness_score']}%**):\n\n"
                f"- **Matched skills:** {', '.join(gap['matched_skills']) or 'None detected yet'}\n"
                f"- **Missing skills to prioritize:** {', '.join(gap['missing_skills']) or 'Great coverage!'}\n\n"
                "Recommended next steps:\n"
                + "\n".join(f"- Learn **{c['skill']}** via {c['resource']}" for c in gap["recommended_courses"][:4])
            )
        elif "resume" in q_l or "improve" in q_l:
            ats = resume.get("ats_score") if resume else None
            if ats is not None:
                reply = (
                    f"Your latest resume has an ATS compatibility indicator of **{ats}/100** (note: this does not guarantee selection).\n\n"
                    "Top ways to strengthen it:\n"
                    "- Use strong action verbs and quantified real outcomes.\n"
                    "- Include a clear Technical Skills section matched to your target role.\n"
                    "- Visit **Resume Improvement** to generate and download an ATS-friendly PDF."
                )
            else:
                reply = "You haven't uploaded a resume yet. Upload a PDF or DOCX under **Resume Upload** so I can give tailored feedback."
        elif "job" in q_l or "suit" in q_l or "find" in q_l or "fresher" in q_l:
            if relevant_jobs:
                reply = "Here are relevant **real** listings currently stored from your connected job sources:\n\n" + "\n".join(
                    f"- **{j.get('title')}** at {j.get('company')} — {j.get('location')} ({j.get('work_mode')})"
                    for j in relevant_jobs
                )
            else:
                reply = "No live jobs are synchronized yet. Go to **Job Search** and click **Sync Live Jobs** to fetch real vacancies from Greenhouse, Lever, Ashby, or Adzuna."
        elif "interview" in q_l:
            reply = (
                f"To prepare for a **{target_role}** interview:\n"
                "- Review core fundamentals, system design trade-offs, and your top 2 projects.\n"
                "- Practice behavioral questions using the STAR format (Situation, Task, Action, Result).\n"
                "- Open **Interview Prep** or **Mock Interview** to practice role-specific questions with feedback."
            )
        else:
            reply = (
                f"I'm connected to your profile (**{target_role}**, {len(user_skills)} skills tracked, {len(all_jobs)} real jobs indexed). "
                "Ask me about matching jobs, missing skills, resume improvements, learning roadmaps, cover letters, or interview preparation."
            )

    await db.chatbot_history.insert_many(
        [
            {"user_id": user["id"], "session_id": session_id, "role": "user", "content": payload.message, "created_at": now},
            {"user_id": user["id"], "session_id": session_id, "role": "assistant", "content": reply, "used_llm": used_llm, "created_at": now},
        ]
    )

    return {
        "session_id": session_id,
        "reply": reply,
        "used_llm": used_llm,
        "referenced_jobs": [
            {"id": str(j["_id"]), "title": j.get("title"), "company": j.get("company"), "location": j.get("location")}
            for j in relevant_jobs
        ],
    }
