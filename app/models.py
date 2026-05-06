from pydantic import BaseModel, validator
from datetime import datetime
from typing import Optional

class LeaveRequest(BaseModel):
    employee_name: str
    leave_type: str  # sick, casual, annual
    start_date: str
    end_date: str
    reason: str

    # TODO: Ensure that leave dates are valid and start_date <= end_date
    @validator('start_date', 'end_date')
    def validate_date_format(cls, v):
        # Accept ISO format date strings (YYYY-MM-DD)
        try:
            datetime.strptime(v, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Date must be in YYYY-MM-DD format")
        return v

    # TODO: Provide the number of days requested (inclusive)
    def requested_days(self) -> int:
        start = datetime.strptime(self.start_date, "%Y-%m-%d").date()
        end = datetime.strptime(self.end_date, "%Y-%m-%d").date()
        delta = (end - start).days + 1
        if delta < 0:
            raise ValueError("end_date must be on or after start_date")
        return delta

class LeaveStatus(BaseModel):
    leave_id: str
    status: str  # PENDING, APPROVED, REJECTED

# New model to track annual leave balance per employee
class EmployeeLeaveBalance(BaseModel):
    employee_name: str
    year: int
    total_days: int = 20  # Each employee gets 20 days per year
    used_days: int = 0

    # TODO: Compute remaining days
    @property
    def remaining_days(self) -> int:
        remaining = self.total_days - self.used_days
        return max(remaining, 0)

    # TODO: Apply a leave request and update used_days if sufficient balance
    def apply_leave(self, leave_request: LeaveRequest) -> bool:
        """Attempt to apply a leave request.

        Returns True if the leave fits within the remaining balance and updates used_days.
        Returns False if insufficient balance (no state change).
        """
        if leave_request.employee_name != self.employee_name:
            raise ValueError("Leave request employee does not match balance record")
        days = leave_request.requested_days()
        if days <= self.remaining_days:
            self.used_days += days
            return True
        return False
