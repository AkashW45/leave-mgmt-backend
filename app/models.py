from pydantic import BaseModel, Field, validator

class EmployeeLeaveBalance(BaseModel):
    """
    Tracks the annual leave balance for an employee.
    Each employee starts with 20 days per year.
    """
    employee_name: str
    balance: int = Field(default=20, ge=0, description="Remaining leave days for the current year")

    # TODO: Implement persistence layer and yearly reset logic.

class LeaveRequest(BaseModel):
    employee_name: str
    leave_type: str  # sick, casual, annual
    start_date: str
    end_date: str
    reason: str
    # New mandatory field tracking the employee's remaining balance at request time.
    balance: int = Field(..., ge=0, description="Remaining leave days for the employee when the request is made")

    @validator('balance')
    def balance_must_be_non_negative(cls, v):
        if v < 0:
            raise ValueError('Balance cannot be negative')
        return v

    # TODO: Ensure that when a leave is approved, the balance is decremented accordingly.
    # TODO: Migrate existing LeaveRequest records to include a default balance of 20.

class LeaveStatus(BaseModel):
    leave_id: str
    status: str  # PENDING, APPROVED, REJECTED
