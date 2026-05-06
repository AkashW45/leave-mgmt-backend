from pydantic import BaseModel, Field
from datetime import date
from typing import List, Optional
from enum import Enum

# Existing Leave management models (unchanged)
class LeaveRequest(BaseModel):
    employee_name: str
    leave_type: str  # sick, casual, annual
    start_date: str
    end_date: str
    reason: str

class LeaveStatus(BaseModel):
    leave_id: str
    status: str  # PENDING, APPROVED, REJECTED

# TODO: Define acceptance criteria for wealth management API endpoints
# e.g., validation rules, response formats, integration points.

# New wealth management models

class AccountType(str, Enum):
    """Types of accounts supported by Morgan Stanley wealth management."""
    INDIVIDUAL = "Individual"
    JOINT = "Joint"
    TRUST = "Trust"
    CORPORATE = "Corporate"

class Currency(str, Enum):
    USD = "USD"
    EUR = "EUR"
    GBP = "GBP"
    JPY = "JPY"

class WealthAccount(BaseModel):
    """Represents a client wealth management account."""
    account_id: str = Field(..., description="Unique identifier for the account")
    client_name: str = Field(..., description="Full name of the account holder")
    account_type: AccountType = Field(..., description="Type of the account")
    currency: Currency = Field(default=Currency.USD, description="Base currency of the account")
    balance: float = Field(..., ge=0, description="Current balance of the account")
    opened_date: date = Field(default_factory=date.today, description="Date when the account was opened")
    # TODO: Add acceptance criteria for account creation validation

class TransactionType(str, Enum):
    DEPOSIT = "Deposit"
    WITHDRAWAL = "Withdrawal"
    BUY = "Buy"
    SELL = "Sell"
    DIVIDEND = "Dividend"

class TransactionStatus(str, Enum):
    PENDING = "Pending"
    COMPLETED = "Completed"
    FAILED = "Failed"

class Transaction(BaseModel):
    """Represents a financial transaction within a wealth account."""
    transaction_id: str = Field(..., description="Unique identifier for the transaction")
    account_id: str = Field(..., description="The wealth account related to this transaction")
    transaction_type: TransactionType = Field(..., description="Nature of the transaction")
    amount: float = Field(..., gt=0, description="Monetary amount of the transaction")
    currency: Currency = Field(default=Currency.USD)
    status: TransactionStatus = Field(default=TransactionStatus.PENDING)
    transaction_date: date = Field(default_factory=date.today)
    description: Optional[str] = Field(None, description="Optional free‑form description")
    # TODO: Ensure transaction amounts are converted correctly when currency differs from account currency

class Holding(BaseModel):
    """Represents a security holding within a portfolio."""
    ticker: str = Field(..., description="Ticker symbol of the security")
    quantity: float = Field(..., gt=0, description="Number of shares/units held")
    average_price: float = Field(..., gt=0, description="Average acquisition price per unit")
    currency: Currency = Field(default=Currency.USD)
    # TODO: Add validation to ensure average_price aligns with market data

class Portfolio(BaseModel):
    """Aggregates holdings for a wealth account."""
    portfolio_id: str = Field(..., description="Unique identifier for the portfolio")
    account_id: str = Field(..., description="Associated wealth account")
    holdings: List[Holding] = Field(default_factory=list, description="List of security holdings")
    created_date: date = Field(default_factory=date.today)
    # TODO: Define acceptance criteria for portfolio valuation calculations

# End of file