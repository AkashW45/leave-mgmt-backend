import pytest
from pydantic import ValidationError

from app.models import EmployeeLeaveBalance, LeaveRequest, LeaveStatus


@pytest.fixture
def employee_name():
    return "John Doe"


def test_employee_leave_balance_default(employee_name):
    """EmployeeLeaveBalance should default to 20 days and enforce non‑negative values."""
    bal = EmployeeLeaveBalance(employee_name=employee_name)
    assert bal.employee_name == employee_name
    assert bal.balance == 20
    # Ensure the field description is present (optional sanity check)
    assert bal.__fields__["balance"].field_info.description == "Remaining leave days for the current year"


def test_employee_leave_balance_custom_and_negative(employee_name):
    """Custom positive balance is accepted; negative balance raises ValidationError."""
    # Positive custom balance
    custom_bal = EmployeeLeaveBalance(employee_name=employee_name, balance=5)
    assert custom_bal.balance == 5

    # Negative balance should be rejected by the Pydantic validator (ge=0)
    with pytest.raises(ValidationError) as exc_info:
        EmployeeLeaveBalance(employee_name=employee_name, balance=-1)
    errors = exc_info.value.errors()
    assert any(err["loc"] == ("balance",) and err["msg"].startswith("ensure this value is greater than or equal to 0") for err in errors)


def test_leave_request_creation_valid(employee_name):
    """LeaveRequest must accept a non‑negative balance and all required fields."""
    lr = LeaveRequest(
        employee_name=employee_name,
        leave_type="annual",
        start_date="2024-07-01",
        end_date="2024-07-05",
        reason="Family vacation",
        balance=15,
    )
    assert lr.employee_name == employee_name
    assert lr.leave_type == "annual"
    assert lr.balance == 15
    # Ensure the validator didn't modify the value
    assert lr.balance >= 0


def test_leave_request_negative_balance_validation(employee_name):
    """A negative balance should trigger the custom validator and raise ValidationError."""
    with pytest.raises(ValidationError) as exc_info:
        LeaveRequest(
            employee_name=employee_name,
            leave_type="sick",
            start_date="2024-08-10",
            end_date="2024-08-12",
            reason="Flu",
            balance=-3,
        )
    errors = exc_info.value.errors()
    # The custom validator adds a ValueError with message "Balance cannot be negative"
    assert any(err["loc"] == ("balance",) and err["msg"] == "Balance cannot be negative" for err in errors)


def test_leave_request_missing_balance_validation(employee_name):
    """Omitting the mandatory 'balance' field should raise a ValidationError."""
    with pytest.raises(ValidationError) as exc_info:
        LeaveRequest(
            employee_name=employee_name,
            leave_type="casual",
            start_date="2024-09-01",
            end_date="2024-09-02",
            reason="Personal",
            # balance omitted on purpose
        )
    errors = exc_info.value.errors()
    assert any(err["loc"] == ("balance",) and err["msg"] == "field required" for err in errors)
