from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date

class LeaveRequest(BaseModel):
    employee_name: str
    leave_type: str  # sick, casual, annual
    start_date: str
    end_date: str
    reason: str

class LeaveStatus(BaseModel):
    leave_id: str
    status: str  # PENDING, APPROVED, REJECTED

# TODO: Define acceptance criteria for feedback creation, validation, and lifecycle
class FeedbackStatus:
    """Possible statuses for a feedback entry."""
    PENDING = "PENDING"
    REVIEWED = "REVIEWED"
    ARCHIVED = "ARCHIVED"

class FeedbackRequest(BaseModel):
    """Model representing a feedback submission from an employee or reviewer."""
    employee_id: str = Field(..., description="Unique identifier of the employee giving feedback")
    reviewer_id: Optional[str] = Field(None, description="Identifier of the reviewer (HR or manager)")
    comments: str = Field(..., min_length=1, description="Feedback text")
    rating: int = Field(..., ge=1, le=5, description="Rating score from 1 (lowest) to 5 (highest)")
    date_submitted: date = Field(default_factory=date.today, description="Date the feedback was submitted")
    # TODO: Add validation to ensure rating is within allowed range (already enforced by Field)

class FeedbackResponse(BaseModel):
    """Model representing a feedback record as stored/retrieved by the system."""
    feedback_id: str = Field(..., description="Unique identifier for the feedback entry")
    employee_id: str
    reviewer_id: Optional[str]
    comments: str
    rating: int
    date_submitted: date
    status: str = Field(default=FeedbackStatus.PENDING, description="Current status of the feedback")
    # TODO: Implement business rules for status transitions (e.g., PENDING -> REVIEWED)

    @classmethod
    def from_request(cls, feedback_id: str, request: FeedbackRequest) -> "FeedbackResponse":
        """Factory method to create a FeedbackResponse from a FeedbackRequest."""
        return cls(
            feedback_id=feedback_id,
            employee_id=request.employee_id,
            reviewer_id=request.reviewer_id,
            comments=request.comments,
            rating=request.rating,
            date_submitted=request.date_submitted,
            status=FeedbackStatus.PENDING,
        )

    @staticmethod
    def average_rating(feedbacks: List["FeedbackResponse"]) -> float:
        """Calculate the average rating from a list of feedback entries."""
        if not feedbacks:
            return 0.0
        total = sum(f.rating for f in feedbacks)
        return total / len(feedbacks)
