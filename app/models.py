from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


class LeaveRequest(BaseModel):
    employee_id: int
    start_date: datetime
    end_date: datetime
    reason: Optional[str] = None


class LeaveStatus(BaseModel):
    leave_id: int
    status: str  # e.g., 'pending', 'approved', 'rejected'
    approved_by: Optional[int] = None
    approved_at: Optional[datetime] = None


# ---------------------------------------------------------------------------
# New models for the Leave Allocation & Deduction Engine
# ---------------------------------------------------------------------------

class Employee(BaseModel):
    employee_id: int
    name: str
    role: str
    department: str
    hire_date: datetime
    is_active: bool = True


class LeaveBalance(BaseModel):
    employee_id: int
    balance_days: float = 0.0
    last_updated: datetime = datetime.utcnow()


class AuditLogEntry(BaseModel):
    log_id: int
    employee_id: int
    change_type: str  # 'allocation', 'deduction', 'adjustment'
    timestamp: datetime = datetime.utcnow()
    performed_by: str  # user or system identifier
    previous_balance: float
    new_balance: float
    reason: str

    class Config:
        orm_mode = True

# TODO: Add validation to ensure balance never goes negative
# TODO: Ensure AuditLogEntry is immutable after creation (e.g., using DB constraints)
