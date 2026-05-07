import pytest
from datetime import date, timedelta
from pydantic import ValidationError

from app.models import (
    FeedbackRequest,
    FeedbackResponse,
    FeedbackStatus,
    LeaveRequest,
    LeaveStatus,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
@pytest.fixture
def valid_feedback_request():
    """Provide a valid FeedbackRequest instance for reuse in tests."""
    return FeedbackRequest(
        employee_id="emp-123",
        reviewer_id="rev-456",
        comments="Great workplace!",
        rating=5,
        # date_submitted is left to default (today)
    )

@pytest.fixture
def feedback_response_list():
    """Create a list of FeedbackResponse objects with known ratings.

    The list contains three entries with ratings 3, 4, and 5 so the expected
    average is 4.0.
    """
    fr1 = FeedbackResponse(
        feedback_id="fb-001",
        employee_id="emp-1",
        reviewer_id=None,
        comments="Okay",
        rating=3,
        date_submitted=date.today() - timedelta(days=2),
        status=FeedbackStatus.PENDING,
    )
    fr2 = FeedbackResponse(
        feedback_id="fb-002",
        employee_id="emp-2",
        reviewer_id="rev-1",
        comments="Good",
        rating=4,
        date_submitted=date.today() - timedelta(days=1),
        status=FeedbackStatus.PENDING,
    )
    fr3 = FeedbackResponse(
        feedback_id="fb-003",
        employee_id="emp-3",
        reviewer_id="rev-2",
        comments="Excellent",
        rating=5,
        date_submitted=date.today(),
        status=FeedbackStatus.PENDING,
    )
    return [fr1, fr2, fr3]

# ---------------------------------------------------------------------------
# Tests for FeedbackRequest validation
# ---------------------------------------------------------------------------
def test_feedback_request_validation_success(valid_feedback_request):
    """A FeedbackRequest with all required fields should be created successfully.

    The ``date_submitted`` field should default to ``date.today()`` when omitted.
    """
    req = valid_feedback_request
    assert req.employee_id == "emp-123"
    assert req.reviewer_id == "rev-456"
    assert req.comments == "Great workplace!"
    assert req.rating == 5
    # date_submitted defaults to today
    assert req.date_submitted == date.today()

@pytest.mark.parametrize("invalid_rating", [-10, 0, 6, 100])
def test_feedback_request_invalid_rating(invalid_rating):
    """Ratings outside the allowed range (1‑5) must raise a ValidationError."""
    with pytest.raises(ValidationError) as exc_info:
        FeedbackRequest(
            employee_id="emp-001",
            comments="Bad rating test",
            rating=invalid_rating,
        )
    # Ensure the error mentions the rating field
    assert "rating" in str(exc_info.value)

# ---------------------------------------------------------------------------
# Tests for FeedbackResponse factory and utilities
# ---------------------------------------------------------------------------
def test_feedback_response_from_request(valid_feedback_request):
    """The ``from_request`` classmethod should correctly copy data and set defaults.

    It also implicitly tests that the simple ``LeaveRequest`` model can be
    instantiated without interference from the new code.
    """
    # Create a LeaveRequest to verify that original models still work unchanged
    leave = LeaveRequest(
        employee_name="John Doe",
        leave_type="annual",
        start_date="2023-01-01",
        end_date="2023-01-10",
        reason="Vacation",
    )
    assert isinstance(leave, LeaveRequest)

    feedback_id = "fb-xyz"
    response = FeedbackResponse.from_request(feedback_id, valid_feedback_request)
    assert response.feedback_id == feedback_id
    assert response.employee_id == valid_feedback_request.employee_id
    assert response.reviewer_id == valid_feedback_request.reviewer_id
    assert response.comments == valid_feedback_request.comments
    assert response.rating == valid_feedback_request.rating
    assert response.date_submitted == valid_feedback_request.date_submitted
    # Default status must be PENDING as defined in FeedbackStatus
    assert response.status == FeedbackStatus.PENDING

def test_average_rating_calculation(feedback_response_list):
    """average_rating should return the correct mean for a non‑empty list."""
    avg = FeedbackResponse.average_rating(feedback_response_list)
    # (3 + 4 + 5) / 3 = 4.0
    assert pytest.approx(avg, 0.0001) == 4.0

def test_average_rating_empty_list():
    """When an empty list is supplied, average_rating must return 0.0."""
    assert FeedbackResponse.average_rating([]) == 0.0
