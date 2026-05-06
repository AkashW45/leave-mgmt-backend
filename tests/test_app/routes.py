import builtins
from datetime import date
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

# Import the module under test
import app.routes as routes

@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    """Reset the in‑memory database and usage tracker before each test.

    The fixture is applied automatically to every test in this file.
    """
    # Replace the global ``db`` with a fresh dict
    monkeypatch.setattr(routes, "db", {}, raising=False)
    # Ensure the usage tracker is empty
    routes._employee_used_days.clear()
    yield
    # No teardown needed – the next test gets a fresh fixture again

def test_calculate_requested_days_normal():
    """Typical usage of ``_calculate_requested_days``.

    - Same start and end date should yield 1 day.
    - A range of several days should be inclusive.
    """
    # Same day
    assert routes._calculate_requested_days(date(2023, 5, 1), date(2023, 5, 1)) == 1
    # Multiple days (inclusive)
    assert routes._calculate_requested_days(date(2023, 5, 1), date(2023, 5, 5)) == 5

def test_calculate_requested_days_invalid():
    """An end date before the start date must raise ``ValueError``."""
    with pytest.raises(ValueError) as excinfo:
        routes._calculate_requested_days(date(2023, 5, 10), date(2023, 5, 1))
    assert "end_date must be on or after start_date" in str(excinfo.value)

def test_submit_leave_success_and_balance_update():
    """Submitting a leave within the employee's balance creates a record
    and updates the internal usage tracker.
    """
    employee = "alice"
    request = SimpleNamespace(
        employee_name=employee,
        start_date=date(2023, 6, 1),
        end_date=date(2023, 6, 3),  # 3 days
        leave_type="VACATION",
        reason="Family trip",
    )

    response = routes.submit_leave(request)
    # Verify response payload
    assert response["status"] == "SUBMITTED"
    assert response["leave_id"].startswith("LV-")

    # The leave should be stored in the mock db
    leave_id = response["leave_id"]
    stored = routes.db[leave_id]
    assert stored["employee"] == employee
    assert stored["type"] == "VACATION"
    assert stored["status"] == "PENDING"

    # Used days tracker must reflect the 3 days taken
    assert routes._employee_used_days[employee] == 3

    # Remaining balance reported by the endpoint
    balance = routes.get_leave_balance(employee)
    assert balance["used_days"] == 3
    assert balance["remaining_days"] == routes.ANNUAL_LEAVE_ENTITLEMENT - 3

def test_submit_leave_insufficient_balance_raises_http_exception():
    """When the requested days exceed the remaining balance the function
    should raise an ``HTTPException`` with status code 400.
    """
    employee = "bob"
    # First, consume 18 days
    first_req = SimpleNamespace(
        employee_name=employee,
        start_date=date(2023, 1, 1),
        end_date=date(2023, 1, 18),  # 18 days
        leave_type="VACATION",
        reason="Initial block",
    )
    routes.submit_leave(first_req)

    # Now request 5 more days – only 2 are left (20 - 18)
    second_req = SimpleNamespace(
        employee_name=employee,
        start_date=date(2023, 2, 1),
        end_date=date(2023, 2, 5),  # 5 days
        leave_type="VACATION",
        reason="Too many days",
    )
    with pytest.raises(HTTPException) as excinfo:
        routes.submit_leave(second_req)
    exc = excinfo.value
    assert exc.status_code == 400
    assert "Insufficient leave balance" in exc.detail
    # Ensure the used days tracker has **not** been updated by the failed request
    assert routes._employee_used_days[employee] == 18

def test_get_leave_balance_edge_cases():
    """Validate balance reporting for a fresh employee and for an employee
    who has exhausted their entitlement.
    """
    fresh_employee = "carol"
    balance_fresh = routes.get_leave_balance(fresh_employee)
    assert balance_fresh["used_days"] == 0
    assert balance_fresh["remaining_days"] == routes.ANNUAL_LEAVE_ENTITLEMENT

    # Exhaust the balance completely
    exhaustive_req = SimpleNamespace(
        employee_name=fresh_employee,
        start_date=date(2023, 3, 1),
        end_date=date(2023, 3, 20),  # 20 days exactly
        leave_type="VACATION",
        reason="Full year",
    )
    routes.submit_leave(exhaustive_req)

    balance_exhausted = routes.get_leave_balance(fresh_employee)
    assert balance_exhausted["used_days"] == routes.ANNUAL_LEAVE_ENTITLEMENT
    assert balance_exhausted["remaining_days"] == 0
