from fastapi import APIRouter
from app.models import LeaveRequest, LeaveStatus
from app.database import db

leave_router = APIRouter()

@leave_router.get("/leaves")
def get_all_leaves():
    return {"leaves": list(db.values())}

@leave_router.post("/leaves")
def submit_leave(request: LeaveRequest):
    leave_id = f"LV-{len(db)+1:03d}"
    db[leave_id] = {
        "id": leave_id,
        "employee": request.employee_name,
        "type": request.leave_type,
        "start_date": request.start_date,
        "end_date": request.end_date,
        "reason": request.reason,
        "status": "PENDING"
    }
    return {"status": "SUBMITTED", "leave_id": leave_id}

@leave_router.put("/leaves/{leave_id}/approve")
def approve_leave(leave_id: str):
    if leave_id not in db:
        return {"error": "Leave not found"}
    db[leave_id]["status"] = "APPROVED"
    return {"status": "APPROVED", "leave_id": leave_id}

@leave_router.put("/leaves/{leave_id}/reject")
def reject_leave(leave_id: str):
    if leave_id not in db:
        return {"error": "Leave not found"}
    db[leave_id]["status"] = "REJECTED"
    return {"status": "REJECTED", "leave_id": leave_id}

@leave_router.get("/leaves/{leave_id}")
def get_leave(leave_id: str):
    if leave_id not in db:
        return {"error": "Leave not found"}
    return db[leave_id]