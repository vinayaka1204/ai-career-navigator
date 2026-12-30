from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException

from app.database import get_db
from app.deps import get_current_user, serialize_doc

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("")
async def list_notifications(user: dict = Depends(get_current_user)):
    db = get_db()
    docs = [serialize_doc(d) async for d in db.notifications.find({"user_id": user["id"]}).sort("created_at", -1).limit(50)]
    unread = sum(1 for d in docs if not d.get("is_read"))
    return {"notifications": docs, "unread_count": unread}


@router.post("/{notif_id}/read")
async def mark_read(notif_id: str, user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(notif_id):
        raise HTTPException(status_code=400, detail="Invalid ID")
    db = get_db()
    await db.notifications.update_one({"_id": ObjectId(notif_id), "user_id": user["id"]}, {"$set": {"is_read": True}})
    return {"ok": True}


@router.post("/read-all")
async def mark_all_read(user: dict = Depends(get_current_user)):
    db = get_db()
    await db.notifications.update_many({"user_id": user["id"], "is_read": False}, {"$set": {"is_read": True}})
    return {"ok": True}
