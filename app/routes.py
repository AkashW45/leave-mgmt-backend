from fastapi import APIRouter, HTTPException
from datetime import datetime
from typing import List, Dict

from app.models import (
    LeaveRequest,
    LeaveStatus,
    LeaveBalance,
    AuditLog,
)
from app.database import db

leave_router = APIRouter()

# -----------------------------------------------------------------------------
# In‑memory stores (placeholders for a real database)
# -----------------------------------------------------------------------------

# Mock leave requests storage: leave_id -> LeaveRequest data
mock_leaves: Dict[int, Dict] = {}

# Mock employee list for initialization job
mock_active_employees: List[int] = [1, 2, 3]  # TODO: Replace with real employee service

# In‑memory balance store: employee_id -> LeaveBalance
balances: Dict[int, LeaveBalance] = {}

# In‑memory audit log list
audit_logs: List[AuditLog] = []

# -----------------------------------------------------------------------------
# Existing leave request endpoints (unchanged logic)
# -----------------------------------------------------------------------------

@leave_router.get('/leaves')
def get_all_leaves():
    return list(mock_leaves.values())


@leave_router.post('/leaves')
def submit_leave(request: LeaveRequest):
    new_id = max(mock_leaves.keys(), default=0) + 1
    mock_leaves[new_id] = request.dict()
    return {"leave_id": new_id, **request.dict()}


@leave_router.put('/leaves/{leave_id}/approve')
def approve_leave(leave_id: int):
    leave = mock_leaves.get(leave_id)
    if not leave:
        raise HTTPException(status_code=404, detail="Leave request not found")

    if leave["status"] == "Approved":
        raise HTTPException(status_code=400, detail="Leave already approved")

    employee_id = leave["employee_id"]
    days_requested = leave["days"]

    # ---------------------------------------------------------------------
    # Balance validation & deduction
    # ---------------------------------------------------------------------
    balance = balances.get(employee_id)
    if not balance:
        raise HTTPException(status_code=400, detail="Leave balance not initialized for employee")

    if days_requested > balance.remaining:
        # Block request as per acceptance criteria
        raise HTTPException(status_code=400, detail="Insufficient leave balance.")

    # Deduct balance
    try:
        balance.deduct(days_requested)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Record audit log entry
    audit_entry = AuditLog(
        employee_id=employee_id,
        change_type="Deduction",
        amount=-days_requested,
        performed_by="system",  # TODO: Replace with actual approver identifier
        reason="Leave approved",
    )
    audit_logs.append(audit_entry)

    # Update leave status
    leave["status"] = "Approved"
    mock_leaves[leave_id] = leave
    return {"leave_id": leave_id, **leave}


@leave_router.put('/leaves/{leave_id}/reject')
def reject_leave(leave_id: int):
    leave = mock_leaves.get(leave_id)
    if not leave:
        raise HTTPException(status_code=404, detail="Leave request not found")
    leave["status"] = "Rejected"
    mock_leaves[leave_id] = leave
    return {"leave_id": leave_id, **leave}


@leave_router.get('/leaves/{leave_id}')
def get_leave(leave_id: int):
    leave = mock_leaves.get(leave_id)
    if not leave:
        raise HTTPException(status_code=404, detail="Leave request not found")
    return {"leave_id": leave_id, **leave}

# -----------------------------------------------------------------------------
# New endpoints for Leave Balance Management
# -----------------------------------------------------------------------------

@leave_router.post('/balances/init')
def initialize_balances():
    """Initializes annual leave balances for all active employees.

    - Runs on January 1st each year (triggered manually here).
    - Creates a Balance record with 20 days entitlement.
    - Generates an audit log entry of type 'Initialization'.
    """
    for emp_id in mock_active_employees:
        balance = LeaveBalance(employee_id=emp_id)
        balances[emp_id] = balance
        audit_entry = AuditLog(
            employee_id=emp_id,
            change_type="Initialization",
            amount=balance.entitlement,
            performed_by="System",
            reason="Annual entitlement reset",
        )
        audit_logs.append(audit_entry)
    return {"status": "Balances initialized", "initialized_for": mock_active_employees}


@leave_router.get('/balances/{employee_id}')
def get_balance(employee_id: int):
    balance = balances.get(employee_id)
    if not balance:
        raise HTTPException(status_code=404, detail="Balance not found for employee")
    return balance.dict()


@leave_router.get('/audit-logs')
def get_audit_logs():
    """Returns the in‑memory audit log entries.

    TODO: Add pagination, filtering, and persistence.
    """
    return [log.dict() for log in audit_logs]
