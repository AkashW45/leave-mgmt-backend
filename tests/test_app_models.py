import pytest
from datetime import datetime
from app.models import (
    calculate_leave_days,
    EmployeeLeaveTracker,
    LeaveStatus,
    LeaveRequest,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def reset_balances():
    """Ensure a clean balance state before each test.

    EmployeeLeaveTracker stores balances in a class‑level dict, so we clear it
    before every test to avoid cross‑test contamination.
    """
    EmployeeLeaveTracker.reset_balances()
    yield
    EmployeeLeaveTracker.reset_balances()

# ---------------------------------------------------------------------------
# Tests for calculate_leave_days
# ---------------------------------------------------------------------------

def test_calculate_leave_days_various_cases():
    # Normal range (inclusive): 2023-01-01 to 2023-01-05 => 5 days
    assert calculate_leave_days("2023-01-01", "2023-01-05") == 5

    # Same start and end date => 1 day
    assert calculate_leave_days("2023-02-14", "2023-02-14") == 1

    # End date before start date – function should guard against negative
    # delta and return 0
    assert calculate_leave_days("2023-03-10", "2023-03-05") == 0

    # Leap year handling – 2024-02-28 to 2024-03-01 => 3 days
    assert calculate_leave_days("2024-02-28", "2024-03-01") == 3

# ---------------------------------------------------------------------------
# Tests for EmployeeLeaveTracker – balance handling
# ---------------------------------------------------------------------------

def test_employee_leave_tracker_initial_balance():
    # Employee not yet tracked should receive the default annual quota (20)
    assert EmployeeLeaveTracker.get_balance("alice") == 20

    # After a successful deduction, balance reflects the change
    assert EmployeeLeaveTracker.deduct_balance("alice", 5) is True
    assert EmployeeLeaveTracker.get_balance("alice") == 15

def test_employee_leave_tracker_successful_deduction():
    # Set up a known balance by deducting a small amount first
    EmployeeLeaveTracker.deduct_balance("bob", 3)  # 20 -> 17
    # Now deduct another 7 days, which should succeed
    result = EmployeeLeaveTracker.deduct_balance("bob", 7)
    assert result is True
    assert EmployeeLeaveTracker.get_balance("bob") == 10

def test_employee_leave_tracker_insufficient_balance():
    # Reduce balance to a low value
    EmployeeLeaveTracker.deduct_balance("carol", 18)  # 20 -> 2
    # Attempt to deduct more than remaining balance
    result = EmployeeLeaveTracker.deduct_balance("carol", 5)
    assert result is False
    # Balance must stay unchanged (still 2)
    assert EmployeeLeaveTracker.get_balance("carol") == 2

def test_employee_leave_tracker_zero_and_negative_deduction():
    # Zero‑day deduction should be a no‑op but succeed
    assert EmployeeLeaveTracker.deduct_balance("dave", 0) is True
    assert EmployeeLeaveTracker.get_balance("dave") == 20

    # Negative days are not meaningful – the implementation treats it as
    # "days > current" check, which will be False, thus the deduction proceeds.
    # We assert that the balance is reduced accordingly (20 - (-3) = 23).
    # This edge case demonstrates the current behaviour; a real system would
    # likely guard against it, but we document the observed result.
    assert EmployeeLeaveTracker.deduct_balance("dave", -3) is True
    assert EmployeeLeaveTracker.get_balance("dave") == 23

# ---------------------------------------------------------------------------
# Tests for LeaveStatus – new optional field
# ---------------------------------------------------------------------------

def test_leave_status_balance_field_defaults_and_assignment():
    # When not provided, balance should be None
    status = LeaveStatus(leave_id="123", status="PENDING")
    assert status.balance is None

    # Explicitly set a balance value
    status_with_balance = LeaveStatus(leave_id="124", status="APPROVED", balance=12)
    assert status_with_balance.balance == 12

    # Ensure other fields remain untouched
    assert status_with_balance.leave_id == "124"
    assert status_with_balance.status == "APPROVED"

# ---------------------------------------------------------------------------
# Tests for LeaveRequest – unchanged model but exercised for completeness
# ---------------------------------------------------------------------------

def test_leave_request_model_validation():
    # Simple creation should succeed – pydantic validates types automatically
    req = LeaveRequest(
        employee_name="Eve",
        leave_type="annual",
        start_date="2023-07-01",
        end_date="2023-07-05",
        reason="Vacation",
    )
    assert req.employee_name == "Eve"
    assert req.leave_type == "annual"
    assert req.start_date == "2023-07-01"
    assert req.end_date == "2023-07-05"
    assert req.reason == "Vacation"
