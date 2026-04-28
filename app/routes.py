from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from datetime import datetime

from app.models import (
    LeaveRequest,
    LeaveStatus,
    Employee,
    LeaveBalance,
    AuditLogEntry,
)
from app.database import db

leave_router = APIRouter()

# ---------------------------------------------------------------------------
# Existing leave request endpoints (unchanged)
# ---------------------------------------------------------------------------

@leave_router.get('/leaves')
def get_all_leaves():
    return db.get('leave_requests', [])


@leave_router.post('/leaves')
def submit_leave(request: LeaveRequest):
    leave_requests = db.setdefault('leave_requests', [])
    leave_requests.append(request)
    return {"message": "Leave request submitted", "request": request}


@leave_router.put('/leaves/{leave_id}/approve')
def approve_leave(leave_id: int):
    # Simplified approval logic
    for lr in db.get('leave_requests', []):
        if getattr(lr, 'leave_id', None) == leave_id:
            # Deduct balance immediately after approval
            employee_id = lr.employee_id
            days_requested = (lr.end_date - lr.start_date).days + 1
            _deduct_balance(employee_id, days_requested, f"Leave Approval - Request #{leave_id}")
            return {"message": "Leave approved", "leave_id": leave_id}
    raise HTTPException(status_code=404, detail="Leave request not found")


@leave_router.put('/leaves/{leave_id}/reject')
def reject_leave(leave_id: int):
    # In a real system we would update status; here we just acknowledge
    return {"message": "Leave rejected", "leave_id": leave_id}


@leave_router.get('/leaves/{leave_id}')
def get_leave(leave_id: int):
    for lr in db.get('leave_requests', []):
        if getattr(lr, 'leave_id', None) == leave_id:
            return lr
    raise HTTPException(status_code=404, detail="Leave request not found")

# ---------------------------------------------------------------------------
# New endpoints for balance view, team summary, and audit log
# ---------------------------------------------------------------------------

@leave_router.get('/balance/{employee_id}')
def get_balance(employee_id: int):
    """Return the current leave balance for a given employee."""
    balance = db.get('balances', {}).get(employee_id)
    if not balance:
        # If no record exists, assume zero balance
        balance = LeaveBalance(employee_id=employee_id, balance_days=0.0)
        db.setdefault('balances', {})[employee_id] = balance
    return balance


@leave_router.get('/team/{manager_id}/summary')
def get_team_summary(
    manager_id: int,
    name: Optional[str] = Query(None, description="Filter by employee name"),
    department: Optional[str] = Query(None, description="Filter by department"),
    min_balance: Optional[float] = Query(None, description="Minimum balance filter"),
    max_balance: Optional[float] = Query(None, description="Maximum balance filter"),
    sort_by: Optional[str] = Query('name', description="Field to sort by: name, role, balance"),
    sort_order: Optional[str] = Query('asc', description="asc or desc"),
):
    """Return a list of employees under the given manager with current balances.
    Supports filtering and sorting as per acceptance criteria.
    """
    # For simplicity, assume manager_id maps to a list of employee_ids stored in db['manager_teams']
    team_employee_ids = db.get('manager_teams', {}).get(manager_id, [])
    employees = [db['employees'][eid] for eid in team_employee_ids if eid in db.get('employees', {})]

    # Apply filters
    if name:
        employees = [e for e in employees if name.lower() in e.name.lower()]
    if department:
        employees = [e for e in employees if e.department == department]

    # Attach balances
    balances = db.get('balances', {})
    result = []
    for emp in employees:
        bal = balances.get(emp.employee_id, LeaveBalance(employee_id=emp.employee_id, balance_days=0.0))
        result.append({
            'employee_id': emp.employee_id,
            'name': emp.name,
            'role': emp.role,
            'department': emp.department,
            'balance_days': bal.balance_days,
        })

    # Balance range filter
    if min_balance is not None:
        result = [r for r in result if r['balance_days'] >= min_balance]
    if max_balance is not None:
        result = [r for r in result if r['balance_days'] <= max_balance]

    # Sorting
    reverse = sort_order.lower() == 'desc'
    if sort_by in {'name', 'role', 'balance'}:
        key_func = lambda x: x[('balance_days' if sort_by == 'balance' else sort_by)]
        result.sort(key=key_func, reverse=reverse)

    return result


@leave_router.get('/audit/{employee_id}')
def get_audit_log(employee_id: int, limit: int = 100):
    """Retrieve audit log entries for a specific employee, most recent first."""
    logs: List[AuditLogEntry] = db.get('audit_logs', {}).get(employee_id, [])
    # Return latest entries up to limit
    sorted_logs = sorted(logs, key=lambda x: x.timestamp, reverse=True)[:limit]
    return sorted_logs

# ---------------------------------------------------------------------------
# Internal helper functions (not exposed as routes)
# ---------------------------------------------------------------------------

def _create_audit_entry(
    employee_id: int,
    change_type: str,
    previous_balance: float,
    new_balance: float,
    performed_by: str,
    reason: str,
) -> AuditLogEntry:
    audit_store = db.setdefault('audit_logs', {})
    employee_logs = audit_store.setdefault(employee_id, [])
    log_id = len(employee_logs) + 1
    entry = AuditLogEntry(
        log_id=log_id,
        employee_id=employee_id,
        change_type=change_type,
        performed_by=performed_by,
        previous_balance=previous_balance,
        new_balance=new_balance,
        reason=reason,
    )
    employee_logs.append(entry)
    return entry


def _adjust_balance(
    employee_id: int,
    delta: float,
    performed_by: str,
    reason: str,
    change_type: str,
):
    balances = db.setdefault('balances', {})
    current = balances.get(employee_id)
    if not current:
        current = LeaveBalance(employee_id=employee_id, balance_days=0.0)
        balances[employee_id] = current
    previous = current.balance_days
    new_balance = previous + delta
    if new_balance < 0:
        raise HTTPException(status_code=400, detail="Insufficient leave balance")
    current.balance_days = new_balance
    current.last_updated = datetime.utcnow()
    _create_audit_entry(
        employee_id=employee_id,
        change_type=change_type,
        previous_balance=previous,
        new_balance=new_balance,
        performed_by=performed_by,
        reason=reason,
    )
    return current


def _allocate_annual_leave(employee_id: int, allocation_days: float, performed_by: str = "system"):
    """Allocate annual or pro‑rated leave to an employee."""
    return _adjust_balance(
        employee_id=employee_id,
        delta=allocation_days,
        performed_by=performed_by,
        reason="Annual Allocation" if allocation_days == 20 else "Pro‑Rated Allocation",
        change_type="allocation",
    )


def _deduct_balance(employee_id: int, days: float, performed_by: str, reason: str = "Leave Approval"):
    """Deduct leave days after approval."""
    return _adjust_balance(
        employee_id=employee_id,
        delta=-days,
        performed_by=performed_by,
        reason=reason,
        change_type="deduction",
    )

# TODO: Implement scheduled batch job (e.g., using APScheduler) that runs on Jan 1
#       and calls _allocate_annual_leave for all active employees, handling pro‑rated logic.
# TODO: Ensure real‑time updates propagate to team summary (e.g., via WebSocket or polling).
# TODO: Add pagination & advanced filtering for large team summaries.
