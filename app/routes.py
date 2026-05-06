from fastapi import APIRouter
from app.models import LeaveRequest, LeaveStatus
from app.database import db
from datetime import datetime

leave_router = APIRouter()

# TODO: Persist employee balances in a real database and handle yearly reset
# In-memory store for employee leave balances (20 days per year)
_employee_balances: dict[str, int] = {}

def _initialize_employee_balance(employee_name: str) -> int:
    """Ensure the employee has a balance entry and return the current balance.
    Each employee starts with 20 days per year.
    """
    if employee_name not in _employee_balances:
        _employee_balances[employee_name] = 20
    return _employee_balances[employee_name]

def _calculate_leave_days(start: str, end: str) -> int:
    """Calculate the number of days for a leave request.
    Dates are expected in ISO format (YYYY-MM-DD). The calculation is inclusive.
    """
    try:
        start_dt = datetime.fromisoformat(start)
        end_dt = datetime.fromisoformat(end)
        delta = (end_dt - start_dt).days + 1
        return max(delta, 0)
    except Exception:
        # In case of malformed dates, treat as 0 days (validation should be elsewhere)
        return 0

@leave_router.get("/leaves")
def get_all_leaves():
    """Return all leave records, each including the employee's current balance.
    TODO: Add pagination and filtering.
    """
    return {"leaves": list(db.values())}

@leave_router.post("/leaves")
def submit_leave(request: LeaveRequest):
    """Create a new leave request.
    The response now includes the employee's current balance.
    TODO: Validate date range and employee existence.
    """
    # Ensure employee has a balance entry
    current_balance = _initialize_employee_balance(request.employee_name)

    leave_id = f"LV-{len(db)+1:03d}"
    db[leave_id] = {
        "id": leave_id,
        "employee": request.employee_name,
        "type": request.leave_type,
        "start_date": request.start_date,
        "end_date": request.end_date,
        "reason": request.reason,
        "status": "PENDING",
        "balance": current_balance  # balance at submission time
    }
    return {"status": "SUBMITTED", "leave_id": leave_id, "balance": current_balance}

@leave_router.put("/leaves/{leave_id}/approve")
def approve_leave(leave_id: str):
    """Approve a pending leave and decrement the employee's balance.
    The response includes the updated balance.
    TODO: Prevent approval if insufficient balance.
    """
    if leave_id not in db:
        return {"error": "Leave not found"}

    leave = db[leave_id]
    if leave["status"] != "PENDING":
        return {"error": "Leave cannot be approved in its current state"}

    # Calculate days to deduct
    days = _calculate_leave_days(leave["start_date"], leave["end_date"])
    employee = leave["employee"]
    current_balance = _initialize_employee_balance(employee)
    new_balance = max(current_balance - days, 0)
    _employee_balances[employee] = new_balance

    # Update leave record
    leave["status"] = "APPROVED"
    leave["balance"] = new_balance

    return {"status": "APPROVED", "leave_id": leave_id, "balance": new_balance}

@leave_router.put("/leaves/{leave_id}/reject")
def reject_leave(leave_id: str):
    """Reject a pending leave request.
    Balance remains unchanged.
    """
    if leave_id not in db:
        return {"error": "Leave not found"}
    db[leave_id]["status"] = "REJECTED"
    return {"status": "REJECTED", "leave_id": leave_id}

@leave_router.get("/leaves/{leave_id}")
def get_leave(leave_id: str):
    """Retrieve a single leave request, including the employee's current balance.
    TODO: Include historical balance snapshots if needed.
    """
    if leave_id not in db:
        return {"error": "Leave not found"}
    return db[leave_id]
