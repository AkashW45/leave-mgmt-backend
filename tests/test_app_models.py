import pytest
from pydantic import ValidationError
from app.models import (
    LeaveRequest,
    LeaveStatus,
    EmployeeLeaveBalance,
    LeaveDetailResponse,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
@pytest.fixture
def sample_leave_request():
    """A basic valid LeaveRequest used by multiple tests."""
    return LeaveRequest(
        employee_name="John Doe",
        leave_type="annual",
        start_date="2024-07-01",
        end_date="2024-07-05",
        reason="Family vacation",
    )

@pytest.fixture
def default_employee_balance():
    """EmployeeLeaveBalance with the default 20‑day entitlement."""
    return EmployeeLeaveBalance(employee_name="John Doe")

# ---------------------------------------------------------------------------
# Tests for the newly added EmployeeLeaveBalance model
# ---------------------------------------------------------------------------
def test_employee_leave_balance_default(default_employee_balance):
    """The default annual_balance should be 20 days when not supplied."""
    assert default_employee_balance.employee_name == "John Doe"
    assert default_employee_balance.annual_balance == 20
    # Ensure the schema includes the description we set via Field
    field_info = EmployeeLeaveBalance.model_fields["annual_balance"].metadata[0]
    assert field_info.description == "Annual leave entitlement in days"

def test_employee_leave_balance_custom():
    """A custom balance value should be accepted and stored unchanged."""
    custom_balance = EmployeeLeaveBalance(employee_name="Jane Smith", annual_balance=15)
    assert custom_balance.employee_name == "Jane Smith"
    assert custom_balance.annual_balance == 15

# ---------------------------------------------------------------------------
# Tests for the modified LeaveStatus model
# ---------------------------------------------------------------------------
def test_leave_status_with_remaining_balance():
    """LeaveStatus should correctly store an optional remaining_balance value."""
    status = LeaveStatus(leave_id="L123", status="APPROVED", remaining_balance=12)
    assert status.leave_id == "L123"
    assert status.status == "APPROVED"
    assert status.remaining_balance == 12

def test_leave_status_without_remaining_balance():
    """When remaining_balance is omitted it should be None (the default)."""
    status = LeaveStatus(leave_id="L124", status="PENDING")
    assert status.leave_id == "L124"
    assert status.status == "PENDING"
    assert status.remaining_balance is None

# ---------------------------------------------------------------------------
# Tests for the composite LeaveDetailResponse model
# ---------------------------------------------------------------------------
def test_leave_detail_response_composition(sample_leave_request, default_employee_balance):
    """LeaveDetailResponse must correctly embed LeaveRequest, LeaveStatus, and EmployeeLeaveBalance."""
    status = LeaveStatus(leave_id="L125", status="APPROVED", remaining_balance=18)
    response = LeaveDetailResponse(
        leave=sample_leave_request,
        status=status,
        balance=default_employee_balance,
    )

    # Access the nested objects directly
    assert response.leave == sample_leave_request
    assert response.status == status
    assert response.balance == default_employee_balance

    # The dict representation should contain the nested structures as dicts
    response_dict = response.model_dump()
    assert isinstance(response_dict["leave"], dict)
    assert isinstance(response_dict["status"], dict)
    assert isinstance(response_dict["balance"], dict)
    assert response_dict["balance"]["annual_balance"] == 20

# ---------------------------------------------------------------------------
# Edge‑case tests for balance handling (no validation currently in the model)
# ---------------------------------------------------------------------------
def test_employee_leave_balance_edge_cases():
    """Zero and negative balances are technically allowed because the model does not enforce constraints.
    The test ensures the model accepts these values – business‑logic validation would be elsewhere.
    """
    zero_balance = EmployeeLeaveBalance(employee_name="Zero Balance", annual_balance=0)
    negative_balance = EmployeeLeaveBalance(employee_name="Negative Balance", annual_balance=-5)

    assert zero_balance.annual_balance == 0
    assert negative_balance.annual_balance == -5

    # Ensure that creating a LeaveStatus with a matching remaining_balance works as expected
    status_zero = LeaveStatus(leave_id="L126", status="REJECTED", remaining_balance=0)
    status_negative = LeaveStatus(leave_id="L127", status="REJECTED", remaining_balance=-1)
    assert status_zero.remaining_balance == 0
    assert status_negative.remaining_balance == -1
