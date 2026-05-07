from fastapi import APIRouter
from app.models import LeaveRequest, LeaveStatus
from app.database import db
from pydantic import BaseModel, Field
from datetime import date, datetime
from typing import List, Dict

leave_router = APIRouter()

# ---------------------------------------------------------------------------
# Existing Leave Management Endpoints (unchanged)
# ---------------------------------------------------------------------------
@leave_router.get("/leaves")
def get_all_leaves():
    return {"leaves": list(db.values())}

@leave_router.post("/leaves")
def submit_leave(request: LeaveRequest):
    leave_id = f"LV-{len(db)+1:03d}"
    db[leave_id] = {
        "id": leave_id,
        "employee": request.employee_name,
        "type": request.leave_type,
        "start_date": request.start_date,
        "end_date": request.end_date,
        "reason": request.reason,
        "status": "PENDING"
    }
    return {"status": "SUBMITTED", "leave_id": leave_id}

@leave_router.put("/leaves/{leave_id}/approve")
def approve_leave(leave_id: str):
    if leave_id not in db:
        return {"error": "Leave not found"}
    db[leave_id]["status"] = "APPROVED"
    return {"status": "APPROVED", "leave_id": leave_id}

@leave_router.put("/leaves/{leave_id}/reject")
def reject_leave(leave_id: str):
    if leave_id not in db:
        return {"error": "Leave not found"}
    db[leave_id]["status"] = "REJECTED"
    return {"status": "REJECTED", "leave_id": leave_id}

@leave_router.get("/leaves/{leave_id}")
def get_leave(leave_id: str):
    if leave_id not in db:
        return {"error": "Leave not found"}
    return db[leave_id]

# ---------------------------------------------------------------------------
# New Invoice Generation System for Credit Cards (added)
# ---------------------------------------------------------------------------
# TODO: Acceptance Criteria –
#   * POST /invoices creates an invoice with correct total calculation.
#   * GET /invoices/{invoice_id} returns the stored invoice data.
#   * GET /invoices lists all generated invoices.
#   * Invoice IDs follow the pattern INV-XXXX.
#   * All endpoints return appropriate HTTP status codes and error messages.
#   * Persistence is mocked via an in‑memory dictionary (can be swapped later).

# In‑memory storage for invoices – separate from the leave `db` to avoid clashes.
_invoices: Dict[str, Dict] = {}

class InvoiceRequest(BaseModel):
    card_number: str = Field(..., description="Credit card number (masked or full as per policy)")
    billing_start: date = Field(..., description="Start date of the billing cycle")
    billing_end: date = Field(..., description="End date of the billing cycle")
    transactions: List[float] = Field(..., description="List of transaction amounts for the period")

class InvoiceResponse(BaseModel):
    invoice_id: str
    card_number: str
    billing_period: str
    total_amount: float
    generated_at: datetime
    status: str = "ISSUED"

@leave_router.post("/invoices")
def generate_invoice(request: InvoiceRequest):
    """Generate a credit‑card invoice.

    The function calculates the total amount from the supplied transactions,
    creates a unique invoice identifier, stores the invoice in the in‑memory
    dictionary, and returns the generated invoice details.
    """
    invoice_id = f"INV-{len(_invoices) + 1:04d}"
    total_amount = sum(request.transactions)
    billing_period = f"{request.billing_start.isoformat()} to {request.billing_end.isoformat()}"
    invoice_data = {
        "invoice_id": invoice_id,
        "card_number": request.card_number,
        "billing_period": billing_period,
        "total_amount": total_amount,
        "generated_at": datetime.utcnow(),
        "status": "ISSUED"
    }
    _invoices[invoice_id] = invoice_data
    return InvoiceResponse(**invoice_data)

@leave_router.get("/invoices/{invoice_id}")
def get_invoice(invoice_id: str):
    """Retrieve a single invoice by its identifier."""
    invoice = _invoices.get(invoice_id)
    if not invoice:
        return {"error": "Invoice not found"}
    return InvoiceResponse(**invoice)

@leave_router.get("/invoices")
def list_invoices():
    """List all generated invoices."""
    return {"invoices": list(_invoices.values())}
