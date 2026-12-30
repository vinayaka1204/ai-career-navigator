from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException

from app.database import get_db
from app.deps import get_current_user, serialize_doc
from app.models.schemas import InterviewAnswerSubmitRequest, InterviewGenerateRequest
from app.services.interview_service import evaluate_answer, generate_questions

router = APIRouter(prefix="/interviews", tags=["Interview Prep"])


@router.get("")
async def list_interviews(user: dict = Depends(get_current_user)):
    db = get_db()
    docs = [serialize_doc(d) async for d in db.interviews.find({"user_id": user["id"]}).sort("created_at", -1)]
    return {"interviews": docs}


@router.post("/generate")
async def create_interview(payload: InterviewGenerateRequest, user: dict = Depends(get_current_user)):
    db = get_db()
    role = payload.role
    company = payload.company
    if payload.job_id and ObjectId.is_valid(payload.job_id):
        job = await db.jobs.find_one({"_id": ObjectId(payload.job_id)})
        if job:
            role = job.get("title", role)
            company = job.get("company", company)

    questions = generate_questions(role, company, payload.interview_type, payload.difficulty, payload.count)
    now = datetime.now(timezone.utc)
    doc = {
        "user_id": user["id"],
        "job_id": payload.job_id,
        "role": role,
        "company": company,
        "difficulty": payload.difficulty,
        "interview_type": payload.interview_type,
        "questions": questions,
        "answers": [],
        "average_score": 0,
        "status": "in_progress",
        "created_at": now,
        "updated_at": now,
    }
    res = await db.interviews.insert_one(doc)
    doc["_id"] = res.inserted_id
    return {"interview": serialize_doc(doc)}


@router.post("/{interview_id}/evaluate")
async def submit_answer(
    interview_id: str,
    payload: InterviewAnswerSubmitRequest,
    user: dict = Depends(get_current_user),
):
    if not ObjectId.is_valid(interview_id):
        raise HTTPException(status_code=400, detail="Invalid interview ID")
    db = get_db()
    interview = await db.interviews.find_one({"_id": ObjectId(interview_id), "user_id": user["id"]})
    if not interview:
        raise HTTPException(status_code=404, detail="Interview session not found")

    evaluation = evaluate_answer(payload.question, payload.answer, payload.category)
    now = datetime.now(timezone.utc)
    result_doc = {
        "user_id": user["id"],
        "interview_id": interview_id,
        "question_id": payload.question_id,
        "question": payload.question,
        "answer": payload.answer,
        "category": payload.category,
        **evaluation,
        "created_at": now,
    }
    await db.interview_results.insert_one(result_doc)

    answers = [a for a in (interview.get("answers") or []) if a.get("question_id") != payload.question_id]
    answers.append({"question_id": payload.question_id, "question": payload.question, "answer": payload.answer, **evaluation})
    avg = round(sum(a["score"] for a in answers) / len(answers)) if answers else 0
    total_q = len(interview.get("questions") or [])
    status = "completed" if len(answers) >= total_q else "in_progress"

    await db.interviews.update_one(
        {"_id": ObjectId(interview_id)},
        {"$set": {"answers": answers, "average_score": avg, "status": status, "updated_at": now}},
    )
    return {"evaluation": evaluation, "average_score": avg, "status": status}


@router.get("/results")
async def list_interview_results(user: dict = Depends(get_current_user)):
    db = get_db()
    docs = [serialize_doc(d) async for d in db.interview_results.find({"user_id": user["id"]}).sort("created_at", -1).limit(50)]
    return {"results": docs}
