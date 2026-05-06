from fastapi import APIRouter
from app.models import LeaveRequest, LeaveStatus
from app.database import db
from datetime import datetime

leave_router = APIRouter()

# In‑memory store for employee leave balances. Each employee starts with 20 days per year.
# TODO: Replace with persistent storage (e.g., a DB table) for production use.
employee_balances: dict[str, int] = {}

def _init_employee_balance(employee: str) -> None:
    """Ensure the employee has a balance entry; initialise to 20 days if missing."""
    if employee not in employee_balances:
        employee_balances[employee] = 20  # yearly allocation

def _calculate_requested_days(start: str, end: str) -> int:
    """Return the inclusive number of days between two ISO‑format dates."""
    start_dt = datetime.fromisoformat(start)
    end_dt = datetime.fromisoformat(end)
    delta = (end_dt - start_dt).days + 1
    return max(delta, 0)

@leave_router.get("/leaves")
def get_all_leaves():
    """Return all leave records with the employee's remaining balance attached.

    TODO: Adjust schema to match API contract – include `remaining_balance` for each leave.
    """
    leaves_with_balance = []
    for leave in db.values():
        employee = leave.get("employee")
        _init_employee_balance(employee)
        leave_copy = leave.copy()
        leave_copy["remaining_balance"] = employee_balances[employee]
        leaves_with_balance.append(leave_copy)
    return {"leaves": leaves_with_balance}

@leave_router.post("/leaves")
def submit_leave(request: LeaveRequest):
    """Submit a new leave request.

    The request is stored with status *PENDING*. The employee's remaining balance is not
    deducted until the leave is approved.
    """
    employee = request.employee_name
    _init_employee_balance(employee)

    # Validate that the employee has enough balance for the requested period.
    requested_days = _calculate_requested_days(request.start_date, request.end_date)
    if requested_days > employee_balances[employee]:
        return {
            "error": "Insufficient leave balance",
            "required_days": requested_days,
            "available_balance": employee_balances[employee]
        }

    leave_id = f"LV-{len(db)+1:03d}"
    db[leave_id] = {
        "id": leave_id,
        "employee": employee,
        "type": request.leave_type,
        "start_date": request.start_date,
        "end_date": request.end_date,
        "reason": request.reason,
        "status": "PENDING",
        # mandatory balance field for forward compatibility
        "balance": employee_balances[employee]
    }
    return {
        "status": "SUBMITTED",
        "leave_id": leave_id,
        "remaining_balance": employee_balances[employee]
    }

@leave_router.put("/leaves/{leave_id}/approve")
def approve_leave(leave_id: str):
    """Approve a pending leave request and deduct the used days from the employee's balance."""
    if leave_id not in db:
        return {"error": "Leave not found"}

    leave = db[leave_id]
    if leave["status"] == "APPROVED":
        return {"status": "ALREADY_APPROVED", "leave_id": leave_id}

    employee = leave["employee"]
    _init_employee_balance(employee)
    requested_days = _calculate_requested_days(leave["start_date"], leave["end_date"])

    if requested_days > employee_balances[employee]:
        return {
            "error": "Insufficient leave balance to approve",
            "required_days": requested_days,
            "available_balance": employee_balances[employee]
        }

    # Deduct balance and mark as approved
    employee_balances[employee] -= requested_days
    leave["status"] = "APPROVED"
    leave["balance"] = employee_balances[employee]
    return {"status": "APPROVED", "leave_id": leave_id, "remaining_balance": employee_balances[employee]}

@leave_router.put("/leaves/{leave_id}/reject")
def reject_leave(leave_id: str):
    """Reject a leave request. If it was already approved, restore the deducted balance."""
    if leave_id not in db:
        return {"error": "Leave not found"}

    leave = db[leave_id]
    previous_status = leave["status"]
    employee = leave["employee"]
    _init_employee_balance(employee)

    if previous_status == "APPROVED":
        # Restore balance because the leave is being undone
        restored_days = _calculate_requested_days(leave["start_date"], leave["end_date"])
        employee_balances[employee] += restored_days

    leave["status"] = "REJECTED"
    leave["balance"] = employee_balances[employee]
    return {"status": "REJECTED", "leave_id": leave_id, "remaining_balance": employee_balances[employee]}

@leave_router.get("/leaves/{leave_id}")
def get_leave(leave_id: str):
    """Retrieve a specific leave record, enriched with the employee's remaining balance."""
    if leave_id not in db:
        return {"error": "Leave not found"}
    leave = db[leave_id].copy()
    employee = leave.get("employee")
    _init_employee_balance(employee)
    leave["remaining_balance"] = employee_balances[employee]
    return leave
