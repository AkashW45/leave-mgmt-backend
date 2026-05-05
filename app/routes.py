from fastapi import APIRouter
from app.models import LeaveRequest, LeaveStatus
from app.database import db
from datetime import datetime

leave_router = APIRouter()

# TODO: Ensure each employee starts with a yearly balance of 20 days and that the balance is reset annually.

def _calculate_leave_days(start: str, end: str) -> int:
    """Calculate the inclusive number of days between two ISO date strings.
    Returns 0 if parsing fails (treated as invalid request elsewhere).
    """
    try:
        start_dt = datetime.fromisoformat(start).date()
        end_dt = datetime.fromisoformat(end).date()
        # Include both start and end dates
        delta = (end_dt - start_dt).days + 1
        return max(delta, 0)
    except Exception:
        return 0


def calculate_balance(employee_name: str) -> int:
    """Compute the remaining leave balance for *employee_name*.
    Each employee is entitled to 20 days per year. The balance is the
    entitlement minus the sum of **APPROVED** leave days.
    """
    total_taken = 0
    for leave in db.values():
        if leave.get("employee") == employee_name and leave.get("status") == "APPROVED":
            total_taken += _calculate_leave_days(leave.get("start_date", ""), leave.get("end_date", ""))
    return max(20 - total_taken, 0)

@leave_router.get("/leaves")
def get_all_leaves():
    """Return all leave requests, each enriched with the employee's current balance.
    TODO: Verify that the added ``balance`` field aligns with API contract.
    """
    enriched = []
    for entry in db.values():
        # Clone to avoid mutating the in‑memory store
        leave_copy = entry.copy()
        leave_copy["balance"] = calculate_balance(entry.get("employee"))
        enriched.append(leave_copy)
    return {"leaves": enriched}

@leave_router.post("/leaves")
def submit_leave(request: LeaveRequest):
    """Create a new leave request.
    The response now includes the employee's remaining balance.
    TODO: Validate that the request dates are sensible before creating the record.
    """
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
    return {
        "status": "SUBMITTED",
        "leave_id": leave_id,
        "balance": calculate_balance(request.employee_name)
    }

@leave_router.put("/leaves/{leave_id}/approve")
def approve_leave(leave_id: str):
    """Approve a leave request if the employee has sufficient balance.
    If the balance is insufficient, the leave is **REJECTED** and an error
    message is returned.
    TODO: Return a proper HTTP status code for insufficient balance.
    """
    if leave_id not in db:
        return {"error": "Leave not found"}

    leave = db[leave_id]
    if leave["status"] != "PENDING":
        return {"error": f"Leave already {leave['status'].lower()}"}

    requested_days = _calculate_leave_days(leave.get("start_date", ""), leave.get("end_date", ""))
    current_balance = calculate_balance(leave.get("employee"))

    if requested_days > current_balance:
        # Insufficient balance – reject the leave
        db[leave_id]["status"] = "REJECTED"
        return {
            "status": "REJECTED",
            "leave_id": leave_id,
            "reason": "INSUFFICIENT_BALANCE",
            "balance": current_balance
        }

    # Sufficient balance – approve and deduct days implicitly via calculate_balance
    db[leave_id]["status"] = "APPROVED"
    return {
        "status": "APPROVED",
        "leave_id": leave_id,
        "balance": calculate_balance(leave.get("employee"))
    }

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
    # Enrich the single leave entry with the current balance
    leave = db[leave_id].copy()
    leave["balance"] = calculate_balance(leave.get("employee"))
    return leave
