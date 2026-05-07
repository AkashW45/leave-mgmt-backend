from datetime import date, datetime
from typing import List

from pydantic import BaseModel


class LeaveRequest(BaseModel):
    employee_name: str
    leave_type: str  # sick, casual, annual
    start_date: str
    end_date: str
    reason: str


class LeaveStatus(BaseModel):
    leave_id: str
    status: str  # PENDING, APPROVED, REJECTED


# ==============================
# Credit Card Invoice Models
# ==============================

class Transaction(BaseModel):
    """Represents a single credit‑card transaction.

    TODO: Extend with currency conversion support and fraud flags.
    """
    transaction_id: str
    card_number: str
    amount: float
    currency: str  # e.g. 'USD', 'EUR'
    merchant: str
    timestamp: datetime


class InvoiceItem(BaseModel):
    """Line item that appears on an invoice.

    TODO: Add tax, discount, and category fields if required by the bank.
    """
    description: str
    amount: float


class CreditCardInvoice(BaseModel):
    """Aggregates transactions into a bill for a specific billing period.

    The model is deliberately simple – production systems will likely need
    additional fields (e.g., interest, minimum payment, reward points).
    """

    invoice_id: str
    card_number: str
    billing_period_start: date
    billing_period_end: date
    due_date: date
    items: List[InvoiceItem]
    total_amount: float
    status: str  # DUE, PAID, OVERDUE

    @classmethod
    def generate(
        cls,
        card_number: str,
        transactions: List[Transaction],
        period_start: date,
        period_end: date,
        due_date: date,
    ) -> "CreditCardInvoice":
        """Generate an invoice from a list of transactions.

        The method filters the provided transactions to those that fall within
        ``period_start`` and ``period_end`` (inclusive), creates ``InvoiceItem``
        entries, computes the total amount, and returns a populated
        ``CreditCardInvoice`` instance.

        TODO: Add validation to ensure ``period_start`` <= ``period_end`` and
        that ``due_date`` is after ``period_end``.
        """
        # Filter transactions for the billing period
        period_items = [
            t
            for t in transactions
            if period_start <= t.timestamp.date() <= period_end
        ]

        # Create invoice line items
        invoice_items = [
            InvoiceItem(
                description=f"{t.merchant} - {t.timestamp.isoformat()}",
                amount=t.amount,
            )
            for t in period_items
        ]

        total = sum(item.amount for item in invoice_items)
        invoice_id = f"{card_number}-{period_end.isoformat()}"

        return cls(
            invoice_id=invoice_id,
            card_number=card_number,
            billing_period_start=period_start,
            billing_period_end=period_end,
            due_date=due_date,
            items=invoice_items,
            total_amount=total,
            status="DUE",
        )


def generate_invoice(
    card_number: str,
    transactions: List[Transaction],
    period_start: date,
    period_end: date,
    due_date: date,
) -> CreditCardInvoice:
    """Convenience wrapper around ``CreditCardInvoice.generate``.

    This function can be used by API endpoints or background jobs.

    TODO: Hook this function into the persistence layer to store the generated
    invoice and emit notifications to the cardholder.
    """
    return CreditCardInvoice.generate(
        card_number=card_number,
        transactions=transactions,
        period_start=period_start,
        period_end=period_end,
        due_date=due_date,
    )
