from fastapi import APIRouter
from app.models import LeaveRequest, LeaveStatus, Feedback, FeedbackStatus
from app.database import db
import datetime

leave_router = APIRouter()
feedback_router = APIRouter()

# ---------------------------------------------------------------------------
# Leave Management Endpoints (existing functionality)
# ---------------------------------------------------------------------------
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

# ---------------------------------------------------------------------------
# Feedback Management Endpoints (new feature)
# ---------------------------------------------------------------------------
@feedback_router.post("/feedback")
def submit_feedback(request: Feedback):
    """Submit a new feedback entry.
    TODO: Validate that employee exists and that required fields are present.
    """
    feedback_id = f"FB-{len(db)+1:03d}"
    db[feedback_id] = {
        "id": feedback_id,
        "employee": request.employee_name,
        "category": request.category,
        "message": request.message,
        "submitted_at": datetime.datetime.utcnow().isoformat(),
        "status": "NEW",  # could map to FeedbackStatus.NEW
        "response": None,
        "responded_at": None,
    }
    return {"status": "SUBMITTED", "feedback_id": feedback_id}

@feedback_router.get("/feedback")
def get_all_feedback():
    """Return a list of all feedback entries.
    TODO: Add pagination and filtering (e.g., by status or employee).
    """
    feedback_items = [item for key, item in db.items() if key.startswith("FB-")]
    return {"feedback": feedback_items}

@feedback_router.get("/feedback/{feedback_id}")
def get_feedback(feedback_id: str):
    """Retrieve a single feedback entry by its ID.
    TODO: Return proper 404 HTTP error if not found.
    """
    if feedback_id not in db or not feedback_id.startswith("FB-"):
        return {"error": "Feedback not found"}
    return db[feedback_id]

@feedback_router.put("/feedback/{feedback_id}/respond")
def respond_feedback(feedback_id: str, response: str):
    """HR can respond to a feedback entry.
    TODO: Record responder identity and enforce status transitions.
    """
    if feedback_id not in db or not feedback_id.startswith("FB-"):
        return {"error": "Feedback not found"}
    db[feedback_id]["response"] = response
    db[feedback_id]["status"] = "RESPONDED"
    db[feedback_id]["responded_at"] = datetime.datetime.utcnow().isoformat()
    return {"status": "RESPONDED", "feedback_id": feedback_id}
