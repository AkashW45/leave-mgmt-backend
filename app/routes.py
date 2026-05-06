from fastapi import APIRouter, HTTPException
from app.models import LeaveRequest, LeaveStatus
from app.database import db

# Existing leave management router
leave_router = APIRouter()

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

# ------------------------------------------------------------
# New Wealth Management router for Morgan Stanley runbook release
# ------------------------------------------------------------
# TODO: Integrate with real portfolio service and persistence layer
# TODO: Implement authentication & authorization for wealth endpoints
# TODO: Add comprehensive validation and error handling

wealth_router = APIRouter(prefix="/wealth")

@wealth_router.get("/portfolio/{client_id}")
def get_portfolio(client_id: str):
    """Retrieve the investment portfolio for a given client.

    Acceptance Criteria (TODO):
    - Return a 200 response with portfolio details when client exists.
    - Return a 404 error when the client_id is not found.
    - Ensure sensitive data is masked according to compliance rules.
    """
    # Placeholder in‑memory store – replace with real DB call
    portfolio_store = {
        "C-001": {"cash": 100000, "holdings": [{"ticker": "AAPL", "shares": 50}]},
        "C-002": {"cash": 250000, "holdings": [{"ticker": "GOOGL", "shares": 30}]},
    }
    if client_id not in portfolio_store:
        raise HTTPException(status_code=404, detail="Client not found")
    return {"client_id": client_id, "portfolio": portfolio_store[client_id]}

@wealth_router.post("/investment/{client_id}")
def create_investment(client_id: str, investment: dict):
    """Create a new investment record for a client.

    Acceptance Criteria (TODO):
    - Validate the investment payload (ticker, amount, etc.).
    - Persist the investment to the data store.
    - Return a confirmation with a generated investment ID.
    """
    # In a real implementation, this would involve DB operations and business logic.
    # Here we simulate ID generation.
    investment_id = f"INV-{len(db)+1:04d}"
    # Store a simplified representation in the shared in‑memory db for demo purposes.
    db[investment_id] = {
        "id": investment_id,
        "client_id": client_id,
        "investment": investment,
        "status": "PENDING"
    }
    return {"status": "CREATED", "investment_id": investment_id}

@wealth_router.delete("/investment/{investment_id}")
def delete_investment(investment_id: str):
    """Delete an existing investment.

    Acceptance Criteria (TODO):
    - Only allow deletion of investments with status PENDING.
    - Return appropriate error codes for not found or forbidden actions.
    """
    if investment_id not in db:
        raise HTTPException(status_code=404, detail="Investment not found")
    if db[investment_id].get("status") != "PENDING":
        raise HTTPException(status_code=403, detail="Only pending investments can be deleted")
    del db[investment_id]
    return {"status": "DELETED", "investment_id": investment_id}
