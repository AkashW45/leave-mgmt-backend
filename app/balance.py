from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel


class ChangeType(str, Enum):
    ALLOCATION = "Allocation"
    DEDUCTION = "Deduction"
    ADJUSTMENT = "Adjustment"
    RESET = "Reset"


class Balance(BaseModel):
    employee_id: int
    remaining_days: int = 20
    # Optional hours representation, derived from remaining_days if needed
    remaining_hours: Optional[int] = None

    def to_hours(self) -> int:
        """Convert remaining_days to hours (8 hours per day)."""
        return self.remaining_days * 8

    def update_hours(self) -> None:
        self.remaining_hours = self.to_hours()


class BalanceAudit(BaseModel):
    timestamp: datetime = datetime.utcnow()
    performed_by: str  # user id or "system"
    employee_id: int
    change_type: ChangeType
    remarks: Optional[str] = None
    delta_days: int
    # Additional fields can be added as needed


# In‑memory store placeholders (replace with actual DB integration)
_balances: dict[int, Balance] = {}
_audit_log: List[BalanceAudit] = []


def get_balance(employee_id: int) -> Balance:
    """Retrieve the current balance for an employee, creating a default if missing."""
    if employee_id not in _balances:
        # Initialize with default allocation
        _balances[employee_id] = Balance(employee_id=employee_id)
        _balances[employee_id].update_hours()
    return _balances[employee_id]


def record_audit(entry: BalanceAudit) -> None:
    """Append an audit entry to the in‑memory log (replace with DB persistence)."""
    _audit_log.append(entry)


def allocate_annual_balance(employee_ids: List[int]) -> None:
    """Allocate 20 days to each active employee at the start of the year.

    TODO: Implement retrieval of active employees from the employee service.
    """
    for emp_id in employee_ids:
        balance = Balance(employee_id=emp_id, remaining_days=20)
        balance.update_hours()
        _balances[emp_id] = balance
        audit = BalanceAudit(
            performed_by="system",
            employee_id=emp_id,
            change_type=ChangeType.ALLOCATION,
            remarks="Annual allocation",
            delta_days=20,
        )
        record_audit(audit)


def deduct_balance(employee_id: int, days: int, performed_by: str) -> None:
    """Deduct leave days after an approved request.

    Raises:
        ValueError: If the employee does not have sufficient balance.
    """
    balance = get_balance(employee_id)
    if days > balance.remaining_days:
        raise ValueError("Insufficient leave balance")
    balance.remaining_days -= days
    balance.update_hours()
    audit = BalanceAudit(
        performed_by=performed_by,
        employee_id=employee_id,
        change_type=ChangeType.DEDUCTION,
        remarks=f"Deducted {days} days for approved leave",
        delta_days=-days,
    )
    record_audit(audit)


def adjust_balance(employee_id: int, delta_days: int, performed_by: str, remarks: Optional[str] = None) -> None:
    """Manually adjust an employee's balance (positive or negative)."""
    balance = get_balance(employee_id)
    balance.remaining_days += delta_days
    balance.update_hours()
    audit = BalanceAudit(
        performed_by=performed_by,
        employee_id=employee_id,
        change_type=ChangeType.ADJUSTMENT,
        remarks=remarks or f"Manual adjustment of {delta_days} days",
        delta_days=delta_days,
    )
    record_audit(audit)


def reset_balances(employee_ids: List[int]) -> None:
    """Reset balances at year‑end and archive the previous state.

    TODO: Implement archiving of the current year's balances before reset.
    """
    for emp_id in employee_ids:
        balance = get_balance(emp_id)
        # Archive step would happen here (not implemented)
        balance.remaining_days = 20
        balance.update_hours()
        audit = BalanceAudit(
            performed_by="system",
            employee_id=emp_id,
            change_type=ChangeType.RESET,
            remarks="Year‑end reset",
            delta_days=20 - balance.remaining_days,
        )
        record_audit(audit)

# TODO: Integrate these functions with FastAPI endpoints and schedule allocation/reset jobs.
# TODO: Add database persistence for Balance and BalanceAudit models.
# TODO: Implement low‑balance indicator logic for dashboard services.
