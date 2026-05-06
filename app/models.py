from pydantic import BaseModel, Field

class LeaveRequest(BaseModel):
    employee_name: str
    leave_type: str  # sick, casual, annual
    start_date: str
    end_date: str
    reason: str
    # TODO: Validate that the employee has sufficient leave balance before creating a request (handled in service layer)

class LeaveStatus(BaseModel):
    leave_id: str
    status: str  # PENDING, APPROVED, REJECTED
    remaining_balance: int | None = None  # Updated after approval; None when not applicable
    # TODO: Populate remaining_balance in the approve_leave endpoint response

# New model to represent an employee's leave balance
class EmployeeLeaveBalance(BaseModel):
    employee_name: str
    annual_balance: int = Field(default=20, description="Annual leave entitlement in days")
    # TODO: Decrease this balance when a leave request is approved (handled in business logic)

# Optional response model that can be used by APIs to return leave info together with balance
class LeaveDetailResponse(BaseModel):
    leave: LeaveRequest
    status: LeaveStatus
    balance: EmployeeLeaveBalance
    # TODO: Ensure API endpoints return this composite model where appropriate
