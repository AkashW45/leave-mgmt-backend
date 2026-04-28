from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel


class Balance(BaseModel):
    employee_id: int
    current_balance: int = 20
    accrued: int = 0
    taken: int = 0
    last_updated: datetime = datetime.utcnow()


class AuditLogEntry(BaseModel):
    timestamp: datetime
    user: str  # "system" or username performing the change
    employee_id: int
    change_type: str  # e.g., "initialization", "approval", "manual_adjustment", "year_end_reset"
    amount: int  # positive for additions, negative for deductions
    rationale: str

# In‑memory stores (place‑holders for real DB tables)
_balances: Dict[int, Balance] = {}
_audit_log: List[AuditLogEntry] = []


def initialize_balances(active_employee_ids: List[int]) -> None:
    """Initialize balances for a new fiscal year.

    TODO: On the first day of the fiscal year (Jan 1), the system automatically sets the leave balance of every active employee to 20 days without manual intervention; no previous balances are carried over.
    """
    for emp_id in active_employee_ids:
        bal = Balance(employee_id=emp_id, current_balance=20, accrued=0, taken=0)
        _balances[emp_id] = bal
        _audit_log.append(
            AuditLogEntry(
                timestamp=datetime.utcnow(),
                user="system",
                employee_id=emp_id,
                change_type="initialization",
                amount=20,
                rationale="Fiscal year start initialization",
            )
        )


def get_balance(employee_id: int) -> Optional[Balance]:
    """Retrieve the current balance for an employee."""
    return _balances.get(employee_id)


def adjust_balance(employee_id: int, days: int, user: str, rationale: str) -> None:
    """HR manual adjustment of an employee's balance.

    Positive *days* adds leave, negative *days* subtracts leave.
    Raises an error if the adjustment would result in a negative balance.
    """
    bal = _balances.get(employee_id)
    if bal is None:
        raise ValueError(f"Balance for employee {employee_id} not found")
    new_balance = bal.current_balance + days
    if new_balance < 0:
        raise ValueError("Adjustment would result in negative balance")
    bal.current_balance = new_balance
    if days > 0:
        bal.accrued += days
    else:
        bal.taken += abs(days)
    bal.last_updated = datetime.utcnow()
    _audit_log.append(
        AuditLogEntry(
            timestamp=bal.last_updated,
            user=user,
            employee_id=employee_id,
            change_type="manual_adjustment",
            amount=days,
            rationale=rationale,
        )
    )


def deduct_for_approval(employee_id: int, leave_days: int, approver: str) -> None:
    """Deduct leave days when a request is approved.

    TODO: When a leave request is approved, the approved number of days is atomically subtracted from the employee's current balance and the updated balance is instantly reflected on both employee and manager dashboards.
    If the deduction would cause a negative balance, the operation is blocked and an error is raised.
    """
    bal = _balances.get(employee_id)
    if bal is None:
        raise ValueError(f"Balance for employee {employee_id} not found")
    if bal.current_balance - leave_days < 0:
        raise ValueError("Insufficient leave balance to approve request")
    bal.current_balance -= leave_days
    bal.taken += leave_days
    bal.last_updated = datetime.utcnow()
    _audit_log.append(
        AuditLogEntry(
            timestamp=bal.last_updated,
            user=approver,
            employee_id=employee_id,
            change_type="approval",
            amount=-leave_days,
            rationale="Leave approved",
        )
    )


def year_end_reset() -> None:
    """Archive current balances and reset all employees to the default entitlement.

    TODO: At fiscal year end, the system archives a snapshot of each employee's balance (including accrued and taken days) before resetting all balances to the default 20‑day entitlement for the new year; archived data is retrievable for audit purposes.
    """
    # Snapshot for audit (in a real implementation this would be persisted)
    snapshot = {emp_id: bal.dict() for emp_id, bal in _balances.items()}
    # TODO: Store *snapshot* in a persistent audit store
    for bal in _balances.values():
        bal.current_balance = 20
        bal.accrued = 0
        bal.taken = 0
        bal.last_updated = datetime.utcnow()
        _audit_log.append(
            AuditLogEntry(
                timestamp=bal.last_updated,
                user="system",
                employee_id=bal.employee_id,
                change_type="year_end_reset",
                amount=20,
                rationale="Fiscal year reset",
            )
        )


def get_audit_log(employee_id: Optional[int] = None) -> List[AuditLogEntry]:
    """Retrieve audit log entries, optionally filtered by *employee_id*."""
    if employee_id is None:
        return _audit_log.copy()
    return [entry for entry in _audit_log if entry.employee_id == employee_id]
