import pytest
from datetime import datetime
from pydantic import ValidationError

from app.models import LeaveRequest, EmployeeLeaveBalance


@pytest.fixture
def leave_request_factory():
    """Factory that returns a LeaveRequest for a given employee and date range."""
    def _factory(employee_name="John Doe", start="2023-05-01", end="2023-05-05", leave_type="annual", reason="vacation"):
        return LeaveRequest(
            employee_name=employee_name,
            leave_type=leave_type,
            start_date=start,
            end_date=end,
            reason=reason,
        )
    return _factory


@pytest.fixture
def employee_balance_factory():
    """Factory that returns an EmployeeLeaveBalance for a given employee and used days."""
    def _factory(employee_name="John Doe", year=2023, used_days=0, total_days=20):
        return EmployeeLeaveBalance(
            employee_name=employee_name,
            year=year,
            used_days=used_days,
            total_days=total_days,
        )
    return _factory


def test_leave_request_valid_dates_and_requested_days(leave_request_factory):
    """A request with correctly formatted ISO dates should be created and the day count should be inclusive."""
    lr = leave_request_factory(start="2023-04-10", end="2023-04-12")
    # dates are valid – no ValidationError should be raised
    assert lr.start_date == "2023-04-10"
    assert lr.end_date == "2023-04-12"
    # 3 days inclusive
    assert lr.requested_days() == 3

    # Same‑day leave should count as 1 day
    lr_same = leave_request_factory(start="2023-04-15", end="2023-04-15")
    assert lr_same.requested_days() == 1


def test_leave_request_invalid_date_format():
    """Providing a non‑ISO date string should raise a ValidationError from the validator."""
    with pytest.raises(ValidationError) as excinfo:
        LeaveRequest(
            employee_name="Jane",
            leave_type="sick",
            start_date="15-04-2023",  # wrong format
            end_date="2023/04/20",    # wrong format
            reason="flu",
        )
    # The error messages should mention the required format
    errors = excinfo.value.errors()
    assert any("YYYY-MM-DD" in err["msg"] for err in errors)


def test_requested_days_negative_delta_raises(leave_request_factory):
    """If end_date is before start_date the method must raise a ValueError."""
    lr = leave_request_factory(start="2023-05-10", end="2023-05-05")
    with pytest.raises(ValueError) as excinfo:
        lr.requested_days()
    assert "end_date must be on or after start_date" in str(excinfo.value)


def test_employee_leave_balance_remaining_days(employee_balance_factory):
    """remaining_days should reflect total minus used and never go below zero."""
    # normal case
    bal = employee_balance_factory(used_days=5)
    assert bal.remaining_days == 15

    # used days exceed total – remaining should be capped at 0
    bal_over = employee_balance_factory(used_days=25)
    assert bal_over.remaining_days == 0

    # custom total days
    bal_custom = employee_balance_factory(total_days=30, used_days=10)
    assert bal_custom.remaining_days == 20


def test_employee_leave_balance_apply_leave_logic(leave_request_factory, employee_balance_factory):
    """apply_leave should update used_days only when balance is sufficient and employee matches.

    The test covers three scenarios in one function using sub‑tests:
    1. Successful application – balance is enough.
    2. Insufficient balance – method returns False and does not modify state.
    3. Employee name mismatch – raises ValueError.
    """
    # 1️⃣ Successful application
    balance = employee_balance_factory(used_days=2)  # 18 days left
    request = leave_request_factory(start="2023-06-01", end="2023-06-03")  # 3 days
    result = balance.apply_leave(request)
    assert result is True
    assert balance.used_days == 5  # 2 + 3
    assert balance.remaining_days == 15

    # 2️⃣ Insufficient balance – request larger than remaining days
    small_balance = employee_balance_factory(used_days=19)  # only 1 day left
    big_request = leave_request_factory(start="2023-07-01", end="2023-07-05")  # 5 days
    result_insufficient = small_balance.apply_leave(big_request)
    assert result_insufficient is False
    # used_days must stay unchanged
    assert small_balance.used_days == 19
    assert small_balance.remaining_days == 1

    # 3️⃣ Employee mismatch – should raise ValueError
    other_balance = employee_balance_factory(employee_name="Alice")
    mismatched_request = leave_request_factory(employee_name="Bob")
    with pytest.raises(ValueError) as excinfo:
        other_balance.apply_leave(mismatched_request)
    assert "Leave request employee does not match balance record" in str(excinfo.value)
