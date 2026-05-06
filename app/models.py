from datetime import datetime
from pydantic import BaseModel, Field, validator

class LeaveRequest(BaseModel):
    employee_name: str
    leave_type: str  # sick, casual, annual
    start_date: str  # ISO format e.g., '2023-09-01'
    end_date: str    # ISO format e.g., '2023-09-05'
    reason: str
    # TODO: Acceptance Criteria - each employee starts with 20 leave days per year
    balance: int = Field(default=20, description="Remaining leave balance for the employee")

    @validator("end_date")
    def validate_dates(cls, v, values):
        """Ensure end_date is not before start_date."""
        start = values.get("start_date")
        if start and v < start:
            raise ValueError("end_date cannot be before start_date")
        return v

    def _parse_date(self, date_str: str) -> datetime:
        """Parse an ISO date string to a datetime object.

        This helper is isolated for easier testing and potential format changes.
        """
        return datetime.fromisoformat(date_str)

    @property
    def duration(self) -> int:
        """Return the number of leave days (inclusive) for this request.

        Business rule: both start_date and end_date count as leave days.
        """
        start = self._parse_date(self.start_date)
        end = self._parse_date(self.end_date)
        return (end - start).days + 1

    def approve(self) -> None:
        """Mark the request as approved and deduct the leave days from balance.

        This method encapsulates the business rule that an approved leave reduces the
        employee's remaining balance. It raises a ValueError if the balance would go
        negative.
        """
        required = self.duration
        if self.balance < required:
            raise ValueError(
                f"Insufficient leave balance: {self.balance} days left, "
                f"but {required} days requested."
            )
        self.balance -= required

class LeaveStatus(BaseModel):
    leave_id: str
    status: str  # PENDING, APPROVED, REJECTED
    # TODO: Acceptance Criteria - when status changes to APPROVED, invoke LeaveRequest.approve()
