from pydantic import BaseModel
from enum import Enum
from datetime import date, datetime
from typing import Optional


class LeaveRequest(BaseModel):
    """Existing leave request model (placeholder fields)."""
    id: int
    employee_id: int
    start_date: date
    end_date: date
    status: str


class LeaveStatus(BaseModel):
    """Existing leave status model (placeholder)."""
    status: str


class EmployeeStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class Employee(BaseModel):
    """Represents an employee in the system."""
    id: int
    name: str
    status: EmployeeStatus


class Entitlement(BaseModel):
    """Entitlement record for a given employee and year."""
    id: int
    employee_id: int
    year: int
    days_allocated: int = 20
    balance: int = 20


class ChangeType(str, Enum):
    ALLOCATION = "allocation"
    DEDUCTION = "deduction"


class BalanceHistory(BaseModel):
    """Audit‑ready history of balance changes."""
    id: int
    employee_id: int
    timestamp: datetime
    change_type: ChangeType
    days_changed: int
    reference_id: int  # e.g., entitlement ID or leave request ID
