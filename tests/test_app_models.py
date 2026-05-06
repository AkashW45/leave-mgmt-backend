import pytest
from datetime import datetime
from app.models import LeaveRequest, LeaveStatus

@pytest.fixture
def sample_leave():
    """A basic 5‑day leave request used by multiple tests."""
    return LeaveRequest(
        employee_name="John Doe",
        leave_type="annual",
        start_date="2023-09-01",
        end_date="2023-09-05",
        reason="Family vacation",
    )

def test_parse_date_helper():
    """_parse_date should correctly convert an ISO string to a datetime object."""
    lr = LeaveRequest(
        employee_name="A",
        leave_type="sick",
        start_date="2023-01-01",
        end_date="2023-01-02",
        reason="Flu",
    )
    dt = lr._parse_date("2023-01-15")
    assert isinstance(dt, datetime)
    assert dt.year == 2023 and dt.month == 1 and dt.day == 15

def test_duration_property(sample_leave):
    """duration must count both start and end dates inclusive."""
    assert sample_leave.duration == 5  # Sep 1‑5 inclusive

def test_approve_reduces_balance(sample_leave):
    """Approving a leave deducts the correct number of days from balance."""
    initial_balance = sample_leave.balance
    required = sample_leave.duration
    sample_leave.approve()
    assert sample_leave.balance == initial_balance - required

def test_approve_raises_when_insufficient_balance():
    """A ValueError is raised if the leave would make the balance negative."""
    lr = LeaveRequest(
        employee_name="B",
        leave_type="annual",
        start_date="2023-12-20",
        end_date="2024-01-10",
        reason="Long vacation",
        balance=10,  # deliberately low
    )
    # duration is 22 days (including both ends)
    assert lr.duration == 22
    with pytest.raises(ValueError) as exc:
        lr.approve()
    assert "Insufficient leave balance" in str(exc.value)

def test_end_date_before_start_date_raises():
    """The validator should reject a request where end_date < start_date."""
    with pytest.raises(ValueError) as exc:
        LeaveRequest(
            employee_name="C",
            leave_type="casual",
            start_date="2023-05-10",
            end_date="2023-05-05",
            reason="Wrong dates",
        )
    assert "end_date cannot be before start_date" in str(exc.value)
