from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class LeaveRequest(BaseModel):
    # Existing fields (placeholder)
    employee_id: int
    start_date: datetime
    end_date: datetime
    days: int
    status: str


class LeaveStatus(BaseModel):
    # Existing fields (placeholder)
    status: str


# -----------------------------------------------------------------------------
# New models for Leave Balance Management
# -----------------------------------------------------------------------------

class LeaveBalance(BaseModel):
    """Represents the leave balance for a single employee.

    TODO: Replace this in‑memory model with a persistent ORM model.
    """

    employee_id: int
    entitlement: int = 20  # Fixed annual entitlement
    used: int = 0
    remaining: int = 20

    def deduct(self, days: int) -> None:
        """Deduct *days* from the remaining balance.

        Raises ValueError if insufficient balance.
        """
        if days > self.remaining:
            raise ValueError("Insufficient leave balance.")
        self.used += days
        self.remaining -= days


class AuditLog(BaseModel):
    """Immutable audit log entry for any balance change.

    TODO: Persist logs to a database and make them searchable.
    """

    employee_id: int
    change_type: str  # 'Initialization', 'Deduction', 'Adjustment'
    amount: int       # Positive for credit, negative for debit
    timestamp: datetime = datetime.utcnow()
    performed_by: str
    reason: Optional[str] = None
