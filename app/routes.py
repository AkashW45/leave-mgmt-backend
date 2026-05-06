from fastapi import APIRouter, HTTPException
from datetime import date
from app.models import LeaveRequest, LeaveStatus
from app.database import db

leave_router = APIRouter()

# ---------------------------------------------------------------------------
# TODO: Acceptance Criteria
# - Each employee starts with 20 leave days per calendar year.
# - Submitting a leave request must not exceed the employee's remaining balance.
# - The system should expose an endpoint to query remaining leave balance.
# - Balance tracking should persist for the lifetime of the application (in‑memory
#   for this prototype).
# ---------------------------------------------------------------------------

# Constant for annual leave entitlement
ANNUAL_LEAVE_ENTITLEMENT = 20

# In‑memory tracker: employee name -> used leave days for the current year
_employee_used_days: dict[str, int] = {}


def _calculate_requested_days(start: date, end: date) -> int:
    """Calculate the number of calendar days for a leave request.

    The calculation is inclusive of both the start and end dates.
    """
    if end < start:
        raise ValueError("end_date must be on or after start_date")
    return (end - start).days + 1


@leave_router.get("/leaves")
def get_all_leaves():
    """Return all leave records stored in the mock database."""
    return {"leaves": list(db.values())}


@leave_router.post("/leaves")
def submit_leave(request: LeaveRequest):
    """Submit a new leave request after validating the employee's balance.

    The function now checks the employee's remaining leave days before creating
    the record. If the request would exceed the allowance, an HTTP 400 error is
    raised.
    """
    # Calculate how many days the request spans
    try:
        requested_days = _calculate_requested_days(request.start_date, request.end_date)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    used_days = _employee_used_days.get(request.employee_name, 0)
    remaining = ANNUAL_LEAVE_ENTITLEMENT - used_days

    if requested_days > remaining:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Insufficient leave balance. Requested {requested_days} days, "
                f"but only {remaining} days remaining."
            ),
        )

    # Create the leave entry
    leave_id = f"LV-{len(db) + 1:03d}"
    db[leave_id] = {
        "id": leave_id,
        "employee": request.employee_name,
        "type": request.leave_type,
        "start_date": request.start_date,
        "end_date": request.end_date,
        "reason": request.reason,
        "status": "PENDING",
    }

    # Update used days tracker
    _employee_used_days[request.employee_name] = used_days + requested_days

    return {"status": "SUBMITTED", "leave_id": leave_id}


@leave_router.put("/leaves/{leave_id}/approve")
def approve_leave(leave_id: str):
    """Mark a leave request as approved."""
    if leave_id not in db:
        return {"error": "Leave not found"}
    db[leave_id]["status"] = "APPROVED"
    return {"status": "APPROVED", "leave_id": leave_id}


@leave_router.put("/leaves/{leave_id}/reject")
def reject_leave(leave_id: str):
    """Mark a leave request as rejected.

    Note: For simplicity the used days are **not** rolled back on rejection.
    In a production system you would likely adjust the balance here.
    """
    if leave_id not in db:
        return {"error": "Leave not found"}
    db[leave_id]["status"] = "REJECTED"
    return {"status": "REJECTED", "leave_id": leave_id}


@leave_router.get("/leaves/{leave_id}")
def get_leave(leave_id: str):
    """Retrieve a single leave record by its identifier."""
    if leave_id not in db:
        return {"error": "Leave not found"}
    return db[leave_id]


@leave_router.get("/balance/{employee_name}")
def get_leave_balance(employee_name: str):
    """Return the remaining leave balance for the given employee.

    The balance is calculated as the annual entitlement minus the days already
    used in submitted leave requests.
    """
    used = _employee_used_days.get(employee_name, 0)
    remaining = ANNUAL_LEAVE_ENTITLEMENT - used
    return {"employee": employee_name, "used_days": used, "remaining_days": remaining}
