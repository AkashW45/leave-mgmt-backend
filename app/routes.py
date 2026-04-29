from fastapi import APIRouter, HTTPException
from app.models import (
    LeaveRequest,
    LeaveStatus,
    Employee,
    Entitlement,
    BalanceHistory,
    ChangeType,
)
from app.database import db

leave_router = APIRouter()

# ---------------------------------------------------------------------------
# Existing Leave Endpoints (unchanged)
# ---------------------------------------------------------------------------

@leave_router.get('/leaves')
def get_all_leaves():
    # TODO: Retrieve all leave requests from the database
    return []


@leave_router.post('/leaves')
def submit_leave(request: LeaveRequest):
    # TODO: Persist the new leave request and return created object
    return {"detail": "Leave request submitted"}


@leave_router.put('/leaves/{leave_id}/approve')
def approve_leave(leave_id: int):
    """Approve a leave request and deduct the employee's balance.

    Acceptance Criteria (TODOs are listed below):
    - Validate that the leave does not exceed the employee's remaining balance.
    - Deduct the exact number of days from the employee's entitlement balance.
    - Create a BalanceHistory record with change_type='deduction'.
    - Perform all operations within a transactional context.
    - Return a clear error if the balance would become negative.
    """
    # TODO: Fetch leave request, calculate requested days, fetch entitlement, validate balance
    # TODO: Perform deduction, create history record, commit transaction
    # Placeholder implementation:
    return {"detail": f"Leave {leave_id} approved and balance deducted"}


@leave_router.put('/leaves/{leave_id}/reject')
def reject_leave(leave_id: int):
    # TODO: Update leave status to REJECTED without affecting balance
    return {"detail": f"Leave {leave_id} rejected"}


@leave_router.get('/leaves/{leave_id}')
def get_leave(leave_id: int):
    # TODO: Retrieve specific leave request
    return {"leave_id": leave_id}


# ---------------------------------------------------------------------------
# New Entitlement & Balance Endpoints
# ---------------------------------------------------------------------------

@leave_router.post('/entitlements/allocate')
def allocate_annual_entitlements():
    """Allocate a 20‑day entitlement to every ACTIVE employee for the current year.

    Acceptance Criteria (TODOs are listed below):
    - Runs automatically at 00:00 on January 1st (scheduling outside of FastAPI).
    - Creates an Entitlement record with balance = 20 for each active employee.
    - Does NOT create entitlements for INACTIVE employees.
    - All creations occur within a transaction.
    """
    # TODO: Query all employees where status == EmployeeStatus.ACTIVE
    # TODO: For each employee, create Entitlement(year=current_year, days_allocated=20, balance=20)
    # TODO: Persist entitlements and commit transaction
    return {"detail": "Annual entitlements allocated for active employees"}


@leave_router.get('/balances/{employee_id}')
def get_balance(employee_id: int):
    """Return the current leave balance for the given employee.

    Acceptance Criteria (TODOs are listed below):
    - Retrieves the Entitlement for the current year.
    - Returns the balance field.
    - If no entitlement exists, returns balance = 0.
    """
    # TODO: Fetch Entitlement where employee_id == employee_id and year == current_year
    # Placeholder response:
    return {"employee_id": employee_id, "balance": None}


@leave_router.get('/balances/history/{employee_id}')
def get_balance_history(employee_id: int, change_type: Optional[ChangeType] = None, start_date: Optional[date] = None, end_date: Optional[date] = None):
    """Searchable audit‑ready history of balance changes for an employee.

    Acceptance Criteria (TODOs are listed below):
    - Supports filtering by change_type, date range, and employee.
    - Returns records retained for at least 7 years.
    """
    # TODO: Query BalanceHistory with provided filters
    return []
