from fastapi import APIRouter
from app.models import LeaveRequest, LeaveStatus
from app.database import db
from datetime import date, datetime

leave_router = APIRouter()

# ------------------------------------------------------------
# In‑memory store for employee leave balances.
# Each employee starts with 20 days per calendar year.
# TODO: Persist this information in the real database.
# ------------------------------------------------------------
_employee_balances: dict[str, int] = {}
_DEFAULT_ANNUAL_BALANCE = 20


def _initialize_balance(employee: str) -> None:
    """Ensure an employee has a balance entry.

    If the employee is not yet known, they receive the default annual
    allocation. In a production system this would be calculated based on
    the employee's hire date, carry‑over, etc.
    """
    if employee not in _employee_balances:
        _employee_balances[employee] = _DEFAULT_ANNUAL_BALANCE


def _calculate_requested_days(start: date, end: date) -> int:
    """Return the inclusive number of leave days requested.

    Assumes ``start`` and ``end`` are ``datetime.date`` objects.
    """
    return (end - start).days + 1


@leave_router.get("/leaves")
def get_all_leaves():
    """Return all leave requests.

    The response format is unchanged, but each leave now also stores the
    number of days requested (``requested_days``).  The caller can query an
    employee's current balance via ``/leaves/{leave_id}``.
    """
    return {"leaves": list(db.values())}


@leave_router.post("/leaves")
def submit_leave(request: LeaveRequest):
    """Create a new leave request after validating available balance.

    * The employee must have enough remaining days.
    * The request is stored with status ``PENDING``.
    * The number of requested days is recorded for later deduction.
    """
    employee = request.employee_name
    _initialize_balance(employee)

    # Compute the number of days requested (inclusive).
    try:
        start_dt = request.start_date if isinstance(request.start_date, date) else datetime.fromisoformat(request.start_date).date()
        end_dt = request.end_date if isinstance(request.end_date, date) else datetime.fromisoformat(request.end_date).date()
    except Exception as e:
        return {"error": f"Invalid date format: {e}"}

    requested_days = _calculate_requested_days(start_dt, end_dt)
    if requested_days <= 0:
        return {"error": "End date must be after start date"}

    # Validate balance.
    if _employee_balances[employee] < requested_days:
        return {
            "error": "Insufficient leave balance",
            "available_balance": _employee_balances[employee],
            "requested_days": requested_days,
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
        "requested_days": requested_days,
    }
    return {"status": "SUBMITTED", "leave_id": leave_id}


@leave_router.put("/leaves/{leave_id}/approve")
def approve_leave(leave_id: str):
    """Approve a pending leave and deduct the balance.

    * If the leave does not exist or is not pending, an error is returned.
    * The employee's balance is decreased by the number of days recorded
      on the leave request.
    """
    if leave_id not in db:
        return {"error": "Leave not found"}
    leave = db[leave_id]
    if leave["status"] != "PENDING":
        return {"error": f"Leave is already {leave['status'].lower()}"}

    employee = leave["employee"]
    _initialize_balance(employee)
    requested_days = leave.get("requested_days", 0)

    # Defensive check – balance should have been validated on submit, but
    # we re‑check in case of data inconsistency.
    if _employee_balances[employee] < requested_days:
        return {
            "error": "Insufficient balance at approval time",
            "available_balance": _employee_balances[employee],
            "requested_days": requested_days,
        }

    _employee_balances[employee] -= requested_days
    leave["status"] = "APPROVED"
    return {
        "status": "APPROVED",
        "leave_id": leave_id,
        "remaining_balance": _employee_balances[employee],
    }


@leave_router.put("/leaves/{leave_id}/reject")
def reject_leave(leave_id: str):
    """Reject a pending leave request.

    The balance is **not** modified on rejection.
    """
    if leave_id not in db:
        return {"error": "Leave not found"}
    db[leave_id]["status"] = "REJECTED"
    return {"status": "REJECTED", "leave_id": leave_id}


@leave_router.get("/leaves/{leave_id}")
def get_leave(leave_id: str):
    """Retrieve a specific leave request.

    The response now also includes the employee's current leave balance.
    """
    if leave_id not in db:
        return {"error": "Leave not found"}
    leave = db[leave_id].copy()
    employee = leave["employee"]
    _initialize_balance(employee)
    leave["current_balance"] = _employee_balances[employee]
    return leave
