from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class LeaveRequest(BaseModel):
    employee_name: str
    leave_type: str  # sick, casual, annual
    start_date: str
    end_date: str
    reason: str


class LeaveStatus(BaseModel):
    leave_id: str
    status: str  # PENDING, APPROVED, REJECTED
    # New field to expose remaining leave balance in API responses
    balance: Optional[int] = None


def calculate_leave_days(start_date: str, end_date: str) -> int:
    """Calculate the number of leave days between two dates (inclusive).

    Expected date format: YYYY-MM-DD. Adjust as needed for the rest of the system.
    """
    start = datetime.strptime(start_date, "%Y-%m-%d")
    end = datetime.strptime(end_date, "%Y-%m-%d")
    # Ensure end is not before start; callers should validate before invoking.
    delta = (end - start).days + 1
    return max(delta, 0)


class EmployeeLeaveTracker:
    """Simple in‑memory tracker for annual leave balances.

    - Each employee starts with 20 days per calendar year.
    - Balance is decreased when a leave request is approved.
    - This is a placeholder; in production this would be backed by a DB.
    """

    _annual_quota: int = 20
    # Mapping of employee name -> remaining balance
    _balances: dict[str, int] = {}

    @classmethod
    def get_balance(cls, employee_name: str) -> int:
        """Return the current leave balance for the given employee.
        If the employee is not yet tracked, initialise with the annual quota.
        """
        return cls._balances.get(employee_name, cls._annual_quota)

    @classmethod
    def deduct_balance(cls, employee_name: str, days: int) -> bool:
        """Deduct *days* from the employee's balance if sufficient.
        Returns ``True`` if deduction succeeded, ``False`` otherwise.
        """
        current = cls.get_balance(employee_name)
        if days > current:
            return False
        cls._balances[employee_name] = current - days
        return True

    @classmethod
    def reset_balances(cls) -> None:
        """Reset all tracked balances to the annual quota.
        Useful for testing or at the start of a new year.
        """
        cls._balances.clear()

# TODO: Ensure API endpoints (get_leave, get_all_leaves, submit_leave) include the 'balance'
# field from LeaveStatus in their response payloads.
# TODO: Update approval logic to call EmployeeLeaveTracker.deduct_balance and reject
# requests with insufficient balance, returning an appropriate status/message.
