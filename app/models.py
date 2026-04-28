from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class LeaveRequest(BaseModel):
    employee_id: int
    start_date: datetime
    end_date: datetime
    reason: Optional[str] = None
    status: str

class LeaveStatus(BaseModel):
    leave_id: int
    status: str
    approved_by: Optional[int] = None
    approved_at: Optional[datetime] = None

# ==== New Models for Leave Balance Management ==== #

class LeaveBalance(BaseModel):
    """Represents an employee's leave balance for a given year.

    TODO:
    - Persist this model in the database (e.g., SQLAlchemy model).
    - Enforce business rules: non‑negative remaining days, max entitlement configurable.
    """
    employee_id: int
    year: int
    allocated_days: int = 20
    used_days: int = 0
    remaining_days: int = 20

class AuditLog(BaseModel):
    """Immutable audit record for any balance‑related action.

    TODO:
    - Store audit logs in a durable store.
    - Provide query capabilities by date, employee, and action type.
    """
    action: str  # e.g., 'allocation', 'approval', 'adjustment'
    employee_id: int
    admin_id: Optional[int] = None
    timestamp: datetime = datetime.utcnow()
    amount: int  # positive for allocation/adjustment, negative for usage
    reason: Optional[str] = None
