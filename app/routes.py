from fastapi import APIRouter, HTTPException
from app.models import LeaveRequest, LeaveStatus, LeaveBalance, AuditLog
from app.database import db
from datetime import datetime

leave_router = APIRouter()

# Existing leave request endpoints

@leave_router.get('/leaves')
async def get_all_leaves():
    # TODO: Implement retrieval from DB
    return []

@leave_router.post('/leaves')
async def submit_leave(request: LeaveRequest):
    # TODO: Implement creation logic
    return {"msg": "Leave submitted"}

@leave_router.put('/leaves/{leave_id}/approve')
async def approve_leave(leave_id: int):
    # TODO: Implement approval logic, decrement balance
    return {"msg": f"Leave {leave_id} approved"}

@leave_router.put('/leaves/{leave_id}/reject')
async def reject_leave(leave_id: int):
    # TODO: Implement rejection logic
    return {"msg": f"Leave {leave_id} rejected"}

@leave_router.get('/leaves/{leave_id}')
async def get_leave(leave_id: int):
    # TODO: Implement single leave retrieval
    return {"leave_id": leave_id}

# ==== New Endpoints for Leave Balance Management ==== #

# In‑memory store for demonstration; replace with real DB calls.
_balance_store = {}
_audit_log = []

@leave_router.get('/balances/{employee_id}')
async def get_balance(employee_id: int):
    """Return the current year's leave balance for the given employee.

    TODO:
    - Fetch from persistent storage.
    - Ensure the balance corresponds to the current calendar year.
    """
    year = datetime.utcnow().year
    key = (employee_id, year)
    balance = _balance_store.get(key)
    if not balance:
        raise HTTPException(status_code=404, detail="Balance not found")
    return balance

@leave_router.post('/balances/{employee_id}/adjust')
async def adjust_balance(
    employee_id: int,
    amount: int,
    reason: str,
    admin_id: int
):
    """Manually adjust an employee's remaining leave days.

    * amount > 0  → increase remaining days
    * amount < 0  → decrease remaining days

    TODO:
    - Validate that resulting remaining_days is within allowed limits (>=0 and <= max entitlement).
    - Persist the updated balance and audit record.
    - Enforce role‑based access control (admin only).
    """
    year = datetime.utcnow().year
    key = (employee_id, year)
    balance: LeaveBalance = _balance_store.get(key)
    if not balance:
        raise HTTPException(status_code=404, detail="Balance not found")

    new_remaining = balance.remaining_days + amount
    if new_remaining < 0:
        raise HTTPException(status_code=400, detail="Adjustment would result in negative balance")
    # Assuming a configurable max entitlement; using 30 as default.
    max_entitlement = 30
    if new_remaining > max_entitlement:
        raise HTTPException(status_code=400, detail="Adjustment exceeds maximum entitlement")

    # Apply adjustment
    balance.used_days = max(balance.used_days - amount, 0) if amount < 0 else balance.used_days
    balance.remaining_days = new_remaining
    _balance_store[key] = balance

    # Record audit entry
    audit = AuditLog(
        action="adjustment",
        employee_id=employee_id,
        admin_id=admin_id,
        amount=amount,
        reason=reason,
        timestamp=datetime.utcnow()
    )
    _audit_log.append(audit)

    return {"balance": balance, "audit": audit}

@leave_router.post('/balances/allocate')
async def allocate_annual_balances():
    """Create allocation records for all active employees at the start of the year.

    TODO:
    - Query employee service to find active employees.
    - For each, create a LeaveBalance with allocated_days=20, used_days=0, remaining_days=20.
    - Create an audit record for each allocation.
    - Ensure idempotency if called multiple times.
    """
    # Placeholder implementation – in real code, replace with DB operations.
    return {"msg": "Annual allocation triggered (placeholder)"}
