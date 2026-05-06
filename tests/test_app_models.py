import pytest
from app.models import LeaveRequest, LeaveStatus, Employee

def test_leave_request_default_balance():
    req = LeaveRequest(
        employee_name="John",
        leave_type="sick",
        start_date="2026-01-01",
        end_date="2026-01-02",
        reason="sick"
    )
    assert req.balance == 20

def test_employee_default_balance():
    emp = Employee(employee_id="E001", name="John")
    assert emp.leave_balance == 20
